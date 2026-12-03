import json
import random
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.db import connection, transaction

from core.models import (
    Cliente,
    ClienteTelefone,
    Pagamento,
    Perfil,
    Recebimento,
    Usuario,
    Venda,
    VendaItem,
)


def gerar_cpf_sintetico(indice: int) -> str:
    """Gera um CPF estritamente sintético (base 100.000.0XX) com dígitos verificadores válidos."""
    base = f"{100000000 + indice:09d}"
    digitos = [int(d) for d in base]

    soma1 = sum(d * peso for d, peso in zip(digitos, range(10, 1, -1)))
    resto1 = (soma1 * 10) % 11
    dv1 = 0 if resto1 == 10 else resto1
    digitos.append(dv1)

    soma2 = sum(d * peso for d, peso in zip(digitos, range(11, 1, -1)))
    resto2 = (soma2 * 10) % 11
    dv2 = 0 if resto2 == 10 else resto2
    digitos.append(dv2)

    s = "".join(map(str, digitos))
    return f"{s[:3]}.{s[3:6]}.{s[6:9]}-{s[9:]}"


class Command(BaseCommand):
    help = "Popula o banco de dados com registros sintéticos para demonstração da v1.0."

    @transaction.atomic
    def handle(self, *args, **options):
        rng = random.Random(42)  # Semente fixa para dados reproduzíveis

        # 1. Perfis de acesso (compatível com GERENTE/ADMIN e FUNCIONARIO/COMUM)
        perfil_gerente = (
            Perfil.objects.filter(nome__iexact="GERENTE").first()
            or Perfil.objects.filter(nome__iexact="ADMIN").first()
        )
        if not perfil_gerente:
            perfil_gerente = Perfil.objects.create(
                nome="GERENTE",
                descricao="Gerente / Administrador com acesso total ao sistema",
            )

        perfil_func = (
            Perfil.objects.filter(nome__iexact="FUNCIONARIO").first()
            or Perfil.objects.filter(nome__iexact="COMUM").first()
        )
        if not perfil_func:
            perfil_func = Perfil.objects.create(
                nome="FUNCIONARIO",
                descricao="Funcionário / Operador de vendas e recebimentos",
            )

        # 2. Usuários (1 ativo por perfil de acesso)
        gerente, _ = Usuario.objects.get_or_create(
            email="gerente@fiadocontrol.local",
            defaults={
                "nome": "Carlos Eduardo Silva",
                "senha_hash": make_password("Gerente@123"),
                "perfil_acesso": perfil_gerente,
                "ativo": True,
            },
        )

        funcionario, _ = Usuario.objects.get_or_create(
            email="funcionario@fiadocontrol.local",
            defaults={
                "nome": "Mariana Costa Oliveira",
                "senha_hash": make_password("Func@123"),
                "perfil_acesso": perfil_func,
                "ativo": True,
            },
        )

        # 3. Configuração inicial (se ainda não existir)
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM configuracao")
            if cursor.fetchone()[0] == 0:
                cursor.execute(
                    """
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_name = 'configuracao'
                    """
                )
                colunas = {row[0] for row in cursor.fetchall()}
                if {"modo_cobranca", "preferencias"}.issubset(colunas):
                    cursor.execute(
                        """
                        INSERT INTO configuracao (taxa_juros, taxa_multa, modo_cobranca, preferencias, definido_por)
                        VALUES (%s, %s, %s, %s::jsonb, %s)
                        """,
                        [Decimal("2.00"), Decimal("1.50"), "unica", json.dumps({}), gerente.id_usuario],
                    )
                else:
                    cursor.execute(
                        """
                        INSERT INTO configuracao (taxa_juros, taxa_multa, definido_por)
                        VALUES (%s, %s, %s)
                        """,
                        [Decimal("2.00"), Decimal("1.50"), gerente.id_usuario],
                    )

        # 4. Catálogo sintético de produtos
        catalogo_produtos = [
            ("Arroz Branco Tipo 1 5kg", Decimal("26.90"), 40),
            ("Feijão Carioca 1kg", Decimal("8.50"), 60),
            ("Açúcar Cristal 2kg", Decimal("9.20"), 45),
            ("Café Torrado e Moído 500g", Decimal("18.90"), 35),
            ("Óleo de Soja 900ml", Decimal("7.80"), 50),
            ("Leite Integral UHT 1L", Decimal("5.60"), 80),
            ("Macarrão Espaguete 500g", Decimal("4.50"), 70),
            ("Farinha de Mandioca 1kg", Decimal("7.00"), 30),
            ("Cuscuz Flocão de Milho 500g", Decimal("2.80"), 90),
            ("Margarina com Sal 500g", Decimal("8.90"), 25),
            ("Biscoito Cream Cracker 400g", Decimal("6.40"), 40),
            ("Sabão em Pó 1,6kg", Decimal("19.50"), 20),
            ("Detergente Líquido 500ml", Decimal("2.60"), 65),
            ("Papel Higiênico 12 Rolos", Decimal("17.90"), 30),
            ("Carne Bovina Acém 1kg", Decimal("34.90"), 15),
            ("Peito de Frango Congelado 1kg", Decimal("16.50"), 25),
            ("Queijo Coalho 500g", Decimal("21.00"), 18),
            ("Ovos Brancos Cartela 30un", Decimal("22.50"), 22),
            ("Refrigerante Cola 2L", Decimal("9.50"), 45),
            ("Água Mineral Garrafão 20L", Decimal("12.00"), 30),
        ]

        with connection.cursor() as cursor:
            for nome_prod, preco_prod, estoque_prod in catalogo_produtos:
                cursor.execute(
                    """
                    INSERT INTO produto (nome, preco_venda, quantidade_estoque, ativo)
                    SELECT %s, %s, %s, TRUE
                    WHERE NOT EXISTS (SELECT 1 FROM produto WHERE nome = %s)
                    """,
                    [nome_prod, preco_prod, estoque_prod, nome_prod],
                )

        # Idempotência para os registros de demonstração em volume
        if Cliente.objects.filter(cpf__startswith="100.000.").exists():
            self.stdout.write(
                self.style.WARNING(
                    "Dados de demonstração já existem no banco. Nenhuma duplicata foi criada."
                )
            )
            return

        # 5. 30 Clientes sintéticos (variando status, bloqueio, limite e endereço)
        nomes_sinteticos = [
            "Ana Paula Ferreira", "Bruno Henrique Souza", "Camila Rodrigues Lima",
            "Daniel Alves Pereira", "Eduarda Martins Rocha", "Felipe Santos Barbosa",
            "Gabriela Almeida Nunes", "Hugo Ribeiro Carvalho", "Isabela Mendes Dias",
            "João Victor Gomes", "Karina Teixeira Araujo", "Lucas Moreira Castro",
            "Manuela Cardoso Pinto", "Natália Correia Lopes", "Otávio Monteiro Ramos",
            "Patrícia Duarte Vieira", "Rafael Nogueira Freitas", "Sabrina Campos Batista",
            "Thiago Azevedo Moura", "Ursula Farias Machado", "Vinícius Prado Tavares",
            "Yasmin Coelho Santana", "Zélia Barros Guimarães", "Arthur Rezende Borges",
            "Beatriz Macedo Siqueira", "Caio Fonseca Andrade", "Diana Peixoto Neves",
            "Emerson Vasconcelos Maia", "Fernanda Aguiar Paiva", "Gustavo Lacerda Cunha",
        ]

        ruas_bairros = [
            "Rua das Acácias, Centro",
            "Avenida Brasil, Fátima",
            "Rua São José, Venâncios",
            "Travessa das Flores, São Vicente",
            "Rua Coronel Lúcio, Centro",
            "Avenida Sargento Hermínio, Planalto",
            "Rua Padre Cícero, Altamira",
            "Rua Boa Vista, Cidade Nova",
            "Rua Sete de Setembro, Centro",
            "Avenida Beira Rio, Santa Luzia",
        ]

        clientes_criados = []
        for idx, nome_cli in enumerate(nomes_sinteticos, start=1):
            cpf_cli = gerar_cpf_sintetico(idx)
            endereco = ruas_bairros[(idx - 1) % len(ruas_bairros)]
            numero_end = None if idx in (10, 20) else str(100 + idx * 7)

            if idx <= 24:
                limite = Decimal(str(rng.choice([400, 600, 800, 1000, 1500, 2000])))
                bloqueado = False
                ativo = True
            elif idx <= 27:
                # Clientes com limite apertado para demonstrar alerta/bloqueio de venda
                limite = Decimal("350.00")
                bloqueado = False
                ativo = True
            elif idx <= 29:
                # Clientes com crédito bloqueado
                limite = Decimal("500.00")
                bloqueado = True
                ativo = True
            else:
                # Cliente inativo
                limite = Decimal("250.00")
                bloqueado = False
                ativo = False

            cliente = Cliente.objects.create(
                nome=nome_cli,
                cpf=cpf_cli,
                limite_credito=limite,
                credito_bloqueado=bloqueado,
                ativo=ativo,
                logradouro_bairro=endereco,
                numero=numero_end,
            )
            clientes_criados.append(cliente)

            # Telefone sintético principal (e secundário para alguns clientes)
            ClienteTelefone.objects.create(
                id_cliente=cliente,
                numero=f"(88) 90000-{1000 + idx:04d}",
            )
            if idx % 4 == 0:
                ClienteTelefone.objects.create(
                    id_cliente=cliente,
                    numero=f"(88) 90001-{2000 + idx:04d}",
                )

        # 6. 48 Vendas sintéticas com itens (venda_item), parcelas (pagamento) e recebimentos
        hoje = date.today()
        agora = datetime.now(timezone.utc)
        clientes_ativos = [c for c in clientes_criados if c.ativo and not c.credito_bloqueado]

        for v_idx in range(1, 49):
            cliente_venda = clientes_ativos[(v_idx - 1) % len(clientes_ativos)]
            vendedor = funcionario if v_idx % 3 != 0 else gerente
            dias_atras = rng.randint(1, 55)
            data_venda_dt = agora - timedelta(days=dias_atras, hours=rng.randint(0, 8))

            # Seleciona de 1 a 4 itens para a venda
            qtd_itens_distintos = rng.randint(1, 4)
            itens_escolhidos = rng.sample(catalogo_produtos, qtd_itens_distintos)

            itens_preparados = []
            valor_total = Decimal("0.00")
            for nome_p, preco_p, _ in itens_escolhidos:
                qtd = rng.randint(1, 3)
                subtotal = (preco_p * qtd).quantize(Decimal("0.01"))
                valor_total += subtotal
                itens_preparados.append((nome_p, qtd, preco_p, subtotal))

            modalidade = "fiado" if v_idx % 2 == 1 else "a_prazo"

            if v_idx <= 36:
                status_venda = "aprovada"
                autorizador = gerente
                motivo_rej = None
            elif v_idx <= 43:
                status_venda = "pendente_autorizacao"
                autorizador = None
                motivo_rej = None
            else:
                status_venda = "rejeitada"
                autorizador = gerente
                motivo_rej = "Limite de crédito excedido no momento da operação"

            venda = Venda.objects.create(
                id_cliente=cliente_venda,
                id_usuario=vendedor,
                valor_total=valor_total,
                modalidade=modalidade,
                status=status_venda,
                motivo_rejeicao=motivo_rej,
                autorizado_por=autorizador,
            )
            # Ajusta data_venda histórica (contornando auto_now_add)
            Venda.objects.filter(pk=venda.pk).update(data_venda=data_venda_dt)

            for nome_p, qtd, preco_p, subtotal in itens_preparados:
                VendaItem.objects.create(
                    id_venda=venda,
                    nome_produto=nome_p,
                    quantidade=qtd,
                    preco_unitario=preco_p,
                    subtotal=subtotal,
                )

            # Gera parcelas apenas para vendas aprovadas
            if status_venda == "aprovada":
                num_parcelas = 1 if modalidade == "fiado" else rng.choice([2, 3])
                valor_base = (valor_total / num_parcelas).quantize(Decimal("0.01"))
                diferenca = valor_total - (valor_base * num_parcelas)

                for p_num in range(1, num_parcelas + 1):
                    valor_parc = valor_base + (diferenca if p_num == num_parcelas else Decimal("0.00"))
                    vencimento = (data_venda_dt.date()) + timedelta(days=30 * p_num)

                    if vencimento < hoje - timedelta(days=5) and v_idx % 3 != 0:
                        status_parc = "pago"
                        dt_pag = vencimento
                    elif vencimento < hoje:
                        status_parc = "atrasado"
                        dt_pag = None
                    else:
                        status_parc = "pendente"
                        dt_pag = None

                    pagamento = Pagamento.objects.create(
                        id_venda=venda,
                        valor_parcela=valor_parc,
                        data_vencimento=vencimento,
                        data_pagamento=dt_pag,
                        status=status_parc,
                    )

                    if status_parc == "pago":
                        Recebimento.objects.create(
                            id_pagamento=pagamento,
                            valor_recebido=valor_parc,
                            valor_juros=Decimal("0.00"),
                            valor_multa=Decimal("0.00"),
                            data_pagamento=dt_pag,
                            id_usuario=vendedor,
                        )

        # 7. Registros de exemplo na auditoria de crédito
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO auditoria_credito
                    (id_cliente, id_usuario, operacao, valores_anteriores, valores_novos, motivo)
                VALUES
                    (%s, %s, 'alteracao_limite', %s::jsonb, %s::jsonb, 'Reajuste de limite após bom histórico de pagamento'),
                    (%s, %s, 'bloqueio_credito', %s::jsonb, %s::jsonb, 'Bloqueio preventivo por parcelas vencidas')
                """,
                [
                    clientes_criados[0].id_cliente,
                    gerente.id_usuario,
                    json.dumps({"limite_credito": "500.00"}),
                    json.dumps({"limite_credito": str(clientes_criados[0].limite_credito)}),
                    clientes_criados[27].id_cliente,
                    gerente.id_usuario,
                    json.dumps({"credito_bloqueado": False}),
                    json.dumps({"credito_bloqueado": True}),
                ],
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Seed concluído com sucesso! 2 perfis, 2 usuários, 20 produtos, 30 clientes e 48 vendas sintéticas criados."
            )
        )