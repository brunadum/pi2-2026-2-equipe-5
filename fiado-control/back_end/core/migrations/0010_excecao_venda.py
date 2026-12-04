from django.db import migrations


# RF07: uma solicitação de exceção por venda recusada por limite excedido ou parcela em
# atraso. Guarda o plano de parcelas pedido, para que a aprovação do gerente gere as
# parcelas sem que o atendente precise registrar a venda de novo.
SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS excecao_venda (
    id_excecao SERIAL PRIMARY KEY,
    id_venda INTEGER NOT NULL UNIQUE REFERENCES venda(id_venda) ON DELETE CASCADE,
    quantidade_parcelas INTEGER NOT NULL CHECK (quantidade_parcelas >= 1),
    data_primeiro_vencimento DATE NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pendente' CHECK (status IN ('pendente', 'aprovada', 'negada')),
    solicitado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    decidido_por INTEGER REFERENCES usuario(id_usuario),
    decidido_em TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_excecao_venda_status ON excecao_venda(status);
"""


class Migration(migrations.Migration):
    dependencies = [('core', '0009_codigo_gerente')]
    operations = [migrations.RunSQL(SCHEMA_SQL, migrations.RunSQL.noop)]
