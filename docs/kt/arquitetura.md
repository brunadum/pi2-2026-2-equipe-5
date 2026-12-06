# KT — Arquitetura do backend

Este documento explica como o backend do Fiado Control é organizado, para quem nunca viu o projeto. Para instalar e configurar o ambiente, veja [01 — Instalação do zero](01-instalacao.md) e [02 — Variáveis de ambiente](02-variaveis-ambiente.md). Para tabelas, migrações e backup, veja [Banco de dados](banco-de-dados.md).

## 1. Visão geral

| Camada | Tecnologia | Local (Docker) | Produção |
|---|---|---|---|
| Frontend | HTML, CSS e JavaScript puros | Nginx, porta 80 do container | Vercel |
| Backend (API) | Python 3 + Django 6.1.1 | `backend`, porta 8000 | Render |
| Banco | PostgreSQL 15 | `db`, porta 5432 | Supabase |

O frontend descobre o endereço da API em `fiado-control/front_end/js/config.js`. Em `localhost`, ele usa `/api`, que o Nginx encaminha ao Django. Fora de `localhost`, ele usa `https://fiado-control-api.onrender.com/api`.

Escolhas que guiam todo o código:

- **SQL escrito à mão.** As views usam `connection.cursor()` com parâmetros (`%s`), nunca concatenação de texto. Os models em `core/models.py` existem para consultas simples e para o admin, mas são `managed = False`: o Django não cria nem altera tabelas por eles.
- **Estrutura do banco por migração `RunSQL`.** Cada mudança de tabela é uma migração em `core/migrations/` com SQL idempotente (`IF NOT EXISTS`). Uma instalação nova também roda `init-scripts/01-schema.sql`.
- **Funções em vez de classes.** Cada rota é uma função Python que recebe `request` e devolve JSON.
- **Respostas JSON padronizadas.** Sucesso devolve o objeto. Erro devolve `{"erro": "codigo", "mensagem": "texto"}` com o status HTTP correspondente.

## 2. Fluxo de uma requisição, do início ao fim

Exemplo: o gerente aprova uma exceção de crédito com `PUT /api/excecoes/7/aprovar`.

```mermaid
sequenceDiagram
    participant F as Frontend (navegador)
    participant M as Middlewares (config/settings.py)
    participant U as core/urls.py
    participant V as View (core/excecoes.py)
    participant B as PostgreSQL
    F->>M: PUT /api/excecoes/7/aprovar + Authorization: Bearer <token>
    M->>M: CorsMiddleware libera a origem e os cabeçalhos
    M->>M: JWTAuthenticationMiddleware valida o token e define request.usuario
    M->>U: config/urls.py envia tudo que começa com api/ para core/urls.py
    U->>V: excecoes.decidir(request, id_excecao="7", decisao="aprovar")
    V->>B: _acesso confere no banco se o usuário está ativo e qual o perfil
    V->>B: transação: bloqueia cliente e exceção, gera parcelas, atualiza venda, grava auditoria
    V->>F: 200 + JSON da decisão (ou {"erro", "mensagem"} com 4xx)
```

Passo a passo:

1. **Entrada.** A requisição chega ao Django por `config/wsgi.py`. `config/urls.py` envia tudo que começa com `api/` para `core/urls.py`.
2. **Middlewares**, na ordem de `MIDDLEWARE` em `config/settings.py`:
   - `corsheaders.middleware.CorsMiddleware`: responde o *preflight* do navegador. Cabeçalhos próprios, como `X-Autorizacao-Gerente`, precisam estar em `CORS_ALLOW_HEADERS`.
   - `core.middleware.JWTAuthenticationMiddleware`: lê `Authorization: Bearer <token>`, valida o JWT (HS256, assinado com `SECRET_KEY`) e coloca em `request.usuario` o `Usuario` ativo. Se o token faltar ou for inválido, `request.usuario` fica `None`. Esse middleware só identifica o usuário; quem bloqueia a falta de login é o `ExigirAutenticacaoMiddleware` (abaixo) e quem decide o perfil é a view.
   - `core.middleware.ExigirAutenticacaoMiddleware`: nega por padrão. Sem usuário autenticado, responde 401 `nao_autenticado` em qualquer rota de `/api/`, exceto login, `/api/docs/` e `/api/openapi.json`. Roda em `process_view`, depois dos outros middlewares.
