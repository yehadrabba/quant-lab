import numpy as np
import pytest
from conftest import HOUR, T, event

from quantlab.backtesting import walk_forward
from quantlab.config import Config
from quantlab.features import frequency, values, windows
from quantlab.models import MODEL, distribution, player_projection
from quantlab.monitoring import drift
from quantlab.persistence import v1 as db
from quantlab.persistence.store import at, snapshot
from quantlab.simulations import joint_players, paired


def test_counts_and_windows():
    assert frequency([1, 2, 2, 4], 2) == {"n": 4, "hits": 1}
    assert frequency([], 0) == {"n": 0, "hits": 0}
    w = windows(list(range(24)))
    assert [w[k]["mean"] for k in ("5", "10", "20", "season_observed")] == [21, 18.5, 13.5, 11.5]
    assert w["5"]["weighted"] > 21
    assert windows([1])["5"]["sd"] is None
    assert values({"PTS": 12, "AST": 11, "REB": 10, "STL": 2, "BLK": 1})["TD"] == 1


def test_monotone_with_push():
    probs = [player_projection([3, 4, 4, 6], line) for line in np.arange(0, 10, 0.5)]
    assert all(abs(r["over"] + r["under"] + r["push"] - 1) < 1e-12 for r in probs)
    for k in ("over", "under"):
        x = [r[k] for r in probs]
        assert x == sorted(x, reverse=k == "over")
    assert probs[8]["push"] == pytest.approx(2 / 6)


def test_joint_reproducible():
    x = paired([[2, 3], [4, 5], [6, 7]], [1, 2, 3], 1000, 7)
    assert np.array_equal(x, paired([[2, 3], [4, 5], [6, 7]], [1, 2, 3], 1000, 7))
    assert np.all(x[:, 0] + 1 == x[:, 1])
    logs = {
        k: [
            {
                "played": True,
                "event": i,
                "minutes": 20,
                "stats": dict.fromkeys(["FGA", "FGM", "PTS", "REB", "AST"], i * k),
            }
            for i in (1, 2, 3)
        ]
        for k in [1, 2]
    }
    sim = joint_players(logs, [1, 2], 1000, 7)
    assert np.all(sim[:, 9] == 2 * sim[:, 3])
    logs[2] = logs[2][:1]
    assert joint_players(logs, [1, 2], 1000, 7) is None


def test_no_target_or_future():
    g = event(9, False)
    past = [event(i) for i in range(1, 9)]
    config = Config()
    a = distribution(past, g, T, config).estimate(config)
    b = distribution(past + [event(9), event(10)], g, T, config).estimate(config)
    assert a == b and a["home_n"] == 8
    assert distribution(past[:4], g, T, config) is None
    assert distribution(past, g, T - 24 * HOUR, config).estimate(config) == a


def test_strict_walk_forward(seeded):
    with seeded.connect() as c:
        games, refs = snapshot(c, T)
        observations = at(c, db.games, T)
    strict = walk_forward(games, refs, Config(), True, observations)
    assert strict["metrics"]["n"] == 3
    assert all(
        f["latest_start"] < f["cutoff"] and f["event"] not in f["history"] for f in strict["folds"]
    )
    assert 0 <= strict["metrics"][MODEL]["brier"] <= 1
    assert not walk_forward(games, refs, Config())["folds"]
    assert not walk_forward(
        games, refs, Config(), True, [{**r, "received": T.isoformat()} for r in observations]
    )["folds"]
    low = {**strict["folds"][0], "win": 1, MODEL: 0.95}
    assert drift([low] * 30 + [{**low, MODEL: 0.01}] * 30)["status"] == "revisar"
