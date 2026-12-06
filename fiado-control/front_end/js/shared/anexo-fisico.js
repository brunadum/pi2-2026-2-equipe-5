// Formulário e janela para anexar o comprovante físico da loja a uma venda (namespace global FC.anexoFisico).
//
// montar(container, opcoes)  → desenha o formulário dentro de um elemento.
// abrirModal(opcoes)         → abre o mesmo formulário numa janela e devolve uma Promise
//                              (registro anexado ou null se o usuário fechar).
// opcoes: { dataVenda, idVenda, rotuloVenda, aoConcluir(registro), aoCancelar() }
//   - com idVenda: a venda já vem escolhida (usado logo depois de registrar a venda);
//   - sem idVenda: o usuário informa só a data e, se quiser, escolhe uma venda daquele dia.
(function () {
  const FC = (window.FC = window.FC || {});
  const { escapeHtml, moeda, hojeISO } = FC.format;
  let contador = 0;

  function tamanhoLegivel(bytes) {
    if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
    return `${(bytes / 1024 / 1024).toFixed(1).replace(".", ",")} MB`;
  }

  function montar(container, { dataVenda, idVenda, rotuloVenda, aoConcluir, aoCancelar } = {}) {
    const n = ++contador;
    const id = (nome) => `af${n}-${nome}`;
    const fixa = !!idVenda;

    container.innerHTML = `
      <form class="anexo-form" novalidate>
        <div class="form-alert" role="alert" hidden data-alerta></div>
        ${fixa ? `<p class="anexo-venda-fixa">Venda: <strong>${escapeHtml(rotuloVenda || `Nº ${idVenda}`)}</strong></p>` : ""}
        <div class="form-field">
          <label for="${id("data")}">Data da venda <span class="req">*</span></label>
          <input id="${id("data")}" type="date" max="${hojeISO()}" value="${escapeHtml(dataVenda || hojeISO())}" data-autofocus>
          <span class="field-error" data-erro="data" hidden></span>
        </div>
        ${fixa ? "" : `
        <div class="form-field">
          <label for="${id("venda")}">Venda (opcional)</label>
          <select id="${id("venda")}"><option value="">Não vincular a uma venda específica</option></select>
          <span class="field-hint" data-dica-venda>Se quiser, escolha a venda daquele dia para facilitar a conferência.</span>
        </div>`}
        <div class="form-field">
          <label for="${id("arquivo")}">Foto ou PDF do comprovante <span class="req">*</span></label>
          <input id="${id("arquivo")}" type="file" accept="image/*,application/pdf" class="anexo-arquivo">
          <span class="field-hint">Fotos (JPG, PNG, WEBP, HEIC) ou PDF, até 10 MB.</span>
          <span class="field-error" data-erro="arquivo" hidden></span>
          <div class="anexo-previa" data-previa hidden></div>
        </div>
        <p class="anexo-aviso" data-aviso hidden></p>
        <footer class="modal-footer anexo-rodape">
          ${aoCancelar ? '<button type="button" class="btn btn-outline" data-cancelar>Cancelar</button>' : ""}
          <button type="submit" class="btn btn-primary" data-enviar>Anexar comprovante</button>
        </footer>
      </form>`;

    const $ = (sel) => container.querySelector(sel);
    const form = $("form");
    const campoData = $(`#${id("data")}`);
    const campoArquivo = $(`#${id("arquivo")}`);
    const campoVenda = fixa ? null : $(`#${id("venda")}`);
    const alerta = $("[data-alerta]");
    const previa = $("[data-previa]");
    const botao = $("[data-enviar]");
    let urlPrevia = null;
    let pedidoVendas = 0;

    const erro = (campo, msg) => {
      const e = $(`[data-erro="${campo}"]`);
      e.textContent = msg || "";
      e.hidden = !msg;
      (campo === "data" ? campoData : campoArquivo).closest(".form-field").classList.toggle("has-error", !!msg);
    };

    function mostrarAvisoLocal() {
      const t = FC.comprovantesFisicos.aviso();
      const a = $("[data-aviso]");
      a.textContent = t;
      a.hidden = !t;
    }

    // Vendas do dia escolhido, para vincular (opcional). Falha silenciosa: o campo é só um apoio.
    async function carregarVendas() {
      if (fixa) return;
      const dia = campoData.value;
      const pedido = ++pedidoVendas;
      campoVenda.innerHTML = '<option value="">Não vincular a uma venda específica</option>';
      if (!dia) return;
      try {
        const lista = await FC.api.request(`/vendas?data_inicio=${dia}&data_fim=${dia}&status=aprovada`);
        if (pedido !== pedidoVendas) return;
        (Array.isArray(lista) ? lista : []).forEach((v) => {
          const o = document.createElement("option");
          o.value = v.id_venda;
          o.textContent = `Venda #${v.id_venda} · ${v.nome_cliente || `Cliente #${v.id_cliente}`} · ${moeda(v.valor_total)}`;
          campoVenda.appendChild(o);
        });
      } catch { /* sem a lista, o usuário segue só com a data */ }
    }

    campoData.addEventListener("change", () => { erro("data", ""); carregarVendas(); });

    campoArquivo.addEventListener("change", () => {
      erro("arquivo", "");
      if (urlPrevia) { URL.revokeObjectURL(urlPrevia); urlPrevia = null; }
      previa.hidden = true;
      previa.innerHTML = "";
      const arq = campoArquivo.files[0];
      if (!arq) return;
      const problema = FC.comprovantesFisicos.validarArquivo(arq);
      if (problema) { erro("arquivo", problema); campoArquivo.value = ""; return; }
      previa.hidden = false;
      if (arq.type.startsWith("image/") && !/hei[cf]$/i.test(arq.type)) {
        urlPrevia = URL.createObjectURL(arq);
        previa.innerHTML = `<img alt="Prévia do comprovante" src="${urlPrevia}"><span>${escapeHtml(arq.name)} · ${tamanhoLegivel(arq.size)}</span>`;
      } else {
        previa.innerHTML = `<span class="anexo-pdf">${arq.type === "application/pdf" ? "PDF" : "Arquivo"}</span><span>${escapeHtml(arq.name)} · ${tamanhoLegivel(arq.size)}</span>`;
      }
    });

    form.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      if (botao.disabled) return;
      alerta.hidden = true;
      erro("data", ""); erro("arquivo", "");
      let ok = true;
      if (!campoData.value) { erro("data", "Informe a data da venda."); ok = false; }
      else if (campoData.value > hojeISO()) { erro("data", "A data não pode ser no futuro."); ok = false; }
      const problema = FC.comprovantesFisicos.validarArquivo(campoArquivo.files[0]);
      if (problema) { erro("arquivo", problema); ok = false; }
      if (!ok) return;

      botao.disabled = true;
      botao.classList.add("is-loading");
      try {
        const registro = await FC.comprovantesFisicos.anexar({
          arquivo: campoArquivo.files[0],
          dataVenda: campoData.value,
          idVenda: fixa ? idVenda : campoVenda.value || null,
        });
        FC.ui.toast("Comprovante físico anexado.");
        mostrarAvisoLocal();
        if (aoConcluir) aoConcluir(registro);
      } catch (e) {
        alerta.textContent = e.mensagem || e.message || "Não foi possível anexar o comprovante.";
        alerta.hidden = false;
      } finally {
        botao.disabled = false;
        botao.classList.remove("is-loading");
      }
    });

    const cancelar = $("[data-cancelar]");
    if (cancelar) cancelar.addEventListener("click", () => aoCancelar());

    carregarVendas();

    return {
      limpar() {
        campoArquivo.value = "";
        campoArquivo.dispatchEvent(new Event("change"));
        campoData.value = dataVenda || hojeISO();
        carregarVendas();
      },
    };
  }

  // Janela única reaproveitada em cada abertura.
  function abrirModal(opcoes = {}) {
    return new Promise((resolve) => {
      let overlay = document.getElementById("modal-anexo-fisico");
      if (overlay) overlay.remove();
      overlay = document.createElement("div");
      overlay.className = "modal-overlay";
      overlay.id = "modal-anexo-fisico";
      overlay.hidden = true;
      overlay.innerHTML = `
        <div class="modal" role="dialog" aria-modal="true" aria-labelledby="modal-anexo-titulo">
          <header class="modal-header">
            <h2 id="modal-anexo-titulo">Anexar comprovante físico</h2>
            <button class="icon-btn" type="button" data-close-modal aria-label="Fechar"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button>
          </header>
          <div data-corpo></div>
        </div>`;
      document.body.appendChild(overlay);

      let resultado = null;
      const modal = FC.ui.criarModal(overlay, { aoFechar: () => { overlay.remove(); resolve(resultado); } });
      montar(overlay.querySelector("[data-corpo]"), {
        ...opcoes,
        aoConcluir: (registro) => { resultado = registro; if (opcoes.aoConcluir) opcoes.aoConcluir(registro); modal.fechar(); },
        aoCancelar: () => modal.fechar(),
      });
      modal.abrir();
    });
  }

  FC.anexoFisico = { montar, abrirModal };
})();
