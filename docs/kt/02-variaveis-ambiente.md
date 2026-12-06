# 02 — Variáveis de ambiente

## Objetivo

Documentar todas as variáveis de ambiente utilizadas na configuração do Fiado Control, facilitando a instalação, operação e manutenção do sistema.

## 1. Arquivos de configuração

- `.env.example`: modelo de configuração disponibilizado no repositório.
- `.env`: arquivo contendo as configurações utilizadas durante a execução.
- `docker-compose.yml`: arquivo responsável pela configuração e orquestração dos containers.
- `back_end/config/settings.py`: arquivo responsável pelas configurações do Django.
- `back_end/Dockerfile`: arquivo responsável pela construção da imagem do backend.

Esses arquivos estão localizados no diretório `fiado-control/` e em seus respectivos subdiretórios.

## 2. Configuração do Django

| Variável | Valor de exemplo | Finalidade |
|---|---|---|
| SECRET_KEY | Chave de exemplo | Chave secreta utilizada pelos mecanismos de segurança e assinatura do Django. |
| DEBUG | True | Habilita informações detalhadas de depuração durante o desenvolvimento. |
| ALLOWED_HOSTS | localhost,127.0.0.1,backend,web | Define os hosts autorizados a acessar a aplicação Django quando o modo de depuração está desativado. |

### Recomendações

- Substituir SECRET_KEY por uma chave segura e exclusiva.
- Utilizar DEBUG=False em produção.
- Configurar ALLOWED_HOSTS com os endereços autorizados no ambiente de implantação.
- Não utilizar os valores padrão de desenvolvimento em produção.

## 3. Configuração do banco de dados

| Variável | Valor de exemplo | Finalidade |
|---|---|---|
| DB_ENGINE | django.db.backends.postgresql | Presente no modelo de configuração, mas não utilizada diretamente pelo settings.py, que define o PostgreSQL de forma fixa. |
| DB_NAME | fiadocontrol | Define o nome do banco de dados. |
| DB_USER | admin | Define o usuário utilizado na conexão com o PostgreSQL. |
| DB_PASSWORD | Senha de exemplo | Define a senha de autenticação no banco de dados. |
| DB_HOST | db | Identifica o serviço do PostgreSQL na rede Docker. |
| DB_PORT | 5432 | Define a porta utilizada pelo backend para acessar o banco de dados. |

A variável DB_HOST utiliza o nome do serviço definido no Docker Compose.

A porta DB_PORT corresponde à porta interna do PostgreSQL no ambiente Docker, não à porta externa disponibilizada no computador.

As variáveis DB_USER, DB_PASSWORD e DB_NAME também são utilizadas pelo Docker Compose para configurar o container do PostgreSQL.

Essas três variáveis são obrigatórias para a inicialização do ambiente Docker conforme a configuração atual.

## 4. Identificação do projeto Docker

| Variável | Valor padrão | Finalidade |
|---|---|---|
| COMPOSE_PROJECT_NAME | fiado-control | Identifica o projeto Docker Compose e auxilia na organização dos containers, redes e volumes. |

Essa variável permite identificar ambientes distintos, como desenvolvimento e testes.

A utilização de nomes diferentes facilita a execução de ambientes isolados no mesmo computador.

## 5. Portas externas dos serviços

| Variável | Valor padrão | Finalidade |
|---|---:|---|
| FRONTEND_PORT | 80 | Porta externa utilizada para acessar a interface do sistema. |
| BACKEND_PORT | 8001 | Porta externa utilizada para acessar o backend. |
| DB_EXTERNAL_PORT | 5433 | Porta externa utilizada para acessar o PostgreSQL. |

As portas externas podem ser alteradas conforme as necessidades do ambiente, sem modificar as portas internas dos serviços.

## 6. Comunicação entre os serviços

```text
Computador                   Container

localhost:80       ------>   frontend:80

localhost:8001     ------>   backend:8000

localhost:5433     ------>   db:5432
```

