# KT — Como adicionar uma rota ao backend

Este guia mostra, passo a passo, como criar uma rota nova na API do Fiado Control, do banco ao Swagger. O exemplo completo é uma rota real: `PUT /api/excecoes/{id_excecao}/aprovar` (RF07, aprovação de exceção de crédito), que reúne autenticação, permissão, validação, transação, auditoria, migração, teste e OpenAPI. Os trechos abaixo foram copiados do código atual.

Fora do escopo: telas do front-end (veja `07` a `09`). Para entender a estrutura antes, leia [Arquitetura do backend](arquitetura.md). Para rodar os testes, veja [Testes do backend](testes-backend.md).

## 1. Visão geral: o que uma rota nova toca

| # | O quê | Arquivo (em `fiado-control/back_end/core/`) | Quando |
|---|---|---|---|
| 1 | Migração (tabela ou coluna nova) | `migrations/00NN_*.py` e `tests.py` | Só se mudar o banco |
| 2 | View (a função que atende a rota) | um módulo em `core/`, por exemplo `excecoes.py` | Sempre |
| 3 | URL | `urls.py` | Sempre |
| 4 | Teste da rota | `test_<assunto>.py` | Sempre |
| 5 | Contrato OpenAPI (Swagger) | `openapi.py` | Sempre |
| 6 | Contagem de operações | `test_documentacao.py` | Sempre |
| 7 | Documentação | `docs/api/` | Se a regra for nova |

Ordem recomendada: 1, 2, 3, 4, 5, 6, 7. Se você esquecer o passo 5 ou 6, o teste `test_toda_rota_da_api_esta_documentada` falha e avisa.

## 2. Passo 1 — Decida o contrato antes de codar

Responda por escrito, em poucas linhas:

- **Método e caminho.** Exemplo: `PUT /excecoes/{id_excecao}/aprovar`. Todas as rotas ficam sob `/api/`.
- **Quem pode.** `_acesso` (passo 3) tem três níveis: qualquer usuário autenticado (leitura), somente gerente (escrita) ou gerente **ou** funcionário com o cabeçalho `X-Autorizacao-Gerente` válido (operação restrita).
- **Login obrigatório por padrão.** O `ExigirAutenticacaoMiddleware` devolve `401 nao_autenticado` em toda rota de `/api/` sem token válido, antes da view. Só `login`, `docs` e `openapi.json` são públicos (`ROTAS_PUBLICAS` em `core/middleware.py`). A rota nova já nasce protegida; `_acesso` continua necessário para decidir o **perfil** (e para ler o usuário).
- **Entrada.** Corpo JSON, parâmetro de caminho ou de consulta, e o que é obrigatório.
- **Saídas e erros.** Código HTTP e o campo `erro` de cada falha. Use os códigos já existentes quando o caso for o mesmo (veja [Formato de erros](../api/formato-de-erros.md)).
- **Altera dados?** Se sim, decida a transação e a auditoria (passo 3).

Formato padrão de erro, sempre o mesmo:

```json
{"erro": "excecao_ja_decidida", "mensagem": "Esta solicitação já foi decidida"}
```

## 3. Passo 2 — Migração (somente se o banco mudar)

Se a rota só usa tabelas que já existem, pule para o passo 3.

O projeto usa **SQL puro** e modelos `managed=False`. O Django não cria tabelas sozinho: cada mudança é uma migração com `RunSQL` e SQL **idempotente** (`IF NOT EXISTS`), para poder rodar mais de uma vez sem erro.

1. Veja o número da última migração em `core/migrations/` (hoje é `0012_comprovante_fisico.py`; a próxima é `0013`).
2. Crie `core/migrations/0013_<assunto>.py` neste formato (é o da tabela `excecao_venda`, `0010_excecao_venda.py`):

```python
from django.db import migrations

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS excecao_venda (
    id_excecao SERIAL PRIMARY KEY,
    id_venda INTEGER NOT NULL UNIQUE REFERENCES venda(id_venda) ON DELETE CASCADE,
    quantidade_parcelas INTEGER NOT NULL CHECK (quantidade_parcelas >= 1),
    status VARCHAR(20) NOT NULL DEFAULT 'pendente' CHECK (status IN ('pendente', 'aprovada', 'negada')),
    decidido_por INTEGER REFERENCES usuario(id_usuario),
    decidido_em TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_excecao_venda_status ON excecao_venda(status);
"""


class Migration(migrations.Migration):
    dependencies = [('core', '0012_comprovante_fisico')]
    operations = [migrations.RunSQL(SCHEMA_SQL, migrations.RunSQL.noop)]
```

