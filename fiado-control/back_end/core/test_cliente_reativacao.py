"""Recadastro de cliente excluído: a exclusão é lógica, então o mesmo CPF reativa o cadastro."""

import json

from django.conf import settings
from django.db import connection
from django.test import override_settings

from .tests import RotasBase

CPF = '52998224725'


@override_settings(MIDDLEWARE=[*settings.MIDDLEWARE, 'core.test_credito.IdentidadeTesteMiddleware'],
                   CREDITO_TESTE_USUARIO=2)
class ReativacaoClienteTests(RotasBase):
    def cadastrar(self, **extra):
        corpo = {'nome': 'Cliente Teste', 'cpf': CPF, 'telefone': ['88988887777'], **extra}
        return self.post('/api/clientes', corpo)

    def excluir(self, id_cliente):
        return self.client.delete(f'/api/clientes/{id_cliente}')

    def linha(self, sql, parametros):
        with connection.cursor() as cursor:
            cursor.execute(sql, parametros)
            return cursor.fetchone()

    def test_recadastrar_cliente_excluido_reativa_o_mesmo_registro(self):
        criado = self.cadastrar()
        self.assertEqual(criado.status_code, 201, criado.content)
        id_cliente = criado.json()['id_cliente']
        self.assertEqual(self.excluir(id_cliente).status_code, 200)

        resposta = self.cadastrar(nome='Cliente Teste Novo', telefone=['88911112222'],
                                  endereco={'logradouro_bairro': 'Rua A, Centro', 'numero': '10'})
        self.assertEqual(resposta.status_code, 200, resposta.content)
        corpo = resposta.json()
        self.assertTrue(corpo['reativado'])
        self.assertEqual(corpo['id_cliente'], id_cliente)
        self.assertTrue(corpo['ativo'])
        self.assertEqual(corpo['nome'], 'Cliente Teste Novo')
        self.assertEqual(corpo['telefone'], ['88911112222'])
        self.assertEqual(corpo['endereco'], {'logradouro_bairro': 'Rua A, Centro', 'numero': '10'})
        self.assertEqual(self.linha("SELECT COUNT(*) FROM cliente WHERE REGEXP_REPLACE(cpf, '[^0-9]', '', 'g') = %s",
                                    [CPF]), (1,))

    def test_reativacao_preserva_bloqueio_e_limite_definidos_pelo_gerente(self):
        id_cliente = self.cadastrar().json()['id_cliente']
        with connection.cursor() as cursor:
            cursor.execute('UPDATE cliente SET limite_credito = 750, credito_bloqueado = TRUE WHERE id_cliente = %s',
                           [id_cliente])
        self.excluir(id_cliente)
        corpo = self.cadastrar().json()
        self.assertEqual(corpo['limite_credito'], 750)
        self.assertTrue(corpo['credito_bloqueado'])

    def test_cpf_de_cliente_ativo_continua_duplicado(self):
        self.cadastrar()
        self.assertErro(self.cadastrar(), 409, 'cpf_duplicado')

    def test_cpf_de_cliente_excluido_com_mascara_tambem_reativa(self):
        id_cliente = self.cadastrar().json()['id_cliente']
        self.excluir(id_cliente)
        resposta = self.cadastrar(cpf='529.982.247-25')
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()['id_cliente'], id_cliente)

    def test_cadastro_novo_grava_endereco_e_rejeita_endereco_invalido(self):
        resposta = self.cadastrar(endereco={'logradouro_bairro': 'Rua B, Fátima', 'numero': '200'})
        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.json()['endereco'], {'logradouro_bairro': 'Rua B, Fátima', 'numero': '200'})
        self.assertNotIn('reativado', resposta.json())
        self.assertErro(self.post('/api/clientes', {'nome': 'X', 'cpf': '11144477735', 'telefone': ['88988887777'],
                                                   'endereco': 'texto'}), 400, 'campo_invalido')

    def test_cliente_excluido_com_cpf_invalido_no_seed_nao_bloqueia_reativacao(self):
        # O seed tem CPFs ilustrativos; a reativação vale para o registro existente.
        self.assertEqual(self.client.delete('/api/clientes/4').status_code, 200)
        resposta = self.post('/api/clientes', {'nome': 'Cliente Sem Limite', 'cpf': '222.222.222-22',
                                               'telefone': ['88999994444']})
        self.assertEqual(resposta.status_code, 200, resposta.content)
        self.assertEqual(json.loads(resposta.content)['id_cliente'], 4)
