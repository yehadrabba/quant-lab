import csv
import subprocess
import sys
from collections import Counter
from pathlib import Path

from scripts.check_scheduler import ready

ROOT = Path(__file__).resolve().parents[1]


def test_scheduler_requires_verified_server():
    pg = "postgresql+psycopg://db.example.invalid/lab"
    assert ready(pg + "?sslmode=verify-full&sslrootcert=system")
    for invalid in (
        "",
        "sqlite:///local",
        pg,
        pg + "?sslmode=require",
        pg + "?sslmode=verify-full&sslmode=disable",
        pg + "?sslmode=verify-full&host=elsewhere",
        "postgresql+psycopg:///lab?sslmode=verify-full",
        "postgresql+psycopg://db.example.invalid?sslmode=verify-full",
    ):
        assert not ready(invalid)


def test_scheduler_redacts_bad_input(monkeypatch):
    probe = "malformed-private-sentinel"
    monkeypatch.setenv("QL_DATABASE_URL", probe)
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/check_scheduler.py")],
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode != 0
    assert probe not in result.stdout + result.stderr
    assert "sslmode=verify-full" in result.stderr


def test_master_matrix_has_one_row_per_requirement():
    spec = (ROOT / "SPECIFICATION.md").read_text().splitlines()
    with (ROOT / "docs/cumplimiento.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    expected = [
        (i, line.removeprefix("- "))
        for i, line in enumerate(spec, 1)
        if line.strip() and not line.startswith("#") and not line.endswith(":")
    ]
    assert [(int(r["Línea"]), r["Requisito"]) for r in rows] == expected
    chapters = Counter(r["ID"].split(".")[0] for r in rows)
    assert len(chapters) == 20
    matrix = (ROOT / "docs/CUMPLIMIENTO.md").read_text()
    assert len({r["ID"] for r in rows}) == len(rows)
    for row in rows:
        assert row["Estado"] in {
            "Implementado y verificado",
            "Parcial",
            "Pendiente",
            "Bloqueado",
        }
        assert row["Evidencia y alcance"]
        assert matrix.count(f"[{row['ID']}](../SPECIFICATION.md#L{row['Línea']})") == 1
        assert f"| {row['Estado']} | {row['Evidencia y alcance']} |" in matrix


def test_post_match_preserves_originals():
    import math

    import pytest

    from scripts.paper_report import render

    cutoff = "2026-01-01T13:00:00Z"
    tip = "2026-01-01T15:00:00Z"
    result = "2026-01-01T18:30:00Z"
    game = {
        "id": "1",
        "start": tip,
        "state": "pre",
        "home": {"id": "10", "score": None, "name": "Local"},
        "away": {"id": "20", "score": None, "name": "Visita"},
    }
    forecast = {"cutoff": cutoff, "id": "first", "p": 0.5}
    pre = {
        "day": "2026-01-01",
        "prices": 0,
        "cutoff": cutoff,
        "events": [{"event": "1", "game": game, "originals": [forecast], "tip": tip}],
    }
    final = {
        **game,
        "state": "final",
        "home": {**game["home"], "score": 95},
        "away": {**game["away"], "score": 92},
    }
    m = {"brier": 0.25, "log_loss": math.log(2), "ece_5": 0.5}
    row = {
        "event": "1",
        "home": "10",
        "away": "20",
        "paired-form-v1": 0.5,
        "actual": 3,
        "win": 1,
        "interval": [-10, 10],
    }
    scores = {
        "metrics": {
            "n": 1,
            "mae": 3,
            "interval_coverage": 1,
            "paired-form-v1": m,
            "league-beta-v1": m,
        },
        "results": [row],
        "paper_records": [],
    }
    post = {
        "cutoff": result,
        "games": [final],
        "sources": [{"id": "x", "observed": result, "received": result}],
        "games_sources": {"1": ["x", result]},
        "performance": {"prospective": scores},
    }
    assert "92–95" in render(pre, post)
    forecast["p"] = 0.8
    with pytest.raises(ValueError, match="probabilidad"):
        render(pre, post)
    forecast["p"] = 0.5
    post["sources"][0]["observed"] = cutoff
    with pytest.raises(ValueError, match="temporal"):
        render(pre, post)
