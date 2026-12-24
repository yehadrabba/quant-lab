"""Pruebas de regresión independientes del informe. Datos exclusivamente sintéticos."""

import copy
import json

import pytest
from conftest import HOUR, T, capture, event

from quantlab.agents import ContextAnalyst, IndependentAuditor, QuantAnalyst, Supervisor
from quantlab.config import Config
from quantlab.contracts import Game, Player
from quantlab.features import player_context
from quantlab.persistence.store import save


def test_no_pregame_performance():
    data = event(9, False).model_dump()
    data["home"]["stats"] = {"points": 18}
    with pytest.raises(ValueError):
        Game.model_validate(data)


def test_team_stats_cannot_overwrite_log():
    data = event(8).model_dump()
    data["home"]["stats"] = {"scored": 0, "margin": 100}
    with pytest.raises(ValueError):
        Game.model_validate(data)


def test_inconsistent_rebound_split():
    line = capture(event(8), T, True).players[0].model_dump()
    line["stats"].update(OREB=3, DREB=3)
    with pytest.raises(ValueError):
        Player.model_validate(line)


def test_optional_rebounds_do_not_break_history():
    row = capture(event(8), T, True).players[0].model_dump()
    later = copy.deepcopy(row)
    later["stats"].pop("OREB")
    assert player_context([row, later])["series"]["OREB"]["5"]["n"] == 1


def test_recompute_catches_consistent_wrong_numbers(seeded):
    cfg = Config()
    with seeded.connect() as c:
        ctx = ContextAnalyst(c, T)
        target = event(9, False)
        item, hist = QuantAnalyst().research(ctx, target, cfg)
        item["estimate"].update(probability=0.01, mc_win=0.01)
        with pytest.raises(ValueError):
            IndependentAuditor().verify(item, hist, target, ctx, cfg)


def test_auditor_finds_omission_even_if_matrix_matches(seeded):
    cfg = Config()
    with seeded.connect() as c:
        ctx = ContextAnalyst(c, T)
        target = event(9, False)
        item, hist = QuantAnalyst().research(ctx, target, cfg)
        item["players"].pop("31")
        item["coverage"] = [row for row in item["coverage"] if row["player"] != "31"]
        with pytest.raises(ValueError):
            IndependentAuditor().verify(item, hist, target, ctx, cfg)


def test_first_quoted_forecast_after_unquoted(seeded, monkeypatch, tmp_path, price):
    worker = Supervisor()
    worker.run()
    path = tmp_path / "prices.json"
    path.write_text(json.dumps([price]))
    monkeypatch.setattr("quantlab.agents.now", lambda: T + HOUR / 10)
    worker.run(prices=path)
    with seeded.begin() as c:
        save(c, capture(event(9), T + 6 * HOUR, True))
    monkeypatch.setattr("quantlab.agents.now", lambda: T + 7 * HOUR)
    rid = worker.run()
    perf = json.loads((tmp_path / "reports" / rid / "report.json").read_bytes())["performance"][
        "prospective"
    ]
    assert perf["metrics"]["n"] == 1
    assert perf["paper"]["family"]["PTS"]["n"] == 1


def test_cutoff_reproduction_read_only(seeded):
    import sqlalchemy as sa

    from quantlab.persistence import v1 as db
    from quantlab.review import matchday, review

    day = T.date()
    with seeded.connect() as c:
        assert not matchday(c, day, T - HOUR, Config())["events"]
        assert not c.scalar(sa.select(db.predictions.c.id))
    baseline = review(day, T)
    with seeded.begin() as c:
        assert not c.scalar(sa.select(db.predictions.c.id))
        save(c, capture(event(9), T + 7 * HOUR, True))
    assert review(day, T) == baseline
    doc = json.loads((baseline / "research.json").read_bytes())
    (target,) = doc["events"]
    assert not target["originals"] and target["game"]["home"]["score"] is None
    assert "9" not in target["estimate"]["events"]
    assert all(
        r["observed"] <= doc["cutoff"] and r["received"] <= doc["cutoff"] for r in doc["sources"]
    )
    with pytest.raises(ValueError):
        review(day, T + 7 * HOUR)
    with pytest.raises(ValueError):
        review(day, T.replace(tzinfo=None))


def test_calendar_independent_ids(tmp_path):
    from quantlab.acquisition.calendar import reconcile

    g = event(9, False)
    g = g.model_copy(
        update={
            "home": g.home.model_copy(update={"name": "Equipo Local"}),
            "away": g.away.model_copy(update={"name": "Equipo Visita"}),
        }
    )
    cards = [
        {
            "cardData": {
                "gameId": "005",
                "homeTeam": {"teamName": "Local"},
                "awayTeam": {"teamName": "Visita"},
                "gameTimeUtc": g.start.isoformat(),
                "gameStatus": 1,
            }
        }
    ]
    props = {"selectedDate": T.date().isoformat(), "gameCardFeed": {"modules": [{"cards": cards}]}}
    p = tmp_path / "calendar.html"

    def export():
        p.write_text(
            '<script id="__NEXT_DATA__">'
            + json.dumps({"props": {"pageProps": props}})
            + "</script>"
        )

    export()
    result = reconcile(p, [g], T.date(), T - HOUR, T)
    assert result["complete"] and result["matches"] == {"9": "005"}
    cards.append(cards[0])
    export()
    assert not reconcile(p, [g], T.date(), T - HOUR, T)["complete"]
    with pytest.raises(ValueError):
        reconcile(p, [g], T.date(), T + HOUR, T)


