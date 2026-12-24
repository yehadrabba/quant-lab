from alembic import op

from quantlab.persistence.v2 import receipts

revision = "0002"
down_revision = "0001"


def upgrade():
    receipts.create(op.get_bind())
    op.execute("INSERT INTO receipts (source, received) SELECT id, observed FROM sources")
    if op.get_bind().dialect.name == "sqlite":
        for action in ("UPDATE", "DELETE"):
            op.execute(
                f"CREATE TRIGGER immutable_receipts_{action} BEFORE {action} ON receipts BEGIN SELECT RAISE(ABORT, 'append-only'); END"
            )
    else:
        op.execute(
            "CREATE TRIGGER immutable BEFORE UPDATE OR DELETE ON receipts FOR EACH ROW EXECUTE FUNCTION ql_immutable()"
        )


def downgrade():
    raise RuntimeError("Conservar las fechas de recepción")
