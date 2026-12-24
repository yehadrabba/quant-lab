import fcntl
import os
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from sqlalchemy.dialects import postgresql, sqlite

from quantlab.config import ROOT, digest, home, stamp
from quantlab.contracts import Capture, Game
from quantlab.persistence import v1 as db
from quantlab.persistence.v2 import receipts


def engine():
    home().mkdir(parents=True, exist_ok=True)
    url = os.getenv("QL_DATABASE_URL") or f"sqlite:///{home() / 'lab.sqlite'}"
    if not url.startswith(("sqlite:///", "postgresql+psycopg://")):
        raise ValueError("Motor no permitido")
    eng = sa.create_engine(url, hide_parameters=True)
    if eng.dialect.name == "sqlite":

        @sa.event.listens_for(eng, "connect")
        def configure(conn, _):
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA recursive_triggers=ON")
            conn.execute("PRAGMA busy_timeout=15000")

    return eng


def migrate(eng):
    cfg = Config(str(ROOT / "alembic.ini"))
    with eng.begin() as conn:
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")


@contextmanager
def exclusive(eng):
    if eng.dialect.name == "sqlite":
        database = eng.url.database
        lock = (
            Path(database).resolve().with_suffix(".writer")
            if database and database != ":memory:"
            else home() / ".writer"
        )
        with lock.open("a") as f:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield
    else:
        with eng.connect() as c:
            if not c.scalar(sa.text("SELECT pg_try_advisory_lock(309811)")):
                raise BlockingIOError
            try:
                yield
            finally:
                c.execute(sa.text("SELECT pg_advisory_unlock(309811)"))


def append(c, table, **kw):
    insert = sqlite.insert if c.dialect.name == "sqlite" else postgresql.insert
    stmt = insert(table).values(**kw).on_conflict_do_nothing().returning(sa.literal(1))
    return int(c.scalar(stmt) is not None)


def save(c, cap: Capture, received=None):
    if received is not None and cap.observed > received:
        raise ValueError("Recepción anterior a la observación")
    sid = digest([cap.origin, stamp(cap.observed), cap.fingerprint])
    if not append(
        c,
        db.sources,
        id=sid,
        origin=cap.origin,
        observed=stamp(cap.observed),
        fingerprint=cap.fingerprint,
        validation="schema+invariants",
    ):
        return 0
    append(c, receipts, source=sid, received=stamp(received or cap.observed))
    for g in cap.games:
        for t in (g.home, g.away):
            append(c, db.teams, id=t.id, name=t.name)
        append(c, db.seasons, id=str(g.season))
        ids = {"id": g.id, "home": g.home.id, "away": g.away.id, "season": str(g.season)}
        if not append(c, db.events, **ids) and not c.scalar(
            sa.select(db.events.c.id).filter_by(**ids)
        ):
            raise ValueError("Cambio de identidad de evento")
        prior = c.execute(sa.select(db.games.c.doc).filter_by(event=g.id, state="final")).scalars()
        for old in prior:
            if g.state == "final" and (old["home"]["score"], old["away"]["score"]) != (
                g.home.score,
                g.away.score,
            ):
                raise ValueError("Resultados contradictorios · requiere conciliación")
        c.execute(
            db.games.insert().values(
                event=g.id,
                source=sid,
                tip=stamp(g.start),
                state=g.state,
                doc=g.model_dump(mode="json"),
            )
        )
    for table, entries in ((db.boxes, cap.players), (db.injuries, cap.injuries)):
        for row in entries:
            append(c, db.people, id=row.player, name=row.name)
            c.execute(
                table.insert().values(
                    source=sid,
                    event=cap.games[0].id,
                    team=row.team,
                    player=row.player,
                    doc=row.model_dump(mode="json"),
                )
            )
    return len(cap.games)


def at(c, table, cutoff):
    stmt = (
        sa.select(table, db.sources.c.observed, receipts.c.received, db.sources.c.origin)
        .join(db.sources, table.c.source == db.sources.c.id)
        .join(receipts, receipts.c.source == table.c.source)
        .where(db.sources.c.observed <= stamp(cutoff), receipts.c.received <= stamp(cutoff))
        .order_by(
            db.sources.c.observed, receipts.c.received, table.c.source, *table.primary_key.columns
        )
    )
    return list(c.execute(stmt).mappings())


def snapshot(c, cutoff: datetime):
    rows = at(c, db.games, cutoff)
    latest = {}
    refs = {}
    for row in rows:
        g = Game.model_validate(row["doc"])
        if g.id in latest and latest[g.id].state == "final" and g.state != "final":
            continue
        latest[g.id] = g
        refs[g.id] = (row["source"], row["observed"])
    return sorted(latest.values(), key=lambda g: (g.start, g.id)), refs


def latest_group(c, table, cutoff):
    result = {}
    ids = {}
    for row in at(c, table, cutoff):
        event = row["event"]
        if ids.get(event) != row["source"]:
            result[event] = []
            ids[event] = row["source"]
        result[event].append(dict(row))
    if table is db.injuries:
        for r in at(c, db.games, cutoff):
            event = r["event"]
            if (
                event in result
                and "summary?event=" in r["origin"]
                and r["observed"] > result[event][0]["observed"]
            ):
                del result[event]
    return result


def prediction_key(model, doc):
    """El orden de las entidades no es evidencia nueva. Las series temporales sí tienen orden."""
    normalized = {**doc}
    for key in ("coverage", "injuries", "prices"):
        normalized[key] = sorted(doc[key], key=digest)
    return digest([model, normalized])


def unique_predictions(records):
    """Las copias anteriores a la normalización permanecen en el registro inmutable."""
    seen = set()
    for r in records:
        key = prediction_key(r["model"], r["doc"])
        if key not in seen:
            seen.add(key)
            yield r
