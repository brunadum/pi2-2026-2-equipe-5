# Documentação de interface — Fiado Control

**Tipo:** Knowledge Transfer (KT) — Transferência de conhecimento de interface e design  
**Versão:** 1.0  
**Data:** 005/12/2026  
**Escopo:** protótipo de alta fidelidade e orientações para manutenção da interface.

## 1. Objetivo

Este documento tem como finalidade transferir o conhecimento relacionado à interface do Fiado Control para a empresa e para futuras equipes de desenvolvimento. Reúne os padrões visuais, os componentes, a organização das telas, os estados da interface e as orientações para localizar, editar e evoluir o protótipo, mantendo a consistência visual e funcional do sistema.

O Fiado Control auxilia no gerenciamento de vendas a prazo, clientes, limites de crédito, pagamentos, usuários e informações financeiras. A interface busca facilitar a execução dessas operações e oferecer feedback sobre seus resultados.

A documentação foi elaborada com base nas imagens das 23 telas e estados do protótipo de alta fidelidade. Não foi realizada inspeção do arquivo editável do Figma nem do código-fonte. Os valores aproximados e as recomendações estão identificados ao longo do documento.

## 2. Padrões visuais

### 2.1. Identidade visual e paleta de cores

A identidade visual utiliza azul-marinho no menu lateral, azul nas ações principais, superfícies claras na área de trabalho e cores semânticas para comunicar o estado das operações.

| Cor | HEX de referência (aproximado) | Aplicação |
| --- | --- | --- |
| Azul-marinho | `#0B1A2B` | Menu lateral e botão de entrada |
| Azul principal | `#2563EB` | Botões primários, links, seleção e gráficos |
| Azul escuro de seleção | `#1E3A5F` | Destaque do item ativo no menu lateral |
| Fundo claro | `#F9FBFC` | Fundo das páginas |
| Branco | `#FFFFFF` | Cards, formulários e modais |
| Texto principal | `#111827` | Títulos, rótulos e informações principais |
| Cinza secundário | `#6B7280` | Descrições, legendas e informações auxiliares |
| Verde | `#16A34A` | Sucesso, pagamentos, aprovações e valores positivos |
| Vermelho | `#DC2626` | Erros, inadimplência, venda negada e campos inválidos |
| Amarelo/alaranjado | `#D97706` | Avisos, atenção e indicadores de risco |
| Cinza-azulado | `#BEC9D5` | Painéis de erro e carregamento |



### 2.2. Tipografia

O protótipo utiliza uma tipografia sem serifa, com hierarquia visual entre títulos, subtítulos, rótulos, valores financeiros e textos auxiliares. Títulos e valores de destaque apresentam maior peso visual; textos complementares utilizam tamanho menor e cores neutras.

| Elemento | Padrão observado | Referência sugerida para manutenção* |
| --- | --- | --- |
| Título da página | Maior destaque, peso forte | 24 px / 600–700 |
| Título de seção ou modal | Peso forte, inferior ao título da página | 18 px / 600 |
| Texto comum | Peso regular | 14 px / 400 |
| Rótulos e botões | Legíveis, peso regular ou médio | 14 px / 500 |
| Texto auxiliar | Menor destaque, cor cinza | 12 px / 400 |
| Valores financeiros em destaque | Peso forte, cor conforme o contexto | 20–24 px / 600–700 |


### 2.3. Layout e organização espacial

As telas internas seguem uma estrutura comum:

- Menu lateral vertical à esquerda, com logomarca, atalhos de navegação e identificação do usuário.
- Área principal clara à direita, destinada ao conteúdo de cada funcionalidade.
- Título e descrição da página na parte superior.
- Cards, tabelas, gráficos e formulários organizados conforme a operação.
- Botões de ação posicionados próximos aos elementos relacionados.

As telas de login e autorização apresentam formulários centralizados, sem o menu lateral. Os modais de cadastro e venda negada apresentam um painel central sobre a tela de origem escurecida.

Para novas telas, manter os alinhamentos e espaçamentos existentes.

### 2.4. Iconografia

Os ícones complementam os textos e facilitam o reconhecimento das ações de navegação, busca, cadastro, segurança, confirmação e alertas. O protótipo apresenta ícones simples, predominantemente lineares.

