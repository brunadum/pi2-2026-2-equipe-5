
# Fiado Control

## Sobre o sistema

O Fiado Control é um sistema desenvolvido para auxiliar estabelecimentos comerciais no gerenciamento de vendas a prazo, clientes, limites de crédito e pagamentos.

## Principais funcionalidades

- Cadastro de clientes e produtos.
- Registro de vendas à vista e a prazo.
- Controle de limites de crédito.
- Gerenciamento de parcelas e pagamentos.
- Emissão de comprovantes.
- Gerenciamento de usuários e permissões.
- Consulta de relatórios financeiros.
- Auditoria de operações.

## Tecnologias utilizadas

| Tecnologia | Finalidade |
|---|---|
| HTML, CSS e JavaScript | Frontend |
| Python 3.14 | Linguagem do backend |
| Django 6.1.1 | Backend e API |
| PostgreSQL 15 | Banco de dados |
| Nginx | Servidor web |
| Docker e Docker Compose | Execução do sistema |
| Git e GitHub | Controle de versão |

## Como instalar o sistema

### 1. Pré-requisitos

Antes de iniciar, certifique-se de possuir:

- Git instalado.
- Docker instalado e em execução.
- Docker Compose.
- Conexão com a internet.

Não é necessário instalar Python, Django ou PostgreSQL separadamente.

### 2. Clonar o repositório

Abra o terminal e execute:

```bash
git clone https://github.com/brunadum/pi2-2026-2-equipe-5.git
```

### 3. Acessar a pasta do sistema

```bash
cd pi2-2026-2-equipe-5/fiado-control
```

### 4. Configurar o ambiente

Crie o arquivo `.env` utilizando o arquivo `.env.example`.

**Windows (PowerShell):**

```powershell
Copy-Item .env.example .env
```

**Linux ou macOS:**

```bash
cp .env.example .env
```

Configure as variáveis de ambiente conforme necessário.

Para mais informações, consulte a documentação de variáveis de ambiente.

### 5. Iniciar o sistema

Certifique-se de que o Docker esteja em execução e utilize:

```bash
docker compose up -d --build
```

O Docker será responsável pela preparação e inicialização do frontend, backend e banco de dados.

### 6. Verificar se o sistema está funcionando

```bash
docker compose ps
```

Verifique se os três serviços estão em execução:

- frontend
- backend
- db

### 7. Acessar o sistema

Abra o navegador e acesse:

http://localhost

Caso a porta do frontend tenha sido alterada no arquivo `.env`, utilize a porta configurada.

## Comandos úteis

| Comando | Finalidade |
|---|---|
| `docker compose up -d --build` | Construir e iniciar o sistema |
| `docker compose ps` | Verificar os containers |
| `docker compose logs -f` | Consultar os logs |
| `docker compose restart` | Reiniciar o sistema |
| `docker compose down` | Encerrar o sistema |

O comando `docker compose down` não remove os dados armazenados nos volumes por padrão.

## Portas padrão

| Serviço | Endereço ou porta externa |
|---|---|
| Frontend | http://localhost |
| Backend | http://localhost:8001 |
| PostgreSQL | 5433 |

As portas podem ser alteradas no arquivo `.env`.

## Solução de problemas

### O sistema não inicia

Verifique se o Docker está em execução.

### O endereço não abre no navegador

Verifique se os containers estão funcionando:

```bash
docker compose ps
```

### O sistema apresenta algum erro

Consulte os logs:

```bash
docker compose logs -f
```

### Uma porta está sendo utilizada por outro programa

Altere a porta correspondente no arquivo `.env` e reinicie o ambiente.

## Documentação técnica (KT)

Para instalação, configuração e manutenção do sistema, consulte:

| Documento | Descrição |
|---|---|
| [Índice do KT](docs/kt/README.md) | Documentação geral |
| [Instalação do zero](docs/kt/01-instalacao.md) | Instalação detalhada |
| [Variáveis de ambiente](docs/kt/02-variaveis-ambiente.md) | Configurações do sistema |
| [Integração contínua](docs/kt/03-ci.md) | Testes automatizados |
| [Logs](docs/kt/04-logs.md) | Identificação de erros |
| [Usuários e perfis](docs/kt/05-usuarios-perfis.md) | Gerenciamento de acesso |
| [Senhas e chaves](docs/kt/06-senhas-chaves.md) | Gerenciamento de credenciais |

## Segurança

- Não compartilhar senhas, tokens ou chaves secretas.
- Não publicar o arquivo `.env` com credenciais reais.
- Realizar backups regularmente.
- Utilizar dados fictícios nos ambientes de teste.

## Versão

v1.0 — Primeira versão de entrega do Fiado Control.

## Desenvolvimento

Projeto desenvolvido pela Equipe 5 da disciplina de Projeto Integrador da Universidade Federal do Ceará (UFC), Campus de Crateús.
