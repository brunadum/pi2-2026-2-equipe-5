"""Comprovante físico (#116): upload, listagem e download, com o Supabase Storage trocado por um falso."""

from datetime import date, timedelta
from importlib import import_module
from unittest import mock
from urllib import error

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from openapi_schema_validator import OAS30Validator
from django.test import SimpleTestCase, override_settings

from . import armazenamento
from .tests import RotasBase

FUNCIONARIO, GERENTE = 1, 2
JPEG = b'\xff\xd8\xff\xe0' + b'0' * 64
PNG = b'\x89PNG\r\n\x1a\n' + b'0' * 64
PDF = b'%PDF-1.4\n' + b'0' * 64
HEIC = b'\x00\x00\x00\x18ftypheic' + b'0' * 64


class ArmazenamentoFalso:
    def __init__(self):
        self.objetos = {}
        self.fora_do_ar = False

    def _checar(self):
        if self.fora_do_ar:
            raise armazenamento.ArmazenamentoIndisponivel('falha')

    def enviar(self, caminho, conteudo, tipo):
        self._checar()
        self.objetos[caminho] = conteudo

    def baixar(self, caminho):
        self._checar()
        return self.objetos[caminho]

    def apagar(self, caminho):
        self._checar()
        self.objetos.pop(caminho, None)


@override_settings(MIDDLEWARE=[*settings.MIDDLEWARE, 'core.test_credito.IdentidadeTesteMiddleware'],
                   CREDITO_TESTE_USUARIO=GERENTE)
