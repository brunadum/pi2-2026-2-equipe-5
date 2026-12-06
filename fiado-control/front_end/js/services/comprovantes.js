
(function () {
  const FC = (window.FC = window.FC || {});

  function salvar(comprovante) {
    const tipo = comprovante.tipo;
    const id = String(comprovante.id || "");

    if (tipo !== "venda" && tipo !== "pagamento") {
      throw new Error("Tipo de comprovante inválido.");
    }

    const prefixo = tipo === "venda" ? "venda" : "pag";

    // Uma baixa que paga várias parcelas de uma vez gera um único comprovante,
    // identificado por todos os recebimentos juntos: "pag-14+15+16+17".
    const formato = tipo === "pagamento"
      ? /^pag-(\d+(?:\+\d+)*)$/
      : /^venda-(\d+)$/;
    const match = id.match(formato);

    if (!match) {
      throw new Error("Identificador de comprovante inválido.");
    }

    const numeros = match[1].split("+").map(Number);

    if (
      numeros.some(
        (n) => !Number.isSafeInteger(n) || n <= 0 || n > 2147483647
      )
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
    const pagamento = referencia.match(/^pag-(\d+(?:\+\d+)*)$/);

    if (venda) {
      return FC.api.request(
        `/vendas/${encodeURIComponent(venda[1])}/comprovante`
      );
    }

    if (pagamento && pagamento[1].includes("+")) {
      return obterAgrupado(pagamento[1].split("+"));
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

  const soma = (a, b) =>
    a == null || b == null ? null : Math.round((Number(a) + Number(b)) * 100) / 100;

  // Junta os comprovantes de vários recebimentos da mesma baixa em um só documento.
  async function obterAgrupado(ids) {
    const lista = await Promise.all(
      ids.map((n) =>
        FC.api.request(`/pagamentos/${encodeURIComponent(n)}/comprovante`)
      )
    );

    if (lista.some((c) => !c || c.tipo !== "pagamento" || !c.cliente)) {
      throw new Error("Comprovante não encontrado.");
    }

    lista.sort((a, b) => a.numero - b.numero);
    const base = lista[0];
    const ultimo = lista[lista.length - 1];

    const vendas = new Map();
    lista.forEach((c) =>
      (c.vendas || []).forEach((v) => vendas.set(v.idVenda, v))
    );

    return {
      ...base,
      id: `pag-${lista.map((c) => c.numero).join("+")}`,
      agrupados: lista.map((c) => c.numero),
      valorTotal: lista.reduce((t, c) => soma(t, c.valorTotal), 0),
      principal: lista.reduce((t, c) => soma(t, c.principal), 0),
      juros: lista.reduce((t, c) => soma(t, c.juros), 0),
      multa: lista.reduce((t, c) => soma(t, c.multa), 0),
      linhas: lista.flatMap((c) => c.linhas || []),
      vendas: [...vendas.values()],
      saldoRestante: ultimo.saldoRestante,
      saldoReferencia: ultimo.saldoReferencia,
    };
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
