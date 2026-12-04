
(() => {
  const api = window.FC?.api;
  const form = document.getElementById("settings-form");
  const status = document.getElementById("settings-status");
  const saveStatus = document.getElementById("save-status");
  const saveButton = document.getElementById("save-settings");
  const tabs = [...document.querySelectorAll("[data-tab]")];

  const INICIAIS = {
    multa_diaria_percentual: 0,
    juros_mensais_percentual: 0,
    desconto_maximo_percentual: 100,
    limite_padrao_cliente: 0,
    bloquear_vendas_atraso: true,
    permitir_cliente_sem_cpf: false,
    exigir_senha_venda: false,
    permitir_venda_parcial: true,
    operador_cadastrar_cliente: true,
    operador_registrar_pagamento: true,
    restringir_relatorios_admin: true,
  };

  const CAMPOS = Object.keys(INICIAIS);

  const FIXOS = {
    bloquear_vendas_atraso: true,
    permitir_cliente_sem_cpf: false,
    exigir_senha_venda: false,
    restringir_relatorios_admin: true,
  };

  let origemConfiguracoes = "indisponivel";
  let podeSalvar = false;
  let ocupado = false;

  function mostrarStatus(
    elemento,
    mensagem,
    erro = false,
    { carregando = false, tentar = false } = {}
  ) {
    elemento.replaceChildren();
    elemento.hidden = !mensagem;
    elemento.classList.toggle("error", erro);

    if (!mensagem) return;

    if (carregando) {
      const giro = document.createElement("span");
      giro.className = "status-spinner";
      giro.setAttribute("aria-hidden", "true");
      elemento.appendChild(giro);
    }

    elemento.appendChild(document.createTextNode(mensagem));

    if (tentar) {
      const botao = document.createElement("button");
      botao.type = "button";
      botao.className = "status-retry";
      botao.textContent = "Tentar novamente";
      botao.addEventListener("click", carregarConfiguracoes);
      elemento.appendChild(botao);
    }
  }

  function normalizarResposta(resposta) {
    if (
      resposta &&
      typeof resposta === "object" &&
      resposta.configuracoes
    ) {
      return resposta.configuracoes;
    }

    return resposta && typeof resposta === "object"
      ? resposta
      : {};
  }

  function preencherFormulario(configuracoes) {
    for (const elemento of form.elements) {
      if (!elemento.name || !(elemento.name in configuracoes)) {
        continue;
      }

      if (elemento.type === "checkbox") {
        elemento.checked = Boolean(configuracoes[elemento.name]);
      } else {
        elemento.value = configuracoes[elemento.name] ?? "";
      }
    }
  }

  function coletarFormulario() {
    const payload = {};

    for (const elemento of form.elements) {
      if (!CAMPOS.includes(elemento.name)) continue;

      payload[elemento.name] =
        elemento.type === "checkbox"
          ? elemento.checked
          : Number(elemento.value);
    }

    return { ...payload, ...FIXOS };
  }

  function atualizarBloqueio() {
    form.classList.toggle("is-loading", ocupado);

    for (const elemento of form.elements) {
      if (CAMPOS.includes(elemento.name)) {
        elemento.disabled =
          ocupado ||
          !podeSalvar ||
          Object.hasOwn(FIXOS, elemento.name);
      }
    }

    saveButton.disabled = ocupado || !podeSalvar;
  }

  function validarResposta(resposta) {
    const dados = normalizarResposta(resposta);

    for (const campo of CAMPOS) {
      const valor = dados[campo];

      if (typeof INICIAIS[campo] === "boolean") {
        if (typeof valor !== "boolean") {
          throw new Error(`Resposta inválida: ${campo}.`);
        }
      } else if (
        valor == null ||
        (typeof valor !== "number" && typeof valor !== "string") ||
        String(valor).trim() === "" ||
        !Number.isFinite(Number(valor))
      ) {
        throw new Error(`Resposta inválida: ${campo}.`);
      }
    }

    return dados;
  }

  async function carregarConfiguracoes() {
    if (ocupado) return;

    ocupado = true;
    podeSalvar = false;
    origemConfiguracoes = "indisponivel";

    atualizarBloqueio();

    mostrarStatus(status, "Carregando configurações…", false, {
      carregando: true,
    });

    saveStatus.textContent = "Carregando configurações…";

    try {
      if (!api) {
        throw new Error("Cliente da API não foi carregado.");
      }

      const resposta = await api.request("/configuracoes/");

      preencherFormulario(validarResposta(resposta));

      origemConfiguracoes = "backend";
      podeSalvar = true;

      mostrarStatus(status, "");
      saveStatus.textContent = "Configurações carregadas do backend.";
    } catch (erro) {
      if (
        erro?.status === 404 &&
        erro?.codigo === "configuracao_nao_encontrada"
      ) {
        preencherFormulario(INICIAIS);

        origemConfiguracoes = "primeiro_cadastro";
        podeSalvar = true;

        mostrarStatus(
          status,
          "Nenhuma configuração cadastrada. Revise os valores sugeridos antes de salvar."
        );

        saveStatus.textContent =
          "Os valores sugeridos ainda não foram gravados no banco.";
      } else {
        mostrarStatus(
          status,
          erro?.mensagem ||
            erro?.message ||
            "Não foi possível consultar o backend.",
          true,
          { tentar: true }
        );

        saveStatus.textContent =
          "Salvamento bloqueado até consultar o servidor.";
      }
    } finally {
      ocupado = false;
      atualizarBloqueio();
    }
  }

  function ativarAba(abaSelecionada) {
    tabs.forEach((aba) => {
      const ativa = aba === abaSelecionada;

      aba.classList.toggle("active", ativa);
      aba.setAttribute("aria-selected", String(ativa));
      aba.tabIndex = ativa ? 0 : -1;
    });

    document.querySelectorAll("[data-section]").forEach((secao) => {
      secao.hidden =
        secao.dataset.section !== abaSelecionada.dataset.tab;
    });

    form.hidden = abaSelecionada.dataset.tab === "seguranca";

    if (abaSelecionada.dataset.tab === "seguranca") {
      Promise.resolve().then(carregarCodigo);
    }
  }

  tabs.forEach((aba) => {
    aba.addEventListener("click", () => ativarAba(aba));
  });

  const abaDoLink = tabs.find(
    (aba) => aba.dataset.tab === location.hash.slice(1)
  );

  if (abaDoLink) {
    ativarAba(abaDoLink);
  }

  form.addEventListener("submit", async (evento) => {
    evento.preventDefault();

    if (ocupado || !podeSalvar || !api || !form.reportValidity()) {
      return;
    }

    const payload = coletarFormulario();

    ocupado = true;
    atualizarBloqueio();

    mostrarStatus(status, "");
    saveStatus.textContent = "Salvando configurações…";

    try {
      const resposta = await api.request("/configuracoes/", {
        method: "PUT",
        body: payload,
      });

      preencherFormulario(validarResposta(resposta));

      origemConfiguracoes = "backend";
      saveStatus.textContent = "Configurações salvas no backend.";
    } catch (erro) {
      mostrarStatus(
        status,
        erro?.mensagem ||
          erro?.message ||
          "Não foi possível salvar as configurações.",
        true
      );

      saveStatus.textContent =
        "Gravação não confirmada pelo servidor. Confira os dados e tente novamente.";
    } finally {
      ocupado = false;
      atualizarBloqueio();
    }
  });

  // Código do gerente
  const cod = {
    form: document.getElementById("codigo-form"),
    situacao: document.getElementById("codigo-situacao"),
    aviso: document.getElementById("codigo-aviso"),
    atualRotulo: document.getElementById("codigo-atual-rotulo"),
    atual: document.getElementById("codigo-atual"),
    novo: document.getElementById("codigo-novo"),
    novo2: document.getElementById("codigo-novo2"),
    erro: document.getElementById("codigo-erro"),
    msg: document.getElementById("codigo-msg"),
    salvar: document.getElementById("codigo-salvar"),
  };

  let codigoDefinido = false;

  const erroCodigo = (texto) => {
    cod.erro.textContent = texto || "";
    cod.erro.hidden = !texto;
  };

  [cod.atual, cod.novo, cod.novo2].forEach((campo) => {
    campo.addEventListener("input", () => {
      campo.value = campo.value.replace(/\D/g, "");
      erroCodigo("");
    });
  });

  async function carregarCodigo() {
    cod.situacao.textContent = "Verificando…";
    cod.situacao.className = "codigo-situacao";

    try {
      codigoDefinido = await window.FC.codigoGerente.definido();

      cod.situacao.textContent = codigoDefinido
        ? "Código definido."
        : "Nenhum código definido ainda. Defina um para liberar o cadastro de usuários.";

      cod.situacao.classList.add(
        codigoDefinido ? "ok" : "pendente"
      );

      cod.atualRotulo.hidden = !codigoDefinido;
      cod.salvar.textContent = codigoDefinido
        ? "Trocar código"
        : "Salvar código";

      const aviso = window.FC.codigoGerente.aviso();

      cod.aviso.hidden = !aviso;
      cod.aviso.classList.toggle("error", !!aviso);
      cod.aviso.textContent = aviso;
    } catch (e) {
      cod.situacao.textContent =
        e.mensagem ||
        "Não foi possível consultar o código do gerente.";

      cod.situacao.classList.add("erro");
    }
  }

  cod.form.addEventListener("submit", async (evento) => {
    evento.preventDefault();

    if (cod.salvar.disabled) return;

    const { FORMATO } = window.FC.codigoGerente;

    if (codigoDefinido && !FORMATO.test(cod.atual.value)) {
      erroCodigo("Informe o código atual (6 números).");
      cod.atual.focus();
      return;
    }

    if (!FORMATO.test(cod.novo.value)) {
      erroCodigo("O novo código deve ter exatamente 6 números.");
      cod.novo.focus();
      return;
    }

    if (cod.novo.value !== cod.novo2.value) {
      erroCodigo("Os códigos digitados não são iguais.");
      cod.novo2.focus();
      return;
    }

    cod.salvar.disabled = true;
    cod.msg.textContent = "Salvando…";

    try {
      await window.FC.codigoGerente.definir({
        codigoNovo: cod.novo.value,
        codigoAtual: codigoDefinido ? cod.atual.value : "",
      });

      cod.form.reset();

      cod.msg.textContent =
        "Código salvo. Ele não é exibido depois de salvo.";

      window.FC.ui?.toast?.("Código do gerente salvo.");

      await carregarCodigo();
    } catch (e) {
      erroCodigo(
        e.codigo === "codigo_atual_invalido"
          ? "O código atual não confere."
          : e.mensagem || "Não foi possível salvar o código."
      );

      cod.msg.textContent =
        "Guarde o código em local seguro. Ele não é exibido depois de salvo.";
    } finally {
      cod.salvar.disabled = false;
    }
  });

  // Menu responsivo
  const sidebar = document.getElementById("sidebar");
  const menu = document.getElementById("mobile-menu");
  const backdrop = document.getElementById("sidebar-backdrop");

  if (sidebar && menu && backdrop) {
    const fecharMenu = () => {
      sidebar.classList.remove("open");
      backdrop.classList.remove("show");
      menu.setAttribute("aria-expanded", "false");
    };

    menu.addEventListener("click", () => {
      const aberto = sidebar.classList.toggle("open");

      backdrop.classList.toggle("show", aberto);
      menu.setAttribute("aria-expanded", String(aberto));
    });

    backdrop.addEventListener("click", fecharMenu);

    document.addEventListener("keydown", (evento) => {
      if (evento.key === "Escape") {
        fecharMenu();
      }
    });
  }

  window.FC_CONFIGURACOES = {
    get origem() {
      return origemConfiguracoes;
    },
  };

  carregarConfiguracoes();
})();