class ComprovantesFisicosTests(RotasBase):
    def setUp(self):
        super().setUp()
        self.deposito = ArmazenamentoFalso()
        patcher = mock.patch.object(armazenamento, 'obter', lambda: self.deposito)
        patcher.start()
        self.addCleanup(patcher.stop)

    def enviar(self, conteudo=JPEG, nome='recibo.jpg', **campos):
        corpo = {'arquivo': SimpleUploadedFile(nome, conteudo), 'data_venda': date.today().isoformat(), **campos}
        return self.client.post('/api/comprovantes-fisicos', corpo)

    def consultar(self, sql, parametros=()):
        with connection.cursor() as cursor:
            cursor.execute(sql, parametros)
            return cursor.fetchall()

    def venda_aprovada(self):
        resposta = self.post('/api/vendas', {
            'id_cliente': 5, 'modalidade': 'a_prazo', 'valor_total': 30, 'quantidade_parcelas': 1,
            'data_primeiro_vencimento': (date.today() + timedelta(days=30)).isoformat()})
        self.assertEqual(resposta.status_code, 201, resposta.content)
        return resposta.json()['id_venda']

    def test_anexar_sem_venda_guarda_no_bucket_e_audita(self):
        resposta = self.enviar()
        self.assertEqual(resposta.status_code, 201, resposta.content)
        corpo = resposta.json()
        self.assertEqual((corpo['nome_arquivo'], corpo['tipo_arquivo'], corpo['tamanho']),
                         ('recibo.jpg', 'image/jpeg', len(JPEG)))
        self.assertIsNone(corpo['id_venda'])
        self.assertEqual(list(self.deposito.objetos.values()), [JPEG])
        caminho = self.consultar('SELECT caminho_armazenamento FROM comprovante_fisico')[0][0]
        self.assertIn(caminho, self.deposito.objetos)
        self.assertNotIn('recibo', caminho)
        auditoria = self.consultar("SELECT id_usuario, id_recurso FROM auditoria_financeira "
                                   "WHERE operacao = 'anexo_comprovante_fisico'")
        self.assertEqual(auditoria, [(GERENTE, corpo['id_comprovante_fisico'])])

    def test_anexar_a_venda_aprovada_mostra_o_cliente_na_lista(self):
        id_venda = self.venda_aprovada()
        criado = self.enviar(PDF, 'via.pdf', id_venda=str(id_venda))
        self.assertEqual(criado.status_code, 201, criado.content)
        self.assertEqual(criado.json()['tipo_arquivo'], 'application/pdf')
        lista = self.client.get('/api/comprovantes-fisicos').json()
        self.assertEqual([(c['id_venda'], c['nome_cliente']) for c in lista], [(id_venda, 'Pedro Alves')])

    def test_tipo_vem_do_conteudo_e_nao_do_nome(self):
        self.assertEqual(self.enviar(PNG, 'foto.jpg').json()['tipo_arquivo'], 'image/png')
        self.assertEqual(self.enviar(HEIC, 'foto.heic').json()['tipo_arquivo'], 'image/heic')
        erro = self.enviar(b'<html><script>alert(1)</script></html>', 'recibo.jpg')
        self.assertErro(erro, 415, 'formato_nao_aceito')
        self.assertEqual(self.consultar('SELECT COUNT(*) FROM comprovante_fisico')[0][0], 2)

    def test_arquivo_grande_vazio_ou_ausente_e_recusado(self):
        self.assertErro(self.enviar(JPEG + b'0' * (10 * 1024 * 1024)), 413, 'arquivo_muito_grande')
        self.assertErro(self.enviar(b''), 400, 'campo_invalido')
        self.assertErro(self.client.post('/api/comprovantes-fisicos', {'data_venda': date.today().isoformat()}),
                        400, 'campo_invalido')
        self.assertEqual(self.deposito.objetos, {})

    def test_data_e_venda_invalidas(self):
        amanha = (date.today() + timedelta(days=1)).isoformat()
        self.assertErro(self.enviar(data_venda=amanha), 400, 'campo_invalido')
        self.assertErro(self.enviar(data_venda='31/12/2026'), 400, 'campo_invalido')
        self.assertErro(self.enviar(id_venda='abc'), 400, 'campo_invalido')
        self.assertErro(self.enviar(id_venda='999'), 404, 'venda_nao_encontrada')
        self.assertEqual(self.deposito.objetos, {})

    def test_venda_rejeitada_ou_cancelada_recusa(self):
        rejeitada = self.post('/api/vendas', {
            'id_cliente': 4, 'modalidade': 'fiado', 'valor_total': 5000,
            'data_primeiro_vencimento': (date.today() + timedelta(days=30)).isoformat()}).json()['id_venda']
        self.assertErro(self.enviar(id_venda=str(rejeitada)), 422, 'venda_nao_aprovada')
        aprovada = self.venda_aprovada()
        # O banco de RotasBase não tem o status 'cancelada' (migração 0007); aplica como em produção.
        with connection.cursor() as cursor:
            cursor.execute(import_module('core.migrations.0007_venda_status_cancelada').SQL)
            cursor.execute("UPDATE venda SET status = 'cancelada' WHERE id_venda = %s", [aprovada])
        self.assertErro(self.enviar(id_venda=str(aprovada)), 422, 'venda_nao_aprovada')
        self.assertEqual(self.deposito.objetos, {})

    def test_baixar_devolve_o_arquivo_original(self):
        id_comprovante = self.enviar(PDF, 'via.pdf').json()['id_comprovante_fisico']
        resposta = self.client.get(f'/api/comprovantes-fisicos/{id_comprovante}/arquivo')
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.content, PDF)
        self.assertEqual(resposta['Content-Type'], 'application/pdf')
        self.assertEqual(resposta['X-Content-Type-Options'], 'nosniff')
        self.assertIn(f'comprovante-fisico-{id_comprovante}.pdf', resposta['Content-Disposition'])

    def test_respostas_seguem_o_schema_publicado(self):
        schema = self.client.get('/api/openapi.json').json()

        def conferir(caminho, metodo, resposta, status):
            self.assertEqual(resposta.status_code, status, resposta.content)
            esperado = schema['paths'][caminho][metodo]['responses'][str(status)]['content']['application/json']['schema']
            OAS30Validator({'components': schema['components'], **esperado}).validate(resposta.json())

        conferir('/comprovantes-fisicos', 'post', self.enviar(), 201)
        conferir('/comprovantes-fisicos', 'post', self.enviar(id_venda=str(self.venda_aprovada())), 201)
        conferir('/comprovantes-fisicos', 'get', self.client.get('/api/comprovantes-fisicos'), 200)
        conferir('/comprovantes-fisicos', 'post', self.enviar(b'texto'), 415)

    def test_erros_ao_baixar(self):
        self.assertErro(self.client.get('/api/comprovantes-fisicos/999/arquivo'), 404, 'comprovante_nao_encontrado')
        self.assertErro(self.client.get('/api/comprovantes-fisicos/abc/arquivo'), 400, 'campo_invalido')
        self.assertErro(self.client.post('/api/comprovantes-fisicos/1/arquivo'), 405, 'metodo_nao_permitido')
        self.assertErro(self.client.put('/api/comprovantes-fisicos'), 405, 'metodo_nao_permitido')

    def test_filtro_por_periodo(self):
        hoje = date.today()
        self.enviar(data_venda=(hoje - timedelta(days=10)).isoformat())
        self.enviar(data_venda=hoje.isoformat())
        so_recente = self.client.get(f'/api/comprovantes-fisicos?data_inicio={(hoje - timedelta(days=1)).isoformat()}')
        self.assertEqual([c['data_venda'] for c in so_recente.json()], [hoje.isoformat()])
        self.assertEqual(len(self.client.get('/api/comprovantes-fisicos').json()), 2)
        self.assertErro(self.client.get('/api/comprovantes-fisicos?data_fim=ontem'), 400, 'campo_invalido')

    @override_settings(CREDITO_TESTE_USUARIO=FUNCIONARIO)
    def test_funcionario_anexa_mas_nao_lista_nem_baixa(self):
        criado = self.enviar()
        self.assertEqual(criado.status_code, 201)
        self.assertErro(self.client.get('/api/comprovantes-fisicos'), 403, 'acesso_negado')
        self.assertErro(self.client.get(f"/api/comprovantes-fisicos/{criado.json()['id_comprovante_fisico']}/arquivo"),
                        403, 'acesso_negado')

    @override_settings(CREDITO_TESTE_USUARIO=None)
    def test_sem_login_nada_funciona(self):
        self.assertErro(self.enviar(), 401, 'nao_autenticado')
        self.assertErro(self.client.get('/api/comprovantes-fisicos'), 401, 'nao_autenticado')
        self.assertErro(self.client.get('/api/comprovantes-fisicos/1/arquivo'), 401, 'nao_autenticado')
        self.assertEqual(self.deposito.objetos, {})

    def test_armazenamento_fora_do_ar_nao_grava_registro(self):
        self.deposito.fora_do_ar = True
        self.assertErro(self.enviar(), 503, 'armazenamento_indisponivel')
        self.assertEqual(self.consultar('SELECT COUNT(*) FROM comprovante_fisico')[0][0], 0)

    def test_download_com_armazenamento_fora_do_ar(self):
        id_comprovante = self.enviar().json()['id_comprovante_fisico']
        self.deposito.fora_do_ar = True
        self.assertErro(self.client.get(f'/api/comprovantes-fisicos/{id_comprovante}/arquivo'),
                        503, 'armazenamento_indisponivel')

    def test_falha_no_banco_remove_o_arquivo_enviado(self):
        with mock.patch('core.comprovantes_fisicos.auditar', side_effect=RuntimeError('falha')):
            with self.assertRaises(RuntimeError):
                self.enviar()
        self.assertEqual(self.deposito.objetos, {})
        self.assertEqual(self.consultar('SELECT COUNT(*) FROM comprovante_fisico')[0][0], 0)