A comunicação interna entre os containers utiliza os nomes dos serviços e suas respectivas portas internas.

Os serviços utilizam a rede `fiado-control-network`, criada pelo Docker Compose com o driver bridge.

O frontend utiliza o Nginx como servidor web e proxy reverso.

O backend utiliza o serviço `db` para estabelecer a conexão com o PostgreSQL.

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

Na pasta `fiado-control/`, execute:

### Windows PowerShell

```powershell
Copy-Item .env.example .env
```

### Linux ou macOS

```bash
cp .env.example .env
```

Após criar o arquivo, configure os valores conforme as necessidades do ambiente.

O arquivo `.env` deve permanecer no diretório da aplicação, juntamente com o arquivo `docker-compose.yml`.

## 9. Configuração de um ambiente isolado

Para evitar conflitos de portas com outro ambiente Docker, é possível utilizar:

```env
COMPOSE_PROJECT_NAME=fiado-control-teste
FRONTEND_PORT=8085
BACKEND_PORT=8005
DB_EXTERNAL_PORT=5435
```

As demais variáveis devem permanecer configuradas conforme as necessidades do ambiente.

Nesse exemplo, os serviços poderão ser acessados pelos seguintes endereços:

| Serviço | Endereço |
|---|---|
| Frontend | http://localhost:8085 |
| Backend | http://localhost:8005 |
| PostgreSQL | localhost:5435 |

Antes de utilizar esse procedimento, verificar se os volumes do Docker Compose também estão isolados.

Não utilizar credenciais ou bancos de produção durante os testes.

## 10. Aplicação das alterações

Após modificar o arquivo `.env`, valide a configuração:

```bash
docker compose config --quiet
```

Recrie os containers:

```bash
docker compose up -d --force-recreate
```

Verifique os serviços:

```bash
docker compose ps
```

Consulte os logs:

```bash
docker compose logs --tail=100
```

A recriação dos containers não exige a remoção dos volumes existentes.

Entretanto, a alteração de DB_PASSWORD no arquivo `.env` não modifica automaticamente a senha de um usuário existente no PostgreSQL.

Para realizar essa alteração, consulte o documento [Senhas e chaves](06-senhas-chaves.md).

## 11. Segurança

- Não publicar o arquivo `.env` com credenciais reais.
- Não utilizar as senhas de exemplo em produção.
- Utilizar uma SECRET_KEY exclusiva para cada ambiente.
- Desativar DEBUG em produção.
- Restringir os hosts autorizados.
- Restringir as origens permitidas pelo CORS.
- Não expor desnecessariamente a porta do PostgreSQL.
- Não compartilhar senhas e chaves em logs ou evidências.
- Realizar backups antes de alterações críticas.
- Utilizar credenciais diferentes para desenvolvimento, testes e produção.
- Não executar a geração de dados sintéticos em ambientes de produção.

## 12. Variável adicional do Dockerfile

| Variável | Valor padrão | Finalidade |
|---|---|---|
| PORT | 8000 | Define a porta do servidor Django quando utilizado o comando padrão do Dockerfile do backend. |

Essa variável não está presente no arquivo `.env.example`.

O Dockerfile do backend utiliza o seguinte comando de inicialização:

```dockerfile
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py runserver 0.0.0.0:${PORT:-8000}"]
```

Caso a variável PORT não seja definida ou esteja vazia, será utilizado o valor 8000.

Ao utilizar o Docker Compose, o comando padrão do Dockerfile é substituído pelo comando definido no `docker-compose.yml`, mantendo a porta interna do backend em 8000.

O Docker Compose executa automaticamente:

```bash
python manage.py migrate --noinput
python manage.py seed
python manage.py runserver 0.0.0.0:8000
```

Para alterar a porta externa do backend no ambiente Docker Compose, utilize a variável BACKEND_PORT.

