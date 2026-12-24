"""Solo GET a dos rutas públicas concretas. Sin sesiones de usuario ni enlaces derivados."""

import json
import ssl
import time
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path

import httpx

from quantlab.config import SPORT_DAY, now
from quantlab.contracts import Capture, Game, Injury, Player, Team

BASE = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/"
STATS = {
    "points",
    "rebounds",
    "assists",
    "fieldGoalsMade",
    "fieldGoalsAttempted",
    "threePointFieldGoalsMade",
    "threePointFieldGoalsAttempted",
    "freeThrowsMade",
    "freeThrowsAttempted",
}


class SourceError(Exception):
    pass


def team(row, state):
    t = row["team"]
    if row["id"] != t["id"]:
        raise ValueError("ID de equipo")
    final = state == "final"
    return Team(
        id=t["id"],
        name=t["displayName"],
        score=row.get("score") if state in ("final", "live") else None,
        periods=[p.get("value", p.get("displayValue")) for p in row.get("linescores", [])]
        if final
        else [],
        stats={
            i["name"]: i["displayValue"] for i in row.get("statistics", []) if i["name"] in STATS
        }
        if final
        else {},
    )


def game(event):
    (comp,) = event["competitions"]
    if comp["id"] != event["id"] or event["uid"] != "s:40~l:46~e:" + event["id"]:
        raise ValueError("Evento NBA")
    status = comp["status"]["type"]
    state = {"pre": "pre", "in": "live", "post": "final"}[status["state"]]
    if status["name"] in (
        "STATUS_POSTPONED",
        "STATUS_CANCELED",
        "STATUS_SUSPENDED",
        "STATUS_DELAYED",
    ) or not comp.get("timeValid", True):
        state = "inactive"
    if (state == "final") != status["completed"]:
        raise ValueError("Estado no conciliado")
    first, second = comp["competitors"]
    sides = {x["homeAway"]: team(x, state) for x in (first, second)}
    return Game(
        id=event["id"],
        start=comp["date"],
        season=event["season"]["year"],
        stage=event["season"]["type"],
        state=state,
        home=sides["home"],
        away=sides["away"],
        neutral=comp.get("neutralSite", False),
    )


def parse_board(data, day, **meta):
    if data["leagues"][0]["abbreviation"] != "NBA":
        raise ValueError("Liga inesperada")
    games = [game(e) for e in data["events"]]
    if any(g.start.astimezone(SPORT_DAY).date() != day for g in games):
        raise ValueError("Fecha de jornada incorrecta")
    return Capture(games=games, **meta)


def box_line(row, labels, team_id):
    minutes = None
    s = {}
    if not row["didNotPlay"]:
        raw = dict(zip(labels, row["stats"], strict=True))
        m, _, sec = raw["MIN"].partition(":")
        if not 0 <= int(sec or 0) < 60:
            raise ValueError("Minutos inválidos")
        minutes = int(m) + int(sec or 0) / 60
        s = {
            k: int(raw[k]) for k in ("PTS", "REB", "AST", "STL", "BLK", "TO", "PF", "OREB", "DREB")
        }
        for name, key in (("FG", "FG"), ("3PT", "3P"), ("FT", "FT")):
            s[key + "M"], s[key + "A"] = map(int, raw[name].split("-"))
    return Player(
        player=row["athlete"]["id"],
        name=row["athlete"]["displayName"],
        team=team_id,
        starter=row["starter"],
        played=not row["didNotPlay"],
        minutes=minutes,
        stats=s,
    )


def parse_summary(data, expected, **meta):
    g = game(data["header"])
    if g.id != expected:
        raise ValueError("Resumen de otro evento")
    players = []
    injuries = []
    if g.state == "final":
        for side in data["boxscore"]["players"]:
            (group,) = side["statistics"]
            players.extend(
                box_line(p, group["labels"], side["team"]["id"]) for p in group["athletes"]
            )
    # El bloque de lesiones de ESPN puede describir el presente incluso en resúmenes antiguos.
    if g.state == "pre" and g.start > meta["observed"]:
        for side in data.get("injuries", []):
            for i in side["injuries"]:
                injuries.append(
                    Injury(
                        player=i["athlete"]["id"],
                        name=i["athlete"]["displayName"],
                        team=side["team"]["id"],
                        status=i["status"],
                        published=i["date"],
                    )
                )
    return Capture(games=[g], players=players, injuries=injuries, **meta)


class ESPN:
    def __init__(self, cache: Path, *, transport=None, wait=time.sleep, clock=now):
        self.cache = cache
        self.wait = wait
        self.clock = clock
        self.transport = transport
        self.last = None

    def _fetch(self, url, parse, argument):
        path = self.cache / (sha256(url.encode()).hexdigest() + ".json")
        if path.exists():
            item = Capture.model_validate_json(path.read_bytes())
            if item.origin == url and timedelta(0) <= self.clock() - item.observed < timedelta(
                minutes=10
            ):
                return item
        with httpx.Client(
            timeout=18,
            verify=ssl.create_default_context(),
            trust_env=True,
            transport=self.transport,
            headers={"User-Agent": "QuantLab/3.0 (private sports research)"},
        ) as client:
            for attempt in range(3):
                if self.last is not None:
                    self.wait(max(0, 1.5 - (time.monotonic() - self.last)))
                self.last = time.monotonic()
                try:
                    with client.stream("GET", url) as r:
                        if r.status_code in (429, 500, 502, 503, 504):
                            delay = r.headers.get("Retry-After", str(2 ** (attempt + 1)))
                            if not delay.isdigit() or int(delay) > 30 or attempt == 2:
                                raise SourceError(f"HTTP {r.status_code} · aplazar")
                            self.wait(int(delay))
                            continue
                        if r.status_code != 200:
                            raise SourceError(f"HTTP {r.status_code} · detener")
                        if "application/json" not in r.headers.get("content-type", ""):
                            raise SourceError("Contenido inesperado")
                        raw = bytearray()
                        for part in r.iter_bytes(chunk_size=65536):
                            raw.extend(part)
                            if len(raw) > 8_000_000:
                                raise SourceError("Respuesta excesiva")
                    item = parse(
                        json.loads(raw),
                        argument,
                        origin=url,
                        observed=self.clock(),
                        fingerprint=sha256(raw).hexdigest(),
                    )
                    path.parent.mkdir(parents=True, exist_ok=True)
                    temp = path.with_suffix(".tmp")
                    temp.write_text(item.model_dump_json(), encoding="utf8")
                    temp.replace(path)
                    return item
                except httpx.TransportError:
                    if attempt == 2:
                        raise SourceError("Transporte agotado") from None
                    self.wait(2 ** (attempt + 1))
                except (ValueError, KeyError, TypeError, IndexError, AttributeError) as e:
                    raise SourceError(f"Esquema o integridad · {type(e).__name__}") from None
        raise SourceError("Sin datos")

    def board(self, day: date):
        return self._fetch(BASE + f"scoreboard?dates={day:%Y%m%d}", parse_board, day)

    def summary(self, event: str):
        if not event.isascii() or not event.isdigit() or len(event) > 15:
            raise ValueError("ID inválido")
        return self._fetch(BASE + "summary?event=" + event, parse_summary, event)
