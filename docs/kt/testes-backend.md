# KT — Como rodar os testes do backend

Este guia permite rodar os testes automatizados do backend a partir de um clone novo do repositório, sem ajuda da equipe. Os comandos foram executados do zero, num clone limpo, no Windows com PowerShell e Docker Desktop. Todos os dados dos testes são sintéticos.

Os testes do backend (Django) ficam em `fiado-control/back_end/core/`. Os testes manuais e de interface são do QA e não fazem parte deste guia.

## 1. Como os testes funcionam

- Os testes precisam de um **PostgreSQL de verdade**. Eles não usam banco em memória.
- O Django cria um banco separado chamado `test_<DB_NAME>` (por padrão, `test_fiadocontrol`), roda os testes nele e o apaga no fim. **Os dados do banco de desenvolvimento não são tocados.**
- O usuário do banco precisa de permissão para criar bancos. O usuário `admin` do Docker já tem.
- A suíte completa tem **255 testes** e leva cerca de **1 minuto e meio**.

## 2. Pré-requisitos

| Ferramenta | Versão | Para quê |
|---|---|---|
| Git | qualquer | Clonar o repositório |
| Docker Desktop (com Docker Compose) | qualquer recente | Subir o PostgreSQL |
| Python | 3.12 ou mais novo (a imagem Docker usa 3.14; a suíte foi verificada na 3.13) | Rodar o Django |

Confira:

```powershell
git --version
docker --version
python --version
```

O Docker Desktop precisa estar **aberto e em execução**. Confira com `docker info`: se aparecer erro de conexão com a API, abra o Docker Desktop e espere ele iniciar.

## 3. Passo a passo (clone novo)

### 3.1 Clonar

```powershell
git clone https://github.com/brunadum/pi2-2026-2-equipe-5.git
cd pi2-2026-2-equipe-5\fiado-control
```

### 3.2 Criar o arquivo `.env`

```powershell
Copy-Item .env.example .env
```

O `.env` guarda a senha do banco. Ele não vai para o Git. Para os testes, o conteúdo do `.env.example` já serve. As variáveis usadas aqui são:

| Variável | Valor do exemplo | Significado |
|---|---|---|
| `DB_NAME` | `fiadocontrol` | Nome do banco (o de teste será `test_fiadocontrol`) |
| `DB_USER` | `admin` | Usuário do banco |
| `DB_PASSWORD` | `senha-de-exemplo-altere-antes-de-usar` | Senha do banco |
| `DB_EXTERNAL_PORT` | `5433` | Porta do computador que dá acesso ao banco no Docker |

Se a porta 5433 já estiver ocupada, troque `DB_EXTERNAL_PORT` no `.env` (por exemplo, para `5434`) e use essa porta no passo 3.5.

### 3.3 Subir somente o banco

```powershell
docker compose up -d db
```

Espere o estado ficar `healthy`:

```powershell
docker compose ps
```

Resultado esperado: o serviço `db` com `Up ... (healthy)`.

### 3.4 Preparar o Python

```powershell
cd back_end
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-test.txt
```

Resultado esperado: a instalação termina sem erro. Os pacotes principais são Django 6.1.1, psycopg2-binary, django-cors-headers, PyJWT, openapi-spec-validator e openapi-schema-validator.

### 3.5 Informar o banco aos testes

As variáveis valem só para a janela atual do PowerShell. Use os mesmos valores do `.env`:

```powershell
$env:DB_HOST='127.0.0.1'
$env:DB_PORT='5433'
$env:DB_NAME='fiadocontrol'
$env:DB_USER='admin'
$env:DB_PASSWORD='senha-de-exemplo-altere-antes-de-usar'
```

Atenção: `DB_HOST` e `DB_PORT` precisam apontar para o banco **do Docker** (`127.0.0.1` e a `DB_EXTERNAL_PORT`). O `.env` usa `DB_HOST=db` e `DB_PORT=5432` porque lá o banco é visto de dentro da rede do Docker; fora do Docker, esses valores não funcionam.

Nunca coloque o endereço do banco de produção (Supabase) nessas variáveis.

### 3.6 Rodar a suíte completa

```powershell
.\.venv\Scripts\python.exe manage.py test core --noinput
```

Resultado esperado, depois de cerca de 90 segundos:

```text
Ran 255 tests in 95.000s

OK
Destroying test database for alias 'default'...
Found 255 test(s).
System check identified no issues (0 silenced).
```

O `--noinput` evita a pergunta de confirmação caso um banco de teste antigo tenha ficado para trás. Se aparecer `FAILED`, veja a seção 6.

## 4. Rodar só uma parte

