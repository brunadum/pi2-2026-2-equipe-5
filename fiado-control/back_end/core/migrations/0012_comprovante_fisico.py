from django.db import migrations


# EC-05 / RF-01: via em papel da venda (foto ou PDF). O arquivo fica no armazenamento externo
# (Supabase Storage, bucket privado); aqui ficam só os metadados e o caminho do objeto, para que
# o banco não engorde e o arquivo sobreviva a novos deploys.
SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS comprovante_fisico (
    id_comprovante_fisico SERIAL PRIMARY KEY,
    data_venda DATE NOT NULL,
    id_venda INTEGER REFERENCES venda(id_venda) ON DELETE SET NULL,
    nome_arquivo VARCHAR(150) NOT NULL,
    tipo_arquivo VARCHAR(40) NOT NULL,
    tamanho INTEGER NOT NULL CHECK (tamanho > 0),
    caminho_armazenamento VARCHAR(200) NOT NULL UNIQUE,
    criado_por INTEGER NOT NULL REFERENCES usuario(id_usuario),
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_comprovante_fisico_data ON comprovante_fisico(data_venda);
CREATE INDEX IF NOT EXISTS idx_comprovante_fisico_venda ON comprovante_fisico(id_venda);
"""


class Migration(migrations.Migration):
    dependencies = [('core', '0011_endereco_cliente_venda_item')]
    operations = [migrations.RunSQL(SCHEMA_SQL, migrations.RunSQL.noop)]
