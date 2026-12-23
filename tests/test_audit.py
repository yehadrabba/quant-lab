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