```powershell
# um arquivo de testes
.\.venv\Scripts\python.exe manage.py test core.test_excecoes --noinput

# uma classe
.\.venv\Scripts\python.exe manage.py test core.test_excecoes.ExcecoesTests --noinput

# um único teste
.\.venv\Scripts\python.exe manage.py test core.test_excecoes.ExcecoesTests.test_decisao_unica --noinput
```

Resultado esperado do arquivo `test_excecoes`: `Ran 10 tests` e `OK`. Para saber qual teste protege cada regra, veja [Regras de negócio no código](regras-no-codigo.md).

Para ver o nome de cada teste enquanto roda, acrescente `-v 2`.

## 5. Onde ficam os testes

| Arquivo (em `core/`) | O que cobre |
|---|---|
| `tests.py` | Clientes, vendas, pagamentos, dashboard, regras RN01 a RN03 e validações de entrada. Também prepara o banco de teste usado por vários outros arquivos |
| `test_credito.py` | Limite e bloqueio de crédito, auditoria e contrato das respostas |
| `test_excecoes.py` | Exceções de crédito (RF07) |
| `test_comprovantes_fisicos.py` | Comprovante físico (foto/PDF da venda), com o Supabase Storage trocado por um armazenamento falso |
| `test_codigo_gerente_auditoria.py` | Código do gerente e consulta da auditoria |
| `test_cancelamento_estorno.py` | Cancelamento de venda e estorno de pagamento |
| `test_configuracoes_tela.py`, `test_financeiro_sprint5.py` | Configurações de cobrança, juros e multa, descontos, relatórios e catálogo |
| `test_autenticacao_rotas.py` | Nenhuma rota responde sem login (exceto login e documentação) |
| `test_usuarios.py`, `test_integracao_jwt.py`, `test_migracao_perfis.py`, `test_dashboard_permissoes.py` | Login, JWT, usuários, perfis e permissões |
| `test_cliente_reativacao.py`, `test_clientes_historico.py` | Recadastro de cliente excluído, edição e histórico |
| `test_documentacao.py`, `test_contrato_v1.py` | Swagger/OpenAPI: todas as rotas documentadas e respostas reais conferidas contra o contrato |

## 6. Erros comuns

| O que aparece | Causa | O que fazer |
|---|---|---|
| `connection to server at "127.0.0.1", port 5433 failed: Connection refused` | O banco não está rodando, ou a porta está errada | Rode `docker compose ps` em `fiado-control`. Se o `db` não estiver `healthy`, rode `docker compose up -d db`. Confira se `DB_PORT` é igual à `DB_EXTERNAL_PORT` |
| `FATAL: password authentication failed for user "admin"` | `DB_PASSWORD` diferente da senha com que o banco foi criado | Use a senha do `.env`. Se você trocou a senha depois de criar o banco, apague o volume com `docker compose down -v` (isso apaga os dados locais) e suba de novo |
| `failed to connect to the docker API ... dockerDesktopLinuxEngine` | O Docker Desktop não está aberto | Abra o Docker Desktop, espere iniciar e tente de novo |
| `ModuleNotFoundError: No module named 'corsheaders'` (ou outro módulo) | As dependências não estão instaladas, ou o Python usado não é o do `.venv` | Rode o passo 3.4 e execute sempre com `.\.venv\Scripts\python.exe` |
| `port is already allocated` ao subir o banco | Outro programa usa a porta 5433 | Troque `DB_EXTERNAL_PORT` no `.env`, rode o `docker compose up -d db` de novo e use a nova porta no passo 3.5 |
| `database "test_fiadocontrol" already exists` com pergunta no terminal | Uma execução anterior foi interrompida | Rode com `--noinput`, que apaga o banco de teste antigo |
| `permission denied to create database` | O usuário do banco não pode criar bancos | Use o usuário `admin` do Docker |
| Testes falhando só depois de você ter mexido no código | Regressão | Rode o arquivo do módulo alterado (seção 4), leia a mensagem do primeiro `FAIL` ou `ERROR` e confira a regra em [Regras de negócio no código](regras-no-codigo.md) |

## 7. Ao terminar

Para parar o banco, mantendo os dados:

```powershell
cd ..
docker compose stop db
```

Para apagar também os dados locais do banco (volume):

```powershell
docker compose down -v
```

## 8. Depois de alterar o código

1. Rode o arquivo de testes do módulo que você mudou.
2. Rode a suíte completa (passo 3.6) e confirme `OK`.
3. Se a resposta de alguma rota mudou, atualize o contrato em `core/openapi.py` e o teste `test_documentacao.py`. O teste `test_toda_rota_da_api_esta_documentada` falha quando existe rota sem documentação.
