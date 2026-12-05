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

| Verificação | G | F |
|---|---|---|
| Carregando, erro com "Tentar novamente", vazio e com dados aparecem nos momentos certos | ☐ | ☐ |
| Mensagem de erro de formulário aparece junto do campo | ☐ | ☐ |
| Sem erros no console (F12) | ☐ | ☐ |
| Janela de 390 px sem rolagem horizontal | ☐ | ☐ |
| Navegação só com o teclado (Tab, Enter, Esc) funciona nos modais | ☐ | ☐ |

## Registro

| Data | Quem conferiu | Navegador e aparelho | Observações |
|---|---|---|---|
|  |  |  |  |
