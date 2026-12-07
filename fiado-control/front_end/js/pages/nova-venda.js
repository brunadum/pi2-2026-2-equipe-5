
(function () {
  const FC = window.FC;
  const {
    moeda,
    arredondar,
    cpf: formatarCpf,
    dataBR,
    hojeISO,
    escapeHtml
  } = FC.format;

  const masks = FC.masks;
  const $ = (id) => document.getElementById(id);

  const MAX_PARCELAS = 12;
  const DIAS_PADRAO_VENCIMENTO = 30;

  const el = {
    grid: $("venda-grid"),
    titulo: $("titulo-pagina"),
    subtitulo: $("subtitulo-pagina"),
    aviso: $("aviso-local"),
    avisoTexto: $("aviso-local-texto"),
    busca: $("cli-busca"),
    buscaLista: $("cli-busca-lista"),
    buscaBtn: $("btn-buscar"),
    buscaErro: $("cli-busca-erro"),
    infoCpf: $("info-cpf"),
    infoLimite: $("info-limite"),
    infoDisp: $("info-disponivel"),
    alertaCredito: $("alerta-credito"),
    itens: $("itens-body"),
    itensVazio: $("itens-vazio"),
    form: $("form-venda"),
    parcelas: $("parcelas"),
    vencimento: $("vencimento"),
    vencDica: $("vencimento-dica"),
    vencErro: $("vencimento-erro"),
    previstas: $("parcelas-previstas"),
    descValor: $("desc-valor"),
    descPct: $("desc-pct"),
    descErro: $("desc-erro"),
    descTipos: document.querySelectorAll("[data-desc-tipo]"),
    subtotal: $("tot-subtotal"),
    desconto: $("tot-desconto"),
    total: $("tot-total"),
    alerta: $("venda-alerta"),
    ok: $("venda-ok"),
    requisito: $("requisito"),
    cancelar: $("btn-cancelar"),
    registrar: $("btn-registrar"),
    opcoes: $("painel-opcoes"),
    resultado: $("painel-resultado"),
  };

  const state = {
    cliente: null,
    resumo: null,
    itens: [],
    modalidade: "fiado",
    nParcelas: 1,
    descTipo: "valor",
    enviando: false,
    fase: "edicao",
    tocouVenc: false,
  };

  let consultaCliente = 0;

  FC.ui.initSidebar();

  const somaItens = () =>
    arredondar(
      state.itens.reduce(
        (s, i) => s + arredondar(i.preco * i.qtd),
        0
      )
    );

  function lerPct() {
    const t = el.descPct.value
      .replace(/[^\d,]/g, "")
      .replace(",", ".");

    return t ? Number(t) : 0;
  }

  function valorDesconto() {
    const sub = somaItens();

    if (state.descTipo === "pct") {
      return arredondar(sub * (lerPct() / 100));
    }

    return masks.valorMoeda(el.descValor) || 0;
  }

  function totais() {
    const subtotal = somaItens();
    const desconto = valorDesconto();

    return {
      subtotal,
      desconto,
      total: arredondar(subtotal - desconto),
    };
  }

  function erroDesconto() {
    const { subtotal, desconto } = totais();

    if (state.descTipo === "pct" && lerPct() > 100) {
      return "O desconto não pode passar de 100%.";
    }

    if (desconto > 0 && subtotal === 0) {
      return "Adicione produtos antes de aplicar desconto.";
    }

    if (desconto >= subtotal && desconto > 0) {
      return "O desconto deve ser menor que o subtotal da venda.";
    }

    return "";
  }

  function bloqueio() {
    if (!state.cliente || !state.resumo) return null;

    const r = state.resumo;

    if (r.credito_bloqueado) {
      return {
        codigo: "credito_bloqueado",
        texto: "O crédito deste cliente está bloqueado.",
      };
    }

    if (r.possui_parcelas_atrasadas) {
      return {
        codigo: "parcelas_em_atraso",
        texto: "Este cliente possui parcelas em atraso.",
      };
    }

    const { total } = totais();

    if (total > r.limite_disponivel + 0.001) {
      return {
        codigo: "limite_credito_excedido",
        texto:
          `O total da venda (${moeda(total)}) excede ` +
          `o limite disponível do cliente (${moeda(r.limite_disponivel)}).`,
      };
    }

    return null;
  }

  function numeroDeParcelas() {
    return state.modalidade === "fiado"
      ? 1
      : state.nParcelas;
  }

  function dataMinima() {
    return hojeISO();
  }

  function erroVencimento() {
    const v = el.vencimento.value;

    if (!v) {
      return "Informe a data do primeiro vencimento.";
    }

    if (
      !/^\d{4}-\d{2}-\d{2}$/.test(v) ||
      Number.isNaN(Date.parse(v))
    ) {
      return "Data inválida.";
    }

    if (v < dataMinima()) {
      return "O vencimento não pode ser anterior a hoje.";
    }

    return "";
  }

  function renderItens() {
    el.itensVazio.hidden = state.itens.length > 0;

    el.itens.closest(".table-wrap").hidden =
      state.itens.length === 0;

    el.itens.innerHTML = state.itens
      .map(
        (it, i) => `
        <tr data-i="${i}">
          <td class="cell-ink">
            ${escapeHtml(it.nome)}
          </td>

          <td class="cell-center">
            <div class="stepper stepper-sm" data-edicao>
              <button
                type="button"
                data-qtd="-1"
                aria-label="Diminuir quantidade de ${escapeHtml(it.nome)}"
                ${it.qtd <= 1 ? "disabled" : ""}
              >−</button>

              <input
                type="text"
                inputmode="numeric"
                value="${it.qtd}"
                maxlength="4"
                aria-label="Quantidade de ${escapeHtml(it.nome)}"
              >

              <button
                type="button"
                data-qtd="1"
                aria-label="Aumentar quantidade de ${escapeHtml(it.nome)}"
                ${it.qtd >= 9999 ? "disabled" : ""}
              >+</button>
            </div>

            <span class="qtd-fixa">${it.qtd}</span>
          </td>

          <td class="cell-right cell-ink">
            ${moeda(it.preco)}
          </td>

          <td class="cell-right cell-strong">
            ${moeda(arredondar(it.preco * it.qtd))}
          </td>

          <td class="cell-right col-acoes" data-edicao>
            <div class="row-actions">
              <button
                class="icon-btn"
                type="button"
                data-acao="editar"
                title="Editar item"
                aria-label="Editar ${escapeHtml(it.nome)}"
              >
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M4 20h4L19 9a2.1 2.1 0 0 0-3-3L5 17v3Z"/>
                  <path d="m14 7 3 3"/>
                </svg>
              </button>

              <button
                class="icon-btn danger"
                type="button"
                data-acao="remover"
                title="Remover item"
                aria-label="Remover ${escapeHtml(it.nome)}"
              >
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3"/>
                </svg>
              </button>
            </div>
          </td>
        </tr>
      `
      )
      .join("");
  }

  function renderParcelasSelect() {
    const total = totais().total;
    const centavos = Math.round(Math.max(0, total) * 100);
    const fiado = state.modalidade === "fiado";

    let html = "";

    for (let n = 1; n <= MAX_PARCELAS; n++) {
      const rotulo =
        n === 1
          ? "1x (Única)"
          : `${n}x de ${moeda(Math.floor(centavos / n) / 100)}`;

      html += `
        <option
          value="${n}"
          ${n === (fiado ? 1 : state.nParcelas) ? "selected" : ""}
        >
          ${rotulo}
        </option>
      `;
    }

    el.parcelas.innerHTML = html;
    el.parcelas.disabled = fiado || state.enviando;
  }

  function renderPrevistas() {
    const n = numeroDeParcelas();
    const total = totais().total;

    if (n < 2 || total <= 0 || erroVencimento()) {
      el.previstas.hidden = true;
      return;
    }

    const centavos = Math.round(total * 100);
    const base = Math.floor(centavos / n);

    el.previstas.innerHTML = Array.from(
      { length: n },
      (_, i) => {
        const valor =
          (i < n - 1
            ? base
            : centavos - base * (n - 1)) / 100;

        const vencimento = FC.clientes.somarMeses(
          el.vencimento.value,
          i
        );

        return `
          <li>
            <span>${i + 1}/${n} · ${dataBR(vencimento)}</span>
            <strong>${moeda(valor)}</strong>
          </li>
        `;
      }
    ).join("");

    el.previstas.hidden = false;
  }

  function renderTotais() {
    const { subtotal, desconto, total } = totais();

    el.subtotal.textContent = moeda(subtotal);
    el.desconto.textContent = moeda(desconto);
    el.total.textContent = moeda(Math.max(0, total));

    const b = bloqueio();

    el.total.classList.toggle("is-alerta", !!b);

    $("painel-produtos").classList.toggle(
      "is-alerta",
      !!b
    );

    el.infoDisp.classList.toggle(
      "is-alerta",
      !!b && b.codigo === "limite_credito_excedido"
    );
  }

  function renderCliente() {
    const c = state.cliente;
    const r = state.resumo;

    el.infoCpf.textContent =
      c ? formatarCpf(c.cpf) : "—";

    el.infoLimite.textContent =
      r ? moeda(r.limite_credito) : "—";

    el.infoDisp.textContent =
      r ? moeda(r.limite_disponivel) : "—";

    el.infoDisp.classList.toggle(
      "is-ok",
      !!r && !bloqueio()
    );

    const b = bloqueio();

    el.alertaCredito.hidden = !b;

    el.alertaCredito.textContent = !b
      ? ""
      : b.codigo === "credito_bloqueado"
        ? `${b.texto} A venda não pode ser aprovada enquanto o crédito estiver bloqueado.`
        : `${b.texto} Ao continuar, peça a aprovação do gerente ou receba uma parcela antes.`;
  }

  function atualizarFormulario() {
    renderTotais();
    renderCliente();

    const falta = [];

    if (!state.cliente) {
      falta.push("Selecione um cliente");
    } else if (!state.resumo) {
      falta.push("Carregando dados do cliente…");
    }

    if (!state.itens.length) {
      falta.push("Adicione ao menos um produto");
    }

    const eDesc = erroDesconto();

    el.descErro.textContent = eDesc;
    el.descErro.hidden = !eDesc;

    el.descErro.closest(".form-field").classList.toggle(
      "has-error",
      !!eDesc
    );

    if (eDesc) {
      falta.push("Corrija o desconto");
    }

    if (
      state.itens.length &&
      !eDesc &&
      totais().total <= 0
    ) {
      falta.push("O total da venda deve ser maior que zero");
    }

    const eVenc = erroVencimento();

    el.vencErro.textContent =
      state.tocouVenc ? eVenc : "";

    el.vencErro.hidden =
      !(state.tocouVenc && eVenc);

    el.vencimento.closest(".form-field").classList.toggle(
      "has-error",
      state.tocouVenc && !!eVenc
    );

    if (eVenc) {
      falta.push("Informe um vencimento válido");
    }

    const b = bloqueio();

    el.registrar.disabled =
      state.enviando ||
      state.fase !== "edicao" ||
      falta.length > 0;

    el.registrar.textContent = !b
      ? "Registrar venda"
      : b.codigo === "credito_bloqueado"
        ? "Enviar para aprovação"
        : "Continuar venda";

    el.registrar.classList.toggle("btn-success", !b);
    el.registrar.classList.toggle("btn-danger", !!b);

    el.requisito.textContent =
      falta.length ? falta[0] + "." : "";

    el.requisito.hidden = !falta.length;

    renderPrevistas();
  }

  function atualizarTudo() {
    renderItens();
    renderParcelasSelect();
    atualizarFormulario();
  }

  function dicaVencimento() {
    el.vencDica.textContent =
      numeroDeParcelas() > 1
        ? "As demais parcelas vencem a cada mês, no mesmo dia."
        : "Data em que o cliente deve pagar.";

    $("lbl-vencimento").textContent =
      numeroDeParcelas() > 1
        ? "Vencimento da 1ª parcela"
        : "Vencimento";
  }

  function vencimentoPadrao() {
    const d = new Date();

    d.setDate(
      d.getDate() + DIAS_PADRAO_VENCIMENTO
    );

    const p = (n) => String(n).padStart(2, "0");

    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
  }

  async function selecionarCliente(cliente) {
    if (state.enviando) return;

    const consulta = ++consultaCliente;

    state.cliente = cliente;
    state.resumo = null;

    el.buscaErro.hidden = true;
    el.ok.hidden = true;

    atualizarFormulario();

    try {
      const resumo =
        await FC.clientes.obterResumo(cliente);

      if (consulta !== consultaCliente) return;

      state.resumo = resumo;

      const aviso = FC.clientes.avisoLocal();

      el.aviso.hidden = !aviso;
      el.avisoTexto.textContent = aviso;
    } catch (e) {
      if (consulta !== consultaCliente) return;

      state.cliente = null;
      state.resumo = null;

      el.buscaErro.textContent =
        e.mensagem ||
        "Não foi possível carregar os dados do cliente.";

      el.buscaErro.hidden = false;
    }

    atualizarTudo();
  }

  const busca = FC.clienteBusca.criar({
    input: el.busca,
    botao: el.buscaBtn,
    lista: el.buscaLista,

    aoSelecionar: selecionarCliente,

    aoLimpar: () => {
      if (state.enviando) return;

      consultaCliente++;

      state.cliente = null;
      state.resumo = null;

      atualizarTudo();
    },

    aoCadastrar: () => {
      if (!state.enviando && state.fase === "edicao") {
        FC.cadastroCliente.abrir();
      }
    },
  });

  FC.cadastroCliente.init({
    obterCpfs: () =>
      new Set(
        busca.obterClientes().map((c) => c.cpf)
      ),

    aoCadastrar: async (cliente) => {
      await busca.recarregar();
      busca.selecionar(cliente);
    },

    aoEditar: () => {},
  });

  $("btn-cadastro-rapido").addEventListener("click", () => {
    if (!state.enviando && state.fase === "edicao") {
      FC.cadastroCliente.abrir();
    }
  });

  FC.produtos.carregar().catch((e) => {
    console.error("Erro ao carregar catálogo de produtos:", e);

    FC.ui.toast(
      "Não foi possível carregar o catálogo de produtos.",
      "erro"
    );
  });

  FC.produtoModal.init({
    aoSalvar(item, indice) {
      if (state.enviando || state.fase !== "edicao") {
        return;
      }

      if (indice != null) {
        state.itens[indice] = item;
      } else {
        const igual = state.itens.find(
          (i) =>
            i.nome.toLowerCase() === item.nome.toLowerCase() &&
            i.preco === item.preco
        );

        if (igual) {
          igual.qtd = Math.min(
            9999,
            igual.qtd + item.qtd
          );
        } else {
          state.itens.push(item);
        }
      }

      atualizarTudo();

      FC.ui.toast(
        indice != null
          ? "Item atualizado."
          : `${item.nome} adicionado à venda.`
      );
    },
  });

  $("btn-add-produto").addEventListener("click", () => {
    if (!state.enviando && state.fase === "edicao") {
      FC.produtoModal.abrir();
    }
  });

  el.itens.addEventListener("click", (e) => {
    if (state.enviando || state.fase !== "edicao") {
      return;
    }

    const linha = e.target.closest("tr");

    if (!linha) return;

    const i = Number(linha.dataset.i);
    const it = state.itens[i];
    const botao = e.target.closest("button");

    if (!botao || !it) return;

    if (botao.dataset.qtd) {
      it.qtd = Math.min(
        9999,
        Math.max(1, it.qtd + Number(botao.dataset.qtd))
      );

      atualizarTudo();
    } else if (botao.dataset.acao === "editar") {
      FC.produtoModal.abrir(it, i);
    } else if (botao.dataset.acao === "remover") {
      state.itens.splice(i, 1);

      atualizarTudo();

      FC.ui.toast(`${it.nome} removido da venda.`);
    }
  });

  el.itens.addEventListener("change", (e) => {
    if (
      state.enviando ||
      state.fase !== "edicao" ||
      e.target.tagName !== "INPUT"
    ) {
      return;
    }

    const linha = e.target.closest("tr");

    if (!linha) return;

    const i = Number(linha.dataset.i);
    const item = state.itens[i];

    if (!item) return;

    const n = Number(
      e.target.value.replace(/\D/g, "")
    );

    item.qtd = n >= 1
      ? Math.min(9999, n)
      : 1;

    atualizarTudo();
  });

  el.form.querySelectorAll('input[name="tipo"]').forEach((r) => {
    r.addEventListener("change", () => {
      if (state.enviando || !r.checked) return;

      state.modalidade = r.value;

      if (
        r.value === "a_prazo" &&
        state.nParcelas < 2
      ) {
        state.nParcelas = 2;
      }

      dicaVencimento();
      atualizarTudo();
    });
  });

  el.parcelas.addEventListener("change", () => {
    if (state.enviando) return;

    state.nParcelas = Number(el.parcelas.value);

    dicaVencimento();
    atualizarFormulario();
  });

  el.vencimento.addEventListener("input", () => {
    state.tocouVenc = true;
    atualizarFormulario();
  });

  el.vencimento.addEventListener("blur", () => {
    state.tocouVenc = true;
    atualizarFormulario();
  });

  masks.mascaraMoeda(el.descValor);

  el.descValor.addEventListener("input", () => {
    renderParcelasSelect();
    atualizarFormulario();
  });

  el.descPct.addEventListener("input", () => {
    let t = el.descPct.value.replace(/[^\d,]/g, "");

    const [inteiro, ...resto] = t.split(",");

    t = resto.length
      ? `${inteiro.slice(0, 3)},${resto.join("").slice(0, 2)}`
      : inteiro.slice(0, 3);

    el.descPct.value = t ? `${t}%` : "";

    const posicao =
      el.descPct.value.length - (t ? 1 : 0);

    el.descPct.setSelectionRange(
      posicao,
      posicao
    );

    renderParcelasSelect();
    atualizarFormulario();
  });

  el.descTipos.forEach((b) => {
    b.addEventListener("click", () => {
      if (state.enviando) return;

      state.descTipo = b.dataset.descTipo;

      el.descTipos.forEach((x) => {
        x.setAttribute(
          "aria-pressed",
          String(x === b)
        );
      });

      el.descValor.hidden =
        state.descTipo !== "valor";

      el.descPct.hidden =
        state.descTipo !== "pct";

      (
        state.descTipo === "valor"
          ? el.descValor
          : el.descPct
      ).focus();

      renderParcelasSelect();
      atualizarFormulario();
    });
  });

  function pad(n, tam = 6) {
    return String(n).padStart(tam, "0");
  }

  function resumoVenda(extra = {}) {
    const { total } = totais();
    const n = numeroDeParcelas();

    return {
      cliente: state.cliente.nome,

      tipo: state.modalidade === "fiado"
        ? "Fiado"
        : "A prazo",

      parcelas: n === 1
        ? "1x (Única)"
        : `${n}x`,

      total,
      ...extra,
    };
  }

  function travarEdicao(travado) {
    el.grid.classList.toggle("travado", travado);

    el.busca.disabled = travado;
    el.buscaBtn.disabled = travado;

    $("btn-add-produto").disabled = travado;
    $("btn-cadastro-rapido").disabled = travado;

    el.itens.querySelectorAll("input, button").forEach((i) => {
      i.disabled = travado;
    });

    el.form.querySelectorAll('input[name="tipo"]').forEach((i) => {
      i.disabled = travado;
    });

    el.parcelas.disabled =
      travado || state.modalidade === "fiado";

    el.vencimento.disabled = travado;
    el.descValor.disabled = travado;
    el.descPct.disabled = travado;

    el.descTipos.forEach((b) => {
      b.disabled = travado;
    });

    el.cancelar.disabled = travado;
    el.registrar.disabled = travado;
  }

  function mostrarSucesso(venda, dados) {
    state.fase = "sucesso";

    const agora = new Date();

    const hora = agora.toLocaleTimeString("pt-BR", {
      hour: "2-digit",
      minute: "2-digit",
    });

    el.titulo.textContent = "Venda registrada";

    el.subtitulo.textContent =
      "A venda foi confirmada com sucesso e já está disponível para acompanhamento.";

    el.opcoes.hidden = true;
    el.resultado.hidden = false;

    el.resultado.innerHTML = `
      <h2>Confirmação da venda</h2>

      <div class="cartao-resultado ok">
        <div class="cartao-topo">
          <span class="cartao-icone" aria-hidden="true">
            <svg viewBox="0 0 24 24">
              <path d="m5 12.5 4.5 4.5L19 7.5"/>
            </svg>
          </span>

          <div>
            <strong>Venda registrada com sucesso</strong>
            <small>
              Nº ${pad(venda.numero)} •
              ${dataBR(hojeISO())} • ${hora}
            </small>
          </div>
        </div>

        <dl>
          <div>
            <dt>Cliente</dt>
            <dd>${escapeHtml(dados.cliente)}</dd>
          </div>

          <div>
            <dt>Tipo de venda</dt>
            <dd>${escapeHtml(dados.tipo)}</dd>
          </div>

          <div>
            <dt>Parcelas</dt>
            <dd>${escapeHtml(dados.parcelas)}</dd>
          </div>

          <div>
            <dt>Total geral</dt>
            <dd class="verde">${moeda(dados.total)}</dd>
          </div>
          ${
            dados.aprovacao
              ? `<div>
                  <dt>Aprovação</dt>
                  <dd>Exceção aprovada pelo gerente</dd>
                </div>`
              : ""
          }
        </dl>
      </div>

      <h3 class="proximos">Próximos passos</h3>

      <ol class="passos">
        <li>
          <span>1</span>
          Verifique o histórico da venda na página do cliente.
        </li>

        <li>
          <span>2</span>
          Emita o comprovante para o cliente, se necessário.
        </li>

        <li>
          <span>3</span>
          Acompanhe o status do pagamento e o limite disponível do cliente.
        </li>
      </ol>

      <div class="acoes-form">
        <a
          class="btn btn-outline"
          href="cliente-detalhes.html?id=${encodeURIComponent(state.cliente.id)}"
        >
          Voltar
        </a>

        <button
          class="btn btn-primary"
          id="btn-nova"
          type="button"
        >
          Nova venda
        </button>
      </div>
    `;

    $("btn-nova").addEventListener("click", reiniciar);

    travarEdicao(true);

    el.resultado.scrollIntoView({
      block: "nearest",
    });
  }

  function mostrarRejeicao(e, dados) {
    state.fase = "rejeitada";

    el.titulo.textContent = "Venda não aprovada";

    el.subtitulo.textContent =
      "O sistema não autorizou esta venda. Revise as condições e tente novamente.";

    el.opcoes.hidden = true;
    el.resultado.hidden = false;

    el.resultado.innerHTML = `
      <h2>Resultado da venda</h2>

      <div class="cartao-resultado erro">
        <div class="cartao-topo">

          <span class="cartao-icone" aria-hidden="true">
            <svg viewBox="0 0 24 24">
              <path d="M6 6l12 12M18 6 6 18"/>
            </svg>
          </span>

          <div>
            <strong>Venda rejeitada</strong>

            <small>
              ${
                e.dados?.id_venda
                  ? `Registro Nº ${pad(e.dados.id_venda)}`
                  : "Nenhum valor foi lançado na conta"
              }
            </small>
          </div>
        </div>

        <p class="motivo">
          ${escapeHtml(e.mensagem || "Venda não autorizada.")}
        </p>

        <dl>
          <div>
            <dt>Cliente</dt>
            <dd>${escapeHtml(dados.cliente)}</dd>
          </div>

          <div>
            <dt>Total da venda</dt>
            <dd class="vermelho">${moeda(dados.total)}</dd>
          </div>
        </dl>
      </div>

      <div class="acoes-form">
        <button
          class="btn btn-outline"
          id="btn-editar"
          type="button"
        >
          Voltar e editar
        </button>

        <button
          class="btn btn-primary"
          id="btn-nova"
          type="button"
        >
          Nova venda
        </button>
      </div>
    `;

    $("btn-editar").addEventListener(
      "click",
      voltarEdicao
    );

    $("btn-nova").addEventListener(
      "click",
      reiniciar
    );

    travarEdicao(true);
  }

  async function voltarEdicao() {
    state.fase = "edicao";

    el.titulo.textContent = "Nova Venda";

    el.subtitulo.textContent =
      "Registre uma nova venda rápida ou parcelada na conta do cliente.";

    el.resultado.hidden = true;
    el.opcoes.hidden = false;

    travarEdicao(false);

    if (state.cliente) {
      await selecionarCliente(state.cliente);
    } else {
      atualizarTudo();
    }
  }

  function reiniciar() {
    if (state.enviando) return;

    consultaCliente++;

    state.cliente = null;
    state.resumo = null;
    state.itens = [];

    state.modalidade = "fiado";
    state.nParcelas = 1;
    state.descTipo = "valor";
    state.tocouVenc = false;

    busca.limpar();
    el.form.reset();

    el.descValor.value = "";
    el.descPct.value = "";

    el.descValor.hidden = false;
    el.descPct.hidden = true;

    el.descTipos.forEach((x) => {
      x.setAttribute(
        "aria-pressed",
        String(x.dataset.descTipo === "valor")
      );
    });

    el.vencimento.min = dataMinima();
    el.vencimento.value = vencimentoPadrao();

    el.alerta.hidden = true;
    el.ok.hidden = true;

    dicaVencimento();
    voltarEdicao();
    atualizarTudo();

    el.busca.focus();
  }

  function oferecerComprovante(venda, dados) {
    const ref = FC.comprovantes.salvar({
      id: `venda-${venda.id_venda}`,
      tipo: "venda",
    });

    if (!ref?.url) {
      throw new Error("Não foi possível gerar o comprovante.");
    }

    const botao = document.createElement("button");

    botao.type = "button";
    botao.className = "btn btn-outline";
    botao.textContent = "Ver comprovante";

    botao.addEventListener("click", () => {
      FC.comprovantes.abrir(ref.url);
    });

    $("btn-nova").before(botao);

    // Comprovante físico da loja: o usuário fotografa/anexa a via em papel logo após a venda.
    const botaoFisico = document.createElement("button");

    botaoFisico.type = "button";
    botaoFisico.className = "btn btn-outline";
    botaoFisico.textContent = "Anexar comprovante físico";

    botaoFisico.addEventListener("click", async () => {
      const anexado = await FC.anexoFisico.abrirModal({
        idVenda: venda.id_venda,
        rotuloVenda: `Nº ${pad(venda.numero)} · ${dados.cliente}`,
        dataVenda: FC.format.hojeISO(),
      });

      if (anexado) {
        botaoFisico.textContent = "Comprovante anexado ✓";
        botaoFisico.disabled = true;
      }
    });

    $("btn-nova").before(botaoFisico);

    FC.comprovantes.perguntarImpressao({
      titulo: "Imprimir comprovante?",
      mensagem:
        `A venda Nº ${pad(venda.numero)} de ${dados.cliente} ` +
        "foi registrada. Deseja imprimir o comprovante da compra?",
      url: ref.url,
    }).catch((erro) => {
      console.error("Erro ao solicitar impressão:", erro);

      FC.ui.toast(
        "Não foi possível solicitar a impressão.",
        "erro"
      );
    });
  }

  // ---------------------------------------------------------------------
  // AJ-01 (Lista de Ajustes da validação de 23/11/2026)
  // Venda com restrição financeira (limite excedido ou parcela em atraso):
  // em vez de só mostrar "Venda rejeitada", um pop-up oferece
  //   • "Aprovar venda": autorização do gerente (logado ou pelo código) e
  //     PUT /excecoes/{id_excecao}/aprovar;
  //   • "Pagar parcela antes": registra o pagamento, atualiza o saldo e
  //     confere de novo as condições da venda;
  //   • "Cancelar": fecha sem registrar nada.
  // Crédito bloqueado não admite exceção e continua na tela de rejeição.

  const RESTRICOES = [
    "limite_credito_excedido",
    "parcelas_em_atraso",
  ];

  const MOTIVOS_REJEICAO = [
    "credito_bloqueado",
    ...RESTRICOES,
  ];

  const restr = {
    overlay: $("modal-restricao"),
    titulo: $("restr-titulo"),
    opcoes: $("restr-opcoes"),
    aviso: $("restr-aviso"),
    motivo: $("restr-motivo"),
    saldo: $("restr-saldo"),
    disponivel: $("restr-disponivel"),
    total: $("restr-total"),
    atrasoLinha: $("restr-atraso-linha"),
    atraso: $("restr-atraso"),
    aprovar: $("restr-aprovar"),
    pagar: $("restr-pagar"),
    pagarDica: $("restr-pagar-dica"),
    form: $("restr-form-pagar"),
    pagAlerta: $("restr-pag-alerta"),
    parcelas: $("restr-parcelas"),
    valor: $("restr-valor"),
    valorErro: $("restr-valor-erro"),
    forma: $("restr-forma"),
    voltar: $("restr-voltar"),
    confirmar: $("restr-confirmar-pag"),
  };

  // idExcecao/idVenda: preenchidos quando o servidor já recusou a venda
  // e abriu a solicitação de exceção (dados da tela desatualizados).
  const ctxRestricao = {
    restricao: null,
    idExcecao: null,
    idVenda: null,
    abertas: [],
    ocupado: false,
    abrindo: false,
  };

  const modalRestricao = FC.ui.criarModal(restr.overlay);

  masks.mascaraMoeda(restr.valor);

  function corpoDaVenda() {
    const { total, subtotal, desconto } = totais();

    return {
      modalidade: state.modalidade,
      parcelas: numeroDeParcelas(),
      total,
      subtotal,
      desconto,
      primeiroVencimento: el.vencimento.value,
      itens: state.itens.map((i) => ({ ...i })),
    };
  }

  function iniciarEnvio() {
    state.enviando = true;
    el.registrar.classList.add("is-loading");
    travarEdicao(true);
  }

  function terminarEnvio() {
    state.enviando = false;
    el.registrar.classList.remove("is-loading");
  }

  function concluirVenda(venda, dados) {
    state.fase = "sucesso";

    // Venda concluída: o aviso de restrição deixa de valer.
    el.alertaCredito.hidden = true;
    el.total.classList.remove("is-alerta");
    $("painel-produtos").classList.remove("is-alerta");

    try {
      mostrarSucesso(venda, dados);
    } catch (e) {
      console.error("Erro ao apresentar venda registrada:", e);

      FC.ui.toast(
        "Venda registrada. Consulte o histórico do cliente.",
        "erro"
      );

      travarEdicao(true);

      return;
    }

    try {
      oferecerComprovante(venda, dados);
    } catch (e) {
      console.error("Erro ao gerar comprovante:", e);

      FC.ui.toast(
        "A venda foi registrada, mas não foi possível gerar o comprovante.",
        "erro"
      );
    }
  }

  function tratarErroEnvio(e, dados) {
    if (MOTIVOS_REJEICAO.includes(e.codigo)) {
      mostrarRejeicao(e, dados);
      return;
    }

    travarEdicao(false);

    el.alerta.textContent =
      e.mensagem ||
      "Não foi possível confirmar a venda. Verifique o histórico do cliente antes de tentar novamente.";

    el.alerta.hidden = false;

    atualizarTudo();
  }

  function mostrarPasso(passo) {
    restr.opcoes.hidden = passo !== "opcoes";
    restr.form.hidden = passo !== "pagar";

    restr.titulo.textContent =
      passo === "pagar"
        ? "Pagar parcela antes da venda"
        : "Venda com restrição de crédito";
  }

  function atualizarBotaoPagar() {
    const tem = ctxRestricao.abertas.length > 0;

    restr.pagar.disabled = ctxRestricao.ocupado || !tem;
    restr.pagarDica.hidden = tem;

    restr.pagarDica.textContent = tem
      ? ""
      : "O cliente não tem parcelas em aberto para pagar agora.";
  }

  function ocupar(ocupado) {
    ctxRestricao.ocupado = ocupado;

    modalRestricao.travar(ocupado);

    restr.aprovar.disabled = ocupado;
    restr.voltar.disabled = ocupado;
    restr.confirmar.disabled = ocupado;
    restr.forma.disabled = ocupado;
    restr.valor.disabled = ocupado;

    restr.parcelas
      .querySelectorAll("input")
      .forEach((i) => {
        i.disabled = ocupado;
      });

    restr.confirmar.classList.toggle("is-loading", ocupado);

    atualizarBotaoPagar();
  }

  function renderRestricao(aviso) {
    const r = state.resumo || {};
    const b = ctxRestricao.restricao;

    restr.motivo.textContent = b.texto;

    restr.saldo.textContent =
      r.saldo_devedor != null ? moeda(r.saldo_devedor) : "—";

    restr.disponivel.textContent =
      r.limite_disponivel != null ? moeda(r.limite_disponivel) : "—";

    restr.total.textContent = moeda(totais().total);

    const atrasadas = ctxRestricao.abertas.filter(
      (p) => p.status === "atrasado"
    );

    restr.atrasoLinha.hidden = !atrasadas.length;

    restr.atraso.textContent =
      `${atrasadas.length} · ` +
      moeda(
        arredondar(
          atrasadas.reduce((s, p) => s + p.devido, 0)
        )
      );

    restr.aviso.textContent = aviso || "";
    restr.aviso.hidden = !aviso;

    atualizarBotaoPagar();
  }

  async function abrirRestricao(
    restricao,
    { idExcecao = null, idVenda = null, aviso = "" } = {}
  ) {
    if (ctxRestricao.abrindo) return;

    ctxRestricao.abrindo = true;
    ctxRestricao.restricao = restricao;
    ctxRestricao.idExcecao = idExcecao;
    ctxRestricao.idVenda = idVenda;

    try {
      const abertas =
        await FC.clientes.obterParcelasAbertas(state.cliente);

      // Atrasadas primeiro; depois pelo vencimento mais próximo.
      ctxRestricao.abertas = abertas.sort(
        (a, b) =>
          (b.status === "atrasado") - (a.status === "atrasado") ||
          String(a.data_vencimento || "").localeCompare(
            String(b.data_vencimento || "")
          )
      );
    } catch (e) {
      console.error("Erro ao carregar parcelas em aberto:", e);
      ctxRestricao.abertas = [];
    } finally {
      ctxRestricao.abrindo = false;
    }

    mostrarPasso("opcoes");
    renderRestricao(aviso);

    if (modalRestricao.estaAberto()) {
      restr.aprovar.focus();
    } else {
      modalRestricao.abrir();
    }
  }

  // "Aprovar venda": o gerente logado passa direto; o funcionário informa
  // o código do gerente. Sem autorização, nada é registrado.
  async function aprovarComGerente() {
    if (ctxRestricao.ocupado || state.enviando) return;

    const restricao = ctxRestricao.restricao;

    modalRestricao.fechar();

    const r = await FC.autorizacao.exigir();

    if (!r.ok) {
      await abrirRestricao(restricao, {
        idExcecao: ctxRestricao.idExcecao,
        idVenda: ctxRestricao.idVenda,
      });

      return;
    }

    const dados = resumoVenda({ aprovacao: true });

    let idExcecao = ctxRestricao.idExcecao;
    let idVenda = ctxRestricao.idVenda;

    iniciarEnvio();

    if (idExcecao == null) {
      try {
        const venda = await FC.clientes.registrarVenda(
          state.cliente,
          corpoDaVenda()
        );

        // As condições mudaram e a venda passou sem precisar de exceção.
        terminarEnvio();
        concluirVenda(venda, resumoVenda());

        return;
      } catch (e) {
        idExcecao = e.dados?.excecao?.id_excecao ?? null;
        idVenda = e.dados?.id_venda ?? null;

        if (!RESTRICOES.includes(e.codigo) || idExcecao == null) {
          terminarEnvio();
          tratarErroEnvio(e, resumoVenda());

          return;
        }
      }
    }

    try {
      const { resposta } = await FC.clientes.decidirExcecao(
        { id: idExcecao, origem: "api" },
        "aprovar",
        { autorizacao: r.autorizacao }
      );

      ctxRestricao.idExcecao = null;
      ctxRestricao.idVenda = null;

      terminarEnvio();

      concluirVenda(
        {
          id_venda: resposta.id_venda,
          numero: resposta.id_venda,
          status: "aprovada",
          parcelas: resposta.parcelas || [],
        },
        dados
      );
    } catch (e) {
      terminarEnvio();

      // A solicitação continua pendente e o gerente pode decidir depois
      // (Dashboard ou Limite de Crédito).
      mostrarRejeicao(
        {
          mensagem:
            `${e.mensagem || "Não foi possível aprovar a venda."} ` +
            "A solicitação ficou pendente para o gerente decidir.",
          dados: { id_venda: idVenda },
        },
        resumoVenda()
      );
    }
  }

  function parcelaEscolhida() {
    const marcada = restr.parcelas.querySelector("input:checked");

    return marcada
      ? ctxRestricao.abertas[Number(marcada.value)]
      : null;
  }

  function erroValorPagamento(mensagem) {
    restr.valorErro.textContent = mensagem || "";
    restr.valorErro.hidden = !mensagem;

    restr.valor
      .closest(".form-field")
      .classList.toggle("has-error", !!mensagem);

    restr.valor.setAttribute("aria-invalid", mensagem ? "true" : "false");
  }

  function abrirPagamento() {
    if (ctxRestricao.ocupado || !ctxRestricao.abertas.length) return;

    restr.parcelas.innerHTML = ctxRestricao.abertas
      .map(
        (p, i) => `
        <label class="check-line">
          <input type="radio" name="restr-parcela" value="${i}" ${i === 0 ? "checked" : ""}>
          <span class="mark"></span>
          <span class="check-text">
            <span>
              Parcela ${p.numero}/${p.total_parcelas} · venc. ${p.data_vencimento ? dataBR(p.data_vencimento) : "—"}
              ${p.status === "atrasado" ? '<span class="atrasada">em atraso</span>' : ""}
            </span>
            <strong>${moeda(p.devido)}</strong>
          </span>
        </label>
      `
      )
      .join("");

    masks.definirMoeda(restr.valor, ctxRestricao.abertas[0].devido);

    restr.pagAlerta.hidden = true;
    erroValorPagamento("");

    mostrarPasso("pagar");

    restr.parcelas.querySelector("input").focus();
  }

  async function confirmarPagamento(evento) {
    evento.preventDefault();

    if (ctxRestricao.ocupado) return;

    const parcela = parcelaEscolhida();
    const valor = masks.valorMoeda(restr.valor);

    restr.pagAlerta.hidden = true;

    if (!parcela) {
      restr.pagAlerta.textContent = "Selecione a parcela que será paga.";
      restr.pagAlerta.hidden = false;
      return;
    }

    if (!valor) {
      erroValorPagamento("Informe o valor recebido.");
      restr.valor.focus();
      return;
    }

    if (valor > parcela.devido + 0.001) {
      erroValorPagamento(
        `O valor não pode passar de ${moeda(parcela.devido)}, que é o devido desta parcela.`
      );
      restr.valor.focus();
      return;
    }

    erroValorPagamento("");
    ocupar(true);

    try {
      await FC.clientes.registrarPagamento(
        state.cliente,
        parcela,
        valor,
        restr.forma.value
      );
    } catch (e) {
      ocupar(false);

      restr.pagAlerta.textContent =
        e.mensagem || "Não foi possível registrar o pagamento.";

      restr.pagAlerta.hidden = false;

      return;
    }

    FC.ui.toast(`Pagamento de ${moeda(valor)} registrado.`);

    // Confere de novo as condições da venda com o saldo atualizado.
    try {
      state.resumo = await FC.clientes.obterResumo(state.cliente);
    } catch (e) {
      console.error("Erro ao atualizar o saldo do cliente:", e);
    }

    ocupar(false);
    atualizarTudo();

    const saldo = state.resumo
      ? ` Saldo devedor atualizado: ${moeda(state.resumo.saldo_devedor)}.`
      : "";

    const registrado = `Pagamento de ${moeda(valor)} registrado.${saldo}`;
    const b = bloqueio();

    if (b && RESTRICOES.includes(b.codigo)) {
      await abrirRestricao(b, {
        idExcecao: ctxRestricao.idExcecao,
        idVenda: ctxRestricao.idVenda,
        aviso: `${registrado} A venda ainda tem restrição.`,
      });

      return;
    }

    modalRestricao.fechar();

    if (b) {
      // O crédito foi bloqueado nesse meio-tempo: o aviso da tela explica.
      return;
    }

    el.ok.textContent =
      `${registrado} A restrição foi resolvida: confira os dados e clique em "Registrar venda".`;

    el.ok.hidden = false;
    el.registrar.focus();
  }

  restr.aprovar.addEventListener("click", aprovarComGerente);
  restr.pagar.addEventListener("click", abrirPagamento);
  restr.form.addEventListener("submit", confirmarPagamento);

  restr.voltar.addEventListener("click", () => {
    if (ctxRestricao.ocupado) return;

    mostrarPasso("opcoes");
    restr.pagar.focus();
  });

  restr.parcelas.addEventListener("change", () => {
    const parcela = parcelaEscolhida();

    if (parcela) {
      masks.definirMoeda(restr.valor, parcela.devido);
      erroValorPagamento("");
    }
  });

  restr.valor.addEventListener("input", () => erroValorPagamento(""));

  async function enviar(evento) {
    evento.preventDefault();

    if (
      state.enviando ||
      state.fase !== "edicao" ||
      el.registrar.disabled
    ) {
      return;
    }

    state.tocouVenc = true;
    el.alerta.hidden = true;
    el.ok.hidden = true;

    atualizarFormulario();

    if (el.registrar.disabled) return;

    // AJ-01: a restrição já é conhecida pela tela, então o pop-up aparece
    // antes de qualquer registro no servidor.
    const restricao = bloqueio();

    if (restricao && RESTRICOES.includes(restricao.codigo)) {
      await abrirRestricao(restricao);
      return;
    }

    const dados = resumoVenda();
    const cliente = state.cliente;

    iniciarEnvio();

    let venda;

    try {
      venda = await FC.clientes.registrarVenda(
        cliente,
        corpoDaVenda()
      );
    } catch (e) {
      terminarEnvio();

      const idExcecao = e.dados?.excecao?.id_excecao ?? null;

      if (RESTRICOES.includes(e.codigo) && idExcecao != null) {
        // O servidor encontrou uma restrição que a tela ainda não mostrava
        // (saldo desatualizado): atualiza os dados e abre o pop-up do AJ-01.
        travarEdicao(false);

        try {
          state.resumo = await FC.clientes.obterResumo(cliente);
        } catch (erro) {
          console.error("Erro ao atualizar o saldo do cliente:", erro);
        }

        atualizarTudo();

        await abrirRestricao(
          bloqueio() || { codigo: e.codigo, texto: e.mensagem },
          { idExcecao, idVenda: e.dados?.id_venda ?? null }
        );

        return;
      }

      tratarErroEnvio(e, dados);

      return;
    }

    terminarEnvio();
    concluirVenda(venda, dados);
  }

  el.form.addEventListener("submit", enviar);

  el.cancelar.addEventListener("click", async () => {
    if (
      state.enviando ||
      state.fase !== "edicao"
    ) {
      return;
    }

    const algo = state.cliente || state.itens.length;

    if (!algo) {
      location.href = "dashboard.html";
      return;
    }

    const ok = await FC.ui.confirmar({
      titulo: "Cancelar esta venda?",
      mensagem: "Os dados informados até agora serão descartados.",
      rotuloConfirmar: "Descartar venda",
      perigo: true,
    });

    if (ok && !state.enviando && state.fase === "edicao") {
      reiniciar();
    }
  });

  el.vencimento.min = dataMinima();
  el.vencimento.value = vencimentoPadrao();

  dicaVencimento();
  atualizarTudo();

  busca.carregar()
    .then(() => {
      const id = new URLSearchParams(
        location.search
      ).get("cliente");

      if (!id) return;

      return FC.clientes.obterCliente(id)
        .then((c) => {
          busca.selecionar(c);
        })
        .catch(() => {
          el.buscaErro.textContent =
            "Não foi possível carregar o cliente informado. Busque-o pelo nome.";

          el.buscaErro.hidden = false;
        });
    })
    .catch((e) => {
      el.buscaErro.textContent =
        e.mensagem ||
        "Não foi possível carregar os clientes.";

      el.buscaErro.hidden = false;
    });
})();