3. **Roteamento.** `core/urls.py` liga cada caminho a uma função. Toda rota existe com e sem a barra final. Rotas fixas vêm antes das rotas com parâmetro, porque o Django usa a primeira que casar.
4. **View.** A função da rota:
   1. confere o método HTTP e devolve 405 `metodo_nao_permitido` se não for o esperado;
   2. confere a permissão, em geral com `credito._acesso` (ver a seção 4);
   3. lê o corpo com `views._ler_json` e valida os campos com as funções de `core/validacoes.py` e `core/financeiro.py`;
   4. abre `transaction.atomic()` quando altera mais de uma tabela e bloqueia as linhas na ordem **cliente → venda/parcela** (`SELECT ... FOR UPDATE`), para evitar *deadlock* entre requisições simultâneas;
   5. grava a auditoria **na mesma transação** da alteração;
   6. responde com `views._json(dados, status)` ou `views._erro(codigo, mensagem, status)`.
5. **Saída.** `views.APIJSONEncoder` transforma `Decimal` em número e datas em texto ISO.

## 3. Pastas e módulos

### 3.1 Pastas

| Caminho | Conteúdo |
|---|---|
| `fiado-control/back_end/config/` | Projeto Django: `settings.py` (banco, CORS, middlewares, `SECRET_KEY` via variáveis de ambiente), `urls.py` (raiz), `wsgi.py`/`asgi.py` |
| `fiado-control/back_end/core/` | Aplicação única com todas as rotas, regras e testes |
| `core/migrations/` | Migrações `RunSQL`, numeradas de `0001` a `0012` |
| `core/management/commands/seed.py` | Comando `python manage.py seed`, que carrega dados sintéticos (só no ambiente local) |
| `core/templates/core/swagger.html` | Página do Swagger UI servida em `/api/docs/` |
| `init-scripts/01-schema.sql` | Estrutura completa do banco para uma instalação nova |
| `fiado-control/docker-compose.yml` | Serviços `frontend`, `backend` e `db`. O `backend` roda `migrate`, `seed` e `runserver` |

### 3.2 Módulos de `core/`

| Módulo | Responsabilidade | Rotas |
|---|---|---|
| `views.py` | Helpers compartilhados (`_json`, `_erro`, `_ler_json`, `_buscar_cliente`, `_somar_meses`), cadastro e edição de clientes, vendas, pagamentos e login | `/clientes`, `/clientes/{id}`, `/clientes/{id}/saldo`, `/parcelas`, `/historico`, `/vendas`, `/pagamentos`, `/dashboard`, `/login/` |
| `middleware.py` | Autenticação JWT (`request.usuario`) e exigência de login em todas as rotas | — |
| `models.py` | Models `managed = False`. `Usuario.perfil` converte o perfil do banco (`ADMIN`/`COMUM`) em `gerente`/`funcionario` | — |
| `validacoes.py` | Validações sem acesso ao banco: CPF, telefone, datas ISO, campos obrigatórios | — |
| `financeiro.py` | Cálculo único de parcelas: principal, juros, multa, valor atualizado e status (`consultar_parcelas`), além de `validar_valor` e `identificador` | — |
| `credito.py` | Limite e bloqueio de crédito (RF06), `_acesso` (permissão usada por quase todas as rotas novas) e `_auditar` (auditoria de crédito) | `/clientes/{id}/limite`, `/clientes/{id}/credito/bloqueio` |
| `excecoes.py` | Exceções de crédito (RF07): lista, aprovação e negação | `/excecoes`, `/excecoes/{id}/aprovar`, `/excecoes/{id}/negar` |
| `codigo_gerente.py` | Código de 6 dígitos do gerente (só o hash fica salvo; bloqueio após 5 erros) e emissão da autorização temporária | `/configuracoes/codigo-gerente`, `/autorizacoes/gerente` |
| `autorizacao_gerente.py` | Token de 120 s enviado em `X-Autorizacao-Gerente`, assinado com uma chave derivada (não serve como login) | — |
| `configuracoes.py` | Configuração de cobrança e do sistema (RF10), políticas fixas e `auditar` (auditoria financeira) | `/configuracoes`, `/configuracoes/cobranca` |
| `descontos.py` | Desconto em parcela (RF10/RN03/RN04) | `/pagamentos/{id_parcela}/desconto` |
| `operacoes_financeiras.py` | Cancelamento de venda (RF13) e estorno de pagamento (RF14) | `/vendas/{id}/cancelar`, `/pagamentos/{id}/estornar` |
| `comprovantes.py` | Comprovantes de venda e de pagamento | `/vendas/{id}/comprovante`, `/pagamentos/{id}/comprovante` |
| `comprovantes_fisicos.py` e `armazenamento.py` | Via em papel da venda (foto ou PDF), guardada no Supabase Storage | `/comprovantes-fisicos`, `/comprovantes-fisicos/{id}/arquivo` |
| `relatorios.py` | Dashboard financeiro (RF09) e relatórios com exportação (RF12) | `/dashboard`, `/relatorios/{tipo}`, `/relatorios/{tipo}/exportar` |
| `usuarios.py` | Gestão de usuários e perfis (RF08) | `/usuarios`, `/usuarios/{id}` |
| `produtos.py` | Catálogo de produtos usado na venda | `/produtos`, `/produtos/{id}` |
| `auditoria.py` | Consulta unificada das auditorias (RF11) | `/auditoria` |
| `openapi.py` | Contrato OpenAPI 3.0 da API (versão 1.0.0) | — |
| `documentacao.py` | Serve o contrato e o Swagger | `/openapi.json`, `/docs/` |
| `tests.py` e `test_*.py` | Testes automatizados (cada `test_*.py` cobre o módulo de mesmo tema) | — |

