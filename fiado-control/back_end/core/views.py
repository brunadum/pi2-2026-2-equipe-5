import calendar
import json
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
import jwt
import datetime
from django.contrib.auth.hashers import check_password
from django.conf import settings

from django.core.serializers.json import DjangoJSONEncoder

from django.http import JsonResponse
from django.db import connection, transaction
from django.views.decorators.csrf import csrf_exempt

from .financeiro import CENTAVO, ZERO, consultar_parcelas, identificador, validar_valor
from .validacoes import (
    campos_ausentes, cpf_valido, data_iso, filtro_cpf, filtro_telefone,
    normalizar_cpf, normalizar_telefone,
)


class APIJSONEncoder(DjangoJSONEncoder):
    def default(self, objeto):
        if isinstance(objeto, Decimal):
            return float(objeto)
        return super().default(objeto)


def _json(dados, status=200):
    return JsonResponse(
        dados,
        status=status,
        safe=False,
        encoder=APIJSONEncoder,
        json_dumps_params={"ensure_ascii": False},
    )


def _erro(codigo, mensagem, status, **extra):
    return _json({"erro": codigo, "mensagem": mensagem, **extra}, status=status)


def _ler_json(request):
    """Devolve o corpo como dict, ou None se não for um JSON de objeto."""
    try:
        dados = json.loads(request.body, parse_float=Decimal)
    except (ValueError, UnicodeDecodeError, InvalidOperation):
        return None
    return dados if isinstance(dados, dict) else None


def _json_invalido():
    return _erro("json_invalido", "O corpo da requisição não é um JSON válido", 400)


def _apenas_digitos(texto):
    if texto is None:
        return ""
    return "".join(c for c in str(texto) if c.isdigit())


def _obter_usuario_padrao():
    with connection.cursor() as cursor:
        cursor.execute("SELECT id_usuario FROM usuario WHERE ativo = TRUE ORDER BY id_usuario LIMIT 1")
        row = cursor.fetchone()
        return row[0] if row else 1


# ---------------------------------------------------------------- clientes

CAMPOS_OBRIGATORIOS_CLIENTE = ("nome", "cpf", "telefone")