O comando seed é destinado à geração de dados de demonstração e não deve ser executado em bancos de produção.

## 13. Comportamento das configurações no Django

As configurações do backend estão implementadas no arquivo:

`fiado-control/back_end/config/settings.py`

### 13.1. SECRET_KEY

A chave secreta é obtida por meio da variável de ambiente SECRET_KEY.

Caso essa variável não seja informada, o sistema utiliza uma chave padrão definida no código-fonte.

Essa configuração é destinada ao desenvolvimento e não deve ser utilizada em produção.

Cada ambiente deve possuir uma chave secreta exclusiva.

### 13.2. DEBUG

O modo de depuração é controlado pela variável DEBUG.

Na implementação atual, o modo de depuração é ativado quando a variável possui exatamente o valor `True`.

Caso a variável não seja definida, o sistema ativa o modo de depuração por padrão.

Em ambientes de produção, utilizar:

```env
DEBUG=False
```

O modo de depuração pode expor informações internas da aplicação e detalhes relacionados aos erros.

### 13.3. ALLOWED_HOSTS

A variável ALLOWED_HOSTS recebe uma lista de hosts separados por vírgulas.

Quando DEBUG=True, a implementação atual permite todos os hosts, utilizando:

```python
ALLOWED_HOSTS = ['*']
```

Nesse caso, os valores definidos na variável de ambiente são substituídos.

Quando DEBUG=False, são utilizados os hosts configurados na variável de ambiente ou os valores padrão definidos no código.

Em produção, devem ser utilizados somente os domínios e endereços autorizados.

### 13.4. DB_HOST

Quando a variável DB_HOST está definida, o Django utiliza o endereço informado.

Caso não esteja definida, o sistema tenta localizar o serviço `db` por meio da resolução de nomes.

Se o serviço for encontrado, utiliza:

```text
db
```

Caso contrário, utiliza:

```text
localhost
```

Esse comportamento permite a adaptação entre ambientes Docker e ambientes de execução local.

### 13.5. DB_ENGINE

Embora esteja presente no arquivo `.env.example`, a variável DB_ENGINE não é utilizada diretamente pelo `settings.py`.

O mecanismo do banco de dados está definido de forma fixa no código-fonte:

```python
'ENGINE': 'django.db.backends.postgresql'
```

Portanto, alterar apenas a variável DB_ENGINE não modifica o mecanismo de banco de dados utilizado pelo sistema.

### 13.6. Configurações de CORS

O projeto utiliza a biblioteca django-cors-headers para controlar requisições realizadas entre diferentes origens.

A implementação possui uma lista de origens configuradas, incluindo ambientes locais e o endereço do frontend implantado na Vercel.

Entretanto, a configuração atual também define:

```python
CORS_ALLOW_ALL_ORIGINS = True
```

Isso permite requisições de todas as origens, independentemente da lista de origens autorizadas.

Para ambientes de produção, recomenda-se desativar essa configuração e permitir somente os endereços necessários.

O controle de CORS não substitui os mecanismos de autenticação e autorização da API.

### 13.7. Autenticação JWT

O backend utiliza um middleware personalizado para autenticação:

```python
core.middleware.JWTAuthenticationMiddleware
```

Esse middleware está registrado na lista de middlewares do Django.

O sistema também permite o cabeçalho HTTP:

```text
x-autorizacao-gerente
```

Esse cabeçalho é utilizado nas operações que exigem autorização do gerente.

A definição do algoritmo de assinatura, da chave utilizada e da validade dos tokens deve ser consultada nos arquivos responsáveis pela implementação da autenticação.

### 13.8. Valores padrão de desenvolvimento

O arquivo `settings.py` possui valores padrão para algumas configurações, incluindo:

- Chave secreta do Django.
- Nome do banco de dados.
- Usuário do PostgreSQL.
- Senha do PostgreSQL.
- Porta do banco de dados.
- Modo de depuração.
- Hosts autorizados.

