# Fiado Control

## Sobre o sistema

O Fiado Control é um sistema desenvolvido para auxiliar estabelecimentos comerciais no gerenciamento de vendas a prazo, oferecendo recursos para controle de clientes, produtos, limites de crédito, vendas, parcelas e pagamentos.

O sistema busca substituir os registros manuais de vendas a prazo, proporcionando maior organização, segurança e controle das informações financeiras.

## Principais funcionalidades

- Cadastro e gerenciamento de clientes.
- Cadastro e gerenciamento de produtos.
- Registro de vendas à vista e a prazo.
- Controle de limites de crédito.
- Gerenciamento de parcelas e pagamentos.
- Aprovação de exceções de crédito pelo gerente.
- Emissão de comprovantes.
- Gerenciamento de usuários e perfis de acesso.
- Consulta de relatórios financeiros.
- Auditoria de operações.

## Tecnologias utilizadas

| Tecnologia | Versão ou imagem | Finalidade |
|---|---|---|
| HTML | HTML5 | Estrutura das páginas |
| CSS | CSS3 | Estilização da interface |
| JavaScript | Não fixada | Interatividade e integração com a API |
| Python | 3.14-slim | Desenvolvimento do backend |
| Django | 6.1.1 | API e regras de negócio |
| PostgreSQL | 15 | Banco de dados |
| Nginx | nginx:alpine | Servidor web e proxy reverso |
| psycopg2-binary | 2.9.13 | Conexão com o PostgreSQL |
| django-cors-headers | Não fixada | Configuração de CORS |
| PyJWT | 2.10.1 | Manipulação de tokens JWT |
| Docker | — | Containerização dos serviços |
| Docker Compose | 2.24.0 ou superior | Orquestração dos containers |
| Git e GitHub | — | Controle de versão e colaboração |

As versões das dependências do backend estão definidas
no arquivo requirements.txt.

As imagens utilizadas pelos serviços estão definidas
nos Dockerfiles e no docker-compose.yml.

## Estrutura do repositório

```text
pi2-2026-2-equipe-5/
│
├── README.md
│
├── docs/
│   ├── api/
│   └── kt/
│
├── init-scripts/
│   ├── 01-schema.sql
│   └── 02-seed.sql
│
├── tests/
│
└── fiado-control/
    ├── .env.example
    ├── docker-compose.yml
    │
    ├── front_end/
    │   ├── README.md
    │   ├── Dockerfile
    │   ├── .dockerignore
    │   ├── nginx.conf
    │   ├── index.html
    │   ├── css/
    │   └── js/
    │
    └── back_end/
        ├── README.md
        ├── Dockerfile
        ├── .dockerignore
        ├── requirements.txt
        ├── manage.py
        ├── config/
        └── core/
```

### Organização das pastas

- `docs/`: documentação técnica e funcional do sistema.
- `docs/api/`: documentação das funcionalidades da API.
- `docs/kt/`: documentação de transferência de conhecimento.
- `init-scripts/`: scripts de inicialização do banco de dados.
- `tests/`: arquivos relacionados aos testes do sistema.
- `front_end/`: interface da aplicação.
- `back_end/`: API, regras de negócio e acesso ao banco de dados.

## Arquitetura do sistema

O sistema utiliza uma arquitetura monorepo, com serviços independentes executados em containers Docker.

```text
              USUÁRIO
                 │
                 ▼
        ┌─────────────────┐
        │    FRONTEND     │
        │ HTML / CSS / JS │
        │      Nginx      │
        │       :80       │
        └────────┬────────┘
                 │ /api
                 ▼
        ┌─────────────────┐
        │     BACKEND     │
        │ Python / Django │
        │      :8000      │
        └────────┬────────┘
                 │
                 ▼
        ┌─────────────────┐
        │ BANCO DE DADOS  │
        │   PostgreSQL    │
        │      :5432      │
        └─────────────────┘
```

O Docker Compose é responsável pela construção, inicialização e comunicação entre os serviços.

O Nginx disponibiliza a interface e encaminha as requisições da API para o backend.

O Django processa as requisições, aplica as regras de negócio e realiza a comunicação com o PostgreSQL.

## Pré-requisitos

Para executar o sistema localmente, é necessário possuir:

- Git.
- Docker.
- Docker Compose.
- Conexão com a internet para obtenção das imagens e dependências.

