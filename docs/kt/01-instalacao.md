
# 01 — Instalação do sistema do zero

## Objetivo

Orientar a instalação e execução do Fiado Control utilizando Docker, sem a necessidade de instalar Python, Django ou PostgreSQL separadamente.

## 1. Pré-requisitos

Antes de iniciar, é necessário possuir:

- Git.
- Docker.
- Docker Compose.
- Conexão com a internet.

No Windows, recomenda-se utilizar o Docker Desktop.

Certifique-se de que o Docker esteja em execução antes de continuar.

## 2. Clonar o repositório

Abra o terminal e execute:

```bash
git clone https://github.com/brunadum/pi2-2026-2-equipe-5.git
```

Acesse a pasta da aplicação:

```bash
cd pi2-2026-2-equipe-5/fiado-control
```

## 3. Configurar as variáveis de ambiente

Crie o arquivo `.env` a partir do arquivo `.env.example`.

### Windows (PowerShell)

```powershell
Copy-Item .env.example .env
```

### Linux ou macOS

```bash
cp .env.example .env
```

Configure as variáveis conforme as necessidades do ambiente.

Para mais informações, consulte [Variáveis de ambiente](02-variaveis-ambiente.md).

## 4. Iniciar o sistema

Execute:

```bash
docker compose up --build -d
```

O Docker será responsável por preparar e inicializar:

- Frontend.
- Backend.
- Banco de dados.

A inicialização do banco de dados e a aplicação das migrações ocorrem automaticamente.

## 5. Verificar se o sistema está funcionando

Execute:

```bash
docker compose ps
```

Verifique se os seguintes serviços estão em execução:

| Serviço | Estado esperado |
|---|---|
| frontend | Up |
| backend | Up |
| db | Up (healthy) |

## 6. Acessar o sistema

Abra o navegador e acesse:

http://localhost

Caso a porta tenha sido alterada no arquivo `.env`, utilize a porta configurada.

## 7. Validar a instalação

Verifique se as principais funcionalidades estão disponíveis:

- [ ] Acessar a interface do sistema.
- [ ] Realizar login.
- [ ] Cadastrar clientes.
- [ ] Cadastrar produtos.
- [ ] Registrar vendas.
- [ ] Registrar pagamentos.
- [ ] Emitir comprovantes.

Utilize dados fictícios para realizar os testes.

## 8. Comandos úteis

| Comando | Finalidade |
|---|---|
| `docker compose ps` | Verificar os serviços |
| `docker compose logs -f` | Consultar os logs |
| `docker compose restart` | Reiniciar o sistema |
| `docker compose down` | Encerrar o sistema |
| `docker compose up -d` | Iniciar novamente |
| `docker compose up --build -d` | Reconstruir e iniciar |

## 9. Solução de problemas

| Problema | Solução |
|---|---|
| Docker indisponível | Iniciar o Docker |
| Porta ocupada | Alterar a porta no arquivo `.env` |
| Sistema não abre | Verificar os containers com `docker compose ps` |
| Erro durante a execução | Consultar os logs com `docker compose logs -f` |

Para mais informações, consulte [Logs](04-logs.md).

## 10. Cuidados importantes

- Não compartilhar senhas ou chaves secretas.
- Não publicar o arquivo `.env` com credenciais reais.
- Realizar backups regularmente.
- Não remover os volumes do banco de dados.

**Atenção:** o comando `docker compose down -v` remove os volumes e pode causar a perda dos dados armazenados.

## Navegação

- [Voltar ao índice do KT](README.md)
- [Próximo: Variáveis de ambiente](02-variaveis-ambiente.md)