Manter a consistência de tamanho, estilo e espessura dos ícones. A biblioteca utilizada no código não pôde ser identificada pelas imagens e deve ser confirmada antes da inclusão de novos ícones.

### 2.5. Botões e ações

| Variante | Aparência observada | Exemplos |
| --- | --- | --- |
| Primário | Fundo azul e texto branco | Novo cliente, buscar, salvar, confirmar código |
| Entrada | Fundo azul-marinho e texto claro | Entrar |
| Sucesso | Fundo verde e texto branco | Registrar venda, confirmar pagamento, aprovar |
| Crítico | Fundo vermelho ou indicação visual vermelha | Venda negada, ação associada à exceção de crédito |
| Secundário | Texto neutro ou botão discreto | Cancelar, voltar, alterar limite |
| Recuperação | Botão de destaque em painel de erro | Recarregar |

O uso de uma cor deve respeitar o significado da operação. A aprovação de uma exceção de crédito, por exemplo, pode utilizar o botão azul no modal de venda negada, conforme a tela 23.

### 2.6. Responsividade e acessibilidade

As imagens apresentam layouts para desktop e mobile.


## 3. Componentes da interface


| Componente | Finalidade | Telas de referência |
| --- | --- | --- |
| Menu lateral (Sidebar) | Navegar entre Dashboard, Nova Venda, Clientes, Relatórios e Configurações; identificar o usuário | 02, 04, 06, 09, 11 |
| Cabeçalho de página | Exibir título e descrição da funcionalidade | 02, 04–11 |
| Botão (Button) | Executar ações, confirmar ou cancelar operações | 01, 03, 06, 07, 23 |
| Campo de entrada (Input) | Receber dados de autenticação, cadastro, valores e configurações | 01, 03, 11, 12, 20 |
| Campo de senha | Receber credenciais com ocultação de caracteres e indicação de erro | 01, 18 |
| Campo de busca | Localizar clientes e registros | 04, 06, 07 |
| Seletor de opções (Radio/Checkbox/Select) | Selecionar formas de pagamento, permissões, configurações e demais opções | 01, 06, 07, 10, 11 |
| Card de indicador | Destacar saldo, valores a receber e demais indicadores financeiros | 02, 05, 09 |
| Card de formulário | Agrupar campos e ações relacionadas | 01, 08, 11, 19–21 |
| Tabela/listagem | Apresentar clientes, produtos, parcelas, usuários e histórico | 04–07, 10 |
| Indicador de status (Badge/Status) | Identificar situações como em dia, atrasado e pagamento concluído | 02, 04, 05, 15 |
| Modal e sobreposição | Exibir cadastro ou decisão sem abandonar o contexto da página | 03, 12, 23 |
| Abas de configuração | Alternar entre grupos de configurações e usuários | 10, 11 |
| Gráfico de barras | Apresentar dados de vendas, pagamentos e faturamento | 02, 09 |
| Feedback de sucesso | Confirmar que uma venda ou pagamento foi concluído | 15, 16 |
| Painel de erro | Informar falha inesperada ou erro 404 e oferecer recuperação | 13, 22 |
| Indicador de carregamento (Spinner) | Comunicar uma operação em andamento | 14 |
| Validação de campo | Informar credenciais ou código de autorização inválidos | 18, 21 |
| Painel de autorização | Informar ausência de permissão e solicitar autorização do gerente | 19–21 |

### 3.1. Diretrizes de reutilização

- Reutilizar os componentes existentes antes de criar novos elementos.
- Caso existam componentes principais e variantes no Figma, editar suas propriedades compartilhadas quando a mudança precisar refletir em todas as instâncias.
- Manter estilos de botões, campos, cards, tabelas e modais consistentes entre telas.
- Prever estados normal, selecionado, foco, desabilitado, carregando e erro quando aplicáveis.
- Para novos componentes, documentar finalidade, variantes, propriedades, estados e exemplos de uso.

### 3.2. Localização no código-fonte

O repositório e a estrutura real do frontend não foram fornecidos. Para concluir a rastreabilidade técnica dos componentes, registrar neste documento os caminhos reais após consultar o código.