class SupabaseStorageTests(SimpleTestCase):
    def test_sem_configuracao_recusa(self):
        with mock.patch.dict('os.environ', {'SUPABASE_URL': '', 'SUPABASE_SERVICE_KEY': '', 'SUPABASE_BUCKET': ''}):
            with self.assertRaises(armazenamento.ArmazenamentoIndisponivel):
                armazenamento.obter()

    def test_exige_https(self):
        ambiente = {'SUPABASE_URL': 'http://x.supabase.co', 'SUPABASE_SERVICE_KEY': 'k', 'SUPABASE_BUCKET': 'b'}
        with mock.patch.dict('os.environ', ambiente):
            with self.assertRaises(armazenamento.ArmazenamentoIndisponivel):
                armazenamento.obter()

    def test_envia_para_o_bucket_privado_com_a_chave_no_cabecalho(self):
        ambiente = {'SUPABASE_URL': 'https://x.supabase.co/', 'SUPABASE_SERVICE_KEY': 'chave', 'SUPABASE_BUCKET': 'recibos'}
        with mock.patch.dict('os.environ', ambiente), mock.patch('core.armazenamento.request.urlopen') as abrir:
            abrir.return_value.__enter__.return_value.read.return_value = b'ok'
            armazenamento.obter().enviar('comprovantes/2026/12/a.jpg', b'dados', 'image/jpeg')
        pedido = abrir.call_args.args[0]
        self.assertEqual(pedido.full_url, 'https://x.supabase.co/storage/v1/object/recibos/comprovantes/2026/12/a.jpg')
        self.assertEqual(pedido.get_method(), 'POST')
        self.assertEqual(pedido.get_header('Authorization'), 'Bearer chave')
        self.assertEqual(pedido.get_header('Content-type'), 'image/jpeg')

    def test_falha_de_rede_nao_vaza_o_endereco(self):
        ambiente = {'SUPABASE_URL': 'https://x.supabase.co', 'SUPABASE_SERVICE_KEY': 'chave', 'SUPABASE_BUCKET': 'b'}
        with mock.patch.dict('os.environ', ambiente),                 mock.patch('core.armazenamento.request.urlopen', side_effect=error.URLError('x.supabase.co')):
            with self.assertRaises(armazenamento.ArmazenamentoIndisponivel) as contexto:
                armazenamento.obter().baixar('a.jpg')
        self.assertNotIn('supabase', str(contexto.exception))
