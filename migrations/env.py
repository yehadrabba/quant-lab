from alembic import context

from quantlab.persistence.store import engine
from quantlab.persistence.v1 import schema


def apply(connection):
    context.configure(connection=connection, target_metadata=schema)
    with context.begin_transaction():
        context.run_migrations()


if "connection" in context.config.attributes:
    apply(context.config.attributes["connection"])
else:
    with engine().begin() as conn:
        apply(conn)
