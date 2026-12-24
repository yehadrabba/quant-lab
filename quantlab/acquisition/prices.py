import csv
import json
from datetime import timedelta
from pathlib import Path
from typing import Literal, Protocol, Self

import numpy as np
import sqlalchemy as sa
from pydantic import AwareDatetime, Field, model_validator

from quantlab.config import digest, stamp
from quantlab.contracts import EVENT, PLAYER, TEAM, Identifier, Name, Record
from quantlab.features import frequency, values
from quantlab.models import player_projection
from quantlab.persistence import v1 as db
from quantlab.persistence.store import append, latest_group, snapshot


class Price(Record):
    event: Identifier
    team: Identifier | None = None
    player: Identifier | None = None
    family: str
    side: Literal["over", "under", "yes", "no"]
    line: float = Field(ge=0, le=600, multiple_of=0.5)
    decimal: float | None = Field(default=None, gt=1, le=10000)
    provider: Name
    captured: AwareDatetime
    state: Literal["confirmed", "unverified", "unavailable"]
    evidence: str = Field(pattern=r"^[A-Za-z0-9_.\-]{3,100}$")

    @model_validator(mode="after")
    def valid(self) -> Self:
        category = (
            self.family in EVENT
            and not self.player
            and not self.team
            or self.family in PLAYER
            and self.player
            and self.team
            or self.family in TEAM
            and self.team
            and not self.player
        )
        if not category:
            raise ValueError("Familia o entidad incompatible")
        binary = self.family in ("WIN", "DD", "TD")
        if binary != (self.side in ("yes", "no")) or (binary and self.line != 0.5):
            raise ValueError("Umbral no compatible")
        if (self.decimal is None) != (self.state == "unavailable"):
            raise ValueError("Precio incompatible")
        return self

    def key(self):
        return (self.event, self.team, self.player, self.family, self.line, self.provider)


class PriceSource(Protocol):
    def read(self) -> list[Price]: ...


class LocalPrices:
    def __init__(self, path: Path):
        self.path = path

    def read(self):
        if self.path.stat().st_size > 2_000_000:
            raise ValueError("Archivo excesivo")
        with self.path.open(encoding="utf-8-sig", newline="") as f:
            if self.path.suffix == ".csv":
                reader = csv.DictReader(f)
                if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
                    raise ValueError("Cabecera inválida")
                raw = [{k: (v or None) for k, v in r.items()} for r in reader]
            elif self.path.suffix == ".json":
                raw = json.load(f)
            else:
                raise ValueError("Formato inválido")
        if not isinstance(raw, list) or not raw:
            raise ValueError("Lista vacía")
        return [Price.model_validate(r) for r in raw]


def ingest_prices(c, source: PriceSource, received):
    games = {g.id: g for g in snapshot(c, received)[0]}
    known = latest_group(c, db.boxes, received)
    count = 0
    for p in source.read():
        g = games.get(p.event)
        if (
            not g
            or p.captured > received
            or p.captured >= g.start
            or (p.team and p.team not in (g.home.id, g.away.id))
        ):
            raise ValueError("Evento, equipo u hora incompatible")
        if p.player:
            played = [
                (games[e].start, r["team"])
                for e, rows in known.items()
                for r in rows
                if r["player"] == p.player
                and games[e].start < p.captured
                and games[e].season == g.season
            ]
            if not played or {team for t, team in played if t == max(played)[0]} != {p.team}:
                raise ValueError("Sin identidad de jugador para ese equipo")
        doc = p.model_dump(mode="json") | {"captured": stamp(p.captured)}
        ident = digest(doc)
        added = append(
            c,
            db.prices,
            id=ident,
            market=digest([*p.key(), p.side]),
            provider=p.provider,
            event=g.id,
            captured=stamp(p.captured),
            received=stamp(received),
            doc=doc,
        )
        if not added and not c.scalar(sa.select(db.prices.c.id).filter_by(id=ident)):
            raise ValueError("Dos precios distintos en el mismo instante")
        count += added
    return count