Não é necessário instalar Python, Django ou PostgreSQL diretamente no computador para executar o ambiente Docker.

## Executar o projeto

### 1. Clonar o repositório

```bash
git clone https://github.com/brunadum/pi2-2026-2-equipe-5.git
```

### 2. Acessar a pasta da aplicação

```bash
cd pi2-2026-2-equipe-5/fiado-control
```

### 3. Configurar as variáveis de ambiente

No Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

No Linux ou macOS:

```bash
cp .env.example .env
```

Configure as variáveis do arquivo `.env` de acordo com o ambiente utilizado.

Não publique senhas, tokens ou chaves secretas no repositório.

### 4. Construir e iniciar os containers

```bash
docker compose up --build -d
```

### 5. Verificar os serviços

```bash
docker compose ps
```

### 6. Consultar os logs

```bash
docker compose logs -f
```

### 7. Encerrar a execução

```bash
docker compose down
```

Esse comando encerra os containers sem remover os volumes de dados por padrão.

## Serviços e portas

| Serviço | Porta interna | Porta externa padrão |
|---|---:|---:|
| Frontend | 80 | 80 |
| Backend | 8000 | 8001 |
| PostgreSQL | 5432 | 5433 |

As portas externas podem ser alteradas pelas variáveis de ambiente.

## Acesso ao sistema

Frontend:

http://localhost

Backend:

http://localhost:8001

Os endereços dependem das portas configuradas no arquivo `.env`.

## Banco de dados

O sistema utiliza PostgreSQL para armazenamento persistente das informações.

Os scripts presentes em `init-scripts/` são utilizados na inicialização de um banco de dados novo.

As migrações do Django são responsáveis pela evolução da estrutura do banco de dados, incluindo ambientes que já possuem informações armazenadas.

Os dados são mantidos em volumes Docker.

## Comunicação entre os serviços

A comunicação interna ocorre por meio da rede criada pelo Docker Compose.

O Nginx encaminha as requisições da API para o serviço `backend`, enquanto o backend acessa o PostgreSQL pelo serviço `db`.

A comunicação entre containers utiliza os nomes dos serviços, em vez de `localhost`.

## Controle de versão

O projeto utiliza Git e GitHub para gerenciamento do código-fonte.

A tag `v1.0` identifica a primeira versão preparada para entrega e validação do sistema.

As melhorias posteriores são integradas à branch principal por meio de Pull Requests.

## Transferência de conhecimento (KT)

A documentação de transferência de conhecimento tem como objetivo facilitar a instalação, operação e manutenção do sistema por novos desenvolvedores e responsáveis técnicos.

| Documento | Descrição |
|---|---|
| [Índice do KT](docs/kt/README.md) | Organização da documentação |
| [Instalação do zero](docs/kt/01-instalacao.md) | Preparação e execução do ambiente |
| [Variáveis de ambiente](docs/kt/02-variaveis-ambiente.md) | Configurações e finalidade das variáveis |
| [Integração contínua](docs/kt/03-ci.md) | Verificações e testes automatizados |
| [Logs](docs/kt/04-logs.md) | Monitoramento e diagnóstico de erros |
| [Usuários e perfis](docs/kt/05-usuarios-perfis.md) | Gerenciamento de usuários e permissões |
| [Senhas e chaves](docs/kt/06-senhas-chaves.md) | Gerenciamento seguro de credenciais |

## Documentação complementar

- [Guia de execução com Docker](docs/execucao-docker-empresa.md).
- [Configurações e relatórios da Sprint 5](docs/api/sprint5-backend2.md).
- [Documentação da API](docs/api/).
- [Documento de visão](Fiado%20Control.pdf).
- [Documento de requisitos](FiadoControl_REQ.pdf).
- [Matriz de rastreabilidade](MatrizRastreabilidade.pdf).
- [Ata de validação](Ata%20de%20valida%C3%A7%C3%A3o.pdf).

## Segurança

- Não versionar arquivos `.env` com credenciais reais.
- Não compartilhar senhas, tokens ou chaves privadas.
- Utilizar dados fictícios nos testes e nas evidências.
- Restringir as permissões conforme o perfil de acesso.
- Realizar backups antes de alterações no banco de dados.

## Desenvolvimento

Projeto desenvolvido pela Equipe 5 da disciplina de Projeto Integrador, da Universidade Federal do Ceará (UFC), Campus de Crateús.