| Grupo | Localização a registrar |
| --- | --- |
| Componentes compartilhados | Diretório real de componentes reutilizáveis |
| Estilos e tema | Arquivo(s) de estilos globais, tokens ou configuração de tema |
| Layout e menu | Arquivo(s) responsáveis pela estrutura de navegação |
| Páginas | Diretório real das telas e rotas |
| Ícones e gráficos | Biblioteca utilizada e arquivos relevantes |

Não criar novos diretórios apenas para corresponder a essa tabela. Utilizar a organização já adotada no projeto.

## 4. Protótipo de alta fidelidade

### 4.1. Localização e acesso

O protótipo do Fiado Control está organizado no Figma em telas numeradas que representam as funcionalidades principais, os estados de retorno das operações e os fluxos de autorização.

- **Ferramenta:** Figma.
- **Link do arquivo editável:** https://www.figma.com/design/Z7P3b2cIGuhyOd50VZN0nd/Fiado-Control-%E2%80%94-10-Telas?node-id=48-352&t=q0DKgdTLBHO076BD-1
- **Responsável pela administração do arquivo:** Laurendo Junior.
- **Permissão:** a visualização permite consultar e editar o design; 


### 4.2. Catálogo de telas

A numeração abaixo segue os títulos exibidos nas imagens do protótipo. O símbolo — indica que não há RF explicitamente indicado no título da tela, não que a funcionalidade esteja sem requisito.

| Nº | Tela/estado | RF indicado no protótipo | Descrição |
| --- | --- | --- | --- |
| 01 | Login | RF14 | Entrada no sistema por usuário e senha. |
| 02 | Dashboard | RF09 | Indicadores, próximas parcelas, gráficos e ações rápidas. |
| 03 | Cadastro rápido de cliente | RF03 | Modal para cadastrar um cliente. |
| 04 | Clientes | RF02 | Listagem, busca e consulta de clientes. |
| 05 | Detalhes do cliente | RF04 | Dados do cliente, informações de crédito e histórico financeiro. |
| 06 | Nova venda | RF01 | Seleção de cliente, produtos, valores e condições de pagamento. |
| 07 | Pagamentos / Baixas | RF05 | Consulta de parcelas e registro de pagamento. |
| 08 | Controle de limite / Aprovação | RF06 / RF07 | Alteração de limite e análise de solicitações de exceção. |
| 09 | Relatórios / Dashboard financeiro | RF09 / RF11 / RF12 | Indicadores, gráficos financeiros e relatórios. |
| 10 | Usuários | RF08 | Consulta de membros da equipe e cadastro/edição de usuários. |
| 11 | Configurações | RF10 | Configuração de juros, limites e demais parâmetros. |
| 12 | Cadastro de usuário | RF03 | Modal de cadastro de novo usuário. |
| 13 | Erro | — | Estado de erro inesperado com opção de recarregar. |
| 14 | Carregando | — | Estado de carregamento com indicador de progresso. |
| 15 | Pagamento concluído | RF07 | Confirmação e informações do pagamento realizado. |
| 16 | Venda registrada | RF01 | Confirmação da venda e próximos passos. |
| 17 | Venda negada | RF01 e RF06 | Indicação de que a venda não pode prosseguir normalmente. |
| 18 | Usuário/senha inválidos | RF14 | Indicação de erro nas credenciais de login. |
| 19 | Usuário sem permissão | RF14 | Restrição de acesso e opção de solicitar código do gerente. |
| 20 | Código do gerente | RF08 | Solicitação de autorização por código. |
| 21 | Código do gerente inválido | — | Feedback de código incorreto e possibilidade de nova tentativa. |
| 22 | Error 404 | — | Estado de página não encontrada com opção de recarregar. |
| 23 | Venda negada — Opções para continuar | RF08 | Modal com opções de aprovar a venda ou pagar parcela antes de prosseguir. |


## 5. Como editar o protótipo no Figma

### 5.1. Acesso e alteração de uma tela existente

1. Acessar o link do arquivo de design informado na seção 4.1.
2. Entrar em uma conta do Figma com permissão de edição.
3. Localizar a página que contém o protótipo de alta fidelidade.
4. Identificar a tela pelo número e pelo nome no painel Layers (Camadas).
5. Antes de alterações relevantes, preservar a versão anterior por meio do histórico de versões, se disponível, ou duplicar o frame para testes.
6. Selecionar os elementos que precisam ser alterados.
7. Utilizar a aba Design para editar textos, dimensões, cores, alinhamentos, espaçamentos e propriedades dos elementos.
8. Reutilizar estilos, variáveis e componentes existentes, caso estejam disponíveis no arquivo.
9. Na aba Prototype, revisar as conexões e interações afetadas pela alteração.
10. Abrir o modo de apresentação e testar a tela, seus estados e os caminhos de ida e retorno.
11. Registrar a alteração e comunicar a equipe responsável pela implementação.