def quotes_at(c, cutoff):
    t = db.prices
    stmt = (
        sa.select(t.c.doc)
        .where(t.c.received <= stamp(cutoff), t.c.captured <= stamp(cutoff))
        .order_by(t.c.captured)
    )
    return [Price.model_validate(row) for row in c.scalars(stmt)]


def compare(quotes, g, cutoff, config, dist, logs, injuries):
    latest = {}
    for p in quotes:
        if p.event == g.id:
            latest[p.key(), p.side] = p
    result = []
    for (key, side), p in latest.items():
        entry = p.model_dump(mode="json")
        result.append(entry)
        entry["usable"] = False
        if p.state != "confirmed" or cutoff - p.captured > timedelta(minutes=config.price_minutes):
            continue
        entry["usable"] = True
        entry["implied"] = 1 / p.decimal
        other = latest.get(
            (key, {"over": "under", "under": "over", "yes": "no", "no": "yes"}[side])
        )
        if other and other.state == "confirmed" and p.captured == other.captured:
            entry["overround"] = 1 / p.decimal + 1 / other.decimal - 1
            entry["normalized"] = entry["implied"] / (entry["overround"] + 1)
        high = side in ("over", "yes")
        if p.player:
            xs = [
                values(r["stats"])[p.family]
                for r in logs.get(p.player, [])
                if r["played"] and r["team"] == p.team
            ][-20:]
            if len(xs) < config.minimum or any(
                i["player"] == p.player and i["status"].lower() == "out" for i in injuries
            ):
                continue
            probs = player_projection(xs, p.line)
            prob = probs["over" if high else "under"]
            push = probs["push"]
            historical = frequency(xs if high else [-x for x in xs], p.line if high else -p.line)
        elif dist is not None:
            h, a = dist.scores.T
            x, y = (h, a) if p.team == g.home.id else (a, h)
            series = {"WIN": (x > y).astype(int), "TOTAL": x + y, "TEAM_PTS": x}[p.family]
            prob = float(dist.weights @ (series > p.line if high else series < p.line))
            push = float(dist.weights @ (series == p.line))
            historical = None
        else:
            continue
        entry.update(probability=prob, push=push, historical=historical)
        if push < 1 - 1e-10:
            entry["gap_conditional"] = prob / (1 - push) - entry["implied"]
    return result


def close_and_score(entry, g, box, quotes):
    p = Price.model_validate({k: entry[k] for k in Price.model_fields})
    if p.player:
        row = next((r["doc"] for r in box if r["player"] == p.player and r["team"] == p.team), None)
        if not row or not row["played"]:
            return None
        actual = values(row["stats"])[p.family]
    else:
        x, y = (g.home, g.away) if p.team == g.home.id else (g.away, g.home)
        actual = {"TOTAL": x.score + y.score, "TEAM_PTS": x.score, "WIN": int(x.score > y.score)}[
            p.family
        ]
    match = [q for q in quotes if q.key() == p.key() and q.side == p.side and q.captured < g.start]
    last = max(match, key=lambda q: q.captured, default=None)
    sign = (1 if p.side in ("over", "yes") else -1) * np.sign(actual - p.line)
    return {
        "family": p.family,
        "team": p.team,
        "player": p.player,
        "actual": actual,
        "line": p.line,
        "side": p.side,
        "outcome": int(sign),
        "provider": p.provider,
        "decimal": p.decimal,
        "probability": entry["probability"],
        "unit_return": p.decimal - 1 if sign > 0 else (-1 if sign < 0 else 0),
        "last_observed": last.decimal if last and last.state == "confirmed" else None,
        "last_observed_at": stamp(last.captured) if last and last.state == "confirmed" else None,
        "decimal_change": last.decimal - p.decimal if last and last.state == "confirmed" else None,
        "implied_change": 1 / last.decimal - 1 / p.decimal
        if last and last.state == "confirmed"
        else None,
        "evidence": p.evidence,
        "captured": stamp(p.captured),
        "push": entry["push"],
    }
