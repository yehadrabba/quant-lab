"""Metadatos congelados de 0001. Las modificaciones futuras requieren otra revisión."""

import sqlalchemy as sa

schema = sa.MetaData()


def text(name, **kw):
    return sa.Column(name, sa.String(256), nullable=False, **kw)


def blob(name="doc"):
    return sa.Column(name, sa.JSON, nullable=False)


def key():
    return text("id", primary_key=True)


def table(name, *cols):
    return sa.Table(name, schema, *cols)


def ref(name, target, **kw):
    return sa.Column(name, sa.String(256), sa.ForeignKey(target + ".id"), nullable=False, **kw)


runs = table("runs", key(), text("started"), text("state"), blob())
incidents = table("incidents", key(), text("at"), text("step"), text("reason"), text("proposal"))
sources = table(
    "sources",
    key(),
    text("origin"),
    text("observed", index=True),
    text("fingerprint"),
    text("validation"),
)
teams = table("teams", key(), text("name"))
people = table("players", key(), text("name"))
seasons = table("seasons", key())
events = table(
    "events", key(), ref("season", "seasons"), ref("home", "teams"), ref("away", "teams")
)
games = table(
    "games",
    ref("event", "events", primary_key=True),
    ref("source", "sources", primary_key=True),
    text("tip"),
    text("state"),
    blob(),
)
boxes = table(
    "boxes",
    ref("event", "events", primary_key=True),
    ref("source", "sources", primary_key=True),
    ref("player", "players", primary_key=True),
    ref("team", "teams"),
    blob(),
)
injuries = table(
    "injuries",
    ref("event", "events", primary_key=True),
    ref("source", "sources", primary_key=True),
    ref("player", "players", primary_key=True),
    ref("team", "teams"),
    blob(),
)
prices = table(
    "prices",
    key(),
    ref("event", "events"),
    text("market"),
    text("provider"),
    text("captured"),
    text("received"),
    blob(),
    sa.UniqueConstraint("event", "market", "provider", "captured"),
)
models = table("models", key(), blob())
predictions = table(
    "predictions",
    key(),
    ref("event", "events"),
    ref("model", "models"),
    text("cutoff"),
    text("tip"),
    blob(),
    sa.CheckConstraint("cutoff < tip"),
)
reports = table("reports", key(), ref("run_id", "runs"), text("cutoff"), blob())
experiments = table("experiments", key(), text("cutoff"), blob())
audits = table("audits", key(), text("at"), blob())
evaluations = table(
    "evaluations", key(), ref("prediction", "predictions"), ref("source", "sources"), blob()
)
