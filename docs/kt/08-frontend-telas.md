# 08 — Front-end: cada tela, a rota que consome, o perfil que a acessa e o RF que atende

## Objetivo

Servir de mapa entre as telas do front-end, as rotas da API e os requisitos funcionais, para facilitar manutenção, testes e rastreabilidade.

## 1. Requisitos funcionais (referência)

| RF | Requisito | RF | Requisito |
|---|---|---|---|
| RF01 | Registrar venda | RF08 | Usuários e níveis de acesso |
| RF02 | Buscar e selecionar cliente | RF09 | Dashboard |
| RF03 | Cadastrar cliente | RF10 | Configuração de cobrança |
| RF04 | Consultar saldo devedor | RF11 | Histórico de auditoria |
| RF05 | Registrar pagamento | RF12 | Relatórios |
| RF06 | Gestão de limites | RF13 | Cancelamentos e estornos |
| RF07 | Aprovação de exceções de crédito | | |

## 2. Telas

Perfis: **G** = gerente (`ADMIN`), **F** = funcionário (`COMUM`). "G (F por código)" significa que o funcionário só conclui a ação informando o código do gerente.

| Tela (arquivo) | Perfil | Rotas da API que consome | RF |
|---|---|---|---|
| Login (`login.html`) | G, F | `POST /login/` | RF08 (acesso), RNF01 |
| Dashboard (`dashboard.html`) | G | `GET /dashboard` | RF09 |
| Clientes (`clientes.html`) | G, F | `GET /clientes`, `POST /clientes` (cadastro rápido e completo); ViaCEP/Nominatim para sugestão de endereço | RF02, RF03 |
| Detalhes do cliente (`cliente-detalhes.html`) | G, F | `GET/PUT/DELETE /clientes/{id}`, `GET /clientes/{id}/saldo`, `/historico`, `/parcelas`, `GET /vendas` (itens da venda), `POST /pagamentos`, `PUT /clientes/{id}/limite`, `GET /auditoria?operacao=alteracao_limite`, `PUT /clientes/{id}/credito/bloqueio`, `POST /pagamentos/{id_parcela}/desconto`, `POST /vendas/{id}/cancelar`, `POST /pagamentos/{id}/estornar`, `GET /configuracoes/codigo-gerente`, `POST /autorizacoes/gerente` | RF04, RF06, RF10, RF13 |
| Limite de crédito (`cliente-limite.html`) | G | `GET /clientes` (busca), `GET /clientes/{id}`, `GET /clientes/{id}/saldo`, `PUT /clientes/{id}/limite`, `GET /auditoria?operacao=alteracao_limite` (histórico de alterações), `GET /excecoes?status=pendente`, `PUT /excecoes/{id}/aprovar` e `/negar` | RF06, RF07 |
| Nova venda (`nova-venda.html`) | G, F | `GET /clientes`, `GET /clientes/{id}/saldo`, `GET /produtos`, `POST /produtos`, `PUT /produtos/{id}`, `POST /vendas`, `GET /vendas`, `GET /vendas/{id}/comprovante`; no pop-up de restrição (AJ-01): `GET /clientes/{id}/parcelas`, `POST /pagamentos`, `POST /autorizacoes/gerente`, `PUT /excecoes/{id}/aprovar`; `POST /comprovantes-fisicos` (anexar comprovante após a venda) | RF01, RF02, RF03, RF04, RF05, RF07 (venda com restrição: aprovação do gerente ou pagamento antes) |
| Registrar pagamento (`registrar-pagamento.html`) | G, F | `GET /clientes` (busca), `GET /clientes/{id}/parcelas`, `POST /pagamentos`, `GET /pagamentos/{id}/comprovante`. Uma baixa que paga várias parcelas gera um único comprovante (`pag-14+15+16+17`) | RF05, RF10 |
| Comprovante de venda (`comprovante-venda.html`) | G, F | `GET /vendas/{id}/comprovante` | RF01 |
| Comprovante de pagamento (`comprovante-pagamento.html`) | G, F | `GET /pagamentos/{id}/comprovante` (aceita vários recebimentos juntos, `?id=pag-14+15`, e soma tudo em um documento) | RF05 |
| Comprovante físico (`comprovante-fisico.html`) | G, F | `POST /comprovantes-fisicos`, `GET /comprovantes-fisicos`, `GET /comprovantes-fisicos/{id}/arquivo`, `GET /vendas` (vendas do dia, opcional) | Pedido do cliente (complementa RF01) |
| Relatórios (`relatorios-dashboard.html`) | G | `GET /dashboard/`, `GET /relatorios/{tipo}`, `GET /relatorios/{tipo}/exportar`, `GET /clientes`, `/vendas`, `/pagamentos` | RF12 |
| Consulta de relatórios (`relatorios-consulta.html`) | G | `GET /relatorios/{vendas,pagamentos,clientes,inadimplencia,financeiro}` e `/exportar`, `GET /clientes`, `GET /comprovantes-fisicos` e `/{id}/arquivo`; abre `comprovante-venda.html` e `comprovante-pagamento.html` | RF12, RF01, RF05 |
| Configurações (`configuracoes.html`) | G | `GET/PUT /configuracoes/`, `GET/PUT /configuracoes/codigo-gerente` | RF10, RF08 |
| Usuários (`usuarios.html`) | G | `GET/POST /usuarios`, `PUT /usuarios/{id}` (editar, inativar, reativar), `DELETE /usuarios/{id}` (excluir; recusa com 409 se o usuário tem histórico), `POST /autorizacoes/gerente` | RF08 |
| Histórico de auditoria (`auditoria.html`) | G | `GET /auditoria`, `GET /usuarios` (nome de quem agiu) | RF11 |
| Sem permissão (`sem-permissao.html`) | G, F | nenhuma | RNF01 |
| Erro 404 (`404.html`) | todos | nenhuma | RNF04 |

## 3. O que cada perfil vê no menu

| Item do menu | Gerente | Funcionário |
|---|---|---|
| Dashboard | sim | não |
| Nova Venda | sim | sim |
| Clientes | sim | sim |
| Pagamentos | sim | sim |
| Relatórios | sim | não |
| Configurações (e abas Usuários, Auditoria, Código do gerente) | sim | não |
| Comprovante físico | aba em Configurações | link "Anexar agora" em Nova Venda |

Dentro das telas compartilhadas, ações exclusivas do gerente (cancelar venda, estornar pagamento, desconto, bloquear crédito, alterar limite, excluir cliente) aparecem para o funcionário, mas só se concluem com o código do gerente. A decisão final é do back-end.

## 4. Observações
- Os nomes das rotas seguem o Swagger final em `GET /api/docs/` e `docs/api/contratoAPI.md`. Em caso de divergência, vale o Swagger.
- As rotas `/comprovantes-fisicos` existem no back-end desde o PR #144 (contrato em `docs/api/comprovantes-fisicos.md`).
- A coluna RF de "Comprovante físico" não tem número porque o requisito veio da conversa com o cliente depois da definição dos RFs.
