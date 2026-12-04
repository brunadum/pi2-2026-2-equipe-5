"""RF07: solicitações de exceção abertas por vendas recusadas e decisão do gerente."""

import json
from datetime import date, timedelta

from django.conf import settings
from django.db import connection
from django.test import override_settings

from .tests import RotasBase

FUNCIONARIO, GERENTE = 1, 2


@override_settings(MIDDLEWARE=[*settings.MIDDLEWARE, 'core.test_credito.IdentidadeTesteMiddleware'],
                   CREDITO_TESTE_USUARIO=GERENTE)
class ExcecoesTests(RotasBase):
    def setUp(self):
        super().setUp()
        self.vencimento = date.today() + timedelta(days=30)

    def vender(self, id_cliente, valor=50, parcelas=2):
        return self.post('/api/vendas', {
            'id_cliente': id_cliente, 'modalidade': 'a_prazo', 'valor_total': valor,
            'quantidade_parcelas': parcelas, 'data_primeiro_vencimento': self.vencimento.isoformat()})

    def put(self, url):
        return self.client.put(url, content_type='application/json')

    def consultar(self, sql, parametros=()):
        with connection.cursor() as cursor:
            cursor.execute(sql, parametros)
            return cursor.fetchall()

    def test_limite_excedido_abre_solicitacao_pendente(self):
        resposta = self.vender(4, valor=100.01, parcelas=3)
        self.assertEqual(resposta.status_code, 422)
        corpo = resposta.json()
        self.assertEqual(corpo['motivo'], 'limite_credito_excedido')
        self.assertEqual(corpo['excecao']['status'], 'pendente')

        lista = self.client.get('/api/excecoes?status=pendente')
        self.assertEqual(lista.status_code, 200)
        self.assertEqual(len(lista.json()), 1)
        excecao = lista.json()[0]
        self.assertEqual(excecao['id_excecao'], corpo['excecao']['id_excecao'])
        self.assertEqual(excecao['id_venda'], corpo['id_venda'])
        self.assertEqual(excecao['id_cliente'], 4)
        self.assertEqual(excecao['nome_cliente'], 'Cliente Sem Limite')
        self.assertEqual(excecao['valor_total'], 100.01)
        self.assertEqual(excecao['motivo'], 'limite_credito_excedido')
        self.assertEqual(excecao['quantidade_parcelas'], 3)
        self.assertEqual(excecao['data_primeiro_vencimento'], self.vencimento.isoformat())
        self.assertTrue(excecao['data_solicitacao'])

    def test_parcela_em_atraso_abre_solicitacao_e_credito_bloqueado_nao(self):
        self.assertIn('excecao', self.vender(3).json())
        with connection.cursor() as cursor:
            cursor.execute('UPDATE cliente SET credito_bloqueado = TRUE WHERE id_cliente = 5')
        bloqueada = self.vender(5)
        self.assertEqual(bloqueada.json()['motivo'], 'credito_bloqueado')
        self.assertNotIn('excecao', bloqueada.json())
        self.assertEqual([e['motivo'] for e in self.client.get('/api/excecoes').json()], ['parcelas_em_atraso'])

    def test_aprovar_gera_parcelas_aprova_venda_e_audita(self):
        corpo = self.vender(4, valor=100.01, parcelas=3).json()
        resposta = self.put(f"/api/excecoes/{corpo['excecao']['id_excecao']}/aprovar")
        self.assertEqual(resposta.status_code, 200, resposta.content)
        decisao = resposta.json()
        self.assertEqual(decisao['status'], 'aprovada')
        self.assertEqual(decisao['status_venda'], 'aprovada')
        self.assertEqual(decisao['decidido_por'], GERENTE)
        self.assertEqual([p['valor_parcela'] for p in decisao['parcelas']], [33.33, 33.33, 33.35])
        self.assertEqual(decisao['parcelas'][0]['data_vencimento'], self.vencimento.isoformat())

        self.assertEqual(self.consultar('SELECT status, autorizado_por FROM venda WHERE id_venda = %s',
                                        [corpo['id_venda']]), [('aprovada', GERENTE)])
        self.assertEqual(self.consultar('SELECT COUNT(*) FROM pagamento WHERE id_venda = %s',
                                        [corpo['id_venda']]), [(3,)])
        self.assertEqual(self.consultar(
            "SELECT id_usuario, id_recurso FROM auditoria_financeira WHERE operacao = 'excecao_aprovada'"),
            [(GERENTE, corpo['id_venda'])])
        self.assertEqual(self.client.get('/api/excecoes').json(), [])
        self.assertEqual(len(self.client.get('/api/excecoes?status=aprovada').json()), 1)

    def test_negar_mantem_venda_rejeitada_sem_parcelas(self):
        corpo = self.vender(4).json()
        resposta = self.put(f"/api/excecoes/{corpo['excecao']['id_excecao']}/negar/")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()['status'], 'negada')
        self.assertEqual(resposta.json()['status_venda'], 'rejeitada')
        self.assertEqual(self.consultar('SELECT status FROM venda WHERE id_venda = %s', [corpo['id_venda']]),
                         [('rejeitada',)])
        self.assertEqual(self.consultar('SELECT COUNT(*) FROM pagamento WHERE id_venda = %s',
                                        [corpo['id_venda']]), [(0,)])
        self.assertEqual(len(self.consultar(
            "SELECT 1 FROM auditoria_financeira WHERE operacao = 'excecao_negada'")), 1)

    def test_decisao_unica(self):
        id_excecao = self.vender(4).json()['excecao']['id_excecao']
        self.assertEqual(self.put(f'/api/excecoes/{id_excecao}/negar').status_code, 200)
        for decisao in ('aprovar', 'negar'):
            self.assertErro(self.put(f'/api/excecoes/{id_excecao}/{decisao}'), 409, 'excecao_ja_decidida')

    def test_vencimento_vencido_na_espera_passa_para_hoje(self):
        corpo = self.vender(4, parcelas=1).json()
        with connection.cursor() as cursor:
            cursor.execute("UPDATE excecao_venda SET data_primeiro_vencimento = CURRENT_DATE - 5")
        parcelas = self.put(f"/api/excecoes/{corpo['excecao']['id_excecao']}/aprovar").json()['parcelas']
        self.assertEqual(parcelas[0]['data_vencimento'], date.today().isoformat())

    def test_cliente_bloqueado_depois_da_solicitacao_nao_pode_ser_aprovado(self):
        corpo = self.vender(4).json()
        with connection.cursor() as cursor:
            cursor.execute('UPDATE cliente SET credito_bloqueado = TRUE WHERE id_cliente = 4')
        self.assertErro(self.put(f"/api/excecoes/{corpo['excecao']['id_excecao']}/aprovar"), 422,
                        'credito_bloqueado')
        self.assertEqual(self.client.get('/api/excecoes').json()[0]['status'], 'pendente')

    def test_erros_de_entrada(self):
        self.assertErro(self.put('/api/excecoes/999/aprovar'), 404, 'excecao_nao_encontrada')
        self.assertErro(self.put('/api/excecoes/abc/aprovar'), 400, 'campo_invalido')
        self.assertErro(self.client.get('/api/excecoes?status=qualquer'), 400, 'campo_invalido')
        self.assertErro(self.client.post('/api/excecoes', json.dumps({}), content_type='application/json'),
                        405, 'metodo_nao_permitido')
        self.assertErro(self.client.get('/api/excecoes/1/aprovar'), 405, 'metodo_nao_permitido')

    @override_settings(CREDITO_TESTE_USUARIO=FUNCIONARIO)
    def test_funcionario_lista_mas_nao_decide(self):
        id_excecao = self.vender(4).json()['excecao']['id_excecao']
        self.assertEqual(self.client.get('/api/excecoes').status_code, 200)
        self.assertErro(self.put(f'/api/excecoes/{id_excecao}/aprovar'), 403, 'acesso_negado')
        self.assertEqual(self.client.get('/api/excecoes').json()[0]['status'], 'pendente')

    @override_settings(CREDITO_TESTE_USUARIO=None)
    def test_sem_autenticacao(self):
        self.assertErro(self.client.get('/api/excecoes'), 401, 'nao_autenticado')
        self.assertErro(self.put('/api/excecoes/1/aprovar'), 401, 'nao_autenticado')
