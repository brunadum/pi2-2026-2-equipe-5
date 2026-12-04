from django.db import migrations


# Endereço do cliente e itens da venda (#106). O `init-scripts/01-schema.sql` já cria essas
# estruturas numa instalação nova; esta migração leva as mesmas mudanças aos bancos que já
# existiam (Supabase de produção e bancos locais antigos). Tudo é idempotente.
SCHEMA_SQL = """
ALTER TABLE cliente
ADD COLUMN IF NOT EXISTS logradouro_bairro VARCHAR(255),
ADD COLUMN IF NOT EXISTS numero VARCHAR(20);

CREATE TABLE IF NOT EXISTS venda_item (
    id_item SERIAL PRIMARY KEY,
    id_venda INTEGER NOT NULL REFERENCES venda(id_venda) ON DELETE CASCADE,
    nome_produto VARCHAR(150) NOT NULL,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    preco_unitario NUMERIC(10, 2) NOT NULL CHECK (preco_unitario >= 0),
    subtotal NUMERIC(10, 2) NOT NULL CHECK (subtotal >= 0)
);

CREATE INDEX IF NOT EXISTS idx_venda_item_id_venda ON venda_item(id_venda);
"""


class Migration(migrations.Migration):
    dependencies = [('core', '0010_excecao_venda')]
    operations = [migrations.RunSQL(SCHEMA_SQL, migrations.RunSQL.noop)]
