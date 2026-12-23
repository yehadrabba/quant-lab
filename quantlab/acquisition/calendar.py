"""Contraste independiente de horarios de un HTML local de NBA.com. Nunca ejecuta scripts."""

import json
from datetime import datetime
from hashlib import sha256
from html.parser import HTMLParser

from quantlab.config import SPORT_DAY, stamp


class ScheduleParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.body = []

    def handle_starttag(self, tag, attrs):
        if tag == "script" and dict(attrs).get("id") == "__NEXT_DATA__":
            self.active = True

    def handle_data(self, data):
        if self.active:
            self.body.append(data)

    def handle_endtag(self, tag):
        if tag == "script":
            self.active = False


def reconcile(path, games, day, observed, cutoff):
    if observed is None or observed > cutoff:
        raise ValueError("Calendario fuera de corte")
    if path.stat().st_size > 10_000_000:
        raise ValueError("Calendario excesivo")
    raw = path.read_bytes()
    parser = ScheduleParser()
    parser.feed(raw.decode())
    props = json.loads("".join(parser.body))["props"]["pageProps"]
    if props["selectedDate"] != day.isoformat():
        raise ValueError("Jornada oficial no coincide")
    cards = [
        row["cardData"]
        for m in props["gameCardFeed"]["modules"]
        for row in m.get("cards", [])
        if row["cardData"].get("gameId")
    ]
    matched = {}
    issues = []
    for row in cards:
        start = datetime.fromisoformat(row["gameTimeUtc"])
        if start.utcoffset() is None or start.astimezone(SPORT_DAY).date() != day:
            raise ValueError("Hora oficial inválida")
        candidates = [
            g
            for g in games
            if g.start == start
            and all(
                getattr(g, s).name.casefold().endswith(" " + row[s + "Team"]["teamName"].casefold())
                for s in ("home", "away")
            )
        ]
        official = str(row["gameId"])
        if (
            len(candidates) != 1
            or not official.isdecimal()
            or official in matched.values()
            or candidates[0].id in matched
            or row["gameStatus"] != 1
        ):
            issues.append("sin coincidencia unívoca prepartido")
            continue
        matched[candidates[0].id] = official
    return {
        "origin": "https://www.nba.com/games?date=" + day.isoformat(),
        "observed": stamp(observed),
        "sha256": sha256(raw).hexdigest(),
        "matches": matched,
        "issues": issues,
        "official_count": len(cards),
        "complete": bool(cards) and not issues and len(matched) == len(games) == len(cards),
    }