Esses valores facilitam a configuração durante o desenvolvimento, mas podem representar riscos quando utilizados em produção.

Recomenda-se remover credenciais fixas do código-fonte e exigir configurações seguras durante a implantação.

Caso alguma credencial presente no código tenha sido utilizada em um ambiente real, deverá ser substituída.

## 14. Problemas frequentes

| Problema | Possível causa ou solução |
|---|---|
| Frontend indisponível | Verificar FRONTEND_PORT e o estado do container. |
| Backend indisponível | Verificar BACKEND_PORT, as configurações e os logs. |
| PostgreSQL indisponível | Verificar DB_HOST, DB_PORT e o estado do container db. |
| Erro de autenticação no banco | Conferir DB_USER e DB_PASSWORD. |
| Porta ocupada | Alterar a porta externa correspondente. |
| Erro DisallowedHost | Conferir DEBUG e ALLOWED_HOSTS. |
| Erro de CORS | Verificar as configurações de origens e cabeçalhos permitidos. |
| Configuração não aplicada | Recriar os containers após alterar o arquivo .env. |
| DB_ENGINE alterada sem efeito | O PostgreSQL está definido diretamente no settings.py. |
| Senha do banco alterada sem efeito | Atualizar também a senha do usuário existente no PostgreSQL. |

## 15. Recomendações para manutenção futura

Durante a revisão das configurações do projeto, foram identificados pontos que podem ser aprimorados:

- Remover credenciais padrão definidas diretamente no código-fonte.
- Exigir uma chave secreta segura em ambientes de produção.
- Desativar o modo de depuração por padrão em produção.
- Restringir as origens permitidas pelo CORS.
- Revisar a necessidade da variável DB_ENGINE.
- Separar a execução do seed dos procedimentos de inicialização em produção.
- Revisar a exposição externa da porta do PostgreSQL.
- Utilizar mecanismos seguros para armazenamento de credenciais.
- Utilizar um servidor de aplicação apropriado para produção, em substituição ao servidor de desenvolvimento do Django.

Essas recomendações representam melhorias futuras e não alterações já implementadas no sistema.

## 16. Arquivos de referência

- [Modelo de variáveis de ambiente](../../fiado-control/.env.example)
- [Docker Compose](../../fiado-control/docker-compose.yml)
- [Configurações do Django](../../fiado-control/back_end/config/settings.py)
- [Dockerfile do backend](../../fiado-control/back_end/Dockerfile)
- [Dockerfile do frontend](../../fiado-control/front_end/Dockerfile)
- [Dependências do backend](../../fiado-control/back_end/requirements.txt)

## Navegação

- [Voltar ao índice do KT](README.md)
- [Anterior: Instalação do zero](01-instalacao.md)
- [Próximo: Integração contínua](03-ci.md)
- [Senhas e chaves](06-senhas-chaves.md)

## 5. Armazenamento dos comprovantes físicos

| Variável | Exemplo | Finalidade |
|---|---|---|
| SUPABASE_URL | `https://<projeto>.supabase.co` | Endereço do projeto no Supabase. Precisa começar com `https://`. |
| SUPABASE_SERVICE_KEY | (chave de serviço) | Chave usada pela API para gravar e ler os arquivos. Dá acesso total ao projeto. |
| SUPABASE_BUCKET | nome do bucket privado | Bucket onde ficam as fotos e PDFs dos comprovantes. |

- Configure as três no Render (variáveis de ambiente do serviço). Elas **não** vão para o Git nem para o front-end.
- O bucket deve ser **privado**. A API repassa o arquivo ao gerente; o navegador nunca recebe link nem chave.
- Sem as três variáveis, `POST /api/comprovantes-fisicos` e o download respondem `503 armazenamento_indisponivel`; o restante do sistema continua funcionando.
- Os testes automáticos não usam o Supabase (usam um armazenamento falso).
