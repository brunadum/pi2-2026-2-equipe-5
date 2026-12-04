"""Swagger v1.0: respostas reais das rotas novas conferidas contra o schema publicado."""

import json
from datetime import date, timedelta

from django.conf import settings
from django.test import override_settings
from openapi_schema_validator import OAS30Validator

from .tests import RotasBase


@override_settings(MIDDLEWARE=[*settings.MIDDLEWARE, 'core.test_credito.IdentidadeTesteMiddleware'],
                   CREDITO_TESTE_USUARIO=2)
class ContratoV1Tests(RotasBase):
    def setUp(self):
        super().setUp()
        self.schema = self.client.get('/api/openapi.json').json()

    def conferir(self, caminho, metodo, resposta, status=200):
        self.assertEqual(resposta.status_code, status, resposta.content)
        esperado = (self.schema['paths'][caminho][metodo]['responses'][str(status)]
                    ['content']['application/json']['schema'])
        OAS30Validator({'components': self.schema['components'], **esperado}).validate(resposta.json())
        return resposta.json()

    def vender_com_itens(self):
        corpo = {'id_cliente': 5, 'modalidade': 'a_prazo', 'valor_total': 30, 'quantidade_parcelas': 2,
                 'data_primeiro_vencimento': (date.today() + timedelta(days=30)).isoformat(),
                 'itens': [{'nome_produto': 'Arroz 5 kg', 'quantidade': 2, 'preco_unitario': 10},
                           {'nome_produto': 'Feijão 1 kg', 'quantidade': 1, 'preco_unitario': 10}]}
        return self.conferir('/vendas', 'post', self.post('/api/vendas', corpo), 201)

    def test_venda_com_itens_listagem_e_comprovante_seguem_o_schema(self):
        venda = self.vender_com_itens()
        self.assertEqual(len(venda['itens']), 2)
        lista = self.conferir('/vendas', 'get', self.client.get('/api/vendas?id_cliente=5'))
        self.assertTrue(any(v['itens'] for v in lista))
        comprovante = self.conferir('/vendas/{id_venda}/comprovante', 'get',
                                    self.client.get(f"/api/vendas/{venda['id_venda']}/comprovante"))
        self.assertEqual(comprovante['nParcelas'], 2)

    def test_comprovante_de_pagamento_segue_o_schema(self):
        venda = self.vender_com_itens()
        pagamento = self.post('/api/pagamentos', {'id_parcela': venda['parcelas'][0]['id_parcela'],
                                                  'valor_recebido': 15, 'forma_pagamento': 'pix'})
        self.assertEqual(pagamento.status_code, 201, pagamento.content)
        comprovante = self.conferir('/pagamentos/{id_pagamento}/comprovante', 'get',
                                    self.client.get(f"/api/pagamentos/{pagamento.json()['id_pagamento']}/comprovante"))
        self.assertTrue(comprovante['linhas'][0]['quitada'])

    def test_excecao_e_cliente_com_endereco_seguem_o_schema(self):
        self.post('/api/vendas', {'id_cliente': 4, 'modalidade': 'fiado', 'valor_total': 50,
                                  'data_primeiro_vencimento': (date.today() + timedelta(days=30)).isoformat()})
        self.conferir('/excecoes', 'get', self.client.get('/api/excecoes'))
        atualizado = self.client.put('/api/clientes/5', json.dumps({
            'nome': 'Pedro Alves', 'telefone': ['88999995555'],
            'endereco': {'logradouro_bairro': 'Rua C, Centro', 'numero': '5'}}), content_type='application/json')
        self.assertEqual(atualizado.status_code, 200, atualizado.content)
        cliente = self.conferir('/clientes/{id_cliente}', 'get', self.client.get('/api/clientes/5'))
        self.assertEqual(cliente['endereco']['numero'], '5')

    def test_erros_documentados_dos_comprovantes(self):
        for url, codigo in (('/api/vendas/999/comprovante', 'venda_nao_encontrada'),
                            ('/api/vendas/4/comprovante', 'venda_nao_aprovada'),
                            ('/api/pagamentos/999/comprovante', 'pagamento_nao_encontrado'),
                            ('/api/vendas/abc/comprovante', 'campo_invalido')):
            with self.subTest(url=url):
                resposta = self.client.get(url)
                self.assertEqual(resposta.json()['erro'], codigo)