Arquivos legados, que nenhuma rota usa:

- `login.py`: versão antiga do login, sem JWT. O login em uso é `views.login_usuario`.
- `dados_fixos.py`: dados fixos da Sprint 2.
- `seed_usuarios.py`: só é usado por `test_integracao_jwt.py`. O seed oficial é `python manage.py seed`.

## 4. Autenticação e perfis

1. **Login.** `POST /api/login/` (`views.login_usuario`) confere e-mail e senha (hash do Django) e devolve um JWT válido por **24 horas**, com `id_usuario`, `email` e `perfil`.
2. **Envio.** O frontend guarda o token no `sessionStorage` e o envia em `Authorization: Bearer <token>`.
3. **Identificação.** `JWTAuthenticationMiddleware` coloca o usuário em `request.usuario`.
4. **Autorização.** `credito._acesso(request, escrita=False, aceita_autorizacao=False)`:
   - sem usuário: **401** `nao_autenticado`;
   - perfil fora de `gerente`/`funcionario`: **403** `acesso_negado`;
   - `escrita=True` e o usuário não é gerente: **403**, a menos que `aceita_autorizacao=True` **e** o pedido traga um `X-Autorizacao-Gerente` válido emitido para esse mesmo usuário.
   - O perfil e o status ativo são **relidos do banco** a cada chamada. Desativar um usuário ou mudar o perfil dele vale na hora, mesmo que o token ainda não tenha expirado.

| Perfil no banco | Perfil na API | Pode |
|---|---|---|
| `ADMIN` | `gerente` | Tudo, inclusive limite, bloqueio, exceções, cancelamento, estorno, usuários, configurações, relatórios e auditoria |
| `COMUM` | `funcionario` | Consultas, vendas e pagamentos. As operações restritas só com o código do gerente |

**Código do gerente.** Um funcionário que precisa de uma operação restrita pede ao gerente que digite o código de 6 dígitos. O frontend chama `POST /api/autorizacoes/gerente` e recebe um token de 120 s, que envia em `X-Autorizacao-Gerente` na operação seguinte.

Toda rota de `/api/` exige login: o `ExigirAutenticacaoMiddleware` devolve **401** `nao_autenticado` quando não há token válido, antes de chegar na view. Só `POST /api/login/`, `/api/docs/` e `/api/openapi.json` são públicos (lista `ROTAS_PUBLICAS` em `core/middleware.py`). Uma rota nova já nasce protegida; o perfil continua sendo conferido em cada rota por `_acesso`.

## 5. Auditoria

Toda alteração sensível grava um registro **na mesma transação** da alteração: se a gravação da auditoria falhar, a alteração também é desfeita.

| Tabela | Função que grava | Operações |
|---|---|---|
| `auditoria_credito` | `credito._auditar` | Alteração de limite e bloqueio de crédito |
| `auditoria_financeira` | `configuracoes.auditar` | Configurações, desconto, cancelamento, estorno, usuários, código do gerente, uso da autorização e decisão de exceção (`excecao_aprovada`/`excecao_negada`) |

Cada registro guarda quem fez (`id_usuario`), a operação, o recurso afetado, os valores antes e depois (JSON) e o motivo. O código do gerente nunca entra na auditoria. `GET /api/auditoria` (só gerente) junta as duas tabelas, da mais recente para a mais antiga.

## 6. Onde olhar primeiro

| Quero... | Comece por |
|---|---|
| Entender uma rota | `core/urls.py` → função indicada → teste correspondente |
| Ver o contrato de uma rota | `/api/docs/` ou `core/openapi.py` |
| Rodar os testes | [Testes do backend](testes-backend.md) |
| Criar uma rota | [Adicionar uma rota](adicionar-rota.md) |
| Mudar uma regra de negócio | [Regras de negócio no código](regras-no-codigo.md) |
| Ver tabelas e migrações | [Banco de dados](banco-de-dados.md) |
| Rodar o sistema do zero | [01 — Instalação do zero](01-instalacao.md) |
