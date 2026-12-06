"""Armazenamento dos comprovantes físicos no Supabase Storage (bucket privado).

O disco do Render é apagado a cada deploy e guardar imagem no Postgres engordaria o banco; por isso o
arquivo vai para um bucket privado e o banco guarda só o caminho do objeto. A API é a única que fala com
o bucket (chave de serviço no servidor): o navegador nunca recebe link nem chave.

Variáveis de ambiente: SUPABASE_URL, SUPABASE_SERVICE_KEY, SUPABASE_BUCKET.
"""

import os
from urllib import error, parse, request

TEMPO_LIMITE = 20


class ArmazenamentoIndisponivel(Exception):
    """Armazenamento não configurado ou fora do ar."""


class SupabaseStorage:
    def __init__(self, url, chave, bucket):
        self.url = url.rstrip('/')
        self.chave = chave
        self.bucket = bucket

    def _endereco(self, caminho):
        return f'{self.url}/storage/v1/object/{parse.quote(self.bucket)}/{parse.quote(caminho)}'

    def _chamar(self, metodo, caminho, dados=None, tipo=None):
        cabecalhos = {'Authorization': f'Bearer {self.chave}', 'apikey': self.chave}
        if tipo:
            cabecalhos['Content-Type'] = tipo
        pedido = request.Request(self._endereco(caminho), data=dados, method=metodo, headers=cabecalhos)
        try:
            with request.urlopen(pedido, timeout=TEMPO_LIMITE) as resposta:
                return resposta.read()
        except (error.URLError, TimeoutError, OSError) as exc:
            # Nunca repassa a mensagem original: ela pode conter o endereço do projeto.
            raise ArmazenamentoIndisponivel(type(exc).__name__) from None

    def enviar(self, caminho, conteudo, tipo):
        self._chamar('POST', caminho, conteudo, tipo)

    def baixar(self, caminho):
        return self._chamar('GET', caminho)

    def apagar(self, caminho):
        self._chamar('DELETE', caminho)


def obter():
    """Cliente do armazenamento configurado no ambiente. Falha se faltar configuração."""
    url = os.environ.get('SUPABASE_URL', '')
    chave = os.environ.get('SUPABASE_SERVICE_KEY', '')
    bucket = os.environ.get('SUPABASE_BUCKET', '')
    if not (url.startswith('https://') and chave and bucket):
        raise ArmazenamentoIndisponivel('nao_configurado')
    return SupabaseStorage(url, chave, bucket)
