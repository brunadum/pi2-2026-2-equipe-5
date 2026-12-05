# 01 — Instalação do sistema do zero

## Objetivo

Orientar a instalação, configuração e execução do Fiado Control em um novo ambiente, utilizando Docker e Docker Compose, sem a necessidade de instalar Python, Django ou PostgreSQL diretamente no computador.

## 1. Pré-requisitos

Para executar o sistema, é necessário possuir:

- Git.
- Docker.
- Docker Compose.
- Conexão com a internet.

No Windows, recomenda-se a utilização do Docker Desktop.

## 2. Verificação do ambiente

Verifique se as ferramentas estão instaladas:

```bash
git --version
docker --version
docker compose version
```

Verifique se o Docker está em execução:

```bash
docker info
```

## 3. Clonagem do repositório

Execute:

```bash
git clone https://github.com/brunadum/pi2-2026-2-equipe-5.git
```

Acesse o diretório do projeto:

```bash
cd pi2-2026-2-equipe-5
```

Para executar especificamente a versão v1.0:

```bash
git checkout v1.0
```

Para utilizar a versão mais atualizada da equipe, mantenha a branch main.

## 4. Configuração das variáveis de ambiente

Acesse a pasta da aplicação:

```bash
cd fiado-control
```

Crie o arquivo `.env` a partir do arquivo `.env.example`.

No Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

No Linux ou macOS:

```bash
cp .env.example .env
```

Configure as variáveis conforme as necessidades do ambiente.

Para mais informações, consulte o documento [Variáveis de ambiente](02-variaveis-ambiente.md).

## 5. Validação do Docker Compose

Antes de iniciar os serviços, valide a configuração:

```bash
docker compose config --quiet
```

Caso existam erros, revise o arquivo `docker-compose.yml` e as variáveis de ambiente.

## 6. Inicialização do sistema

Execute:

```bash
docker compose up --build -d
```

Esse comando é responsável por:

- Construir as imagens Docker.
- Criar a rede interna.
- Criar os volumes necessários.
- Inicializar o PostgreSQL.
- Inicializar o backend.
- Inicializar o frontend.

## 7. Arquitetura dos serviços

```text
        Docker Compose
               |
       Rede interna Docker
               |
    +----------+----------+
    |          |          |
 Frontend   Backend   PostgreSQL
  Nginx      Django    Banco de
   :80        :8000      dados
                         :5432
```

## 8. Verificação dos containers

Execute:

```bash
docker compose ps
```

Verifique se os serviços estão em execução.

| Container | Responsabilidade |
|---|---|
| frontend | Disponibilizar a interface do sistema |
| backend | Executar a API e as regras de negócio |
| db | Armazenar os dados no PostgreSQL |

O banco de dados deverá apresentar o estado `healthy` após a conclusão do healthcheck.

## 9. Inicialização do banco de dados

O projeto possui scripts SQL responsáveis pela inicialização de bancos novos:

- `init-scripts/01-schema.sql`: criação da estrutura inicial do banco de dados.
- `init-scripts/02-seed.sql`: inserção dos dados iniciais.

Esses scripts são executados durante a inicialização de um banco com diretório de dados vazio.

As migrações do Django são responsáveis pela evolução da estrutura do banco, incluindo ambientes que já possuem dados.

Para verificar as migrações:

```bash
docker compose exec backend python manage.py showmigrations
```

Para aplicar migrações pendentes:

```bash
docker compose exec backend python manage.py migrate
```

## 10. Acesso ao sistema

Considerando as portas externas padrão:

| Serviço | Endereço |
|---|---|
| Frontend | http://localhost |
| Backend | http://localhost:8001 |
| PostgreSQL | localhost:5433 |

Caso as portas sejam modificadas no arquivo `.env`, utilize os valores configurados.

## 11. Validação da instalação

Após a inicialização, devem ser realizadas as seguintes verificações utilizando dados fictícios:

- [ ] Containers em execução.
- [ ] PostgreSQL disponível.
- [ ] Migrações aplicadas.
- [ ] Interface acessível.
- [ ] Comunicação entre frontend e backend.
- [ ] Autenticação de usuários.
- [ ] Cadastro de clientes.
- [ ] Cadastro de produtos.
- [ ] Registro de vendas.
- [ ] Consulta de parcelas.
- [ ] Registro de pagamentos.
- [ ] Emissão de comprovantes.

## 12. Consulta de logs

Para visualizar os logs de todos os serviços:

```bash
docker compose logs -f
```

Para visualizar os logs do backend:

```bash
docker compose logs -f backend
```

Para visualizar os logs do frontend:

```bash
docker compose logs -f frontend
```

Para visualizar os logs do banco de dados:

```bash
docker compose logs -f db
```

Pressione `Ctrl+C` para sair da visualização dos logs.

Para mais informações, consulte o documento [Logs](04-logs.md).

## 13. Encerramento do sistema

Para encerrar os containers:

```bash
docker compose down
```

Os volumes de dados são preservados por padrão.

## 14. Reinicialização do sistema

Para iniciar novamente:

```bash
docker compose up -d
```

Para reconstruir as imagens após alterações:

```bash
docker compose up --build -d
```

## 15. Cuidados com o banco de dados

O comando abaixo remove os volumes gerenciados pelo Docker Compose:

```bash
docker compose down -v
```

Esse comando pode provocar a perda dos dados armazenados no PostgreSQL.

Sua utilização deve ser restrita a ambientes descartáveis de teste, após a confirmação de que não existem informações importantes nos volumes envolvidos.

## 16. Solução de problemas

| Problema | Possível solução |
|---|---|
| Docker indisponível | Verificar se o Docker está em execução |
| Porta ocupada | Alterar a porta externa no arquivo `.env` |
| Banco de dados indisponível | Verificar os logs do serviço `db` |
| Backend indisponível | Verificar os logs e as variáveis de ambiente |
| Migrações pendentes | Verificar e executar as migrações |
| Frontend não acessa a API | Verificar o backend e a configuração do Nginx |

## 17. Segurança

- Não publicar arquivos `.env` com credenciais reais.
- Não utilizar senhas de teste em produção.
- Utilizar dados fictícios durante as validações.
- Realizar backups antes de modificar o banco de dados.
- Não remover volumes de produção.
- Restringir o acesso às credenciais do sistema.

 ## Variável adicional do Dockerfile

| Variável | Valor padrão | Finalidade |
|---|---|---|
| PORT | 8000 | Define a porta do servidor Django quando executado pelo comando padrão do Dockerfile. |

Essa variável não consta no arquivo .env.example.

Ao utilizar o Docker Compose, o comando de inicialização do Dockerfile é substituído e a porta interna do backend permanece definida como 8000.

## Navegação

- [Voltar ao índice do KT](README.md)
- [Próximo: Variáveis de ambiente](02-variaveis-ambiente.md)