### 5.2. Edição de um componente compartilhado

1. Selecionar a instância do componente que precisa ser alterado.
2. Caso seja uma instância de componente, localizar o componente principal (Go to main component, quando disponível).
3. Definir se a alteração deve afetar todas as instâncias ou apenas a tela selecionada.
4. Editar o componente principal para mudanças globais ou utilizar propriedades/variantes da instância para mudanças locais.
5. Revisar as telas afetadas e validar os estados e fluxos associados.

### 5.3. Criação de novas telas

1. Identificar o requisito funcional ou a necessidade que originou a nova tela.
2. Duplicar um frame de estrutura semelhante ou criar um frame com as mesmas dimensões de referência.
3. Reutilizar o layout, o menu lateral, a tipografia e os componentes adequados.
4. Utilizar a paleta semântica e preservar o padrão de espaçamentos.
5. Incluir os estados necessários, como carregamento, vazio, sucesso, erro e ausência de permissão, conforme aplicável.
6. Nomear o frame seguindo a numeração e o padrão do protótipo: `Número — Nome da tela RFxx`, quando houver requisito associado.
7. Configurar as interações e os destinos na aba Prototype.
8. Testar a navegação e solicitar revisão da equipe responsável.
9. Atualizar o catálogo de telas, a documentação de interface e a matriz de rastreabilidade, quando aplicável.

## 6. Estados e feedback da interface

O sistema apresenta estados específicos para orientar o usuário durante e após uma operação. A manutenção deve preservar as seguintes distinções:

| Estado | Referência | Orientação |
| --- | --- | --- |
| Carregamento | Tela 14 | Informar que uma operação está em andamento; evitar envios duplicados. |
| Sucesso | Telas 15 e 16 | Confirmar a conclusão e orientar o próximo passo. |
| Erro inesperado | Tela 13 | Informar a falha e oferecer opção de recuperação. |
| Credenciais inválidas | Tela 18 | Indicar que os dados de login não foram aceitos. |
| Sem permissão | Tela 19 | Informar a restrição e apresentar a alternativa de autorização quando prevista. |
| Código inválido | Tela 21 | Indicar erro e permitir uma nova tentativa conforme as regras de segurança. |
| Página não encontrada | Tela 22 | Apresentar o erro 404 e oferecer a ação de recuperação. |
| Venda negada | Telas 17 e 23 | Explicar a restrição e apresentar as alternativas previstas para continuar. |
| Vazio (recomendação) | Não identificado nas imagens | Informar ausência de registros e oferecer ação pertinente, quando aplicável. |

As validações de segurança, permissões e limites devem ser implementadas no sistema conforme os requisitos; o protótipo visual não garante sua execução.

## 7. Orientações para manutenção do frontend

O protótipo deve ser utilizado como referência visual para a implementação, em conjunto com os requisitos e as regras de negócio. Uma alteração no Figma não modifica automaticamente o sistema em produção.

Antes de realizar mudanças na interface implementada:

1. Identificar a tela, o requisito associado e o componente correspondente no código.
2. Conferir os estilos e componentes já existentes no frontend.
3. Realizar a mudança preservando o padrão visual e as regras de negócio.
4. Validar os fluxos principais, erros, permissões e estados de retorno afetados.
5. Revisar as alterações de código e atualizar o protótipo quando necessário.
6. Registrar a mudança em uma issue ou no mecanismo de acompanhamento utilizado pela equipe, vinculando a tela e o requisito, quando aplicável.
7. Atualizar esta documentação quando houver mudanças nos padrões ou componentes.


## 8. Registro de alterações

| Data | Versão | Descrição |
| --- | --- | --- |
| 07/12/2026 | 1.0 | Elaboração da documentação inicial de interface com base nas imagens do protótipo de alta fidelidade disponibilizadas na plataforma Figma. |

---


