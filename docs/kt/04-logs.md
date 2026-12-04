# 04 — Consulta e análise de logs

## Objetivo

Orientar os responsáveis pela manutenção do Fiado Control na consulta de logs, identificação de falhas e diagnóstico de problemas nos serviços da aplicação.

## 1. O que são logs?

Logs são registros gerados durante a execução do sistema.

Esses registros permitem acompanhar acontecimentos, erros, requisições e informações relacionadas ao funcionamento dos serviços.

## 2. Serviços monitorados

| Serviço | Informações registradas |
|---|---|
| frontend | Requisições HTTP e funcionamento do Nginx. |
| backend | Requisições da API, erros do Django e inicialização. |
| db | Inicialização, conexões e erros do PostgreSQL. |

## 3. Verificação dos containers

Na pasta fiado-control, execute:

```bash
docker compose ps
```

Esse comando permite verificar o estado dos serviços.

## 4. Consultar todos os logs

```bash
docker compose logs
```

Para acompanhar os registros em tempo real:

```bash
docker compose logs -f
```

Pressione Ctrl+C para interromper a visualização.

Essa ação não encerra os containers.

## 5. Logs do frontend

```bash
docker compose logs -f frontend
```

Utilize esse comando para investigar:

- Problemas de acesso à interface.
- Erros HTTP.
- Falhas no encaminhamento das requisições.
- Problemas de comunicação com o backend.

## 6. Logs do backend

```bash
docker compose logs -f backend
```

Utilize esse comando para investigar:

- Erros na API.
- Falhas de autenticação.
- Problemas nas migrações.
- Erros nas regras de negócio.
- Falhas de conexão com o banco de dados.

## 7. Logs do PostgreSQL

```bash
docker compose logs -f db
```

Utilize esse comando para investigar:

- Inicialização do banco de dados.
- Execução dos scripts SQL.
- Falhas de conexão.
- Erros de autenticação.
- Problemas na estrutura do banco.

## 8. Filtrar registros

Visualizar as últimas 100 linhas:

```bash
docker compose logs --tail=100
```

Visualizar as últimas 50 linhas do backend:

```bash
docker compose logs --tail=50 backend
```

Visualizar registros da última hora:

```bash
docker compose logs --since=1h
```

Visualizar registros com data e horário:

```bash
docker compose logs --timestamps
```

## 9. Principais códigos HTTP

| Código | Significado |
|---|---|
| 200 | Requisição realizada com sucesso. |
| 201 | Recurso criado com sucesso. |
| 400 | Requisição inválida. |
| 401 | Autenticação necessária ou inválida. |
| 403 | Acesso não autorizado. |
| 404 | Recurso não encontrado. |
| 422 | Requisição compreendida, mas não processada por uma condição semântica ou regra de negócio. |
| 500 | Erro interno do servidor. |
| 502 | Falha na comunicação com o serviço de destino. |
| 503 | Serviço temporariamente indisponível. |

## 10. Diagnóstico de problemas

| Problema | Verificação recomendada |
|---|---|
| Interface indisponível | Logs do frontend e estado dos containers. |
| API indisponível | Logs do backend. |
| Erro de conexão | Logs do backend e do banco. |
| Erro 502 | Comunicação entre Nginx e Django. |
| Coluna inexistente | Estrutura do banco e migrações pendentes. |
| Porta ocupada | Configuração das portas externas. |
| Falha na autenticação | Credenciais, permissões e configurações. |

## 11. Exportação de logs

Para salvar os registros em um arquivo:

```bash
docker compose logs --timestamps > logs-fiado-control.txt
```

Para exportar apenas os registros do backend:

```bash
docker compose logs --timestamps backend > logs-backend.txt
```

Os arquivos devem ser revisados antes de serem compartilhados.

## 12. Segurança e privacidade

- Não publicar logs contendo senhas ou tokens.
- Não compartilhar informações pessoais de clientes.
- Utilizar dados fictícios nas evidências.
- Restringir o acesso aos arquivos de diagnóstico.
- Evitar registrar informações sensíveis desnecessariamente.

## Navegação

- [Voltar ao índice do KT](README.md)
- [Anterior: Integração contínua](03-ci.md)
- [Próximo: Usuários e perfis](05-usuarios-perfis.md)
