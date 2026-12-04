# 02 — Variáveis de ambiente

## Objetivo

Apresentar as configurações utilizadas pelo Fiado Control, explicando a finalidade das variáveis de ambiente e orientando sua utilização nos ambientes de desenvolvimento, testes e produção.

## 1. O que são variáveis de ambiente?

Variáveis de ambiente permitem configurar o comportamento da aplicação sem modificar diretamente o código-fonte.

São utilizadas para definir configurações como:

- Conexão com o banco de dados.
- Portas dos serviços.
- Endereços permitidos.
- Identificação do ambiente Docker.
- Senhas e chaves de segurança.

## 2. Arquivos de configuração

Os arquivos de configuração estão localizados na pasta `fiado-control/`.

```text
fiado-control/
├── .env.example
├── .env
├── docker-compose.yml
├── back_end/
└── front_end/
```

### .env.example

Arquivo de referência contendo as variáveis necessárias para configurar o sistema.

Pode ser disponibilizado no repositório, desde que não contenha credenciais reais.

### .env

Arquivo que contém os valores utilizados no ambiente de execução.

Não deve ser publicado no GitHub quando contiver informações sensíveis.

## 3. Criação do arquivo .env

No Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

No Linux ou macOS:

```bash
cp .env.example .env
```

Após criar o arquivo, configure os valores de acordo com o ambiente.

## 4. Variáveis de configuração do Docker

| Variável | Valor padrão conhecido | Finalidade |
|---|---|---|
| FRONTEND_PORT | 80 | Define a porta externa do frontend. |
| BACKEND_PORT | 8001 | Define a porta externa do backend. |
| DB_EXTERNAL_PORT | 5433 | Define a porta externa do PostgreSQL. |
| COMPOSE_PROJECT_NAME | fiado-control | Identifica o projeto no Docker Compose. |

Os valores devem ser conferidos no arquivo `.env.example` da versão utilizada.

## 5. Configurações do Django

### ALLOWED_HOSTS

Define os nomes de hosts e endereços aceitos pelo Django.

Exemplo para desenvolvimento:

```env
ALLOWED_HOSTS=localhost,127.0.0.1,backend,web
```

Em produção, devem ser utilizados apenas os endereços autorizados.

### Configurações de segurança

O Django também necessita de configurações relacionadas à chave secreta, ao modo de depuração e à conexão com o banco de dados.

As variáveis efetivamente utilizadas devem ser identificadas no arquivo de configurações do backend e no `.env.example`.

Em produção:

- O modo de depuração deve permanecer desativado.
- A chave secreta deve ser exclusiva do ambiente.
- As credenciais devem ser armazenadas de forma segura.

## 6. Configurações do banco de dados

A conexão com o PostgreSQL depende das seguintes informações:

| Configuração | Finalidade |
|---|---|
| Nome do banco | Identifica o banco utilizado pela aplicação. |
| Usuário | Identifica a conta utilizada na conexão. |
| Senha | Autentica o usuário do banco de dados. |
| Host | Identifica o servidor do banco de dados. |
| Porta | Define a porta utilizada na conexão. |

Na rede interna do Docker, o serviço PostgreSQL é identificado pelo nome `db` e utiliza a porta interna `5432`.

Os nomes exatos das variáveis devem corresponder às configurações do Docker Compose e do Django.

## 7. Portas internas e externas

```text
Computador                 Rede Docker

localhost:80     ------>   frontend:80

localhost:8001   ------>   backend:8000

localhost:5433   ------>   db:5432
```

A porta externa permite acessar um serviço a partir do computador.

A porta interna permite a comunicação entre os containers.

## 8. Alteração das portas

Caso uma porta esteja ocupada, é possível alterar a configuração no arquivo `.env`.

Exemplo para um ambiente isolado de testes:

```env
FRONTEND_PORT=8085
BACKEND_PORT=8005
DB_EXTERNAL_PORT=5435
COMPOSE_PROJECT_NAME=fiado-control-teste
```

Nesse exemplo, o frontend estará disponível em:

http://localhost:8085

O backend estará disponível em:

http://localhost:8005

## 9. Aplicação das alterações

Após modificar o arquivo `.env`, valide a configuração:

```bash
docker compose config --quiet
```

Em seguida, execute:

```bash
docker compose up -d --force-recreate
```

Verifique o funcionamento dos serviços:

```bash
docker compose ps
```

Não é necessário remover os volumes do banco de dados para aplicar alterações nas portas.

A alteração das credenciais de um banco existente exige procedimentos adicionais. Modificar apenas o arquivo `.env` pode não ser suficiente.

## 10. Segurança

- Não compartilhar arquivos `.env` contendo credenciais reais.
- Não utilizar senhas de desenvolvimento em produção.
- Não publicar chaves secretas no GitHub.
- Utilizar credenciais diferentes para cada ambiente.
- Restringir o acesso ao banco de dados.
- Evitar a exposição de credenciais em logs e evidências.
- Realizar backups antes de alterações críticas.

## 11. Problemas frequentes

| Problema | Possível causa |
|---|---|
| Frontend indisponível | Porta externa incorreta ou ocupada. |
| Backend indisponível | Configuração inválida ou falha na inicialização. |
| Erro de conexão com o banco | Host, usuário, senha ou porta incorretos. |
| Erro DisallowedHost | Endereço não autorizado pelo Django. |
| Configuração não aplicada | Containers não recriados após a alteração. |

## Navegação

- [Voltar ao índice do KT](README.md)
- [Anterior: Instalação do zero](01-instalacao.md)
- [Próximo: Integração contínua](03-ci.md)
