"""Comprovante físico: a via em papel da venda, fotografada ou em PDF (EC-05 / RF-01).

Contrato usado pelo front-end em docs/api/comprovantes-fisicos.md. O arquivo vai para o Supabase Storage
(ver `armazenamento.py`); a tabela `comprovante_fisico` guarda só os metadados e o caminho do objeto.
Anexar: gerente e funcionário. Listar e baixar: somente gerente. O tipo do arquivo é decidido pelo
conteúdo (assinatura dos primeiros bytes), não pelo nome nem pelo tipo informado pelo navegador.
"""

import re
import uuid
from datetime import date

from django.db import connection, transaction
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt

from . import armazenamento
from .configuracoes import auditar
from .credito import _acesso
from .financeiro import identificador
from .views import _erro, _json

TAMANHO_MAXIMO = 10 * 1024 * 1024
EXTENSOES = {'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'image/heic': 'heic',
             'image/heif': 'heif', 'application/pdf': 'pdf'}
MARCAS_HEIC = {b'heic', b'heix', b'heim', b'heis', b'hevc', b'hevx', b'hevm', b'hevs'}
MARCAS_HEIF = {b'mif1', b'msf1'}

CONSULTA = """
    SELECT f.id_comprovante_fisico, f.data_venda, f.id_venda, c.nome, f.nome_arquivo,
           f.tipo_arquivo, f.tamanho, f.criado_em
    FROM comprovante_fisico f
    LEFT JOIN venda v ON v.id_venda = f.id_venda
    LEFT JOIN cliente c ON c.id_cliente = v.id_cliente
"""
DATA = re.compile(r'\d{4}-\d{2}-\d{2}')


def tipo_pelo_conteudo(dados):
    """Tipo MIME a partir da assinatura do arquivo, ou None se não for um formato aceito."""
    if dados.startswith(b'\xff\xd8\xff'):
        return 'image/jpeg'
    if dados.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if dados[:4] == b'RIFF' and dados[8:12] == b'WEBP':
        return 'image/webp'
    if dados.startswith(b'%PDF-'):
        return 'application/pdf'
    if dados[4:8] == b'ftyp':
        if dados[8:12] in MARCAS_HEIC:
            return 'image/heic'
        if dados[8:12] in MARCAS_HEIF:
            return 'image/heif'
    return None


def _data(texto):
    if not texto or not DATA.fullmatch(texto):
        return None
    try:
        return date.fromisoformat(texto)
    except ValueError:
        return None


def _nome_seguro(nome):
    nome = re.sub(r'[\x00-\x1f\x7f/\\]', '', (nome or '').replace('\\', '/').split('/')[-1]).strip()
    return (nome or 'comprovante')[:150]


def _registro(linha):
    registro = dict(zip(('id_comprovante_fisico', 'data_venda', 'id_venda', 'nome_cliente', 'nome_arquivo',
                         'tipo_arquivo', 'tamanho', 'criado_em'), linha))
    registro['data_venda'] = registro['data_venda'].isoformat()
    registro['criado_em'] = registro['criado_em'].isoformat()
    return registro


def _indisponivel():
    return _erro('armazenamento_indisponivel',
                 'Não foi possível acessar o armazenamento dos comprovantes. Tente novamente em instantes', 503)


@csrf_exempt
def comprovantes(request):
    if request.method == 'POST':
        return _anexar(request)
    if request.method == 'GET':
        return _listar(request)
    return _erro('metodo_nao_permitido', 'Método não permitido nesta rota', 405)


