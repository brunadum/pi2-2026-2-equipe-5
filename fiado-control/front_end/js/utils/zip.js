// Gera um arquivo .zip simples (sem compressão) no navegador (namespace global FC.zip).
// Usado para baixar de uma vez todos os comprovantes físicos de um período.
(function () {
  const FC = (window.FC = window.FC || {});

  const TABELA = (() => {
    const t = new Uint32Array(256);
    for (let n = 0; n < 256; n++) {
      let c = n;
      for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
      t[n] = c >>> 0;
    }
    return t;
  })();

  function crc32(bytes) {
    let c = 0xffffffff;
    for (let i = 0; i < bytes.length; i++) c = TABELA[(c ^ bytes[i]) & 0xff] ^ (c >>> 8);
    return (c ^ 0xffffffff) >>> 0;
  }

  function dosData(d) {
    const hora = (d.getHours() << 11) | (d.getMinutes() << 5) | (d.getSeconds() >> 1);
    const dia = (Math.max(d.getFullYear() - 1980, 0) << 9) | ((d.getMonth() + 1) << 5) | d.getDate();
    return { hora, dia };
  }

  // arquivos: [{ nome: "a.pdf", dados: Uint8Array }]  →  Blob (application/zip)
  function criar(arquivos) {
    const texto = new TextEncoder();
    const { hora, dia } = dosData(new Date());
    const partes = [];
    const central = [];
    let posicao = 0;

    for (const arq of arquivos) {
      const nome = texto.encode(arq.nome);
      const dados = arq.dados;
      const crc = crc32(dados);

      const local = new DataView(new ArrayBuffer(30));
      local.setUint32(0, 0x04034b50, true);
      local.setUint16(4, 20, true);
      local.setUint16(6, 0x0800, true); // nomes em UTF-8
      local.setUint16(8, 0, true); // sem compressão
      local.setUint16(10, hora, true);
      local.setUint16(12, dia, true);
      local.setUint32(14, crc, true);
      local.setUint32(18, dados.length, true);
      local.setUint32(22, dados.length, true);
      local.setUint16(26, nome.length, true);
      local.setUint16(28, 0, true);
      partes.push(local.buffer, nome, dados);

      const cab = new DataView(new ArrayBuffer(46));
      cab.setUint32(0, 0x02014b50, true);
      cab.setUint16(4, 20, true);
      cab.setUint16(6, 20, true);
      cab.setUint16(8, 0x0800, true);
      cab.setUint16(10, 0, true);
      cab.setUint16(12, hora, true);
      cab.setUint16(14, dia, true);
      cab.setUint32(16, crc, true);
      cab.setUint32(20, dados.length, true);
      cab.setUint32(24, dados.length, true);
      cab.setUint16(28, nome.length, true);
      cab.setUint32(42, posicao, true);
      central.push(cab.buffer, nome);

      posicao += 30 + nome.length + dados.length;
    }

    const tamanhoCentral = central.reduce((s, p) => s + (p.byteLength ?? p.length), 0);
    const fim = new DataView(new ArrayBuffer(22));
    fim.setUint32(0, 0x06054b50, true);
    fim.setUint16(8, arquivos.length, true);
    fim.setUint16(10, arquivos.length, true);
    fim.setUint32(12, tamanhoCentral, true);
    fim.setUint32(16, posicao, true);

    return new Blob([...partes, ...central, fim.buffer], { type: "application/zip" });
  }

  FC.zip = { criar, crc32 };
})();
