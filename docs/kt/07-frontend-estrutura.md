# 07 — Front-end: estrutura, acesso à API, autenticação e como adicionar uma tela

## Objetivo

Explicar como o front-end do Fiado Control está organizado, como ele conversa com a API, como a autenticação funciona e como incluir uma nova tela, para que qualquer pessoa consiga manter o código sem depender da equipe original.

## 1. Tecnologias e princípios

- HTML, CSS e JavaScript puros. Não há framework, `npm` nem etapa de build.
- Cada tela é um arquivo `.html` em `front_end/pages/`, com um `.js` próprio em `front_end/js/pages/` e, quando necessário, um `.css` em `front_end/css/pages/`.
- Todo o código compartilhado fica em um único objeto global chamado `window.FC` (por exemplo `FC.api`, `FC.auth`, `FC.ui`, `FC.format`). Cada arquivo é uma função que se executa sozinha e adiciona o seu pedaço ao `FC`.
- A ordem dos `<script>` no HTML importa: um arquivo só pode usar o que foi carregado antes dele.
- Em produção a pasta é servida pelo Nginx (container `frontend`). O Nginx também repassa `/api/` para o back-end (`front_end/nginx.conf`) e mostra `404.html` nas rotas inexistentes.

## 2. Estrutura de pastas

```text
front_end/
├── Dockerfile, nginx.conf, 404.html, index.html
├── pages/                  uma tela por arquivo (login, dashboard, clientes, nova-venda...)
├── css/
│   ├── global.css          variáveis de cor, tipografia, reset
│   ├── layout.css          menu lateral e área principal
│   ├── components.css      botões, campos, tabelas, modais, avisos
│   ├── autorizacao.css, anexo-fisico.css    estilos de componentes compartilhados
│   └── pages/              estilos exclusivos de cada tela
├── js/
│   ├── config.js           endereço da API (FC_CONFIG.API_BASE_URL)
│   ├── login.js            tela de login
│   ├── services/           camada de acesso à API (um arquivo por assunto)
│   ├── shared/             auth.js, ui.js, autorizacao.js, anexo-fisico.js
│   ├── components/         pedaços reutilizáveis de tela (busca de cliente, modal de produto...)
│   ├── utils/              format.js, masks.js, validators.js, zip.js
│   └── pages/              um script por tela
└── assets/                 ícones e imagens
```

Regra prática: **services** conversam com a API e não mexem na tela; **pages** montam a tela e chamam os services; **shared/components** são usados por várias telas.

## 3. Camada de acesso à API

### 3.1 Endereço da API
`js/config.js` define `FC_CONFIG.API_BASE_URL`: `/api` quando a página abre em `localhost`, `127.0.0.1` ou `192.168.*` (o Nginx repassa para o back-end), e a URL de produção nos demais casos.

### 3.2 `FC.api` (`js/services/api.js`)
- `FC.api.request(caminho, { method, body, headers, signal })` chama a API e devolve o JSON. Envia automaticamente `Authorization: Bearer <token>`. Se `body` for um objeto, vai como JSON; se for `FormData` (envio de arquivo), vai como multipart.
- `FC.api.baixar(caminho, nome)` baixa um arquivo (CSV, por exemplo) já com o token; `FC.api.obterBlob(caminho)` devolve o arquivo sem baixar.
- Erros viram `FC.api.ApiError` com os campos `status`, `codigo` (o campo `erro` da API), `mensagem`, `dados` e `rede` (verdadeiro quando o servidor não respondeu).
- Tratamento centralizado: **401** com token enviado leva ao login (sessão expirada); **403** vira "Você não tem permissão para realizar esta ação.".
- `erro.naoImplementado` é verdadeiro para 404 sem corpo ou 405. Na v1.0 todas as rotas usadas pelo front existem; a propriedade continua no código como proteção, para o caso de o front ser publicado contra um back-end mais antigo (ver seção 6).

### 3.3 Services
Cada arquivo em `js/services/` agrupa as chamadas de um assunto:

| Arquivo | Assunto |
|---|---|
| `clientes.js` | clientes, saldo, histórico, parcelas, limite, vendas, pagamentos, exceções |
| `operacoes.js` | cancelar venda, estornar pagamento, desconto, bloquear crédito (exigem motivo) |
| `usuarios.js` | listar, criar, editar, inativar/reativar usuários |
| `produtos.js` | catálogo de produtos |
| `codigo-gerente.js` | código de 6 dígitos do gerente e emissão do token de autorização |
| `auditoria.js` | histórico de auditoria |
| `relatorios.js` | relatórios e exportação CSV |
| `comprovantes.js` | comprovantes de venda e de pagamento |
| `comprovantes-fisicos.js` | foto/PDF do comprovante da loja (ver seção 6) |
| `enderecos.js` | sugestão de rua/bairro ao cadastrar cliente (ViaCEP, com Nominatim de reserva) |

Os services traduzem códigos de erro da API em mensagens simples para o usuário. Para mudar um texto de erro, procure o `codigo` no service correspondente.

## 4. Como a autenticação funciona

1. Em `login.html`, `js/login.js` envia `POST /api/login/` com e-mail e senha.
2. A resposta traz `token` (JWT), `perfil` (`ADMIN` ou `COMUM`) e `nome`. Eles são guardados em `sessionStorage` (somem ao fechar a aba).
3. O usuário é levado para `dashboard.html` (gerente) ou `nova-venda.html` (funcionário).
4. Toda página interna carrega `js/shared/auth.js` **no `<head>`**, antes de qualquer outro script. Ele:
   - manda para o login quem não tem token ou cujo token venceu (a validade é lida do próprio JWT);
   - manda para `sem-permissao.html` quem abre uma página que o perfil não pode usar (lista `PAGINAS_GERENTE`);
   - preenche nome e perfil no menu lateral, esconde do menu os itens proibidos e cria o botão "Sair do sistema", que abre um modal de confirmação antes de encerrar a sessão.
5. `ADMIN` é tratado como **gerente**; qualquer outro perfil, como **funcionário**. `FC.auth.pode("limite")` e o atributo `data-somente="gerente"` escondem botões que só o gerente usa.
6. **Esconder não é proteger.** Quem decide é sempre o back-end (403). O front só evita mostrar o que não funciona.

### Código do gerente (autorização de operações restritas)
Para ações como cadastrar usuário ou, quando feitas por funcionário, cancelar venda, estornar pagamento, alterar limite e aprovar uma venda com restrição na Nova Venda (seção 6.1), o front chama `FC.autorizacao.exigir()`. A página precisa carregar `css/autorizacao.css`, `js/services/codigo-gerente.js` e `js/shared/autorizacao.js`:
- gerente logado passa direto;
- funcionário vê "sem permissão" e pode informar o código de 6 dígitos;
- o front envia `POST /api/autorizacoes/gerente` e recebe um `token_autorizacao` válido por 120 s, que segue no cabeçalho `X-Autorizacao-Gerente` da operação;
- `exigir({ forcar: true })` pede o código mesmo para o gerente (usado ao cadastrar usuário).

## 5. Como adicionar uma tela, passo a passo

Exemplo: tela "Fornecedores" (`fornecedores.html`).

1. **Copie uma tela parecida** de `pages/` (por exemplo `usuarios.html`) para `pages/fornecedores.html`. Ela já traz menu lateral, cabeçalho e os `<link>` de CSS.
2. **Ajuste o `<head>`**: título, e mantenha `<script src="../js/shared/auth.js"></script>` como primeiro script.
3. **Crie o estilo** em `css/pages/fornecedores.css` (se precisar) e inclua o `<link>`.
4. **Crie o service** `js/services/fornecedores.js` com o padrão:
   ```js
   (function () {
     const FC = (window.FC = window.FC || {});
     const { request } = FC.api;
     const listar = () => request("/fornecedores");
     FC.fornecedores = { listar };
   })();
   ```