(O trecho acima resume as colunas; a migração real tem todas.) Dois cuidados: `dependencies` aponta para a migração **anterior**, e o SQL fica numa constante `SCHEMA_SQL` para os testes reaproveitarem.

3. **Registre o SQL nos testes.** Os testes recriam o banco por um SQL próprio em `core/tests.py`, na função `RotasBase._reset_banco`. Uma tabela ou coluna nova **não existe nos testes** até você acrescentar a linha ali, junto das outras:

```python
cursor.execute(import_module('core.migrations.0010_excecao_venda').SCHEMA_SQL)
cursor.execute(import_module('core.migrations.0012_comprovante_fisico').SCHEMA_SQL)
# nova:
cursor.execute(import_module('core.migrations.0013_<assunto>').SCHEMA_SQL)
```

   Esquecer isso gera erros como `relation "..." does not exist` ou `column "..." does not exist` em dezenas de testes. Foi o que aconteceu com a migração 0011.

4. Depois que a migração entrar na `main`, o banco de produção (Supabase) a recebe no próximo `python manage.py migrate` do deploy. Confira no log do deploy. Mais detalhes em [Banco de dados](banco-de-dados.md).

## 4. Passo 3 — Escreva a view

Uma view é uma função que recebe `request` e devolve `_json(...)` ou `_erro(...)`. Coloque-a no módulo do assunto (`excecoes.py`, `usuarios.py`, `produtos.py`...) ou crie um módulo novo.

### 4.1 Rota de leitura (mínima)

`excecoes.listar` é o menor modelo completo:

```python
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
```

### 4.2 Rota de escrita (exemplo completo)

`excecoes.decidir` (resumida; o código inteiro está em `core/excecoes.py`):

```python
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
        ...
        if excecao['status'] != 'pendente':
            return _erro('excecao_ja_decidida', 'Esta solicitação já foi decidida', 409,
                         status_atual=excecao['status'])
        ...
        cursor.execute('UPDATE excecao_venda SET status = %s, decidido_por = %s, decidido_em = CURRENT_TIMESTAMP '
                       'WHERE id_excecao = %s', [status, usuario, id_excecao])
        auditar(cursor, usuario, f'excecao_{status}', id_venda, anterior, novo,
                f'Exceção de crédito {status} para a venda #{id_venda}')
    return _json(resposta)
```

Cada bloco tem uma função. Siga a mesma ordem na sua rota:

| Bloco | O que fazer | Por quê |
|---|---|---|
| `if request.method != 'PUT'` | Devolver `405 metodo_nao_permitido` | A mesma função atende todos os métodos da URL; é ela que recusa os outros |
| `@csrf_exempt` | Colocar em `POST`, `PUT`, `PATCH` e `DELETE` | A API usa JWT, não cookie de sessão; sem isso o Django rejeita a escrita por CSRF |
| `_acesso(request, ...)` | Primeira coisa depois do método | Devolve `(id_usuario, None)` ou `(None, resposta_de_erro)`: `401 nao_autenticado` sem login, `403 acesso_negado` sem permissão. O perfil e o status do usuário são relidos do banco, não do token |
| `escrita=True` | Exigir gerente | Sem ele, qualquer usuário ativo passa |
| `aceita_autorizacao=True` | Aceitar funcionário com `X-Autorizacao-Gerente` válido (token de 120 s) | Só para operações restritas, como aprovar exceção, cancelar venda e estornar pagamento |
| `identificador(...)` | Validar ids vindos da URL | Devolve `None` para `abc`, `0` ou número fora do limite; responda `400 campo_invalido` |
| `_ler_json(request)` e `_json_invalido()` | Ler o corpo JSON | `_ler_json` devolve `None` se o corpo for inválido; responda `400 json_invalido`. Veja `credito._alterar` |
| `validar_valor(...)` (em `financeiro.py`) | Validar valores em reais | Duas casas decimais, dentro do limite |
| `transaction.atomic()` | Envolver tudo que escreve | Ou grava tudo, ou nada: a decisão, as parcelas e a auditoria saem juntas |
| `SELECT ... FOR UPDATE` | Travar a linha antes de decidir | Impede dois gerentes de decidirem a mesma solicitação ao mesmo tempo |
| Ordem dos travamentos | **Cliente primeiro, depois venda/parcela** | Mesma ordem em todo o sistema; ordens diferentes causam deadlock |
| `_erro(codigo, mensagem, status, **extra)` | Falhas de regra | `404` não existe, `409` estado incompatível, `422` regra de negócio violada. Campos extras entram no JSON (`status_atual`) |
| `auditar(...)` | Registrar quem fez o quê | Grava em `auditoria_financeira` **na mesma transação**: se a auditoria falhar, a operação inteira volta |