def _consultar_clientes(nome="", cpf="", telefone=""):
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT
                c.id_cliente,
                c.nome,
                c.cpf,
                c.limite_credito,
                c.ativo,
                c.credito_bloqueado,
                ct.numero,
                c.logradouro_bairro,
                c.numero
            FROM cliente c
            LEFT JOIN cliente_telefone ct
                ON c.id_cliente = ct.id_cliente
            ORDER BY c.id_cliente, ct.id_telefone
        """)

        registros = cursor.fetchall()

    clientes = {}

    for (
        id_cliente,
        nome_cliente,
        cpf_cliente,
        limite_credito,
        ativo,
        bloqueado,
        numero_telefone,
        logradouro_bairro,
        numero_endereco,
    ) in registros:

        if id_cliente not in clientes:
            clientes[id_cliente] = {
                "id_cliente": id_cliente,
                "nome": nome_cliente,
                "cpf": _apenas_digitos(cpf_cliente),
                "telefone": [],
                "limite_credito": limite_credito,
                "credito_bloqueado": bloqueado,
                "ativo": ativo,

                # Endereço recuperado do PostgreSQL.
                "endereco": {
                    "logradouro_bairro": logradouro_bairro or "",
                    "numero": numero_endereco or "",
                },
            }

        if (
            numero_telefone
            and numero_telefone not in clientes[id_cliente]["telefone"]
        ):
            clientes[id_cliente]["telefone"].append(numero_telefone)

    resultado = list(clientes.values())

    if nome:
        resultado = [
            c for c in resultado
            if nome.lower() in c["nome"].lower()
        ]

    if cpf:
        cpf_limpo = _apenas_digitos(cpf)
        resultado = [
            c for c in resultado
            if cpf_limpo in _apenas_digitos(c["cpf"])
        ]

    if telefone:
        tel_limpo = _apenas_digitos(telefone)
        resultado = [
            c for c in resultado
            if any(
                tel_limpo in _apenas_digitos(t)
                for t in c["telefone"]
            )
        ]

    return resultado


def _buscar_cliente(id_cliente, bloquear=False):
    with connection.cursor() as cursor:

        # Consulta os dados do cliente, incluindo o endereço.
        cursor.execute(
            "SELECT id_cliente, nome, cpf, limite_credito, "
            "ativo, credito_bloqueado, logradouro_bairro, numero "
            "FROM cliente WHERE id_cliente = %s"
            + (" FOR UPDATE" if bloquear else ""),
            [id_cliente],
        )

        linha = cursor.fetchone()

        if linha is None:
            return None

        # Consulta os telefones do cliente.
        cursor.execute(
            "SELECT numero FROM cliente_telefone "
            "WHERE id_cliente = %s ORDER BY id_telefone",
            [id_cliente],
        )

        telefones = [r[0] for r in cursor.fetchall()]

    return {
        "id_cliente": linha[0],
        "nome": linha[1],
        "cpf": _apenas_digitos(linha[2]),
        "telefone": telefones,
        "limite_credito": linha[3],
        "credito_bloqueado": linha[5],
        "ativo": linha[4],

        # Endereço recuperado do PostgreSQL.
        "endereco": {
            "logradouro_bairro": linha[6] or "",
            "numero": linha[7] or "",
        },
    }


def _cliente_nao_encontrado():
    return _erro(
        "cliente_nao_encontrado",
        "Cliente não encontrado",
        404,
    )

def _validar_endereco(endereco):
    """Devolve ((logradouro_bairro, numero), None) ou ((None, None), resposta de erro)."""
    if not isinstance(endereco, dict):
        return (None, None), _erro("campo_invalido", "Endereço deve ser um objeto", 400)
    if "logradouro_bairro" not in endereco or "numero" not in endereco:
        return (None, None), _erro("campo_obrigatorio", "Informe o logradouro, bairro e número", 400)
    logradouro_bairro = endereco["logradouro_bairro"]
    numero = endereco["numero"]
    if not isinstance(logradouro_bairro, str) or len(logradouro_bairro.strip()) > 255:
        return (None, None), _erro("campo_invalido", "Logradouro e bairro inválidos", 400)
    if not isinstance(numero, str) or len(numero.strip()) > 20:
        return (None, None), _erro("campo_invalido", "Número do endereço inválido", 400)
    return (logradouro_bairro.strip(), numero.strip()), None


def _cadastrar_cliente(request):
    from .configuracoes import politicas
    opcoes = politicas()
    usuario = getattr(request, 'usuario', None)
    if not opcoes['operador_cadastrar_cliente'] and (usuario is None or usuario.perfil != 'gerente'):
        return _erro('acesso_negado', 'Cadastro de clientes restrito ao gerente pela configuração', 403)
    dados = _ler_json(request)
    if dados is None:
        return _json_invalido()
    faltando = campos_ausentes(dados, CAMPOS_OBRIGATORIOS_CLIENTE)
    if faltando:
        return _erro('campo_obrigatorio', 'Campos obrigatórios ausentes', 400, campos=faltando)
    nome = dados['nome']
    cpf = normalizar_cpf(dados['cpf'])
    telefones = dados['telefone']
    if not isinstance(nome, str) or not 1 <= len(nome.strip()) <= 100:
        return _erro('campo_invalido', 'Nome deve ser texto com até 100 caracteres', 400)
    if cpf is None:
        return _erro('cpf_invalido', 'CPF deve conter 11 dígitos, com ou sem a máscara XXX.XXX.XXX-XX', 422)
    if not isinstance(telefones, list):
        return _erro('telefone_invalido', 'Telefone deve ser uma lista de números brasileiros com DDD', 400)
    telefones = [normalizar_telefone(t) for t in telefones]
    if not telefones or any(t is None for t in telefones):
        return _erro('telefone_invalido', 'Informe telefone fixo ou celular com DDD e DDI 55 opcional', 400)
    telefones = list(dict.fromkeys(telefones))
    endereco = (None, None)
    if dados.get('endereco') is not None:
        endereco, erro = _validar_endereco(dados['endereco'])
        if erro is not None:
            return erro
    with transaction.atomic(), connection.cursor() as cursor:
        # Serializa apenas cadastros com o mesmo CPF, incluindo o seed formatado.
        cursor.execute('SELECT pg_advisory_xact_lock(%s)', [int(cpf)])
        cursor.execute("SELECT id_cliente, ativo FROM cliente WHERE REGEXP_REPLACE(cpf, '[^0-9]', '', 'g') = %s "
                       'FOR UPDATE', [cpf])
        existente = cursor.fetchone()
        if existente and existente[1]:
            return _erro('cpf_duplicado', 'CPF já cadastrado para outro cliente', 409)
        if existente:
            # A exclusão é lógica: o mesmo CPF reativa o cadastro e preserva o histórico,
            # o limite e o bloqueio definidos pelo gerente. Nome, telefones e endereço
            # passam a ser os informados agora.
            id_cliente = existente[0]
            cursor.execute('UPDATE cliente SET nome = %s, ativo = TRUE, '
                           'logradouro_bairro = COALESCE(%s, logradouro_bairro), numero = COALESCE(%s, numero) '
                           'WHERE id_cliente = %s', [nome.strip(), *endereco, id_cliente])
            cursor.execute('DELETE FROM cliente_telefone WHERE id_cliente = %s', [id_cliente])
            for telefone in telefones:
                cursor.execute('INSERT INTO cliente_telefone (id_cliente, numero) VALUES (%s, %s)', [id_cliente, telefone])
            return _json({**_buscar_cliente(id_cliente), 'reativado': True})
        # O seed contém CPFs ilustrativos: duplicidade existente tem precedência.
        if not cpf_valido(cpf):
            return _erro('cpf_invalido', 'CPF inválido: confira os dígitos verificadores', 422)
        cursor.execute('INSERT INTO cliente (nome, cpf, limite_credito, ativo, logradouro_bairro, numero) '
                       'VALUES (%s, %s, %s, TRUE, %s, %s) RETURNING id_cliente',
                       [nome.strip(), cpf, opcoes['limite_padrao_cliente'], *endereco])
        id_cliente = cursor.fetchone()[0]
        for telefone in telefones:
            cursor.execute('INSERT INTO cliente_telefone (id_cliente, numero) VALUES (%s, %s)', [id_cliente, telefone])
        novo = _buscar_cliente(id_cliente)
    return _json(novo, status=201)


@csrf_exempt
def clientes(request):
    if request.method == "GET":
        nome = request.GET.get('nome', '').strip()
        cpf = request.GET.get('cpf', '').strip()
        telefone = request.GET.get('telefone', '').strip()
        if len(nome) > 100 or cpf and filtro_cpf(cpf) is None or telefone and filtro_telefone(telefone) is None:
            return _erro('campo_invalido', 'Confira os filtros: nome até 100 caracteres, CPF até 11 dígitos e telefone até 11 dígitos com DDI 55 opcional', 400)
        lista = _consultar_clientes(nome, filtro_cpf(cpf) if cpf else '', filtro_telefone(telefone) if telefone else '')
        return _json(lista)

    if request.method == "POST":
        return _cadastrar_cliente(request)

    return _erro("metodo_nao_permitido", "Método não permitido nesta rota", 405)


@csrf_exempt
def cliente_detalhe(request, id_cliente):
    id_cliente = identificador(id_cliente)

    if id_cliente is None:
        return _erro(
            "campo_invalido",
            "Identificador do cliente deve ser um inteiro positivo válido",
            400,
        )

    if request.method == "GET":
        cliente = _buscar_cliente(id_cliente)

        if cliente is None:
            return _cliente_nao_encontrado()

        return _json(cliente)

    if request.method == "PUT":
        if getattr(request, "usuario", None) is None:
            return _erro(
                "nao_autenticado",
                "Autenticação necessária",
                401,
            )

        dados = _ler_json(request)

        if dados is None:
            return _json_invalido()

        faltando = campos_ausentes(dados, ("nome", "telefone"))

        if faltando:
            return _erro(
                "campo_obrigatorio",
                "Campos obrigatórios ausentes",
                400,
                campos=faltando,
            )

        nome = dados["nome"]
        telefones = dados["telefone"]

        # Recebe e valida os dados do endereço.
        endereco = dados.get("endereco")
        if endereco is not None:
            (logradouro_bairro, numero), erro = _validar_endereco(endereco)
            if erro is not None:
                return erro

        # Validação do nome.
        if not isinstance(nome, str) or not 1 <= len(nome.strip()) <= 100:
            return _erro(
                "campo_invalido",
                "Nome deve conter entre 1 e 100 caracteres",
                400,
            )

        # Validação do CPF.
        cpf_informado = "cpf" in dados and dados["cpf"] not in (None, "")
        cpf = normalizar_cpf(dados["cpf"]) if cpf_informado else None

        if cpf_informado and (cpf is None or not cpf_valido(cpf)):
            return _erro(
                "cpf_invalido",
                "CPF inválido",
                422,
            )

        # Validação dos telefones.
        if not isinstance(telefones, list):
            return _erro(
                "telefone_invalido",
                "Telefone deve ser uma lista",
                400,
            )

        telefones = [normalizar_telefone(t) for t in telefones]

        if not telefones or any(t is None for t in telefones):
            return _erro(
                "telefone_invalido",
                "Informe um telefone válido com DDD",
                400,
            )

        telefones = list(dict.fromkeys(telefones))

        with transaction.atomic():
            with connection.cursor() as cursor:

                # Verifica se o cliente existe.
                cursor.execute(
                    "SELECT id_cliente FROM cliente "
                    "WHERE id_cliente = %s FOR UPDATE",
                    [id_cliente],
                )

                if cursor.fetchone() is None:
                    return _cliente_nao_encontrado()

                # Atualização do nome e CPF.
                if cpf_informado:
                    cursor.execute(
                        "SELECT 1 FROM cliente "
                        "WHERE REGEXP_REPLACE(cpf, '[^0-9]', '', 'g') = %s "
                        "AND id_cliente <> %s",
                        [cpf, id_cliente],
                    )

                    if cursor.fetchone():
                        return _erro(
                            "cpf_duplicado",
                            "CPF já cadastrado para outro cliente",
                            409,
                        )

                    cursor.execute(
                        "UPDATE cliente SET nome = %s, cpf = %s "
                        "WHERE id_cliente = %s",
                        [nome.strip(), cpf, id_cliente],
                    )

                else:
                    cursor.execute(
                        "UPDATE cliente SET nome = %s "
                        "WHERE id_cliente = %s",
                        [nome.strip(), id_cliente],
                    )

                # Atualização do endereço no PostgreSQL.
                if endereco is not None:
                    cursor.execute(
                        "UPDATE cliente "
                        "SET logradouro_bairro = %s, numero = %s "
                        "WHERE id_cliente = %s",
                        [
                            logradouro_bairro,
                            numero,
                            id_cliente,
                        ],
                    )

                # Remove os telefones antigos.
                cursor.execute(
                    "DELETE FROM cliente_telefone WHERE id_cliente = %s",
                    [id_cliente],
                )

                # Insere os telefones atualizados.
                for telefone in telefones:
                    cursor.execute(
                        "INSERT INTO cliente_telefone "
                        "(id_cliente, numero) VALUES (%s, %s)",
                        [id_cliente, telefone],
                    )

            cliente = _buscar_cliente(id_cliente)

        return _json(cliente)

    if request.method == "DELETE":
        if getattr(request, "usuario", None) is None:
            return _erro(
                "nao_autenticado",
                "Autenticação necessária",
                401,
            )

        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT ativo FROM cliente "
                    "WHERE id_cliente = %s FOR UPDATE",
                    [id_cliente],
                )

                registro = cursor.fetchone()

                if registro is None or not registro[0]:
                    return _cliente_nao_encontrado()

                parcelas = consultar_parcelas(id_cliente)

                saldo_devedor = sum(
                    (p["valor_atualizado"] for p in parcelas),
                    ZERO,
                )

                if saldo_devedor > ZERO:
                    return _erro(
                        "cliente_com_divida",
                        "Cliente possui dívidas pendentes",
                        409,
                    )

                cursor.execute(
                    "UPDATE cliente SET ativo = FALSE "
                    "WHERE id_cliente = %s",
                    [id_cliente],
                )

        return _json({
            "mensagem": "Cliente desativado com sucesso"
        })

    return _erro(
        "metodo_nao_permitido",
        "Método não permitido nesta rota",
        405,
    )

def _parcelas_do_cliente(id_cliente, status=None):
    parcelas = consultar_parcelas(id_cliente)
    for parcela in parcelas:
        parcela.pop('id_cliente')
        parcela.pop('nome')
    return [p for p in parcelas if p['status'] == status] if status else parcelas


@csrf_exempt
def cliente_parcelas(request, id_cliente):
    if request.method != "GET":
        return _erro("metodo_nao_permitido", "Método não permitido nesta rota", 405)
    id_cliente = identificador(id_cliente)
    if id_cliente is None:
        return _erro('campo_invalido', 'Identificador do cliente deve ser um inteiro positivo válido', 400)
    if _buscar_cliente(id_cliente) is None:
        return _cliente_nao_encontrado()

    status = request.GET.get("status", "").strip()
    if status and status not in ("pendente", "parcial", "pago", "atrasado"):
        return _erro("campo_invalido", "status deve ser pendente, parcial, pago ou atrasado", 400)
    return _json(_parcelas_do_cliente(id_cliente, status or None))


@csrf_exempt
def cliente_saldo(request, id_cliente):
    if request.method != "GET":
        return _erro("metodo_nao_permitido", "Método não permitido nesta rota", 405)
    id_cliente = identificador(id_cliente)
    if id_cliente is None:
        return _erro('campo_invalido', 'Identificador do cliente deve ser um inteiro positivo válido', 400)
    cliente = _buscar_cliente(id_cliente)
    if cliente is None:
        return _cliente_nao_encontrado()

    parcelas = _parcelas_do_cliente(id_cliente)
    saldo = round(sum((p["valor_atualizado"] for p in parcelas), ZERO), 2)
    return _json({
        "id_cliente": id_cliente,
        "saldo_devedor": saldo,
        "limite_credito": cliente["limite_credito"],
        "limite_disponivel": max(ZERO, cliente["limite_credito"] - saldo),
        "possui_parcelas_atrasadas": any(p["status"] == "atrasado" for p in parcelas),
        "credito_bloqueado": cliente["credito_bloqueado"],
    })


@csrf_exempt
def cliente_historico(request, id_cliente):
    if request.method != "GET":
        return _erro("metodo_nao_permitido", "Método não permitido nesta rota", 405)
    if getattr(request, "usuario", None) is None:
        return _erro("nao_autenticado", "Autenticação necessária", 401)

    id_cliente = identificador(id_cliente)
    if id_cliente is None:
        return _erro("campo_invalido", "Identificador do cliente deve ser um inteiro positivo válido", 400)
    if _buscar_cliente(id_cliente) is None:
        return _cliente_nao_encontrado()

    filtros_data = {}
    for campo in ("data_inicio", "data_fim"):
        valor = request.GET.get(campo, "").strip()
        if not valor:
            continue
        try:
            filtros_data[campo] = data_iso(valor)
        except ValueError:
            return _erro("campo_invalido", "Datas de filtro devem estar no formato AAAA-MM-DD", 400)

    if "data_inicio" in filtros_data and "data_fim" in filtros_data and filtros_data["data_inicio"] > filtros_data["data_fim"]:
        return _erro("campo_invalido", "data_inicio não pode ser posterior a data_fim", 400)

    movimentacoes = []
    with connection.cursor() as cursor:
        sql_vendas = """
            SELECT id_venda, data_venda::date, valor_total, status
            FROM venda
            WHERE id_cliente = %s
        """
        params_vendas = [id_cliente]
        if "data_inicio" in filtros_data:
            sql_vendas += " AND data_venda::date >= %s"
            params_vendas.append(filtros_data["data_inicio"])
        if "data_fim" in filtros_data:
            sql_vendas += " AND data_venda::date <= %s"
            params_vendas.append(filtros_data["data_fim"])

        cursor.execute(sql_vendas, params_vendas)
        for id_venda, data_mov, valor_total, status_venda in cursor.fetchall():
            movimentacoes.append({
                "tipo": "venda",
                "id": id_venda,
                "data": data_mov.isoformat(),
                "valor": valor_total,
            })
            if status_venda == "cancelada":
                movimentacoes.append({
                    "tipo": "cancelamento",
                    "id": id_venda,
                    "data": data_mov.isoformat(),
                    "valor": valor_total,
                })

        sql_rec = """
            SELECT r.id_recebimento, r.data_pagamento, r.valor_recebido
            FROM recebimento r
            INNER JOIN pagamento p ON p.id_pagamento = r.id_pagamento
            INNER JOIN venda v ON v.id_venda = p.id_venda
            WHERE v.id_cliente = %s
        """
        params_rec = [id_cliente]
        if "data_inicio" in filtros_data:
            sql_rec += " AND r.data_pagamento >= %s"
            params_rec.append(filtros_data["data_inicio"])
        if "data_fim" in filtros_data:
            sql_rec += " AND r.data_pagamento <= %s"
            params_rec.append(filtros_data["data_fim"])

        cursor.execute(sql_rec, params_rec)
        for id_rec, data_pag, valor_rec in cursor.fetchall():
            movimentacoes.append({
                "tipo": "pagamento",
                "id": id_rec,
                "data": data_pag.isoformat(),
                "valor": valor_rec,
            })

    movimentacoes.sort(key=lambda item: (item["data"], item["id"]), reverse=True)
    return _json(movimentacoes)


# ------------------------------------------------------------------ vendas

CAMPOS_OBRIGATORIOS_VENDA = (
    "id_cliente",
    "modalidade",
    "valor_total",
    "data_primeiro_vencimento",
)
MODALIDADES = ("fiado", "a_prazo")
MOTIVOS_EXCECAO = ("limite_credito_excedido", "parcelas_em_atraso")


def _somar_meses(data, meses):
    indice = data.month - 1 + meses
    ano = data.year + indice // 12
    mes = indice % 12 + 1
    dia = min(data.day, calendar.monthrange(ano, mes)[1])
    return date(ano, mes, dia)

def _consultar_vendas(filtros=None):
    filtros = filtros or {}
    condicoes = []
    parametros = []

    # Filtros de cliente, status e modalidade.
    for campo in ('id_cliente', 'status', 'modalidade'):
        if campo in filtros:
            condicoes.append(f'v.{campo} = %s')
            parametros.append(filtros[campo])

    # Filtros de data.
    for campo, operador in (
        ('data_inicio', '>='),
        ('data_fim', '<=')
    ):
        if campo in filtros:
            condicoes.append(
                f'v.data_venda::date {operador} %s'
            )
            parametros.append(filtros[campo])

    where = (
        ' WHERE ' + ' AND '.join(condicoes)
        if condicoes else ''
    )

    with connection.cursor() as cursor:

        # Consulta as vendas.
        cursor.execute("""
            SELECT
                v.id_venda,
                v.id_cliente,
                c.nome,
                v.id_usuario,
                v.data_venda,
                v.valor_total,
                v.modalidade,
                v.status,
                v.motivo_rejeicao,
                v.autorizado_por
            FROM venda v
            INNER JOIN cliente c
                ON v.id_cliente = c.id_cliente
        """ + where + ' ORDER BY v.id_venda', parametros)

        registros = cursor.fetchall()

        # NOVO: identifica as vendas encontradas.
        ids_vendas = [registro[0] for registro in registros]

        itens_por_venda = {}

        # NOVO: consulta os produtos no PostgreSQL.
        if ids_vendas:
            cursor.execute("""
                SELECT
                    id_item,
                    id_venda,
                    nome_produto,
                    quantidade,
                    preco_unitario,
                    subtotal
                FROM venda_item
                WHERE id_venda = ANY(%s)
                ORDER BY id_venda, id_item
            """, [ids_vendas])

            registros_itens = cursor.fetchall()

            for (
                id_item,
                id_venda,
                nome_produto,
                quantidade,
                preco_unitario,
                subtotal,
            ) in registros_itens:

                item = {
                    "id_item": id_item,
                    "nome_produto": nome_produto,
                    "quantidade": quantidade,
                    "preco_unitario": float(preco_unitario),
                    "subtotal": float(subtotal),
                }

                if id_venda not in itens_por_venda:
                    itens_por_venda[id_venda] = []

                itens_por_venda[id_venda].append(item)

    vendas = []

    for (
        id_venda,
        id_cliente,
        nome_cliente,
        id_usuario,
        data_venda,
        valor_total,
        modalidade,
        status,
        motivo_rejeicao,
        autorizado_por,
    ) in registros:

        vendas.append({
            "id_venda": id_venda,
            "id_cliente": id_cliente,
            "nome_cliente": nome_cliente,
            "id_usuario": id_usuario,
            "data_venda": (
                data_venda.isoformat()
                if data_venda else None
            ),
            "valor_total": float(valor_total),
            "modalidade": modalidade,
            "status": status,
            "motivo_rejeicao": motivo_rejeicao,
            "autorizado_por": autorizado_por,

            # NOVO: retorna os produtos comprados.
            "itens": itens_por_venda.get(id_venda, []),
        })

    return vendas


def _registrar_venda(request):
    dados = _ler_json(request)

    if dados is None:
        return _json_invalido()

    faltando = campos_ausentes(dados, CAMPOS_OBRIGATORIOS_VENDA)

    if faltando:
        return _erro(
            "campo_obrigatorio",
            "Campos obrigatórios ausentes",
            400,
            campos=faltando,
        )

    if dados["modalidade"] not in MODALIDADES:
        return _erro(
            "campo_invalido",
            "Modalidade deve ser fiado ou a_prazo",
            400,
        )

    # Validação da quantidade de parcelas.
    if dados["modalidade"] == "fiado":
        quantidade_informada = dados.get("quantidade_parcelas", 1)

        if type(quantidade_informada) is not int or quantidade_informada != 1:
            return _erro(
                "campo_invalido",
                "Venda fiado deve ter exatamente uma parcela",
                400,
            )

        quantidade = 1

    else:
        quantidade = dados.get("quantidade_parcelas")

        if quantidade in (None, "", []):
            return _erro(
                "campo_obrigatorio",
                "Campo obrigatório ausente: quantidade_parcelas",
                400,
            )

        if (
            not isinstance(quantidade, int)
            or isinstance(quantidade, bool)
            or quantidade < 1
        ):
            return _erro(
                "campo_invalido",
                "quantidade_parcelas deve ser um inteiro maior que zero",
                400,
            )

    # Validação do valor total e do cliente.
    valor_total = validar_valor(dados["valor_total"])
    id_cliente = identificador(dados["id_cliente"])

    if valor_total is None or id_cliente is None:
        return _erro(
            "campo_invalido",
            "Informe id_cliente inteiro positivo e valor_total positivo com até duas casas decimais",
            400,
        )

    # =============================================
    # NOVO: RECEBIMENTO E VALIDAÇÃO DOS ITENS
    # =============================================

    itens = dados.get("itens", [])

    if not isinstance(itens, list):
        return _erro(
            "campo_invalido",
            "Os itens da venda devem ser uma lista",
            400,
        )

    itens_validados = []
    total_itens = Decimal("0.00")

    for item in itens:

        if not isinstance(item, dict):
            return _erro(
                "campo_invalido",
                "Cada item deve ser um objeto",
                400,
            )

        nome_produto = item.get("nome_produto")
        quantidade_item = item.get("quantidade")
        preco_unitario = validar_valor(item.get("preco_unitario"))

        # Validação do nome do produto.
        if (
            not isinstance(nome_produto, str)
            or not 1 <= len(nome_produto.strip()) <= 150
        ):
            return _erro(
                "campo_invalido",
                "Nome do produto inválido",
                400,
            )

        # Validação da quantidade.
        if (
            type(quantidade_item) is not int
            or not 1 <= quantidade_item <= 2147483647
        ):
            return _erro(
                "campo_invalido",
                "A quantidade do produto deve ser um inteiro positivo válido",
                400,
            )

        # Validação do preço.
        if (
            preco_unitario is None
            or preco_unitario <= ZERO
            or preco_unitario > Decimal("99999999.99")
        ):
            return _erro(
                "campo_invalido",
                "Preço unitário inválido",
                400,
            )

        # Calcula o subtotal no servidor.
        subtotal = preco_unitario * quantidade_item

        if subtotal > Decimal("99999999.99"):
            return _erro(
                "campo_invalido",
                "Subtotal do produto excede o valor permitido",
                400,
            )

        total_itens += subtotal

        itens_validados.append({
            "nome_produto": nome_produto.strip(),
            "quantidade": quantidade_item,
            "preco_unitario": preco_unitario,
            "subtotal": subtotal,
        })

    # Confere se o total corresponde aos produtos.
    if itens_validados and total_itens != valor_total:
        return _erro(
            "valor_total_invalido",
            "O valor total da venda não corresponde à soma dos produtos",
            400,
        )

    # =============================================
    # VALIDAÇÕES EXISTENTES DA VENDA
    # =============================================

    total_centavos = int(valor_total * 100)

    if quantidade > total_centavos:
        return _erro(
            "campo_invalido",
            "Cada parcela deve ter pelo menos um centavo",
            400,
        )

    try:
        primeiro_vencimento = data_iso(
            dados["data_primeiro_vencimento"]
        )

        _somar_meses(
            primeiro_vencimento,
            quantidade - 1,
        )

    except (ValueError, TypeError, OverflowError):
        return _erro(
            "campo_invalido",
            "data_primeiro_vencimento deve estar no formato AAAA-MM-DD",
            400,
        )

    if primeiro_vencimento < date.today():
        return _erro(
            "vencimento_invalido",
            "O primeiro vencimento não pode ser anterior à data de hoje",
            422,
        )

    with transaction.atomic():

        cliente = _buscar_cliente(
            id_cliente,
            bloquear=True,
        )

        if cliente is None:
            return _erro(
                "cliente_nao_encontrado",
                "Cliente não encontrado",
                404,
            )

        parcelas = _parcelas_do_cliente(id_cliente)

        saldo_devedor = round(
            sum(
                (p["valor_atualizado"] for p in parcelas),
                ZERO,
            ),
            2,
        )

        limite_disponivel = max(
            ZERO,
            cliente["limite_credito"] - saldo_devedor,
        )

        possui_atrasadas = any(
            p["status"] == "atrasado"
            for p in parcelas
        )

        motivo = None

        if cliente["credito_bloqueado"]:
            motivo = "credito_bloqueado"

        elif possui_atrasadas:
            motivo = "parcelas_em_atraso"

        elif valor_total > limite_disponivel:
            motivo = "limite_credito_excedido"

        id_usuario = _obter_usuario_padrao()

        with connection.cursor() as cursor:

            # Registro de vendas rejeitadas.
            if motivo:
                cursor.execute("""
                    INSERT INTO venda (
                        id_cliente,
                        id_usuario,
                        data_venda,
                        valor_total,
                        modalidade,
                        status,
                        motivo_rejeicao
                    )
                    VALUES (
                        %s, %s, CURRENT_TIMESTAMP,
                        %s, %s, 'rejeitada', %s
                    )
                    RETURNING id_venda
                """, [
                    cliente["id_cliente"],
                    id_usuario,
                    valor_total,
                    dados["modalidade"],
                    motivo,
                ])

                id_venda = cursor.fetchone()[0]
                resposta = {"id_venda": id_venda, "status": "rejeitada", "motivo": motivo}

                # RF07: limite excedido e parcela em atraso abrem uma solicitação de
                # exceção para o gerente; crédito bloqueado não admite exceção.
                if motivo in MOTIVOS_EXCECAO:
                    cursor.execute("""
                        INSERT INTO excecao_venda (id_venda, quantidade_parcelas, data_primeiro_vencimento)
                        VALUES (%s, %s, %s)
                        RETURNING id_excecao
                    """, [id_venda, quantidade, primeiro_vencimento])
                    resposta["excecao"] = {"id_excecao": cursor.fetchone()[0], "status": "pendente"}

                return _json(resposta, status=422)

            # Registro da venda aprovada.
            cursor.execute("""
                INSERT INTO venda (
                    id_cliente,
                    id_usuario,
                    data_venda,
                    valor_total,
                    modalidade,
                    status
                )
                VALUES (
                    %s, %s, CURRENT_TIMESTAMP,
                    %s, %s, 'aprovada'
                )
                RETURNING id_venda
            """, [
                cliente["id_cliente"],
                id_usuario,
                valor_total,
                dados["modalidade"],
            ])

            id_venda = cursor.fetchone()[0]

            # =============================================
            # NOVO: REGISTRO DOS PRODUTOS DA VENDA
            # =============================================

            itens_resposta = []

            for item in itens_validados:

                cursor.execute("""
                    INSERT INTO venda_item (
                        id_venda,
                        nome_produto,
                        quantidade,
                        preco_unitario,
                        subtotal
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id_item
                """, [
                    id_venda,
                    item["nome_produto"],
                    item["quantidade"],
                    item["preco_unitario"],
                    item["subtotal"],
                ])

                id_item = cursor.fetchone()[0]

                itens_resposta.append({
                    "id_item": id_item,
                    "nome_produto": item["nome_produto"],
                    "quantidade": item["quantidade"],
                    "preco_unitario": float(
                        item["preco_unitario"]
                    ),
                    "subtotal": float(item["subtotal"]),
                })

            # =============================================
            # REGISTRO DAS PARCELAS
            # =============================================

            base = total_centavos // quantidade
            parcelas_resposta = []

            for i in range(quantidade):

                centavos = (
                    base
                    if i < quantidade - 1
                    else total_centavos - base * (quantidade - 1)
                )

                valor_parcela = Decimal(centavos) * CENTAVO

                vencimento = _somar_meses(
                    primeiro_vencimento,
                    i,
                ).isoformat()

                cursor.execute("""
                    INSERT INTO pagamento (
                        id_venda,
                        valor_parcela,
                        data_vencimento,
                        status
                    )
                    VALUES (%s, %s, %s, 'pendente')
                    RETURNING id_pagamento
                """, [
                    id_venda,
                    valor_parcela,
                    vencimento,
                ])

                id_pagamento = cursor.fetchone()[0]

                parcelas_resposta.append({
                    "id_parcela": id_pagamento,
                    "numero": i + 1,
                    "valor_parcela": valor_parcela,
                    "data_vencimento": vencimento,
                })

        # Resposta da API.
        venda = {
            "id_venda": id_venda,
            "id_cliente": cliente["id_cliente"],
            "id_usuario": id_usuario,
            "modalidade": dados["modalidade"],
            "data_venda": date.today().isoformat(),
            "valor_total": float(valor_total),
            "status": "aprovada",
            "itens": itens_resposta,
            "parcelas": parcelas_resposta,
        }

        return _json(venda, status=201)

@csrf_exempt
def vendas(request):
    if request.method == "GET":
        filtros = {}
        for campo in ('id_cliente', 'status', 'modalidade', 'data_inicio', 'data_fim'):
            valor = request.GET.get(campo, '').strip()
            if not valor:
                continue
            if campo == 'id_cliente':
                valor = identificador(valor)
                if valor is None:
                    return _erro('campo_invalido', 'id_cliente deve ser um inteiro positivo válido', 400)
            elif campo == 'status':
                if valor not in ('aprovada', 'rejeitada', 'pendente_autorizacao', 'cancelada'):
                    return _erro('campo_invalido', 'Status de venda inválido', 400)
            elif campo == 'modalidade':
                if valor not in MODALIDADES:
                    return _erro('campo_invalido', 'Modalidade deve ser fiado ou a_prazo', 400)
            else:
                try:
                    valor = data_iso(valor)
                except ValueError:
                    return _erro('campo_invalido', 'Datas de filtro devem estar no formato AAAA-MM-DD', 400)
            filtros[campo] = valor
        if 'data_inicio' in filtros and 'data_fim' in filtros and filtros['data_inicio'] > filtros['data_fim']:
            return _erro('campo_invalido', 'data_inicio não pode ser posterior a data_fim', 400)
        lista = _consultar_vendas(filtros)
        return _json(lista)

    if request.method == "POST":
        return _registrar_venda(request)

    return _erro("metodo_nao_permitido", "Método não permitido nesta rota", 405)


# -------------------------------------------------------------- pagamentos

CAMPOS_OBRIGATORIOS_PAGAMENTO = ("id_parcela", "valor_recebido")


def _registrar_pagamento(request):
    from .configuracoes import politicas
    opcoes = politicas()
    usuario = getattr(request, 'usuario', None)
    if not opcoes['operador_registrar_pagamento'] and (usuario is None or usuario.perfil != 'gerente'):
        return _erro('acesso_negado', 'Registro de pagamento restrito ao gerente pela configuração', 403)
    dados = _ler_json(request)
    if dados is None:
        return _json_invalido()
    faltando = campos_ausentes(dados, CAMPOS_OBRIGATORIOS_PAGAMENTO)
    if faltando:
        return _erro('campo_obrigatorio', 'Campos obrigatórios ausentes', 400, campos=faltando)
    id_parcela = identificador(dados['id_parcela'])
    recebido = validar_valor(dados['valor_recebido'])
    if id_parcela is None or recebido is None:
        return _erro('campo_invalido', 'Informe id_parcela inteiro positivo e valor_recebido positivo com até duas casas decimais', 400)
    forma = dados.get('forma_pagamento')
    if forma is not None and forma not in ('dinheiro', 'pix', 'cartao_credito', 'cartao_debito', 'outro'):
        return _erro('campo_invalido', 'Forma de pagamento inválida', 400)

    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("""
            SELECT v.id_cliente FROM pagamento p JOIN venda v ON v.id_venda = p.id_venda
            WHERE p.id_pagamento = %s AND v.status = 'aprovada'
        """, [id_parcela])
        linha = cursor.fetchone()
        if linha is None:
            return _erro('parcela_nao_encontrada', 'Parcela não encontrada', 404)
        id_cliente = linha[0]
        # Mesma ordem de bloqueio das vendas: cliente, depois parcela.
        _buscar_cliente(id_cliente, bloquear=True)
        cursor.execute("""
            SELECT p.id_pagamento FROM pagamento p JOIN venda v ON v.id_venda = p.id_venda
            WHERE p.id_pagamento = %s AND v.status = 'aprovada' FOR UPDATE OF p
        """, [id_parcela])
        if cursor.fetchone() is None:
            return _erro('parcela_nao_encontrada', 'Parcela não encontrada', 404)
        parcela = next(p for p in consultar_parcelas(id_cliente) if p['id_parcela'] == id_parcela)
        devido = parcela['valor_atualizado']
        if devido == ZERO:
            return _erro('parcela_ja_paga', 'Esta parcela já foi paga', 422)
        if recebido > devido:
            return _erro('valor_excede_devido', 'O valor do pagamento excede o valor devido da parcela', 422)
        if recebido < devido and not opcoes['permitir_venda_parcial']:
            return _erro('pagamento_parcial_nao_permitido', 'Pagamentos parciais estão desativados na configuração', 422)
        juros_pagos = min(recebido, parcela['juros'])
        multa_paga = min(recebido - juros_pagos, parcela['multa'])
        usuario = getattr(request, 'usuario', None)
        id_usuario = usuario.pk if usuario is not None else _obter_usuario_padrao()
        hoje = date.today()
        cursor.execute("""
            INSERT INTO recebimento (id_pagamento, valor_recebido, valor_juros, valor_multa, data_pagamento, id_usuario, forma_pagamento)
            VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id_recebimento
        """, [id_parcela, recebido, juros_pagos, multa_paga, hoje, id_usuario, forma])
        id_recebimento = cursor.fetchone()[0]
        restante = devido - recebido
        estado_banco = 'pago' if restante == ZERO else 'atrasado' if parcela['status'] == 'atrasado' else 'pendente'
        cursor.execute('UPDATE pagamento SET status = %s, data_pagamento = %s WHERE id_pagamento = %s',
                       [estado_banco, hoje if restante == ZERO else None, id_parcela])
        saldo_cliente = sum((p['valor_atualizado'] for p in consultar_parcelas(id_cliente)), ZERO)
        resposta = {
            'id_pagamento': id_recebimento, 'id_parcela': id_parcela,
            'valor_recebido': recebido, 'data_pagamento': hoje.isoformat(),
            'status_parcela': 'pago' if restante == ZERO else 'parcial',
            'saldo_parcela': restante, 'saldo_devedor_cliente': saldo_cliente,
        }
    return _json(resposta, status=201)


@csrf_exempt
def pagamentos(request):
    if request.method == 'GET':
        from .relatorios import pagamentos as listar_pagamentos
        return listar_pagamentos(request)
    if request.method == "POST":
        return _registrar_pagamento(request)

    return _erro("metodo_nao_permitido", "Método não permitido nesta rota", 405)


# --------------------------------------------------------------- dashboard

@csrf_exempt
def dashboard(request):
    from .relatorios import dashboard as consultar_dashboard
    return consultar_dashboard(request)


def inserir_produto(nome, preco, estoque):
    with connection.cursor() as cursor:
        cursor.execute("""
            INSERT INTO produto (nome, preco_venda, quantidade_estoque) 
            VALUES (%s, %s, %s) RETURNING id;
        """, [nome, preco, estoque])
        resultado = cursor.fetchone()
        return resultado[0] if resultado else None


def listar_produtos_ativos():
    with connection.cursor() as cursor:
        cursor.execute("SELECT id, nome, preco_venda, quantidade_estoque FROM produto WHERE ativo = TRUE ORDER BY nome;")
        colunas = [col[0] for col in cursor.description]
        return [dict(zip(colunas, linha)) for linha in cursor.fetchall()]


@csrf_exempt
def login_usuario(request):
    if request.method == 'POST':
        try:
            dados = json.loads(request.body)
            email = dados.get('email')
            senha_digitada = dados.get('senha')

            with connection.cursor() as cursor:
                cursor.execute("""
              SELECT u.id_usuario, u.nome, u.senha_hash, p.nome
              FROM usuario u
              JOIN perfil p ON u.id_perfil = p.id
              WHERE u.email = %s AND u.ativo = TRUE
            """, [email])
                usuario = cursor.fetchone()

            if usuario:
                id_usuario, nome, senha_hash, perfil_nome = usuario

                if check_password(senha_digitada, senha_hash):
                    payload = {
                        'id_usuario': id_usuario,
                        'email': email,
                        'perfil': perfil_nome,
                        'exp': datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=24)
                    }
                    token = jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')

                    return JsonResponse({
                        'token': token,
                        'nome': nome,
                        'perfil': perfil_nome
                    }, status=200)

            return JsonResponse({'erro': 'Email ou senha invalidos'}, status=401)
        except Exception as e:
            return JsonResponse({'erro': str(e)}, status=400)

    return JsonResponse({'erro': 'Método não permitido'}, status=405)