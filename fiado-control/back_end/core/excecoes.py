"""RF07: aprovação de exceções de crédito pelo gerente.

Uma venda recusada por limite excedido ou parcela em atraso abre uma solicitação em
`excecao_venda` (ver `views._registrar_venda`). O gerente lista as pendentes e decide:
aprovar gera as parcelas com o plano pedido e torna a venda aprovada; negar mantém a venda
rejeitada. As duas decisões ficam em `auditoria_financeira`.
"""

from datetime import date
from decimal import Decimal

from django.db import connection, transaction
from django.views.decorators.csrf import csrf_exempt

from .configuracoes import auditar
from .credito import _acesso
from .financeiro import CENTAVO, identificador
from .views import _buscar_cliente, _erro, _json, _somar_meses

STATUS = ('pendente', 'aprovada', 'negada')
CAMPOS = ('id_excecao', 'id_venda', 'id_cliente', 'nome_cliente', 'valor_total', 'modalidade', 'motivo',
          'quantidade_parcelas', 'data_primeiro_vencimento', 'status', 'data_solicitacao',
          'decidido_por', 'decidido_em')
CONSULTA = """
    SELECT e.id_excecao, v.id_venda, v.id_cliente, c.nome, v.valor_total, v.modalidade,
           v.motivo_rejeicao, e.quantidade_parcelas, e.data_primeiro_vencimento, e.status,
           e.solicitado_em, e.decidido_por, e.decidido_em
    FROM excecao_venda e
    INNER JOIN venda v ON v.id_venda = e.id_venda
    INNER JOIN cliente c ON c.id_cliente = v.id_cliente
"""


def _registro(linha):
    excecao = dict(zip(CAMPOS, linha))
    excecao['valor_total'] = float(excecao['valor_total'])
    for campo in ('data_primeiro_vencimento', 'data_solicitacao', 'decidido_em'):
        if excecao[campo] is not None:
            excecao[campo] = excecao[campo].isoformat()
    return excecao


def listar(request):
    if request.method != 'GET':
        return _erro('metodo_nao_permitido', 'Método não permitido nesta rota', 405)
    _, erro = _acesso(request)
    if erro is not None:
        return erro
    status = request.GET.get('status', 'pendente')
    if status not in STATUS:
        return _erro('campo_invalido', 'status deve ser pendente, aprovada ou negada', 400)
    with connection.cursor() as cursor:
        cursor.execute(CONSULTA + ' WHERE e.status = %s ORDER BY e.solicitado_em DESC, e.id_excecao DESC',
                       [status])
        return _json([_registro(linha) for linha in cursor.fetchall()])


def _gerar_parcelas(cursor, id_venda, valor_total, quantidade, primeiro_vencimento):
    """Mesma divisão do registro de venda: centavos iguais e o resto na última parcela."""
    total_centavos = int(valor_total * 100)
    base = total_centavos // quantidade
    parcelas = []
    for i in range(quantidade):
        centavos = base if i < quantidade - 1 else total_centavos - base * (quantidade - 1)
        valor_parcela = Decimal(centavos) * CENTAVO
        vencimento = _somar_meses(primeiro_vencimento, i).isoformat()
        cursor.execute("""
            INSERT INTO pagamento (id_venda, valor_parcela, data_vencimento, status)
            VALUES (%s, %s, %s, 'pendente')
            RETURNING id_pagamento
        """, [id_venda, valor_parcela, vencimento])
        parcelas.append({'id_parcela': cursor.fetchone()[0], 'numero': i + 1,
                         'valor_parcela': valor_parcela, 'data_vencimento': vencimento})
    return parcelas


@csrf_exempt
def decidir(request, id_excecao, decisao):
    if request.method != 'PUT':
        return _erro('metodo_nao_permitido', 'Método não permitido nesta rota', 405)
    usuario, erro = _acesso(request, escrita=True, aceita_autorizacao=True)
    if erro is not None:
        return erro
    id_excecao = identificador(id_excecao)
    if id_excecao is None:
        return _erro('campo_invalido', 'Identificador de exceção inválido', 400)

    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute('SELECT v.id_cliente FROM excecao_venda e INNER JOIN venda v ON v.id_venda = e.id_venda '
                       'WHERE e.id_excecao = %s', [id_excecao])
        linha = cursor.fetchone()
        if linha is None:
            return _erro('excecao_nao_encontrada', 'Solicitação de exceção não encontrada', 404)
        # Mesma ordem de bloqueio do sistema: cliente, depois venda.
        cliente = _buscar_cliente(linha[0], bloquear=True)
        cursor.execute('SELECT 1 FROM excecao_venda WHERE id_excecao = %s FOR UPDATE', [id_excecao])
        cursor.execute(CONSULTA + ' WHERE e.id_excecao = %s', [id_excecao])
        excecao = dict(zip(CAMPOS, cursor.fetchone()))

        if excecao['status'] != 'pendente':
            return _erro('excecao_ja_decidida', 'Esta solicitação já foi decidida', 409,
                         status_atual=excecao['status'])

        id_venda = excecao['id_venda']
        anterior = {'status_excecao': 'pendente', 'status_venda': 'rejeitada', 'motivo': excecao['motivo']}
        resposta = {'id_excecao': id_excecao, 'id_venda': id_venda, 'decidido_por': usuario}

        if decisao == 'aprovar':
            if cliente['credito_bloqueado']:
                return _erro('credito_bloqueado',
                             'O crédito do cliente foi bloqueado depois da solicitação; desbloqueie antes de aprovar',
                             422)
            # O vencimento pedido pode ter passado enquanto a solicitação aguardava.
            primeiro_vencimento = max(excecao['data_primeiro_vencimento'], date.today())
            parcelas = _gerar_parcelas(cursor, id_venda, excecao['valor_total'],
                                       excecao['quantidade_parcelas'], primeiro_vencimento)
            cursor.execute("UPDATE venda SET status = 'aprovada', autorizado_por = %s WHERE id_venda = %s",
                           [usuario, id_venda])
            status = 'aprovada'
            resposta.update({'status': status, 'status_venda': 'aprovada', 'parcelas': parcelas})
            novo = {'status_excecao': status, 'status_venda': 'aprovada',
                    'quantidade_parcelas': len(parcelas), 'valor_total': excecao['valor_total']}
        else:
            status = 'negada'
            resposta.update({'status': status, 'status_venda': 'rejeitada'})
            novo = {'status_excecao': status, 'status_venda': 'rejeitada'}

        cursor.execute('UPDATE excecao_venda SET status = %s, decidido_por = %s, decidido_em = CURRENT_TIMESTAMP '
                       'WHERE id_excecao = %s', [status, usuario, id_excecao])
        auditar(cursor, usuario, f'excecao_{status}', id_venda, anterior, novo,
                f'Exceção de crédito {status} para a venda #{id_venda}')
    return _json(resposta)
