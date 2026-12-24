from alembic import op

from quantlab.persistence.v1 import schema

revision = "0001"
down_revision = None


def upgrade():
    schema.create_all(op.get_bind())
    if op.get_bind().dialect.name == "sqlite":
        for name in (
            "predictions",
            "prices",
            "games",
            "sources",
            "boxes",
            "injuries",
            "evaluations",
            "models",
            "experiments",
            "audits",
            "reports",
        ):
            for action in ("UPDATE", "DELETE"):
                op.execute(f"""CREATE TRIGGER immutable_{name}_{action}
                BEFORE {action} ON {name} BEGIN SELECT RAISE(ABORT, 'append-only'); END""")
    else:
        op.execute("""CREATE FUNCTION ql_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN RAISE EXCEPTION 'append-only'; END; $$""")
        for name in (
            "predictions",
            "prices",
            "games",
            "sources",
            "boxes",
            "injuries",
            "evaluations",
            "models",
            "experiments",
            "audits",
            "reports",
        ):
            op.execute(
                f"CREATE TRIGGER immutable BEFORE UPDATE OR DELETE ON {name} FOR EACH ROW EXECUTE FUNCTION ql_immutable()"
            )


def downgrade():
    raise RuntimeError("Historial protegido. Restaure una copia en una base independiente.")
