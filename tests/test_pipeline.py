import csv
import json
from datetime import timedelta

import pandas as pd
import pytest
import sqlalchemy as sa
from conftest import HOUR, T, capture, event
from streamlit.testing.v1 import AppTest

from quantlab.__main__ import schedule
from quantlab.acquisition.prices import LocalPrices, Price, ingest_prices, quotes_at
from quantlab.agents import Supervisor
from quantlab.config import ROOT, Config, digest, stamp
from quantlab.persistence import v1 as db
from quantlab.persistence.store import exclusive, migrate, save, snapshot


def count(c, t):
    return c.scalar(sa.select(sa.func.count()).select_from(t))


def test_migration_idempotency_lock(seeded):
    migrate(seeded)
    with seeded.begin() as c:
        assert save(c, capture(event(9, False), T - HOUR / 2)) == 0
        assert len(snapshot(c, T)[0]) == 9
        assert len(snapshot(c, T - HOUR)[0]) == 8
        with pytest.raises(ValueError, match="contradictorios"), c.begin_nested():
            altered = event(3).model_copy(
                update={"home": event(3).home.model_copy(update={"score": 24})}
            )
            save(c, capture(altered, T))
    with exclusive(seeded), pytest.raises(BlockingIOError), exclusive(seeded):
        pytest.fail("Dos escritores")


def test_security_and_empty_report(tmp_path, monkeypatch):
    app = AppTest.from_file(str(ROOT / "dashboard.py")).run(timeout=20)
    assert not app.exception and app.info
    rid = Supervisor().run()
    result = tmp_path / "reports" / rid
    assert "Sin partidos" in (result / "report.md").read_text()
    assert pd.read_parquet(result / "games.parquet").empty
    assert not app.run(timeout=20).exception
    monkeypatch.setattr("sys.argv", ["quantlab", "sync"])
    from quantlab.__main__ import main

    with pytest.raises(SystemExit) as e:
        main()
    assert e.value.code == 2


def test_end_to_end(seeded, tmp_path, price, monkeypatch):
    path = tmp_path / "quotes.json"
    path.write_text(
        json.dumps([price, {**price, "side": "under", "decimal": 1.9}, {**price, "line": 12.5}])
    )
    worker = Supervisor()
    rid = worker.run(prices=path, slot="test")
    assert rid == worker.run(slot="test")
    worker.run(prices=path)
    dest = tmp_path / "reports" / rid
    doc = json.loads((dest / "report.json").read_text())
    assert doc["run"] == rid and doc["checks"][0]["state"] == "ok"
    d = doc["details"][0]
    assert len(d["coverage"]) == 29 and d["players"]["31"]["n"] == 8
    assert d["prices"][0]["overround"] == pytest.approx(1 / 1.95 + 1 / 1.9 - 1)
    assert d["prices"][0]["historical"] == {"n": 8, "hits": 6}
    assert d["prices"][0]["probability"] >= d["prices"][2]["probability"]
    assert len(pd.read_parquet(dest / "coverage.parquet")) == 29
    assert len(pd.read_parquet(dest / "sources.parquet")) == 17
    assert all(
        s in (dest / "report.md").read_text()
        for s in ("Estimaciones", "Cobertura", "Desempeño", "Procedencia")
    )
    with seeded.begin() as c:
        assert count(c, db.predictions) == 1 and count(c, db.prices) == 3 and count(c, db.runs) == 2
        for stmt in [db.predictions.delete(), db.predictions.update().values(cutoff="2024")]:
            with pytest.raises(sa.exc.IntegrityError), c.begin_nested():
                c.execute(stmt)
    app = AppTest.from_file(str(ROOT / "dashboard.py")).run(timeout=20)
    assert not app.exception and len(app.tabs) == 6
    assert not app.radio[0].set_value("replay").run(timeout=20).exception
    finish = T + 6 * HOUR
    with seeded.begin() as c:
        save(c, capture(event(9), finish, True))
    monkeypatch.setattr("quantlab.agents.now", lambda: finish + HOUR)
    follow = worker.run()
    data = json.loads((tmp_path / "reports" / follow / "report.json").read_text())
    assert data["performance"]["prospective"]["metrics"]["n"] == 1
    with seeded.connect() as c:
        settled = c.scalar(sa.select(db.evaluations.c.doc))
        assert settled["prices"][0]["unit_return"] == -1
        assert settled["prices"][1]["unit_return"] == pytest.approx(0.9)
        assert c.scalar(sa.select(db.predictions.c.doc)) == d


@pytest.mark.parametrize(
    "patch",
    [
        {"team": "2"},
        {"player": "543"},
        {"event": "58"},
        {"decimal": 1},
        {"provider": "<script>"},
        {"captured": T.replace(tzinfo=None).isoformat()},
        {"captured": (T + HOUR).isoformat()},
        {"family": "PRAQ"},
        {"decimal": "inf"},
        {"line": 10.25},
    ],
)
def test_reject_price(seeded, tmp_path, patch, price):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps([price | patch]))
    with pytest.raises(ValueError), seeded.begin() as c:
        ingest_prices(c, LocalPrices(path), T)
    with seeded.connect() as c:
        assert not quotes_at(c, T)


