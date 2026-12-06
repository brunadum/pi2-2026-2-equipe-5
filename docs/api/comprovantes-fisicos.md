# Comprovantes físicos — contrato para o back-end

O "comprovante físico" é a via em papel que a loja entrega ao cliente. O funcionário fotografa (ou escaneia
em PDF) e anexa no sistema, na hora da venda ou depois, em Configurações › Comprovante físico. O gerente
consulta e baixa tudo em Relatórios › Comprovantes físicos, por data ou período.

> **Status:** rotas implementadas no back-end (#116). O arquivo fica no Supabase Storage (bucket privado) e o
> banco guarda só os metadados e o caminho (`comprovante_fisico`, migração `0012`). Com as rotas no ar, o aviso do
> front some sozinho. Falta apenas configurar `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` e `SUPABASE_BUCKET` no Render
> (ver `docs/kt/02-variaveis-ambiente.md`).

## Regras
- Formatos aceitos: JPG, PNG, WEBP, HEIC/HEIF e PDF. Tamanho máximo: 10 MB (o front já valida).
- `data_venda` é a data da venda a que o papel se refere (AAAA-MM-DD, não pode ser futura).
- `id_venda` é opcional. Quando informado, a venda deve existir e estar **aprovada** (rejeitada, cancelada ou pendente é recusada com `422 venda_nao_aprovada`).
- O tipo do arquivo é decidido pelo **conteúdo** (assinatura dos primeiros bytes), não pelo nome nem pelo tipo enviado pelo navegador.
- Anexar: gerente e funcionário. Listar e baixar: somente gerente (403 para funcionário).
- Todas as rotas exigem `Authorization: Bearer <token>`.

## POST /comprovantes-fisicos
`multipart/form-data` com os campos:

| campo | obrigatório | descrição |
|---|---|---|
| `arquivo` | sim | foto ou PDF |
| `data_venda` | sim | AAAA-MM-DD |
| `id_venda` | não | inteiro positivo |

Resposta `201`:
```json
{
  "id_comprovante_fisico": 12,
  "data_venda": "2026-12-05",
  "id_venda": 9,
  "nome_arquivo": "recibo.pdf",
  "tipo_arquivo": "application/pdf",
  "tamanho": 183420,
  "criado_em": "2026-12-05T13:44:10"
}
```
Erros: `400 campo_invalido` (data inválida/futura, arquivo ausente), `404 venda_nao_encontrada`,
`413 arquivo_muito_grande`, `415 formato_nao_aceito`, `422 venda_nao_aprovada`, `503 armazenamento_indisponivel`
(armazenamento fora do ar ou sem configuração; nada é gravado no banco).

## GET /comprovantes-fisicos?data_inicio=AAAA-MM-DD&data_fim=AAAA-MM-DD
Lista (mais recente primeiro) os comprovantes cuja `data_venda` está no período. Os dois filtros são opcionais.
Resposta `200`: lista com o mesmo formato do POST (o front também aceita `{ "comprovantes": [...] }`).
Pode incluir `nome_cliente` quando houver `id_venda`.

## GET /comprovantes-fisicos/{id}/arquivo
Devolve o arquivo original, com o `Content-Type` correto (o front usa o Blob para abrir ou baixar).
`404 comprovante_nao_encontrado` se o id não existir; `503 armazenamento_indisponivel` se o armazenamento não responder. A API repassa o conteúdo (o bucket é privado).

## Auditoria
A operação `anexo_comprovante_fisico` é registrada em `auditoria_financeira` (usuário, data/hora, `id_comprovante_fisico` como recurso, e `id_venda`, data, nome, tipo e tamanho nos valores novos), na mesma transação do registro.

## CORS
Se o front for servido por outro domínio, liberar `multipart/form-data` no `CORS_ALLOW_HEADERS` já existente
(não é preciso novo cabeçalho).
