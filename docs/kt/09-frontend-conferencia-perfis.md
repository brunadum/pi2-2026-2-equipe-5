# 09 — Front-end: conferência da interface por perfil

## Objetivo

Lista para conferir, tela por tela, o que cada perfil enxerga e consegue fazer. Usar sempre com dados sintéticos do seed.

## Como executar

1. Suba o sistema do zero (`01-instalacao.md`).
2. Abra o front em duas janelas (ou uma janela comum e uma anônima) para manter os dois perfis logados ao mesmo tempo.
3. Entre com cada usuário do seed (e-mails e senhas em `05-usuarios-perfis.md` e no comando `seed`):
   - gerente: `gerente@fiadocontrol.local`
   - funcionário: `funcionario@fiadocontrol.local`
4. Para cada linha, marque **OK**, **Falhou** ou **N/A** e anote o que viu.

## A. Acesso às páginas

Digite o endereço da página diretamente na barra do navegador.

| Página | Gerente deve | Funcionário deve | G | F |
|---|---|---|---|---|
| `dashboard.html` | abrir | ir para `sem-permissao.html` | ☐ | ☐ |
| `relatorios-dashboard.html` | abrir | ir para `sem-permissao.html` | ☐ | ☐ |
| `relatorios-consulta.html` | abrir | ir para `sem-permissao.html` | ☐ | ☐ |
| `configuracoes.html` | abrir | ir para `sem-permissao.html` | ☐ | ☐ |
| `usuarios.html` | abrir | ir para `sem-permissao.html` | ☐ | ☐ |
| `auditoria.html` | abrir | ir para `sem-permissao.html` | ☐ | ☐ |
| `cliente-limite.html` | abrir | ir para `sem-permissao.html` | ☐ | ☐ |
| `clientes.html` | abrir | abrir | ☐ | ☐ |
| `cliente-detalhes.html?id=1` | abrir | abrir | ☐ | ☐ |
| `nova-venda.html` | abrir | abrir | ☐ | ☐ |
| `registrar-pagamento.html` | abrir | abrir | ☐ | ☐ |
| `comprovante-fisico.html` | abrir (todas as abas) | abrir (só a aba "Comprovante físico") | ☐ | ☐ |
| `comprovante-venda.html?id=venda-1` | abrir | abrir | ☐ | ☐ |
| `comprovante-pagamento.html?id=pag-1` | abrir | abrir | ☐ | ☐ |
| qualquer página sem estar logado | ir para o login | ir para o login | ☐ | ☐ |
| endereço que não existe | página "ERROR 404" | página "ERROR 404" | ☐ | ☐ |

## B. Menu lateral

| Item | Gerente | Funcionário | G | F |
|---|---|---|---|---|
| Dashboard | visível | oculto | ☐ | ☐ |
| Nova Venda, Clientes, Pagamentos | visíveis | visíveis | ☐ | ☐ |
| Relatórios, Configurações | visíveis | ocultos | ☐ | ☐ |
| Nome e perfil no rodapé do menu | nome do gerente / "Gerente" | nome do funcionário / "Funcionário" | ☐ | ☐ |
| Botão "Sair do sistema" | pede confirmação; "Sim, sair" volta ao login, "Cancelar" mantém a sessão | igual | ☐ | ☐ |
| Tela inicial após o login | Dashboard | Nova Venda | ☐ | ☐ |

## C. Ações dentro das telas compartilhadas

| Ação | Gerente | Funcionário | G | F |
|---|---|---|---|---|
| Cancelar venda (detalhes do cliente) | pede motivo e conclui | pede código do gerente, depois motivo | ☐ | ☐ |
| Estornar pagamento | pede motivo e conclui | pede código do gerente | ☐ | ☐ |
| Conceder desconto | conclui | pede código do gerente | ☐ | ☐ |
| Bloquear / desbloquear crédito | conclui | pede código do gerente | ☐ | ☐ |
| Alterar limite do cliente | conclui | pede código do gerente | ☐ | ☐ |
| Código errado | — | mensagem "Código inválido", sem sair da tela | ☐ | ☐ |
| Anexar comprovante físico após a venda | disponível | disponível | ☐ | ☐ |
| Venda acima do limite | gera exceção pendente | gera exceção pendente | ☐ | ☐ |

