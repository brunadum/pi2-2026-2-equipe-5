# 10 — Front-end: aparelhos e navegadores testados e limitações conhecidas

## Objetivo

Registrar em quais aparelhos e navegadores o front-end da v1.0 foi testado, o resultado de cada teste, as limitações já conhecidas (com o motivo) e como repetir os testes. Use sempre os dados sintéticos do seed.

## 1. Aparelhos e navegadores testados

| Aparelho / modelo | Sistema | Navegador e versão | Largura da tela | Resultado |
|---|---|---|---|---|
| Notebook (desenvolvimento) | Windows 10 Pro 22H2 | Chromium 156 (navegador embutido do ambiente de desenvolvimento) | 1280 px | OK: todas as telas nos dois perfis, sem erros no console |
| Notebook, em modo dispositivo | Windows 10 Pro 22H2 | Chromium 156, emulação de celular (agente Android) | 390 × 844 | OK depois das correções da Sprint 6 (ver `09`, seção E) |
| Computador | Windows | Google Chrome (versão: ____ ) | ____ | ☐ a preencher |
| Computador | Windows | Microsoft Edge (versão: ____ ) | ____ | ☐ a preencher |
| Celular real (modelo: ____ ) | Android / iOS (versão: ____ ) | ____ | ____ | ☐ a preencher |

Para descobrir a versão do navegador: Chrome em `chrome://version`, Edge em `edge://version`. No celular, use o menu do navegador › Configurações › Sobre.

## 2. Limitações conhecidas

| Limitação | Motivo | O que fazer |
|---|---|---|
| A sessão some ao fechar a aba ou o navegador | O token fica em `sessionStorage` por segurança (`07`, seção 4) | Entrar de novo; é o comportamento esperado |
| Navegadores antigos (Internet Explorer, Chrome/Edge anteriores a 2023, Safari anterior ao 15.4) não são suportados | O código usa JavaScript moderno (`?.`, `??`, `async/await`) e o seletor CSS `:has()` | Usar Chrome, Edge, Firefox ou Safari atualizados |
| Em telas estreitas, tabelas largas e as abas de Configurações rolam para o lado dentro do próprio quadro | Há colunas demais para caber em 390 px; a página em si não rola | Arrastar a tabela para o lado; previsto no layout |
| Comprovante de venda aprovada por exceção (AJ-01 ou Limite de Crédito) sai sem a lista de produtos | O back-end grava os itens só de vendas aprovadas na hora; a venda recusada que vira exceção não guarda os itens | Limitação do back-end (Backend 2); o total, as parcelas e o cliente aparecem corretos |
| Se a aprovação pelo código do gerente demorar mais de 120 s, a venda fica pendente | O token do código do gerente vale 120 s (`07`, seção 4) | O gerente decide a solicitação em Limite de Crédito |
| O anexo de comprovante físico responde 503 em ambiente local sem Supabase | As variáveis `SUPABASE_*` são opcionais no desenvolvimento (`02-variaveis-ambiente.md`) | Preencher as variáveis para testar o anexo |
| Fonte Inter carregada do Google Fonts | Sem internet, o navegador usa a fonte padrão do sistema | Nenhuma ação: o layout continua funcionando |
| Imprimir comprovante depende da janela de impressão do navegador | O front usa `window.print()` | No celular, use "Compartilhar › Imprimir" ou salve em PDF |

## 3. Como repetir os testes

1. Suba o sistema do zero (`01-instalacao.md`) e entre com `gerente@fiadocontrol.local` e com `funcionario@fiadocontrol.local` (senhas em `05-usuarios-perfis.md`).
2. **Computador:** abra o front no Chrome e no Edge e siga a lista do `09-frontend-conferencia-perfis.md`.
3. **Modo dispositivo:** F12 › ícone de celular (Ctrl+Shift+M) › Dimensions "Responsive" com 390 × 844. Percorra todas as telas e confira se não há rolagem horizontal da página. No console, `document.documentElement.scrollWidth` deve dar 390.
4. **Celular real:** com o computador e o celular na mesma rede Wi-Fi, abra `http://<IP-do-computador>/pages/login.html` (o `config.js` usa `/api` para endereços `192.168.*`). Descubra o IP com `ipconfig`.
5. **Estados de erro:** `docker compose stop backend`, recarregue as telas e confira o "Tentar novamente"; depois `docker compose start backend` e clique em "Tentar novamente".
6. **Teclado:** percorra as telas só com Tab, Shift+Tab, Enter e Esc. O foco precisa estar sempre visível, e nos modais o Tab não pode sair do modal.
7. Anote o resultado na tabela da seção 1 e no "Registro" do `09`.