def test_csv_price_history_and_conflict(seeded, price, tmp_path):
    path = tmp_path / "data.csv"

    def write(row):
        with path.open("w") as f:
            writer = csv.DictWriter(f, fieldnames=list(price))
            writer.writeheader()
            writer.writerow(row)

    write(price)
    with seeded.begin() as c:
        assert ingest_prices(c, LocalPrices(path), T) == 1
        assert not quotes_at(c, T - timedelta(seconds=1))
        write(price | {"decimal": 2})
        with pytest.raises(ValueError):
            ingest_prices(c, LocalPrices(path), T)
        write(price | {"decimal": 2, "captured": stamp(T)})
        assert ingest_prices(c, LocalPrices(path), T) == 1
        assert [p.decimal for p in quotes_at(c, T)] == [1.95, 2]


def test_stale_and_failed_runs(seeded, tmp_path, monkeypatch):
    (tmp_path / "config.json").write_text('{"freshness_minutes":10}')
    worker = Supervisor()
    rid = worker.run()
    report = json.loads((tmp_path / "reports" / rid / "report.json").read_text())
    assert report["details"][0]["reason"] == "calendario obsoleto"
    with pytest.raises(ValueError):
        worker.run(events=["secret?test"], slot="retry")
    assert worker.run(slot="retry") == digest("retry")
    with seeded.connect() as c:
        assert count(c, db.predictions) == 0
        assert "secret" not in c.scalar(sa.select(db.incidents.c.reason))


def test_local_import_received(tmp_path):
    cap = capture(event(1), T - HOUR).model_dump(mode="json")
    cap.pop("fingerprint")
    path = tmp_path / "records.json"
    path.write_text(json.dumps([{**cap, "fingerprint": digest(cap)}]))
    rid = Supervisor().run(records=path)
    from quantlab.persistence.store import engine

    with engine().connect() as c:
        assert not snapshot(c, T - HOUR / 2)[0]
        assert len(snapshot(c, T)[0]) == 1
    assert rid


def test_schedule():
    assert [task for task, _ in schedule(T, Config())] == [
        "evaluate",
        "collect",
        "refresh",
        "model",
    ]
    assert not list(schedule(T - 8 * HOUR, Config()))
    assert Price.model_fields["captured"]


def test_operational_windows_and_config():
    from quantlab.__main__ import live_windows

    g = event(9, False)
    assert list(live_windows([g], T + 2 * HOUR)) == [(g, "before")]
    assert not list(live_windows([g], T + 4 * HOUR))
    assert list(live_windows([g], T + 6 * HOUR)) == [(g, "after-3")]
    assert not list(live_windows([event(9)], T + 6 * HOUR))
    with pytest.raises(ValueError):
        Config(steps={"report": "50:00"})


def test_prices_no_future_and_withdrawn(seeded, price, tmp_path):
    path = tmp_path / "quotes.json"
    path.write_text(
        json.dumps(
            [price, {**price, "state": "unavailable", "decimal": None, "captured": stamp(T)}]
        )
    )
    rid = Supervisor().run(prices=path)
    item = json.loads((tmp_path / "reports" / rid / "report.json").read_text())["details"][0]
    row = next(r for r in item["coverage"] if r["player"] == "31" and r["family"] == "PTS")
    assert row["state"] == "no disponible"
    assert "probability" not in item["prices"][0]


def test_redacted_invalid_record_and_schema(tmp_path):
    from quantlab.persistence.store import engine

    path = tmp_path / "bad.json"
    path.write_text(json.dumps([{"origin": "local:DoNotExpose"}]))
    with pytest.raises(ValueError):
        Supervisor().run(records=path)
    with engine().connect() as c:
        assert count(c, db.sources) == 0
        assert "DoNotExpose" not in str(c.execute(sa.select(db.incidents)).all())
    assert not (tmp_path / "reports").exists()


def test_agent_fetch_summaries(monkeypatch, tmp_path):
    from quantlab.acquisition.espn import ESPN

    calls = []

    def board(self, day):
        return capture(event(9, False), T - HOUR)

    def summary(self, event_id):
        calls.append(event_id)
        return capture(event(9, False), T)

    monkeypatch.setattr(ESPN, "board", board)
    monkeypatch.setattr(ESPN, "summary", summary)
    worker = Supervisor()
    rid = worker.run(days=[T.date()], summaries=True)
    assert calls == ["9"]
    assert (
        len(json.loads((tmp_path / "reports" / rid / "report.json").read_bytes())["sources"]) == 2
    )


def test_order_independent_and_immutable(seeded):
    from quantlab.persistence.store import append, prediction_key, unique_predictions

    worker = Supervisor()
    worker.run()
    with seeded.begin() as c:
        row = dict(c.execute(sa.select(db.predictions)).mappings().one())
        doc = row["doc"]
        reordered = {**doc, "coverage": list(reversed(doc["coverage"]))}
        assert prediction_key(row["model"], reordered) == row["id"]
        assert prediction_key(row["model"], {**doc, "prices": [{"line": 9.5}]}) != row["id"]
        append(
            c,
            db.predictions,
            **{**row, "id": "old", "doc": reordered, "cutoff": stamp(T + HOUR / 10)},
        )
    worker.run()
    with seeded.connect() as c:
        all_rows = list(
            c.execute(sa.select(db.predictions).order_by(db.predictions.c.cutoff)).mappings()
        )
        assert len(all_rows) == 2
        (original,) = unique_predictions(all_rows)
        assert original["id"] == row["id"]