5. **Crie o script da tela** `js/pages/fornecedores.js` (também uma função autoexecutável) que chama `FC.ui.initSidebar()` e usa `FC.fornecedores.listar()`.
6. **Inclua os scripts no fim do HTML, nesta ordem**: `config.js`, `utils/format.js`, `shared/ui.js`, `services/api.js`, o seu service e, por último, o script da tela.
7. **Mostre os quatro estados** da tela: carregando, erro (com "Tentar novamente"), vazio e com dados. Copie os blocos `state-box` de `usuarios.html`.
8. **Escape todo texto vindo da API** com `FC.format.escapeHtml` antes de usar em `innerHTML`.
9. **Menu**: adicione um `<a class="nav-link" href="fornecedores.html">` na `<nav class="main-nav">` de cada página onde o item deve aparecer.
10. **Permissão**: se a tela for só do gerente, inclua `"fornecedores.html"` em `PAGINAS_GERENTE` no `js/shared/auth.js`. Confirme que o back-end também devolve 403 ao funcionário.
11. **Documente**: acrescente a linha da tela em `docs/kt/08-frontend-telas.md`.
12. **Teste** com um gerente e um funcionário (seção "Como testar").

## 6. Comprovantes físicos (observação para quem mantém)

As rotas `POST /comprovantes-fisicos`, `GET /comprovantes-fisicos` e `GET /comprovantes-fisicos/{id}/arquivo` existem no back-end desde o PR #144 (contrato em `docs/api/comprovantes-fisicos.md`). `FC.comprovantesFisicos` envia o arquivo por `FormData` e a consulta de relatórios lista e baixa os anexos por essas rotas.

O service ainda guarda um modo de reserva: se o servidor responder que a rota não existe (`erro.naoImplementado`), os arquivos ficam no próprio navegador (IndexedDB) e a tela mostra um aviso amarelo. Com o back-end da v1.0 esse modo não é usado; ele só aparece se o front for apontado para um back-end anterior ao PR #144.

## 6.1 Venda com restrição de crédito (AJ-01)

Ajuste pedido pelo cliente na validação de 23/11/2026. Quando o cliente da venda está com o limite excedido ou com parcela em atraso, `js/pages/nova-venda.js` abre o pop-up `#modal-restricao` em vez de mostrar só "Venda rejeitada":

- **Aprovar venda**: chama `FC.autorizacao.exigir()` (gerente passa direto; funcionário informa o código), envia `POST /vendas` (o back-end recusa com 422 e devolve `excecao.id_excecao`) e em seguida `PUT /excecoes/{id}/aprovar` com o cabeçalho `X-Autorizacao-Gerente`, por `FC.clientes.decidirExcecao(excecao, "aprovar", { autorizacao })`. Se a aprovação falhar, a solicitação fica pendente para o gerente decidir no Limite de Crédito.
- **Pagar parcela antes**: lista as parcelas abertas (`GET /clientes/{id}/parcelas`, atrasadas primeiro), registra o pagamento (`POST /pagamentos`), relê o saldo (`GET /clientes/{id}/saldo`) e confere de novo a restrição. Se ainda houver restrição, o pop-up volta com os números atualizados; se não, a tela avisa e a venda é registrada normalmente.
- **Cancelar**: fecha o pop-up sem registrar nada.

Crédito bloqueado não admite exceção (regra do back-end) e continua indo para a tela "Venda não aprovada".

## 7. Como testar uma alteração

1. Suba o sistema (`01-instalacao.md`) e abra o endereço do front.
2. Entre com o gerente e com o funcionário do seed (`05-usuarios-perfis.md`) e percorra a tela alterada nos dois perfis.
3. Abra o console do navegador (F12): não pode haver erros em vermelho.
4. Reduza a janela para ~390 px e confira que não aparece rolagem horizontal.
5. Siga a lista de `09-frontend-conferencia-perfis.md`.
