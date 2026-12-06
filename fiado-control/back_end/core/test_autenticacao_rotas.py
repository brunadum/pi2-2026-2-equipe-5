"""RNF01: nenhuma rota de /api/ responde sem login, exceto o login e a documentação."""

import re

import jwt
from django.conf import settings
from django.test import SimpleTestCase

from .tests import RotasBase

PUBLICAS = {'/api/login', '/api/docs', '/api/openapi.json'}


def caminhos_da_api():
    from .urls import urlpatterns
    caminhos = set()
    for rota in urlpatterns:
        caminho = '/api/' + re.sub(r'<str:\w+>', '1', str(rota.pattern))
        if caminho.rstrip('/') not in PUBLICAS:
            caminhos.add(caminho)
    return sorted(caminhos)


class RotasExigemLoginTests(SimpleTestCase):
    def conferir_401(self, resposta, descricao):
        self.assertEqual(resposta.status_code, 401, descricao)
        self.assertEqual(resposta.json()['erro'], 'nao_autenticado', descricao)
        self.assertEqual(resposta['WWW-Authenticate'], 'Bearer')

    def test_toda_rota_recusa_requisicao_sem_token(self):
        caminhos = caminhos_da_api()
        self.assertGreater(len(caminhos), 40)
        for caminho in caminhos:
            for metodo in ('get', 'post', 'put', 'delete'):
                with self.subTest(caminho=caminho, metodo=metodo):
                    self.conferir_401(getattr(self.client, metodo)(caminho), f'{metodo.upper()} {caminho}')

    def test_token_invalido_ou_de_outra_chave_e_recusado(self):
        forjado = jwt.encode({'id_usuario': 2}, 'chave-errada', algorithm='HS256')
        for cabecalho in ({}, {'HTTP_AUTHORIZATION': 'Bearer lixo'}, {'HTTP_AUTHORIZATION': f'Bearer {forjado}'},
                          {'HTTP_AUTHORIZATION': 'Basic abc'}):
            with self.subTest(cabecalho=cabecalho):
                self.conferir_401(self.client.get('/api/clientes/', **cabecalho), 'clientes')

    def test_login_e_documentacao_continuam_publicos(self):
        self.assertEqual(self.client.get('/api/docs/').status_code, 200)
        self.assertEqual(self.client.get('/api/openapi.json').status_code, 200)
        resposta = self.client.post('/api/login/', '{}', content_type='application/json')
        self.assertNotEqual(resposta.status_code, 401)

    def test_preflight_do_navegador_nao_exige_login(self):
        resposta = self.client.options(
            '/api/clientes', HTTP_ORIGIN='https://pi2-2026-2-equipe-5-frontend.vercel.app',
            HTTP_ACCESS_CONTROL_REQUEST_METHOD='GET', HTTP_ACCESS_CONTROL_REQUEST_HEADERS='authorization')
        self.assertEqual(resposta.status_code, 200)


class RotasComTokenValidoTests(RotasBase):
    def test_token_valido_acessa_clientes(self):
        token = jwt.encode({'id_usuario': 1}, settings.SECRET_KEY, algorithm='HS256')
        resposta = self.client.get('/api/clientes/', HTTP_AUTHORIZATION=f'Bearer {token}')
        self.assertEqual(resposta.status_code, 200, resposta.content)
        self.assertGreater(len(resposta.json()), 0)

    def test_usuario_inativo_perde_o_acesso(self):
        token = jwt.encode({'id_usuario': 1}, settings.SECRET_KEY, algorithm='HS256')
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute('UPDATE usuario SET ativo = FALSE WHERE id_usuario = 1')
        resposta = self.client.get('/api/clientes/', HTTP_AUTHORIZATION=f'Bearer {token}')
        self.assertEqual(resposta.status_code, 401)