Regras que valem para toda rota nova:

- **SQL sempre parametrizado** (`%s` com lista), nunca com `f-string` ou concatenação. Isso evita injeção de SQL.
- **`erro` em `snake_case` e mensagem em português**, sem detalhes internos (sem stack trace, sem SQL).
- **Datas e valores na resposta:** converta `Decimal` e `date` antes de devolver (`float(...)`, `.isoformat()`), como em `_registro`.
- Auditoria financeira usa `configuracoes.auditar`; auditoria de crédito do cliente usa `credito._auditar`. Escolha a do assunto.
- Não grave senha, token nem dado pessoal em auditoria ou log.

## 5. Passo 4 — Registre a URL

Em `core/urls.py`, importe o módulo (se for novo) e acrescente **duas linhas por rota: com e sem barra final**. O front-end e o Swagger chamam sem barra, e outros clientes podem chamar com barra:

```python
path('excecoes', excecoes.listar),
path('excecoes/', excecoes.listar),
path('excecoes/<str:id_excecao>/aprovar', excecoes.decidir, {'decisao': 'aprovar'}),
path('excecoes/<str:id_excecao>/aprovar/', excecoes.decidir, {'decisao': 'aprovar'}),
```

Pontos de atenção:

- O parâmetro é sempre `<str:nome>`. A validação do número é feita na view (`identificador`), para devolver `400` no formato padrão em vez de `404` do Django.
- **Rota mais específica antes da mais genérica.** `clientes/<str:id_cliente>/limite` vem antes de `clientes/<str:id_cliente>`, e `relatorios/<str:tipo>/exportar` antes de `relatorios/<str:tipo>`. Uma rota fixa (como `configuracoes/cobranca`) também precisa vir antes de qualquer rota com parâmetro no mesmo prefixo, senão o trecho fixo é lido como um id.
- O dicionário `{'decisao': 'aprovar'}` passa argumentos extras para a view, útil para reaproveitar uma função em rotas parecidas.
- O prefixo `/api/` já vem de `config/urls.py`; não repita.

## 6. Passo 5 — Escreva os testes

Crie `core/test_<assunto>.py` (veja `test_excecoes.py`). A base `RotasBase` (em `tests.py`) recria o banco com clientes de exemplo a cada teste e oferece `self.client` e `self.post(...)`.

Para simular o usuário logado, o padrão do projeto é este:

```python
@override_settings(MIDDLEWARE=[*settings.MIDDLEWARE, 'core.test_credito.IdentidadeTesteMiddleware'],
                   CREDITO_TESTE_USUARIO=GERENTE)
class ExcecoesTests(RotasBase):
```

`CREDITO_TESTE_USUARIO` define quem está logado: `1` é funcionário e `2` é gerente. Sem essa configuração, o teste chama a rota como usuário anônimo e recebe `401`. Nos testes antigos de `tests.py` use o decorador `@COMO_GERENTE`. Para testar login real com JWT, veja `test_integracao_jwt.py`.

Cubra, no mínimo, para cada rota:

| Caso | Exemplo no projeto |
|---|---|
| Sucesso, conferindo o corpo e o banco | `test_aprovar_gera_parcelas_aprova_venda_e_audita` |
| Sem autenticação (`401`) e sem permissão (`403`) | `test_sem_autenticacao` e `test_funcionario_lista_mas_nao_decide` |
| Id inválido (`400`) e inexistente (`404`) | `test_erros_de_entrada` (`/api/excecoes/abc/aprovar` e `/api/excecoes/999/aprovar`) |
| Conflito de estado (`409`) | `test_decisao_unica`: decidir a mesma solicitação duas vezes |
| Regra de negócio (`422`), sem alterar nada | `test_cliente_bloqueado_depois_da_solicitacao_nao_pode_ser_aprovado` |
| Método errado (`405`) | `test_erros_de_entrada` (`POST /api/excecoes`) |
| Auditoria gravada | consultar `auditoria_financeira` depois da operação (em `test_aprovar_gera_parcelas_aprova_venda_e_audita`) |

Rode primeiro só o seu arquivo e depois a suíte inteira:

```powershell
.\.venv\Scripts\python.exe manage.py test core.test_excecoes --noinput
.\.venv\Scripts\python.exe manage.py test core --noinput
```

