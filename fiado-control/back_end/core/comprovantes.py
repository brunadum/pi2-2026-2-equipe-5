
from django.db import connection
from django.views.decorators.http import require_GET

from .models import Venda, VendaItem, Pagamento, ClienteTelefone
from .credito import _acesso
from .views import _json, _erro
from .financeiro import identificador, consultar_parcelas, ZERO


@require_GET
def comprovante_venda(request, id_venda):
    _, erro = _acesso(request)

    if erro is not None:
        return erro

    id_venda = identificador(id_venda)

    if id_venda is None:
        return _erro(
            "campo_invalido",
            "Identificador de venda inválido.",
            400
        )

    venda = (
        Venda.objects
        .select_related("id_cliente", "id_usuario")
        .filter(id_venda=id_venda)
        .first()
    )

    if venda is None:
        return _erro(
            "venda_nao_encontrada",
            "Venda não encontrada.",
            404
        )

    if venda.status != "aprovada":
        return _erro(
            "venda_nao_aprovada",
            "A venda não está aprovada.",
            409
        )

    cliente = venda.id_cliente

    telefones = list(
        ClienteTelefone.objects
        .filter(id_cliente=cliente)
        .order_by("id_telefone")
        .values_list("numero", flat=True)
    )

    itens = list(
        VendaItem.objects
        .filter(id_venda=venda)
        .order_by("id_item")
    )

    produtos = [
        {
            "nome": item.nome_produto,
            "qtd": item.quantidade,
            "preco": item.preco_unitario,
            "subtotal": item.subtotal,
        }
        for item in itens
    ]

    pagamentos = list(
        Pagamento.objects
        .filter(id_venda=venda)
        .order_by("data_vencimento", "id_pagamento")
    )

    parcelas = [
        {
            "id_pagamento": parcela.id_pagamento,
            "numero": indice,
            "valor": parcela.valor_parcela,
            "vencimento": parcela.data_vencimento,
            "status": parcela.status,
        }
        for indice, parcela in enumerate(pagamentos, start=1)
    ]

    subtotal = (
        sum(item.subtotal for item in itens)
        if itens
        else venda.valor_total
    )

    desconto = max(ZERO, subtotal - venda.valor_total)

    modalidades = {
        "fiado": "Fiado",
        "a_prazo": "A prazo",
    }

    return _json({
        "id": f"venda-{venda.id_venda}",
        "tipo": "venda",
        "numero": venda.id_venda,
        "emitidoEm": venda.data_venda,
        "operador": venda.id_usuario.nome,
        "status": venda.status,

        "cliente": {
            "id": cliente.id_cliente,
            "nome": cliente.nome,
            "cpf": cliente.cpf,
            "telefone": telefones,
        },

        "itens": produtos,
        "subtotal": subtotal,
        "desconto": desconto,
        "total": venda.valor_total,

        "tipoVenda": modalidades.get(
            venda.modalidade,
            venda.modalidade
        ),

        "nParcelas": len(parcelas),
        "parcelas": parcelas,
    })


