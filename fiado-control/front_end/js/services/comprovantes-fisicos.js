// Serviço dos comprovantes físicos (a via em papel da loja, fotografada ou em PDF) — FC.comprovantesFisicos.
//
// Rotas que o back-end precisa oferecer (contrato em docs/api/comprovantes-fisicos.md):
//   POST /comprovantes-fisicos                 multipart: arquivo, data_venda (AAAA-MM-DD), id_venda (opcional)
//   GET  /comprovantes-fisicos?data_inicio=&data_fim=    → lista (somente gerente)
//   GET  /comprovantes-fisicos/{id}/arquivo    → o arquivo enviado
//
// Enquanto essas rotas não existem (404 sem corpo / 405), os arquivos ficam guardados NESTE navegador
// (IndexedDB) e a tela avisa o usuário. Assim o fluxo já funciona, mas só enxerga o que foi anexado aqui.
(function () {
  const FC = (window.FC = window.FC || {});
  const { request, obterBlob, salvarBlob } = FC.api;

  const TIPOS_ACEITOS = ["image/jpeg", "image/png", "image/webp", "image/heic", "image/heif", "application/pdf"];
  const EXTENSOES = { "image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/heic": "heic", "image/heif": "heif", "application/pdf": "pdf" };
  const TAMANHO_MAXIMO = 10 * 1024 * 1024; // 10 MB

  const state = { local: false };
  const modoLocal = () => state.local;

  const aviso = () =>
    state.local
      ? "O servidor ainda não guarda comprovantes físicos. Os arquivos ficam salvos apenas neste navegador e não aparecem em outros computadores."
      : "";

  function validarArquivo(arquivo) {
    if (!arquivo) return "Escolha a foto ou o PDF do comprovante.";
    const tipo = (arquivo.type || "").toLowerCase();
    const ext = (arquivo.name.split(".").pop() || "").toLowerCase();
    const okTipo = TIPOS_ACEITOS.includes(tipo) || (!tipo && ["jpg", "jpeg", "png", "webp", "heic", "pdf"].includes(ext));
    if (!okTipo) return "Formato não aceito. Envie uma foto (JPG, PNG, WEBP ou HEIC) ou um PDF.";
    if (arquivo.size === 0) return "O arquivo está vazio.";
    if (arquivo.size > TAMANHO_MAXIMO) return "O arquivo é grande demais. O limite é 10 MB.";
    return "";
  }

  function extensao(registro) {
    const doNome = (registro.nome_arquivo || "").split(".").pop();
    return EXTENSOES[registro.tipo_arquivo] || (doNome && doNome.length <= 5 ? doNome : "bin");
  }

  const nomeDownload = (r) => `comprovante-fisico-${r.data_venda || "sem-data"}-${String(r.id).replace(/[^\w-]/g, "")}.${extensao(r)}`;

  // ------------------------------------------------------------------ armazenamento local (IndexedDB)
  let bancoPromessa = null;
  function banco() {
    if (!bancoPromessa) {
      bancoPromessa = new Promise((resolve, reject) => {
        if (!window.indexedDB) return reject(new Error("Este navegador não permite guardar arquivos localmente."));
        const req = indexedDB.open("fiadoControl.comprovantesFisicos", 1);
        req.onupgradeneeded = () => req.result.createObjectStore("anexos", { keyPath: "chave", autoIncrement: true });
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => reject(new Error("Não foi possível abrir o armazenamento local."));
      });
    }
    return bancoPromessa;
  }

  async function transacao(modo, fn) {
    const db = await banco();
    return new Promise((resolve, reject) => {
      const tx = db.transaction("anexos", modo);
      const r = fn(tx.objectStore("anexos"));
      tx.oncomplete = () => resolve(r && "result" in r ? r.result : undefined);
      tx.onerror = () => reject(new Error("Falha ao acessar o armazenamento local."));
      tx.onabort = () => reject(new Error("Falha ao acessar o armazenamento local."));
    });
  }

  const doLocal = (x) => ({
    id: `local-${x.chave}`,
    local: true,
    data_venda: x.data_venda,
    id_venda: x.id_venda || null,
    nome_arquivo: x.nome_arquivo,
    tipo_arquivo: x.tipo_arquivo,
    tamanho: x.tamanho,
    criado_em: x.criado_em,
  });

  async function anexarLocal({ arquivo, dataVenda, idVenda }) {
    const buffer = await arquivo.arrayBuffer();
    const chave = await transacao("readwrite", (s) =>
      s.add({
        data_venda: dataVenda,
        id_venda: idVenda || null,
        nome_arquivo: arquivo.name,
        tipo_arquivo: arquivo.type || "application/octet-stream",
        tamanho: arquivo.size,
        criado_em: new Date().toISOString(),
        dados: buffer,
      }),
    );
    return { id: `local-${chave}`, local: true, data_venda: dataVenda, id_venda: idVenda || null, nome_arquivo: arquivo.name };
  }

  async function listarLocal({ data_inicio, data_fim } = {}) {
    const todos = await transacao("readonly", (s) => s.getAll());
    return (todos || [])
      .filter((x) => (!data_inicio || x.data_venda >= data_inicio) && (!data_fim || x.data_venda <= data_fim))
      .map(doLocal);
  }

  async function blobLocal(registro) {
    const chave = Number(String(registro.id).replace("local-", ""));
    const x = await transacao("readonly", (s) => s.get(chave));
    if (!x) throw new Error("Arquivo não encontrado neste navegador.");
    return new Blob([x.dados], { type: x.tipo_arquivo });
  }

  // ------------------------------------------------------------------ API
  const normalizar = (r) => ({
    id: String(r.id_comprovante_fisico ?? r.id),
    local: false,
    data_venda: String(r.data_venda || "").slice(0, 10),
    id_venda: r.id_venda ?? null,
    nome_cliente: r.nome_cliente || "",
    nome_arquivo: r.nome_arquivo || "",
    tipo_arquivo: r.tipo_arquivo || r.tipo || "",
    tamanho: r.tamanho ?? null,
    criado_em: r.criado_em || r.data_anexo || "",
  });

  async function anexar({ arquivo, dataVenda, idVenda }) {
    const problema = validarArquivo(arquivo);
    if (problema) throw new Error(problema);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(dataVenda || "")) throw new Error("Informe a data da venda.");

    if (!state.local) {
      const form = new FormData();
      form.append("arquivo", arquivo, arquivo.name);
      form.append("data_venda", dataVenda);
      if (idVenda) form.append("id_venda", String(idVenda));
      try {
        const r = await request("/comprovantes-fisicos", { method: "POST", body: form });
        return normalizar(r || {});
      } catch (e) {
        if (!e.naoImplementado) throw e;
        state.local = true; // rota ainda não existe no servidor
      }
    }
    return anexarLocal({ arquivo, dataVenda, idVenda });
  }

  async function listar({ data_inicio, data_fim } = {}) {
    if (!state.local) {
      const q = new URLSearchParams();
      if (data_inicio) q.set("data_inicio", data_inicio);
      if (data_fim) q.set("data_fim", data_fim);
      try {
        const r = await request(`/comprovantes-fisicos${q.toString() ? `?${q}` : ""}`);
        const lista = Array.isArray(r) ? r : r?.comprovantes || [];
        return lista.map(normalizar);
      } catch (e) {
        if (!e.naoImplementado) throw e;
        state.local = true;
      }
    }
    return listarLocal({ data_inicio, data_fim });
  }

  async function obterArquivo(registro) {
    return registro.local ? blobLocal(registro) : obterBlob(`/comprovantes-fisicos/${encodeURIComponent(registro.id)}/arquivo`);
  }

  async function baixar(registro) {
    salvarBlob(await obterArquivo(registro), nomeDownload(registro));
  }

  // Abre o arquivo em outra aba (foto ou PDF).
  async function abrir(registro) {
    const url = URL.createObjectURL(await obterArquivo(registro));
    const janela = window.open(url, "_blank");
    if (!janela) location.href = url;
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  }

  // Todos os arquivos da lista em um único .zip.
  async function baixarTodos(lista, rotuloPeriodo = "") {
    const arquivos = [];
    for (const r of lista) {
      const blob = await obterArquivo(r);
      arquivos.push({ nome: nomeDownload(r), dados: new Uint8Array(await blob.arrayBuffer()) });
    }
    const hoje = new Date().toISOString().slice(0, 10);
    salvarBlob(FC.zip.criar(arquivos), `comprovantes-fisicos-${rotuloPeriodo || hoje}.zip`);
  }

  FC.comprovantesFisicos = {
    TAMANHO_MAXIMO,
    validarArquivo,
    anexar,
    listar,
    abrir,
    baixar,
    baixarTodos,
    modoLocal,
    aviso,
  };
})();
