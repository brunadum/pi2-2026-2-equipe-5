# 02 — Variáveis de ambiente

## Objetivo

Documentar todas as variáveis de ambiente utilizadas na configuração do Fiado Control, facilitando a instalação, operação e manutenção do sistema.

## 1. Arquivos de configuração

- `.env.example`: modelo de configuração disponibilizado no repositório.
- `.env`: arquivo contendo as configurações utilizadas durante a execução.
- `docker-compose.yml`: arquivo responsável pela configuração e orquestração dos containers.

Esses arquivos estão localizados no diretório `fiado-control/`.

## 2. Configuração do Django

| Variável | Valor de exemplo | Finalidade |
|---|---|---|
| SECRET_KEY | Chave de exemplo | Chave secreta utilizada pelos mecanismos de segurança e assinatura do Django. |
| DEBUG | True | Habilita informações detalhadas de depuração durante o desenvolvimento. |
| ALLOWED_HOSTS | localhost,127.0.0.1,backend,web | Define os hosts autorizados a acessar a aplicação Django. |

### Recomendações

- Substituir SECRET_KEY por uma chave segura e exclusiva.
- Utilizar DEBUG=False em produção.
- Configurar ALLOWED_HOSTS com os endereços autorizados no ambiente de implantação.

## 3. Configuração do banco de dados

| Variável | Valor de exemplo | Finalidade |
|---|---|---|
| DB_ENGINE | django.db.backends.postgresql | Define o mecanismo de banco de dados utilizado pelo Django. |
| DB_NAME | fiadocontrol | Define o nome do banco de dados. |
| DB_USER | admin | Define o usuário utilizado na conexão com o PostgreSQL. |
| DB_PASSWORD | Senha de exemplo | Define a senha de autenticação no banco de dados. |
| DB_HOST | db | Identifica o serviço do PostgreSQL na rede Docker. |
| DB_PORT | 5432 | Define a porta utilizada pelo backend para acessar o banco de dados. |

A variável DB_HOST utiliza o nome do serviço definido no Docker Compose.

A porta DB_PORT corresponde à porta interna do PostgreSQL, não à porta externa disponibilizada no computador.

## 4. Identificação do projeto Docker

| Variável | Valor padrão | Finalidade |
|---|---|---|
| COMPOSE_PROJECT_NAME | fiado-control | Identifica o projeto Docker Compose e auxilia na organização dos containers, redes e volumes. |

Essa variável permite identificar ambientes distintos, como desenvolvimento e testes.

## 5. Portas externas dos serviços

| Variável | Valor padrão | Finalidade |
|---|---:|---|
| FRONTEND_PORT | 80 | Porta externa utilizada para acessar a interface do sistema. |
| BACKEND_PORT | 8001 | Porta externa utilizada para acessar o backend. |
| DB_EXTERNAL_PORT | 5433 | Porta externa utilizada para acessar o PostgreSQL. |

## 6. Comunicação entre os serviços

```text
Computador                   Container

localhost:80       ------>   frontend:80

localhost:8001     ------>   backend:8000

localhost:5433     ------>   db:5432
```

A comunicação interna entre os containers utiliza os nomes dos serviços e suas respectivas portas internas.

## 7. Modelo de configuração

O arquivo `.env.example` disponibiliza a seguinte configuração:

```env
# Configuração do Django
SECRET_KEY=chave-de-exemplo-altere-antes-de-usar
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,backend,web

# Configuração do banco de dados
DB_ENGINE=django.db.backends.postgresql
DB_NAME=fiadocontrol
DB_USER=admin
DB_PASSWORD=senha-de-exemplo-altere-antes-de-usar
DB_HOST=db
DB_PORT=5432

# Identificação do projeto Docker
COMPOSE_PROJECT_NAME=fiado-control

# Portas externas dos serviços
FRONTEND_PORT=80
BACKEND_PORT=8001
DB_EXTERNAL_PORT=5433
```

Os valores apresentados são exemplos de configuração e não devem ser utilizados como credenciais de produção.

## 8. Criação do arquivo .env

Na pasta fiado-control, execute:

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Linux ou macOS:

```bash
cp .env.example .env
```

Após criar o arquivo, configure os valores conforme as necessidades do ambiente.

## 9. Configuração de um ambiente isolado

Para evitar conflitos de portas com outro ambiente Docker, é possível utilizar:

```env
COMPOSE_PROJECT_NAME=fiado-control-teste
FRONTEND_PORT=8085
BACKEND_PORT=8005
DB_EXTERNAL_PORT=5435
```

As demais variáveis devem permanecer configuradas conforme as necessidades do ambiente.

Antes de utilizar esse procedimento, verificar se os volumes do Docker Compose também estão isolados.

## 10. Aplicação das alterações

Validar a configuração:

```bash
docker compose config --quiet
```

Recriar os containers:

```bash
docker compose up -d --force-recreate
```

Verificar os serviços:

```bash
docker compose ps
```

Consultar os logs:

```bash
docker compose logs --tail=100
```

A alteração de DB_PASSWORD no arquivo .env não modifica automaticamente a senha de um usuário existente no PostgreSQL.

Para realizar essa alteração, consulte o documento de senhas e chaves.

## 11. Segurança

- Não publicar o arquivo .env com credenciais reais.
- Não utilizar as senhas de exemplo em produção.
- Utilizar uma SECRET_KEY exclusiva para cada ambiente.
- Desativar DEBUG em produção.
- Restringir os hosts autorizados.
- Não expor desnecessariamente a porta do PostgreSQL.
- Não compartilhar senhas e chaves em logs ou evidências.
- Realizar backups antes de alterações críticas.

## 12. Variável adicional do Dockerfile

| Variável | Valor padrão | Finalidade |
|---|---|---|
| PORT | 8000 | Define a porta do servidor Django quando utilizado o comando padrão do Dockerfile do backend. |

Essa variável não está presente no arquivo `.env.example`.

Ao utilizar o Docker Compose, o comando padrão do
Dockerfile é substituído pelo comando definido no
`docker-compose.yml`, mantendo a porta interna do
backend em 8000.

Para alterar a porta externa do backend no ambiente
Docker Compose, utilize a variável BACKEND_PORT.  

## Arquivo de referência

- [Modelo de variáveis de ambiente](../../fiado-control/.env.example)

## Navegação

- [Voltar ao índice do KT](README.md)
- [Anterior: Instalação do zero](01-instalacao.md)
- [Próximo: Integração contínua](03-ci.md)
- [Senhas e chaves](06-senhas-chaves.md)
