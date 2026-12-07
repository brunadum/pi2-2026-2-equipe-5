
# 02 — Variáveis de ambiente

## Objetivo

Explicar como configurar o Fiado Control para que o sistema funcione corretamente.

## 1. O que é o arquivo .env?

O arquivo `.env` contém as configurações necessárias para o funcionamento do sistema, como senhas, endereços e portas de acesso.

O projeto disponibiliza um arquivo chamado `.env.example`, que serve como modelo.

## 2. Como criar o arquivo .env?

Abra o terminal na pasta `fiado-control`.

### Windows (PowerShell)

Copie o comando abaixo, cole no terminal e pressione Enter:

```powershell
Copy-Item .env.example .env
```

### Linux ou macOS

```bash
cp .env.example .env
```

Após executar o comando, será criado o arquivo `.env`.

Abra esse arquivo em um editor de texto para visualizar ou alterar as configurações.

## 3. Configurações do sistema

| Variável | Exemplo | Para que serve? |
|---|---|---|
| SECRET_KEY | Chave secreta | Protege informações internas do sistema. |
| DEBUG | True | Permite visualizar detalhes dos erros. |
| ALLOWED_HOSTS | localhost,127.0.0.1,backend,web | Define os endereços autorizados quando DEBUG=False. |

Para utilização em produção, configure uma chave secreta segura, utilize `DEBUG=False` e informe os endereços autorizados.

## 4. Configurações do banco de dados

| Variável | Exemplo | Para que serve? |
|---|---|---|
| DB_ENGINE | django.db.backends.postgresql | Identifica o tipo de banco de dados no modelo de configuração. |
| DB_NAME | fiadocontrol | Nome do banco de dados. |
| DB_USER | admin | Usuário do banco de dados. |
| DB_PASSWORD | Senha segura | Senha do banco de dados. |
| DB_HOST | db | Endereço interno do banco de dados. |
| DB_PORT | 5432 | Porta interna do banco de dados. |

Em uma nova instalação com Docker, mantenha as configurações padrão de nome, endereço e porta do banco de dados, salvo necessidade específica.

As variáveis `DB_NAME`, `DB_USER` e `DB_PASSWORD` são obrigatórias.

A variável `DB_ENGINE` pode ser mantida como está, pois o sistema já utiliza PostgreSQL.

## 5. Configuração do Docker

| Variável | Valor padrão | Para que serve? |
|---|---|---|
| COMPOSE_PROJECT_NAME | fiado-control | Identifica o sistema dentro do Docker. |
| FRONTEND_PORT | 80 | Porta de acesso à interface do sistema. |
| BACKEND_PORT | 8001 | Porta de acesso ao backend. |
| DB_EXTERNAL_PORT | 5433 | Porta externa do banco de dados. |

Essas configurações podem ser mantidas caso não exista conflito com outros programas.

## 6. Modelo do arquivo .env

```env
# Configuração do sistema
SECRET_KEY=chave-de-exemplo-altere-antes-de-usar
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,backend,web

# Banco de dados
DB_ENGINE=django.db.backends.postgresql
DB_NAME=fiadocontrol
DB_USER=admin
DB_PASSWORD=senha-de-exemplo-altere-antes-de-usar
DB_HOST=db
DB_PORT=5432

# Docker
COMPOSE_PROJECT_NAME=fiado-control

# Portas de acesso
FRONTEND_PORT=80
BACKEND_PORT=8001
DB_EXTERNAL_PORT=5433
```

Substitua a chave secreta e a senha de exemplo por valores seguros antes de utilizar o sistema.

## 7. Como alterar a porta de acesso?

Caso a porta padrão esteja sendo utilizada por outro programa, abra o arquivo `.env` e altere as portas externas.

Por exemplo:

```env
FRONTEND_PORT=8080
BACKEND_PORT=8001
DB_EXTERNAL_PORT=5433
```

Nesse caso, o sistema será acessado pelo navegador no endereço:

http://localhost:8080

Não é necessário alterar as portas internas do banco de dados.

## 8. Como aplicar as alterações?

Após alterar o arquivo `.env`, salve o arquivo.

Abra o terminal na pasta `fiado-control` e execute:

```bash
docker compose up -d --force-recreate
```

Para verificar se o sistema está funcionando, execute:

```bash
docker compose ps
```

Caso ocorra algum erro, execute:

```bash
docker compose logs --tail=100
```

## 9. Armazenamento de comprovantes físicos

O sistema utiliza o Supabase para armazenar fotos e arquivos PDF dos comprovantes físicos.

Para utilizar essa funcionalidade, é necessário configurar:

| Variável | Para que serve? |
|---|---|
| SUPABASE_URL | Endereço do projeto no Supabase. |
| SUPABASE_SERVICE_KEY | Chave de acesso ao armazenamento. |
| SUPABASE_BUCKET | Nome da pasta de armazenamento dos comprovantes. |

Essas variáveis devem ser configuradas no serviço de backend do Render.

O endereço do Supabase deve começar com `https://`, e o bucket deve ser privado.

Caso essas configurações não sejam realizadas, o armazenamento de comprovantes físicos ficará indisponível, mas as demais funcionalidades continuarão funcionando.

## 10. Problemas comuns

| Problema | O que fazer? |
|---|---|
| O sistema não abre | Verifique a porta FRONTEND_PORT. |
| Porta ocupada | Altere a porta externa correspondente no arquivo .env. |
| Erro no banco de dados | Confira o usuário e a senha. |
| Alterações não aplicadas | Execute novamente o comando de recriação dos containers. |
| Comprovantes físicos indisponíveis | Verifique as configurações do Supabase. |

## 11. Cuidados importantes

- Não compartilhe senhas ou chaves secretas.
- Não publique o arquivo `.env` no GitHub.
- Não utilize senhas de exemplo em produção.
- Utilize `DEBUG=False` em produção.
- Restrinja os endereços autorizados.
- Não exponha desnecessariamente o banco de dados.
- Realize backups regularmente.

**Atenção:** alterar a senha do banco de dados no arquivo `.env` não altera automaticamente a senha de um banco já existente.

Para alterar senhas, consulte [Senhas e chaves](06-senhas-chaves.md).

A configuração Docker atual é destinada ao desenvolvimento e aos testes, incluindo a criação automática de dados de demonstração. Antes de utilizar o sistema em produção, procure o responsável técnico.

## Navegação

- [Voltar ao índice do KT](README.md)
- [Anterior: Instalação do zero](01-instalacao.md)
- [Próximo: Integração contínua](03-ci.md)
- [Senhas e chaves](06-senhas-chaves.md)
