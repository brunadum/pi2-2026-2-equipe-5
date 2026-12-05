# Knowledge Transfer (KT) — Banco de Dados (`FiadoControl`)

Este documento consolida a arquitetura, modelagem relacional, ciclo de migrations, automação em containers, rotina de carga sintética (`seed`) e procedimentos de backup e restauração do banco de dados do sistema **FiadoControl**.

---

## 1. Visão Geral e Arquitetura

O banco de dados utiliza **PostgreSQL 15** como SGBD relacional principal, operado em dois cenários distintos:

| Ambiente | Provedor / Infraestrutura | Inicialização do Schema | Carga de Dados (`seed`) |
| :--- | :--- | :--- | :--- |
| **Desenvolvimento / Homologação Local** | Docker Compose (`fiadocontrol-db` + `fiado-control-backend`) | `01-schema.sql` + `python manage.py migrate --noinput` | Executado automaticamente na subida do container (`python manage.py seed`) |
| **Produção** | PostgreSQL gerenciado no **Supabase** + Backend Django no **Render** | `python manage.py migrate --noinput` via `Dockerfile` | **Desabilitado** (evita inserção de registros sintéticos em produção) |

### Componentes de Infraestrutura Local (`fiado-control/docker-compose.yml`)
* **Serviço `db` (`fiadocontrol-db`):** Imagem oficial `postgres:15-alpine`, persistindo dados no volume nomeado `fiadocontrol_dados`. Na primeira criação do volume, executa o script DDL em `fiado-control/db/init-scripts/01-schema.sql` e expõe um `healthcheck` (`pg_isready`).
* **Serviço `backend` (`fiado-control-backend`):** Aguarda o status `healthy` do `db` e executa em sequência:
  ```bash
  python manage.py migrate --noinput && python manage.py seed && python manage.py runserver 0.0.0.0:8000
  ```

---

## 2. Estrutura Relacional e Evolução do Schema

### 2.1. Entidades Principais

| Tabela | Chave Primária | Descrição e Principais Atributos | Relacionamentos (FKs) |
| :--- | :--- | :--- | :--- |
| **`perfil`** | `id` (`SERIAL`) | Define os níveis de acesso do sistema (`ADMIN` para Gerente e `COMUM` para Funcionário). | — |
| **`usuario`** | `id_usuario` (`SERIAL`) | Usuários autenticáveis do sistema (`nome`, `email`, `senha` com hash PBKDF2, `ativo`). | `id_perfil` $\rightarrow$ `perfil(id)` |
| **`cliente`** | `id_cliente` (`SERIAL`) | Cadastro de clientes para vendas a prazo (`nome`, `cpf`, `telefone`, `logradouro_bairro`, `numero`, `limite_credito`, `credito_bloqueado`, `ativo`). | — |
| **`produto`** | `id_produto` (`SERIAL`) | Catálogo de itens comercializados (`nome`, `preco`, `estoque`, `ativo`). | — |
| **`venda`** | `id_venda` (`SERIAL`) | Cabeçalho das vendas registradas (`valor_total`, `status`, `data_venda`). | `id_cliente` $\rightarrow$ `cliente(id_cliente)`<br>`id_usuario` $\rightarrow$ `usuario(id_usuario)` |
| **`venda_item`** | `id_venda_item` (`SERIAL`) | Itens vinculados a cada venda (`quantidade`, `preco_unitario`). | `id_venda` $\rightarrow$ `venda(id_venda)`<br>`id_produto` $\rightarrow$ `produto(id_produto)` |

### 2.2. Regras de Integridade e Segurança
* **Unicidade (`UNIQUE`):** Aplicada em `cliente.cpf` e `usuario.email` para impedir cadastros duplicados.
* **Integridade Referencial:** Todas as vendas exigem um cliente e um usuário operador válidos; os itens de venda dependem da existência da venda e do produto correspondentes.
* **Sequências (`SERIAL`):** Todas as chaves primárias utilizam sequências gerenciadas automaticamente pelo PostgreSQL.
* **Proteção de Credenciais:** Nenhuma senha é armazenada em texto puro; o Django ORM utiliza algoritmos de hash criptográfico (`make_password`) antes da persistência.

