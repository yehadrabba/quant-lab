"""Control independiente de dos exportaciones del mismo conjunto prepartido, sin BD."""

import argparse
import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from statistics import fmean


def check(ok, label):
    if not ok:
        raise ValueError(label)


def instant(iso):
    value = datetime.fromisoformat(iso)
    check(value.utcoffset() is not None, "Falta zona")
    return value


def same(x, y, label):
    check(math.isclose(x, y, abs_tol=1e-12, rel_tol=1e-12), label)


def crosscheck(report, review):
    cutoff = instant(review["cutoff"])
    check(review["implementation"] == report["model"]["implementation"], "Código diferente")
    check(review["config"] == report["model"]["config"], "Configuración diferente")
    sources = {s["id"] for s in review["sources"]}
    check(sources == {s["id"] for s in report["sources"]}, "Cortes con fuentes distintas")
    for s in review["sources"]:
        check(instant(s["observed"]) <= instant(s["received"]) <= cutoff, "Recepción inválida")
    games = {g["id"]: g for g in report["games"]}
    targets = {e["event"] for e in review["events"]}
    check(len(targets) == len(review["events"]) > 0, "Eventos ausentes o duplicados")
    check(targets == {g["id"] for g in games.values() if g["state"] == "pre"}, "Cartelera")
    schedule = review["schedule"]
    if schedule:
        check(instant(schedule["observed"]) <= cutoff, "Calendario posterior")
        matches = schedule["matches"]
        check(set(matches) == targets and len(set(matches.values())) == len(targets), "Cruces")
    results = {}
    states = Counter()
    for e in review["events"]:
        g = games[e["event"]]
        check(g == e["game"] and instant(g["start"]) > cutoff, "Evento fuera del corte")
        check(all(g[k]["score"] is None for k in ["home", "away"]), "Marcador del objetivo")
        check(set(e["sources"].values()) | set(e["injury_sources"]) <= sources, "Trazabilidad")
        check(all(instant(p["cutoff"]) <= cutoff for p in e["originals"]), "Original posterior")
        rows = e["coverage"]
        keyset = {(r["team"], r["player"], r["family"]) for r in rows}
        check(len(keyset) == len(rows), "Cobertura duplicada")
        people = {(p["logs"][-1]["team"], pid) for pid, p in e["players"].items()}
        people.update((i["team"], i["player"]) for i in e["injuries"])
        families = ["PTS", "REB", "AST", "3PM", "STL", "BLK", "PR", "PA", "RA", "PRA", "DD", "TD"]
        expected = {(t, p, f) for t, p in people for f in families}
        expected.update(
            (g[k]["id"], None, f) for k in ("home", "away") for f in ("WIN", "TEAM_PTS")
        )
        expected.add((None, None, "TOTAL"))
        check(expected == keyset, "Cobertura de familias")
        states.update(r["state"] for r in rows)
        for p in e["players"].values():
            for row in p["logs"]:
                check(row["source"] in sources and instant(row["start"]) < cutoff, "Log individual")
        forecast = e["estimate"]
        if not forecast:
            continue
        history = sorted(
            (
                h
                for h in games.values()
                if h["state"] == "final"
                and (h["season"], h["stage"]) == (g["season"], g["stage"])
                and instant(h["start"]) < cutoff
            ),
            key=lambda h: (instant(h["start"]), h["id"]),
        )
        check(set(forecast["events"]) == {h["id"] for h in history}, "Histórico de estimación")
        wins = [h["home"]["score"] > h["away"]["score"] for h in history]
        weighted = 6 * fmean(wins)
        denom = 6.0
        for side in ("home", "away"):
            team = g[side]["id"]
            past = [h for h in history if team in (h["home"]["id"], h["away"]["id"])]
            for age, h in enumerate(reversed(past[-20:])):
                oriented = h[side]["id"] == team
                w = math.exp2(-age / 10) * (1 if oriented else 0.7)
                weighted += w * ((h["home"]["score"] > h["away"]["score"]) == oriented)
                denom += w
        same(weighted / denom, forecast["probability"], "Probabilidad de victoria")
        same((1 + sum(wins)) / (2 + len(wins)), forecast["reference"], "Referencia")
        check(sum(forecast["mc_histogram"]) == review["config"]["samples"], "Simulaciones")
        results[e["event"]] = weighted / denom
    check(dict(states) == review["coverage"], "Resumen de estados")
    replay = report["performance"]["replay"]
    folds = replay["folds"]
    check(replay["metrics"]["n"] == len(folds) > 0, "Se requiere histórico reconstruido")
    for row in folds:
        actual = games[row["event"]]
        check(actual["state"] == "final" and row["event"] not in targets, "Final inválido")
        check(actual["home"]["score"] - actual["away"]["score"] == row["actual"], "Margen")
        check(row["win"] == int(row["actual"] > 0), "Resultado")
        limit = instant(actual["start"]) - timedelta(hours=24)
        check(all(instant(games[k]["start"]) < limit for k in row["history"]), "Embargo")
    for name in ("paired-form-v1", "league-beta-v1"):
        m = replay["metrics"][name]
        errors = [r[name] - r["win"] for r in folds]
        same(fmean(x * x for x in errors), m["brier"], "Brier")
        same(
            -fmean(math.log(r[name] if r["win"] else 1 - r[name]) for r in folds),
            m["log_loss"],
            "Log loss",
        )
        bins = defaultdict(list)
        for r, diff in zip(folds, errors, strict=True):
            bins[max(1, math.ceil(r[name] * 5))].append(diff)
        same(sum(abs(sum(b)) for b in bins.values()) / len(folds), m["ece_5"], "ECE")
    return {
        "capturas": len(sources),
        "pronósticos": len(results),
        "cobertura": sum(states.values()),
        "reconstrucciones": len(folds),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("research", type=Path)
    args = parser.parse_args()
    print(crosscheck(json.loads(args.report.read_bytes()), json.loads(args.research.read_bytes())))