def test_injury_only_and_role_changes(seeded):
    from quantlab.contracts import Injury

    injury = Injury(player="66", name="Solo Parte", team="1", published=T - HOUR, status="Out")
    new = capture(event(9, False), T).model_copy(update={"injuries": [injury]})
    with seeded.begin() as c:
        save(c, new)
        ctx = ContextAnalyst(c, T)
        item, hist = QuantAnalyst().research(ctx, event(9, False), Config())
        assert (
            IndependentAuditor().verify(item, hist, event(9, False), ctx, Config())["state"] == "ok"
        )
        rows = [r for r in item["coverage"] if r["player"] == "66"]
        assert len(rows) == 12 and all(r["state"] == "excluido" for r in rows)
    logs = item["players"]["31"]["logs"]
    logs[-1]["starter"] = False
    assert player_context(logs)["starter_transitions"] == 1
    assert player_context(logs)["starter_changed"]


def test_correlations_usage_and_pace():
    from quantlab.coverage import advanced, matrix
    from quantlab.features import rotations

    games = [event(i) for i in range(1, 7)]
    boxes = {}
    for g in games:
        lines = []
        for doc in capture(g, T, True).players:
            for i in range(5):
                d = doc.model_dump()
                d.update(minutes=48, player=doc.player + str(i))
                lines.append({"doc": d, "team": doc.team, "source": "fixture"})
        boxes[g.id] = lines
    rotations_now = rotations(games, boxes)
    assert rotations_now["310"][0]["usage_estimated"] == pytest.approx(20)
    assert advanced(boxes)["1"]["1"]["estimated_pace_per_48"] == pytest.approx(55)
    _, _, joint = matrix(event(9, False), rotations_now, [], True, [], Config())
    assert joint["1"]["observed_points_correlation"] == pytest.approx(1)
    assert len(joint["1"]["shared_games"]) == 6


def test_poisson_nb_and_calibration(seeded):
    from quantlab.backtesting import walk_forward
    from quantlab.models import MODEL, count_scores
    from quantlab.persistence.store import snapshot

    history = [event(i) for i in range(1, 8)]
    low = count_scores(history, event(9, False), event(9))
    assert all(s["k"] is None and s["nb_nll"] == s["poisson_nll"] for s in low)
    history[1] = history[1].model_copy(
        update={"home": history[1].home.model_copy(update={"score": 90})}
    )
    high = count_scores(history, event(9, False), event(9))
    assert high[0]["k"] > 0 and high[0]["poisson_nll"] != high[0]["nb_nll"]
    with seeded.connect() as c:
        games, refs = snapshot(c, T)
    result = walk_forward(games, refs, Config(), False)
    assert result["points"]["n"] == 6
    calibration = result["metrics"][MODEL]
    assert 0 <= calibration["ece_5"] <= 1
    assert sum(b["n"] for b in calibration["calibration"]) == 3


def test_current_stint_only():
    from quantlab.features import rotations

    games = [event(i) for i in range(1, 4)]
    boxes = {
        g.id: [
            {"doc": {"team": team, "player": "3", "played": False}, "team": team, "source": "test"}
        ]
        for g, team in zip(games, ["1", "2", "1"], strict=True)
    }
    assert len(rotations(games, boxes)["3"]) == 1


def test_replace_forbidden_and_market_without_team_fit(seeded, price, tmp_path):
    import sqlalchemy as sa

    from quantlab.persistence import v1 as db

    # La sede neutral bloquea el estimador colectivo, pero no el registro condicional individual.
    with seeded.begin() as c:
        neutral = event(9, False).model_copy(update={"neutral": True})
        save(c, capture(neutral, T))
    path = tmp_path / "market.json"
    path.write_text(json.dumps([price]))
    Supervisor().run(prices=path)
    with seeded.connect() as c:
        doc = c.scalar(sa.select(db.predictions.c.doc))
        assert doc["estimate"] is None and "probability" in doc["prices"][0]
        with pytest.raises(sa.exc.IntegrityError):
            c.exec_driver_sql("INSERT OR REPLACE INTO predictions SELECT * FROM predictions")


def test_cli_schedule_is_idempotent(seeded, monkeypatch):
    import sqlalchemy as sa

    from quantlab.__main__ import main
    from quantlab.acquisition.espn import ESPN
    from quantlab.persistence import v1 as db

    monkeypatch.setenv("QL_ESPN_AUTHORIZED", "1")
    monkeypatch.setattr("sys.argv", ["quantlab", "scheduled"])
    monkeypatch.setattr("quantlab.__main__.now", lambda: T)
    calls = []

    def board(self, day):
        calls.append(day)
        return capture(event(9, False), T)

    monkeypatch.setattr(ESPN, "board", board)
    monkeypatch.setattr(ESPN, "summary", lambda self, i: capture(event(9, False), T))
    main()
    main()
    assert len(calls) == 8
    with seeded.connect() as c:
        assert len(c.execute(sa.select(db.runs)).all()) == 4
        assert len(c.execute(sa.select(db.predictions)).all()) == 1