### 2.3. Histórico de Migrations (`core`)
O controle evolutivo do schema é versionado em `fiado-control/back_end/core/migrations/`:
1. `0001_initial` — Estrutura base das entidades de domínio (`perfil`, `usuario`, `cliente`, `produto`, `venda`, `venda_item`).
2. `0002_auditoria_credito` — Estruturas de rastreabilidade para alterações de limite e bloqueio de crédito.
3. `0003_integrar_perfis_usuario` — Vínculo relacional e regras de perfil entre usuários e permissões.
4. `0004_auditoria_financeira` — Registros de auditoria para movimentações e quitações financeiras.
5. `0005_catalogo_descontos` — Suporte a regras de desconto no catálogo e nas vendas.
6. `0006_configuracoes_tela` — Persistência de parâmetros e preferências operacionais do sistema.
7. `0007_venda_status_cancelada` — Suporte ao fluxo de cancelamento de vendas mantendo histórico íntegro.
8. `0008_initial` — Consolidação de estado e ajustes estruturais de endereço e itens.
9. `0009_codigo_gerente` — Suporte à validação de código de autorização gerencial.

---

## 3. Operação Local e Reconstrução do Ambiente (Docker)

### 3.1. Subida Padrão (Preservando Dados)
Dentro da pasta `fiado-control`:
```bash
docker compose up -d
```

### 3.2. Reconstrução Completa do Zero (Ambiente Limpo)
Sempre que houver alteração estrutural em scripts DDL (`01-schema.sql`) ou necessidade de resetar o ambiente local:
```bash
cd fiado-control
docker compose down -v
docker compose up -d --build
```
> **Nota:** O parâmetro `-v` remove o volume `fiadocontrol_dados`, forçando o PostgreSQL a recriar o banco e o Django a aplicar todas as migrations e o `seed` automaticamente.

### 3.3. Verificação do Estado das Migrations
```bash
docker compose exec backend python manage.py showmigrations core
```

---

## 4. Carga de Dados Sintéticos (`seed`)

O comando customizado está localizado em `fiado-control/back_end/core/management/commands/seed.py` e é **idempotente** (pode ser executado múltiplas vezes sem duplicar registros).

* **Execução manual (quando necessário):**
  ```bash
  docker compose exec backend python manage.py seed
  ```
* **Volumetria gerada pelo seed:** 2 perfis (`ADMIN` e `COMUM`), 2 usuários vinculados aos perfis, 20 produtos, 30 clientes e 48 vendas sintéticas com seus respectivos itens.
* **Credenciais sintéticas para testes funcionais:**
  * **Perfil Gerente (`ADMIN`):** `gerente@fiadocontrol.local` | Senha: `Gerente@123`
  * **Perfil Funcionário (`COMUM`):** `funcionario@fiadocontrol.local` | Senha: `Func@123`

---

## 5. Rotina de Backup Lógico e Restauração

Os procedimentos abaixo foram validados no ambiente Docker utilizando `pg_dump` e `psql`.

### 5.1. Gerar Backup Completo (`.sql`)
```bash
docker compose exec db pg_dump -U admin -d fiadocontrol --clean --if-exists -f /tmp/backup_fiadocontrol.sql
docker cp fiadocontrol-db:/tmp/backup_fiadocontrol.sql ./backup_fiadocontrol.sql
```

### 5.2. Restaurar Backup em um Banco Limpo
1. Recrie o banco de destino:
   ```bash
   docker compose exec db psql -U admin -d postgres -c "DROP DATABASE IF EXISTS fiadocontrol WITH (FORCE);"
   docker compose exec db psql -U admin -d postgres -c "CREATE DATABASE fiadocontrol;"
   ```
2. Importe o arquivo de backup:
   ```bash
   Get-Content backup_fiadocontrol.sql -Raw -Encoding UTF8 | docker compose exec -T db psql -U admin -d fiadocontrol
   ```
3. **Importante:** Após validar a restauração, remova arquivos `.sql` temporários da pasta local e do container para evitar versionamento acidental no Git.

---

## 6. Troubleshooting Comum

| Sintoma | Causa Provável | Solução |
| :--- | :--- | :--- |
| `ProgrammingError: column "..." does not exist` ao rodar `seed` ou acessar endpoints | Volume antigo do PostgreSQL em cache local sem as colunas recentes do `01-schema.sql` | Executar `docker compose down -v` seguido de `docker compose up -d --build` |
| `duplicate key value violates unique constraint` após restauração manual | Sequência (`SERIAL`) dessincronizada com o maior `ID` da tabela | Garantir que o dump foi gerado com `pg_dump` completo (que inclui `SELECT pg_catalog.setval(...)` ao final) |
| `failed to connect to the docker API` no Windows | Docker Desktop fechado ou engine ainda inicializando | Abrir o Docker Desktop, aguardar o status *Engine running* e rodar `docker compose up -d` |