Os comandos assumem as variáveis de banco do guia [Testes do backend](testes-backend.md), seção 3.5.

## 7. Passo 6 — Documente no OpenAPI (Swagger)

O contrato fica em `core/openapi.py`, montado com funções auxiliares. Para cada método de cada rota, acrescente uma entrada em `PATHS`:

```python
PATHS['/excecoes'] = {'get': operacao(
    'listarExcecoes', 'Listar solicitações de exceção de crédito', 'RF07', lista(ref('Excecao')),
    autenticada=True, parametros=[parametro('status', {**STATUS_EXCECAO, 'default': 'pendente'})],
    erros=[(400, 'campo_invalido: status desconhecido'), *AUTENTICADA_BASE, (403, 'acesso_negado')],
    descricao='Gerente ou funcionário ativos. ...')}
```

e, para a escrita:

```python
PATHS['/excecoes/{id_excecao}/aprovar'] = {'put': operacao(
    'aprovarExcecao', 'Aprovar exceção de crédito', 'RF07', ref('ExcecaoDecidida'), entrada='SemCorpo',
    autenticada=True,
    parametros=[{'name': 'id_excecao', 'in': 'path', 'required': True, 'schema': ID}, HEADER_AUTORIZACAO],
    erros=[(400, 'campo_invalido'), *ERROS_GERENTE, (404, 'excecao_nao_encontrada'),
           (409, 'excecao_ja_decidida'), (422, 'credito_bloqueado')],
    descricao='Somente gerente, ou funcionário com X-Autorizacao-Gerente válido. ...')}
PATHS['/excecoes/{id_excecao}/aprovar']['put']['requestBody']['required'] = False
```

Como preencher `operacao(identificador, titulo, requisito, saida, *, entrada, parametros, erros, descricao, autenticada, status)`:

| Argumento | Como preencher |
|---|---|
| `identificador` | `operationId` **único** em toda a API (`aprovarExcecao`). Repetido derruba o teste |
| `titulo` | Frase curta em português |
| `requisito` | Tag do requisito (`RF07`), que agrupa as operações no Swagger |
| `saida` | Schema da resposta de sucesso: `ref('Nome')` ou `lista(ref('Nome'))` |
| `entrada` | Nome do schema do corpo. Obrigatório em `post`, `put` e `patch`, mesmo sem corpo (use `SemCorpo` e depois `required = False`, como acima) |
| `autenticada=True` | Marca a rota como protegida por `bearerAuth` |
| `parametros` | `parametro('status')` para consulta; dicionário `{'name', 'in': 'path', ...}` para caminho; `HEADER_AUTORIZACAO` para o cabeçalho do gerente |
| `erros` | Lista `(codigo, 'erro_devolvido')`. Use `AUTENTICADA_BASE` (`401`) e `ERROS_GERENTE` (`401` e `403`). O `405` entra sozinho |
| `status` | Código de sucesso se não for `200` (por exemplo `'201'`) |

Os schemas de entrada e saída ficam no dicionário `SCHEMAS`, montados com `objeto({...})`, `ID`, `TEXTO` e `VALOR`:

```python
'ExcecaoDecidida': objeto({'id_excecao': ID, 'id_venda': ID, 'decidido_por': ID, 'status': TEXTO, ...},
                          ['id_excecao', 'id_venda', 'decidido_por', 'status', 'status_venda']),
```

O segundo argumento de `objeto` lista os campos obrigatórios; sem ele, todos são obrigatórios. Se um campo pode faltar na resposta, ele **não** pode estar na lista.

Confira no navegador: suba a API e abra `http://127.0.0.1:8000/api/docs/`. O arquivo JSON fica em `/api/openapi.json`.

## 8. Passo 7 — Atualize `test_documentacao.py`

Este arquivo guarda a contagem de operações da API. Toda operação nova (cada combinação de caminho e método) muda o número:

```python
self.assertEqual(len(ids), len(set(ids)))   # operationId sem repetição
self.assertEqual(len(ids), 53)              # <-- número total de operações documentadas
```

Como atualizar:

1. Conte quantas operações você acrescentou. A rota `PUT /excecoes/{id}/aprovar` conta 1, e `negar` conta mais 1. Uma rota com `GET` e `POST` na mesma URL conta 2.
2. Some ao número atual e troque o `53` em `core/test_documentacao.py` (procure por `len(ids)`; confira o número atual no arquivo antes de somar). Se você acrescentou 2 operações, o valor passa a ser `55`.
3. Rode `manage.py test core.test_documentacao --noinput`.

