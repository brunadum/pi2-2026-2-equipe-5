
(function () {
  const FC = (window.FC = window.FC || {});

  function salvar(comprovante) {
    const tipo = comprovante.tipo;
    const id = String(comprovante.id || "");

    if (tipo !== "venda" && tipo !== "pagamento") {
      throw new Error("Tipo de comprovante inválido.");
    }

    const prefixo = tipo === "venda" ? "venda" : "pag";

    const formato = new RegExp(`^${prefixo}-(\\d+)$`);
    const match = id.match(formato);

    if (!match) {
      throw new Error("Identificador de comprovante inválido.");
    }

    const numero = Number(match[1]);

    if (
      !Number.isSafeInteger(numero) ||
      numero <= 0 ||
      numero > 2147483647
    ) {
      throw new Error(
        "O comprovante precisa de um identificador válido do backend."
      );
    }

    const pagina = tipo === "venda"
      ? "comprovante-venda.html"
      : "comprovante-pagamento.html";

    return {
      id,
      url: `${pagina}?id=${encodeURIComponent(id)}`,
    };
  }

  async function obter(id) {
    const referencia = String(id || "");

    const venda = referencia.match(/^venda-(\d+)$/);
    const pagamento = referencia.match(/^pag-(\d+)$/);

    if (venda) {
      return FC.api.request(
        `/vendas/${encodeURIComponent(venda[1])}/comprovante`
      );
    }

    if (pagamento) {
      const numero = Number(pagamento[1]);

      if (
        !Number.isSafeInteger(numero) ||
        numero <= 0 ||
        numero > 2147483647
      ) {
        throw new Error(
          "Identificador de pagamento inválido."
        );
      }

      return FC.api.request(
        `/pagamentos/${encodeURIComponent(pagamento[1])}/comprovante`
      );
    }

    throw new Error("Identificador de comprovante inválido.");
  }

  function abrir(url, { imprimir = false } = {}) {
    const destino = url + (imprimir ? "&imprimir=1" : "");

    const janela = window.open(destino, "_blank");

    if (!janela) {
      location.href = destino;
    }
  }

  function perguntarImpressao({ titulo, mensagem, url }) {
    return FC.ui.confirmar({
      titulo,
      mensagem,
      rotuloConfirmar: "Imprimir comprovante",
      rotuloCancelar: "Agora não",
    }).then((sim) => {
      if (sim) {
        abrir(url, { imprimir: true });
      }

      return sim;
    });
  }

  FC.comprovantes = {
    salvar,
    obter,
    abrir,
    perguntarImpressao,
  };
})();