## D. Telas exclusivas do gerente (conferir no perfil gerente)

| Tela | O que conferir | OK |
|---|---|---|
| Dashboard | números batem com o seed; estado de erro com "Tentar novamente" | ☐ |
| Limite de crédito | lista exceções pendentes; aprovar e negar funcionam | ☐ |
| Usuários | cadastrar (pede código), editar, inativar, reativar e excluir (confirmação; recusa se houver histórico) | ☐ |
| Configurações › Código do gerente | define e troca o código; não mostra o código salvo | ☐ |
| Histórico de auditoria | operações aparecem com usuário, data e motivo; filtros funcionam | ☐ |
| Relatórios › Consulta | as 8 linhas carregam; filtro de datas; exportar CSV; "Comprovantes físicos" avisa quando o servidor não guarda arquivos | ☐ |

## E. Estados de tela e responsividade (todas as telas, nos dois perfis)

| Verificação | G | F | Como foi conferido (Sprint 6) |
|---|---|---|---|
| Carregando, erro com "Tentar novamente", vazio e com dados aparecem nos momentos certos | ☑ | ☑ | Back-end desligado de propósito (`docker stop` do container `backend`) e todas as telas abertas. Dashboard, Clientes, Detalhes do cliente, Limite, Relatórios, Configurações, Usuários e Auditoria mostram o erro com "Tentar novamente". **Corrigido:** Registrar pagamento ficava em "Selecione um cliente" sem aviso; agora mostra o erro e "Tentar novamente". Os comprovantes mostram o erro sem botão (basta recarregar a página). Consulta de relatórios e Comprovante físico só chamam a API depois de uma ação do usuário, e a mensagem aparece nesse momento. |
| Mensagem de erro de formulário aparece junto do campo | ☑ | ☑ | Nova Venda (vencimento, desconto e valor do pagamento no pop-up AJ-01), cadastro de cliente, produto, usuários, limite e código do gerente mostram o erro abaixo do campo e não enviam. **Corrigido:** o login dizia "Nome do usuário", mas o sistema pede e-mail; agora o rótulo é "E-mail", e o campo vazio fica destacado (`aria-invalid`) e recebe o foco. |
| Sem erros no console (F12) | ☑ | ☑ | Com o back-end no ar, as 17 telas abertas nos dois perfis sem erros. Com o back-end fora, só aparecem os 502 esperados. |
| Janela de 390 px sem rolagem horizontal | ☑ | ☑ | Medido `document.documentElement.scrollWidth` em todas as telas a 390 × 844. Tabelas e abas de Configurações rolam dentro do próprio quadro, como previsto. **Corrigido:** (1) com produtos na Nova Venda, o texto oculto "Ações" do cabeçalho da tabela escapava da rolagem e a página ficava com 449 px (`.table-wrap` agora tem `position: relative`); (2) modais com texto longo (confirmações e pop-up AJ-01) passavam da tela (`.modal-overlay` agora tem `grid-template-columns: minmax(0, 1fr)`). |
| Navegação só com o teclado (Tab, Enter, Esc) funciona nos modais | ☑ | ☑ | Venda concluída só pelo teclado até o pop-up AJ-01; Tab percorre os botões com foco visível e fica preso no modal; Esc fecha e o foco volta para o botão que abriu. Campos sem rótulo: **corrigido** o campo de desconto em % da Nova Venda (`aria-labelledby`). Botões só com ícone: todos têm `aria-label`. |

## Registro

| Data | Quem conferiu | Navegador e aparelho | Observações |
|---|---|---|---|
| 06/12/2026 | Equipe de front-end (Sprint 6) | Chromium 156 (navegador embutido do ambiente de desenvolvimento) no Windows 10, em 1280 px e em emulação de celular 390 × 844 | Seção E conferida (e, da seção A, o envio do funcionário para `sem-permissao.html` nas 7 páginas do gerente) com o seed final (`gerente@fiadocontrol.local` e `funcionario@fiadocontrol.local`). Correções descritas na seção E. Aparelhos e navegadores em `10-frontend-compatibilidade.md`. |