O que cada teste do arquivo protege:

| Teste | Falha quando |
|---|---|
| `test_openapi_valido_com_todas_as_referencias` | O JSON do `openapi.py` não é um OpenAPI válido, ou um `ref('Nome')` aponta para schema que não existe |
| `test_schema_publico_e_somente_operacoes_existentes` | A URL documentada não existe em `urls.py`, um `operationId` se repete, falta `requestBody` em `post`/`put`/`patch`, ou a contagem de operações mudou |
| `test_toda_rota_da_api_esta_documentada` | Existe rota em `urls.py` sem documentação (ou o caminho está escrito diferente) |

Mensagens típicas e o que fazer:

| Mensagem | Causa |
|---|---|
| `AssertionError: 54 != 53` | O primeiro número é o de operações que a API tem agora; o segundo é o valor escrito no teste. Troque o valor do teste pelo primeiro, depois de conferir que ele é o esperado (e não um `operationId` duplicado ou uma entrada esquecida) |
| `AssertionError: {'/seu/caminho'} != set()` | Rota em `urls.py` sem entrada em `PATHS`, ou `{id}` escrito com outro nome |
| `Resolver404` | Rota documentada em `PATHS` que não existe em `urls.py` |
| `jsonschema ... is not valid` | Schema mal formado, por exemplo `required` citando um campo que não está em `properties` |

Opcional, mas recomendado: confira a resposta **real** contra o schema publicado, em `test_contrato_v1.py`, como já é feito com os comprovantes:

```python
lista = self.conferir('/vendas', 'get', self.client.get('/api/vendas?id_cliente=5'))
```

`conferir(caminho, metodo, resposta, status)` valida o corpo contra o schema do OpenAPI. Se o schema disser que um campo é obrigatório e a view não o devolver, o teste falha. Isso evita Swagger diferente da API.

## 9. Passo 8 — Documentação em texto

- Se a rota traz regra de negócio nova, descreva em `docs/api/<assunto>.md` (modelo: `docs/api/excecoes.md`) e, se for requisito, acrescente a linha em `docs/api/mapeamento-casos-de-uso-rotas.md`.
- Se criou um código de erro novo, acrescente-o em `docs/api/formato-de-erros.md`.
- Se a regra é importante para quem mantém, acrescente uma linha em [Regras de negócio no código](regras-no-codigo.md) apontando a função e o teste que a protege.

## 10. Checklist antes de abrir o PR

- [ ] A view confere o método (`405`), chama `_acesso` e valida os ids e o corpo.
- [ ] Escrita usa `transaction.atomic()`, travamento na ordem cliente → venda e `auditar` na mesma transação.
- [ ] SQL parametrizado; respostas sem `Decimal` ou `date` crus.
- [ ] URL registrada com e sem barra, rotas fixas antes das com parâmetro.
- [ ] Migração `00NN` idempotente **e** linha correspondente em `tests.py::_reset_banco`.
- [ ] Testes cobrem sucesso, `401`, `403`, `400`, `404`, conflito e auditoria.
- [ ] `PATHS` e `SCHEMAS` em `openapi.py` atualizados, com `operationId` único.
- [ ] Contagem de `len(ids)` em `test_documentacao.py` atualizada.
- [ ] Suíte completa passando: `manage.py test core --noinput`.
- [ ] Documentação em `docs/api/` atualizada, se a regra for nova.
- [ ] Nenhum segredo, senha ou dado real no código, nos testes ou nos exemplos.

## 11. Erros comuns ao criar uma rota

| Sintoma | Causa provável |
|---|---|
| `403 Forbidden (CSRF verification failed)` em `PUT`/`POST` | Faltou `@csrf_exempt` na view |
| A rota responde `404` do Django (página HTML) | Faltou `path(...)` em `urls.py`, ou a variante com/sem barra |
| Um trecho fixo da URL é tratado como id e devolve `400` | Rota fixa declarada depois da rota com parâmetro |
| `relation "x" does not exist` só nos testes | Migração criada, mas não adicionada em `tests.py::_reset_banco` |
| `column "x" does not exist` em produção | A migração não foi aplicada no banco do deploy |
| `Object of type Decimal is not JSON serializable` | Faltou converter `Decimal`/`date` na resposta |
| Deadlock ou teste que trava | Travamentos em ordem diferente de cliente → venda → parcela |
| Operação gravada sem linha na auditoria | `auditar` ficou fora do `transaction.atomic()` |
| Swagger mostra o campo, a API não devolve | Schema desatualizado; use `conferir` em `test_contrato_v1.py` |
