import sqlalchemy as sa

from quantlab.persistence import v1

receipts = sa.Table(
    "receipts",
    sa.MetaData(),
    sa.Column("source", sa.String(256), sa.ForeignKey(v1.sources.c.id), primary_key=True),
    sa.Column("received", sa.String(256), nullable=False),
)