@require_GET
def comprovante_pagamento(request, id_pagamento):
    _, erro = _acesso(request)

    if erro is not None:
        return erro

    id_pagamento = identificador(id_pagamento)

    if id_pagamento is None:
        return _erro(
            "campo_invalido",
            "Identificador de pagamento inválido.",
            400
        )

    # O identificador corresponde ao registro de recebimento.
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT
                r.id_recebimento,
                r.id_pagamento,
                r.valor_recebido,
                r.valor_juros,
                r.valor_multa,
                r.data_pagamento,
                r.forma_pagamento,
                u.nome,
                p.data_vencimento,
                v.id_venda,
                v.status,
                c.id_cliente,
                c.nome,
                c.cpf
            FROM recebimento r
            JOIN pagamento p
                ON p.id_pagamento = r.id_pagamento
            JOIN venda v
                ON v.id_venda = p.id_venda
            JOIN cliente c
                ON c.id_cliente = v.id_cliente
            LEFT JOIN usuario u
                ON u.id_usuario = r.id_usuario
            WHERE r.id_recebimento = %s
        """, [id_pagamento])

        registro = cursor.fetchone()

    if registro is None:
        return _erro(
            "pagamento_nao_encontrado",
            "Pagamento não encontrado ou estornado.",
            404
        )

    (
        id_recebimento,
        id_parcela,
        valor_recebido,
        valor_juros,
        valor_multa,
        data_pagamento,
        forma_pagamento,
        operador,
        vencimento,
        id_venda,
        status_venda,
        id_cliente,
        nome_cliente,
        cpf_cliente,
    ) = registro

    if status_venda != "aprovada":
        return _erro(
            "venda_nao_aprovada",
            "A venda vinculada não está aprovada.",
            409
        )

    telefones = list(
        ClienteTelefone.objects
        .filter(id_cliente_id=id_cliente)
        .order_by("id_telefone")
        .values_list("numero", flat=True)
    )

    venda = Venda.objects.get(id_venda=id_venda)

    itens = [
        {
            "nome": item.nome_produto,
            "qtd": item.quantidade,
            "preco": item.preco_unitario,
            "subtotal": item.subtotal,
        }
        for item in VendaItem.objects
        .filter(id_venda_id=id_venda)
        .order_by("id_item")
    ]

    parcelas_venda = list(
        Pagamento.objects
        .filter(id_venda_id=id_venda)
        .order_by("data_vencimento", "id_pagamento")
    )

    numero_parcela = next(
        (
            numero
            for numero, parcela in enumerate(
                parcelas_venda, start=1
            )
            if parcela.id_pagamento == id_parcela
        ),
        None
    )

    total_parcelas = len(parcelas_venda)

    parcelas_pagas = sum(
        1 for parcela in parcelas_venda
        if parcela.status == "pago"
    )

    parcelas_cliente = consultar_parcelas(id_cliente)

    parcela_atual = next(
        (
            parcela
            for parcela in parcelas_cliente
            if parcela["id_parcela"] == id_parcela
        ),
        None
    )

    if parcela_atual is None:
        return _erro(
            "parcela_nao_encontrada",
            "Não foi possível consultar a parcela.",
            404
        )

    saldo_parcela = parcela_atual["valor_atualizado"]

    saldo_cliente = sum(
        (
            parcela["valor_atualizado"]
            for parcela in parcelas_cliente
        ),
        ZERO
    )

    formas = {
        "dinheiro": "Dinheiro",
        "pix": "PIX",
        "cartao_credito": "Cartão de crédito",
        "cartao_debito": "Cartão de débito",
        "outro": "Outro",
    }

    return _json({
        "id": f"pag-{id_recebimento}",
        "tipo": "pagamento",
        "numero": id_recebimento,
        "emitidoEm": data_pagamento,
        "operador": operador,

        "cliente": {
            "id": id_cliente,
            "nome": nome_cliente,
            "cpf": cpf_cliente,
            "telefone": telefones,
        },

        "forma": formas.get(
            forma_pagamento,
            forma_pagamento or "Não informada"
        ),

        "valorTotal": valor_recebido,
        "juros": valor_juros,
        "multa": valor_multa,
        "principal": (
            valor_recebido - valor_juros - valor_multa
        ),

        "linhas": [
            {
                "idPagamento": id_recebimento,
                "idParcela": id_parcela,
                "idVenda": id_venda,
                "numero": numero_parcela,
                "total": total_parcelas,
                "vencimento": vencimento,
                "valor": valor_recebido,
                "juros": valor_juros,
                "multa": valor_multa,
                "quitada": saldo_parcela == ZERO,
                "saldoParcela": saldo_parcela,
            }
        ],

        "vendas": [
            {
                "idVenda": id_venda,
                "data": venda.data_venda,
                "valor_total": venda.valor_total,
                "itens": itens,
                "total_parcelas": total_parcelas,
                "pagas": parcelas_pagas,
                "restantes": total_parcelas - parcelas_pagas,
            }
        ],

        "saldoRestante": saldo_cliente,
        "saldoReferencia": "atual",
    })
