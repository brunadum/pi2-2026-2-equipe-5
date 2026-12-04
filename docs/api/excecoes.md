# RF07 — Aprovação de exceções de crédito

OpenAPI 0.8.0. Atende o contrato que o frontend já consome (`js/services/clientes.js`, `listarExcecoes` e `decidirExcecao`; tela `cliente-limite`).

## Fluxo

1. `POST /api/vendas` recusada por **limite excedido** ou **parcela em atraso** grava a venda como `rejeitada` e abre uma solicitação em `excecao_venda`, guardando o plano pedido (`quantidade_parcelas`, `data_primeiro_vencimento`). A resposta 422 passa a trazer `"excecao": {"id_excecao": N, "status": "pendente"}`.
2. Venda recusada por **crédito bloqueado** não abre solicitação.
3. O gerente lista as pendentes e decide uma única vez.

## Rotas

| Método | Rota | Quem | Resultado |
|---|---|---|---|
| GET | `/api/excecoes?status=pendente` (`aprovada`, `negada`; padrão `pendente`) | gerente ou funcionário | lista com `id_excecao`, `id_venda`, `id_cliente`, `nome_cliente`, `valor_total`, `modalidade`, `motivo`, `quantidade_parcelas`, `data_primeiro_vencimento`, `status`, `data_solicitacao`, `decidido_por`, `decidido_em` |
| PUT | `/api/excecoes/{id_excecao}/aprovar` | gerente (ou funcionário com `X-Autorizacao-Gerente`) | gera as parcelas, venda `aprovada` com `autorizado_por` = gerente |
| PUT | `/api/excecoes/{id_excecao}/negar` | idem | venda continua `rejeitada`, sem parcelas |

Regras da aprovação:

- As parcelas seguem a mesma divisão do registro de venda (centavos iguais, o resto na última).
- Se o primeiro vencimento pedido já passou enquanto a solicitação esperava, ele passa para hoje.
- Se o crédito do cliente foi bloqueado depois da solicitação, a aprovação é recusada com 422 `credito_bloqueado`.

Erros: 400 `campo_invalido`, 401 `nao_autenticado`, 403 `acesso_negado`, 404 `excecao_nao_encontrada`, 405 `metodo_nao_permitido`, 409 `excecao_ja_decidida`.

Cada decisão é registrada em `auditoria_financeira`, na mesma transação, com a operação `excecao_aprovada` ou `excecao_negada` e `id_recurso` = `id_venda`. Aparece em `GET /api/auditoria`.

## Banco

Migração `0010_excecao_venda`: a tabela `excecao_venda` tem `id_venda` único, `status` (`pendente`/`aprovada`/`negada`), `solicitado_em`, `decidido_por` e `decidido_em`. Vendas rejeitadas antes desta migração não têm solicitação e não aparecem na lista.

## Testes

`core/test_excecoes.py` (10 testes): abertura por limite e por atraso; crédito bloqueado sem solicitação; aprovação (parcelas, venda, auditoria); negação; decisão única; vencimento vencido; bloqueio posterior; erros de entrada; perfis e autenticação. `core/test_documentacao.py` passou a 48 operações.