def _anexar(request):
    usuario, erro = _acesso(request)
    if erro is not None:
        return erro
    if int(request.META.get('CONTENT_LENGTH') or 0) > TAMANHO_MAXIMO + 1024 * 1024:
        return _erro('arquivo_muito_grande', 'O arquivo é grande demais. O limite é 10 MB', 413)
    arquivo = request.FILES.get('arquivo')
    if arquivo is None or arquivo.size == 0:
        return _erro('campo_invalido', 'Envie a foto ou o PDF do comprovante no campo arquivo', 400)
    if arquivo.size > TAMANHO_MAXIMO:
        return _erro('arquivo_muito_grande', 'O arquivo é grande demais. O limite é 10 MB', 413)
    data_venda = _data(request.POST.get('data_venda'))
    if data_venda is None or data_venda > date.today():
        return _erro('campo_invalido', 'data_venda deve ser uma data válida (AAAA-MM-DD) que não seja futura', 400)
    id_venda = None
    if request.POST.get('id_venda'):
        id_venda = identificador(request.POST['id_venda'])
        if id_venda is None:
            return _erro('campo_invalido', 'id_venda deve ser um inteiro positivo', 400)
    conteudo = arquivo.read()
    tipo = tipo_pelo_conteudo(conteudo)
    if tipo is None:
        return _erro('formato_nao_aceito', 'Formato não aceito. Envie JPG, PNG, WEBP, HEIC ou PDF', 415)
    if id_venda is not None:
        with connection.cursor() as cursor:
            cursor.execute('SELECT status FROM venda WHERE id_venda = %s', [id_venda])
            venda = cursor.fetchone()
        if venda is None:
            return _erro('venda_nao_encontrada', 'Venda não encontrada', 404)
        if venda[0] != 'aprovada':
            return _erro('venda_nao_aprovada', 'Só é possível anexar o comprovante de uma venda aprovada', 422)

    caminho = f'comprovantes/{data_venda:%Y/%m}/{uuid.uuid4().hex}.{EXTENSOES[tipo]}'
    try:
        deposito = armazenamento.obter()
        deposito.enviar(caminho, conteudo, tipo)
    except armazenamento.ArmazenamentoIndisponivel:
        return _indisponivel()
    nome = _nome_seguro(arquivo.name)
    try:
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO comprovante_fisico (data_venda, id_venda, nome_arquivo, tipo_arquivo, tamanho,
                                                caminho_armazenamento, criado_por)
                VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id_comprovante_fisico
            """, [data_venda, id_venda, nome, tipo, len(conteudo), caminho, usuario])
            id_comprovante = cursor.fetchone()[0]
            auditar(cursor, usuario, 'anexo_comprovante_fisico', id_comprovante, {},
                    {'id_venda': id_venda, 'data_venda': data_venda, 'nome_arquivo': nome,
                     'tipo_arquivo': tipo, 'tamanho': len(conteudo)},
                    'Anexo de comprovante físico')
            cursor.execute(CONSULTA + ' WHERE f.id_comprovante_fisico = %s', [id_comprovante])
            registro = _registro(cursor.fetchone())
    except Exception:
        # O banco não guardou o registro: não deixa um arquivo sem dono no bucket.
        try:
            deposito.apagar(caminho)
        except armazenamento.ArmazenamentoIndisponivel:
            pass
        raise
    return _json(registro, status=201)


def _listar(request):
    _, erro = _acesso(request, escrita=True)
    if erro is not None:
        return erro
    filtros, parametros = [], []
    for campo, operador in (('data_inicio', '>='), ('data_fim', '<=')):
        texto = request.GET.get(campo)
        if texto:
            valor = _data(texto)
            if valor is None:
                return _erro('campo_invalido', f'{campo} deve ser uma data válida (AAAA-MM-DD)', 400)
            filtros.append(f'f.data_venda {operador} %s')
            parametros.append(valor)
    with connection.cursor() as cursor:
        cursor.execute(CONSULTA + (' WHERE ' + ' AND '.join(filtros) if filtros else '') +
                       ' ORDER BY f.criado_em DESC, f.id_comprovante_fisico DESC', parametros)
        return _json([_registro(linha) for linha in cursor.fetchall()])


def arquivo(request, id_comprovante):
    if request.method != 'GET':
        return _erro('metodo_nao_permitido', 'Método não permitido nesta rota', 405)
    _, erro = _acesso(request, escrita=True)
    if erro is not None:
        return erro
    id_comprovante = identificador(id_comprovante)
    if id_comprovante is None:
        return _erro('campo_invalido', 'Identificador de comprovante inválido', 400)
    with connection.cursor() as cursor:
        cursor.execute('SELECT caminho_armazenamento, tipo_arquivo FROM comprovante_fisico '
                       'WHERE id_comprovante_fisico = %s', [id_comprovante])
        linha = cursor.fetchone()
    if linha is None:
        return _erro('comprovante_nao_encontrado', 'Comprovante físico não encontrado', 404)
    try:
        conteudo = armazenamento.obter().baixar(linha[0])
    except armazenamento.ArmazenamentoIndisponivel:
        return _indisponivel()
    resposta = HttpResponse(conteudo, content_type=linha[1])
    resposta['Content-Disposition'] = f'inline; filename="comprovante-fisico-{id_comprovante}.{EXTENSOES[linha[1]]}"'
    resposta['X-Content-Type-Options'] = 'nosniff'
    resposta['Cache-Control'] = 'private, no-store'
    return resposta
