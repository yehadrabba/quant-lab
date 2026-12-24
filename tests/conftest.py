"""Únicamente entidades y marcadores sintéticos. Cada prueba usa una base efímera."""

from datetime import UTC, datetime, timedelta

import pytest

from quantlab.config import digest
from quantlab.contracts import Capture, Game, Player, Team
from quantlab.persistence.store import engine, migrate, save

T = datetime(2025, 1, 25, 18, tzinfo=UTC)
HOUR = timedelta(hours=1)


@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    monkeypatch.setenv("QL_HOME", str(tmp_path))
    monkeypatch.delenv("QL_DATABASE_URL", raising=False)
    monkeypatch.delenv("QL_ESPN_AUTHORIZED", raising=False)
    monkeypatch.setattr("quantlab.agents.now", lambda: T)


def event(i, final=True):
    return Game(
        id=str(i),
        start=T + (i - 9) * 48 * HOUR + 3 * HOUR,
        season=2025,
        stage=2,
        state="final" if final else "pre",
        home=Team(id="1", name="Local", score=10 + 2 * (i % 3) if final else None),
        away=Team(
            id="2", name="Visita", score=12 if final and i % 3 == 0 else 8 if final else None
        ),
    )


def capture(g, observed, box=False):
    lines = []
    if box:
        for team in (g.home, g.away):
            n = team.score // 2
            lines.append(
                Player(
                    player="3" + team.id,
                    team=team.id,
                    name="Prueba " + team.id,
                    starter=True,
                    played=True,
                    minutes=20,
                    stats={
                        "FGM": n,
                        "FGA": 10,
                        "3PM": 0,
                        "3PA": 0,
                        "FTM": 0,
                        "FTA": 0,
                        "PTS": n * 2,
                        "REB": 1,
                        "AST": 3,
                        "STL": 1,
                        "BLK": 0,
                        "PF": 1,
                        "TO": 1,
                        "OREB": 0,
                    },
                )
            )
    return Capture(
        games=[g],
        observed=observed,
        origin="local:test",
        fingerprint=digest([g.model_dump(mode="json"), box]),
        players=lines,
    )


@pytest.fixture
def seeded():
    eng = engine()
    migrate(eng)
    with eng.begin() as c:
        for i in range(1, 9):
            g = event(i)
            save(c, capture(event(i, False), g.start - 3 * HOUR))
            save(c, capture(g, g.start + 3 * HOUR, True))
        save(c, capture(event(9, False), T - HOUR / 2))
    yield eng
    eng.dispose()


@pytest.fixture
def price():
    return {
        "event": "9",
        "family": "PTS",
        "team": "1",
        "player": "31",
        "side": "over",
        "line": 11.5,
        "decimal": 1.95,
        "provider": "Prueba",
        "captured": (T - HOUR / 4).isoformat(),
        "state": "confirmed",
        "evidence": "fixture01",
    }
