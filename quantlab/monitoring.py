import itertools
import math
from collections import defaultdict
from datetime import timedelta

import sqlalchemy as sa

from quantlab.acquisition.prices import close_and_score
from quantlab.config import digest, stamp
from quantlab.evaluation import metrics, paper_metrics, score, segments
from quantlab.models import MODEL
from quantlab.persistence import v1 as db
from quantlab.persistence.store import append, unique_predictions


def drift(rows):
    if len(rows) < 60:
        return {"status": "muestra insuficiente", "n": len(rows)}
    delta = metrics(rows[-30:])[MODEL]["brier"] - metrics(rows[-60:-30])[MODEL]["brier"]
    return {"status": "revisar" if delta > 0.05 else "sin alerta", "delta_brier": delta, "n": 60}


def recompute(history, target):
    # Segunda implementación escalar sin NumPy, team_log ni Distribution.
    weighted = []
    for side, tid in [(1, target.home.id), (-1, target.away.id)]:
        games = [g for g in history if tid in (g.home.id, g.away.id)]
        for age, g in enumerate(reversed(games[-20:])):
            orientation = side if tid == g.home.id else -side
            margin = orientation * (g.home.score - g.away.score)
            weighted.append((margin, 0.5 ** (age / 10) * (1 if orientation == 1 else 0.7)))
    weighted.extend((g.home.score - g.away.score, 6 / len(history)) for g in history)
    den = math.fsum(w for m, w in weighted)
    return math.fsum(w for m, w in weighted if m > 0) / den, math.fsum(
        m * w for m, w in weighted
    ) / den


def audit(item, history, target, refs, cutoff, config):
    if not cutoff < target.start or target.state != "pre":
        raise ValueError("Corte inválido")
    result = item["estimate"]
    if result:
        if any(
            g.start >= cutoff or refs[g.id][1] > stamp(cutoff) or g.id == target.id for g in history
        ):
            raise ValueError("Fuga temporal")
        for side in ["home", "away"]:
            tid = getattr(target, side).id
            scores = [
                g.home.score if g.home.id == tid else g.away.score
                for g in history
                if tid in (g.home.id, g.away.id)
            ]
            context = item[side]
            if (
                scores != [r["scored"] for r in context["logs"]]
                or len(scores[-20:]) != result[side + "_n"]
            ):
                raise ValueError("Conteo no concilia")
        p = result["probability"]
        p2, margin = recompute(history, target)
        if (
            abs(p - p2) > 1e-10
            or abs(margin - result["mean_margin"]) > 1e-9
            or sum(result["mc_histogram"]) != config.samples
        ):
            raise ValueError("Reestimación independiente inconsistente")
        if (
            not 0 <= p <= 1
            or result["interval"][0] > result["interval"][1]
            or abs(p - result["mc_win"]) > 6 * result["mc_se"] + 0.002
        ):
            raise ValueError("Simulación inconsistente")
        if {g.id for g in history} != set(result["events"]) or any(
            g.id not in refs for g in history
        ):
            raise ValueError("Fuente faltante")
        base = (sum(g.home.score > g.away.score for g in history) + 1) / (len(history) + 2)
        if abs(base - result["reference"]) > 1e-10:
            raise ValueError("Referencia inválida")
    seen = set()
    for r in item["coverage"]:
        key = r["team"], r["player"], r["family"]
        if key in seen:
            raise ValueError("Cobertura duplicada")
        seen.add(key)
    from quantlab.contracts import PLAYER, TEAM

    required = {(None, None, "TOTAL")} | {
        (side.id, None, family) for side in (target.home, target.away) for family in TEAM
    }
    for pid, detail in item["players"].items():
        required.update((detail["logs"][-1]["team"], pid, k) for k in PLAYER)
    for entry in item["injuries"]:
        required.update((entry["team"], entry["player"], k) for k in PLAYER)
    if not required.issubset(seen):
        raise ValueError("Cobertura incompleta")
    alternatives = defaultdict(list)
    for p in item["prices"]:
        if "probability" not in p:
            continue
        if (
            not p["usable"]
            or abs(1 / p["decimal"] - p["implied"]) > 1e-10
            or not 0 <= p["probability"] <= 1 + 1e-10
        ):
            raise ValueError("Precio o probabilidad inválidos")
        sign = 1 if p["side"] in ("over", "yes") else -1
        alternatives[p["family"], p["team"], p["player"], p["side"]].append(
            (p["line"], sign * p["probability"])
        )
    for rows in alternatives.values():
        ordered = sorted(rows)
        if any(b[1] > a[1] + 1e-10 for a, b in itertools.pairwise(ordered)):
            raise ValueError("Monotonía")
    return {"event": target.id, "coverage": len(seen), "state": "ok", "estimated": bool(result)}


def settle(c, games, refs, boxes, quotes, cutoff):
    final = {g.id: g for g in games if g.state == "final"}
    rows = []
    paper = []
    seen = set()
    quoted = set()
    forecasts = c.execute(
        sa.select(db.predictions)
        .where(db.predictions.c.cutoff < stamp(cutoff))
        .order_by(db.predictions.c.cutoff, db.predictions.c.id)
    ).mappings()
    for pred in unique_predictions(forecasts):
        g = final.get(pred["event"])
        if g is None or pred["tip"] != stamp(g.start) or refs[g.id][1] <= pred["cutoff"]:
            continue
        doc = pred["doc"]
        row = score(g, doc["estimate"]) if doc["estimate"] else None
        results = [
            close_and_score(p, g, boxes.get(g.id, []), quotes)
            for p in doc["prices"]
            if "probability" in p
        ]
        record = {"score": row, "prices": [r for r in results if r is not None]}
        append(
            c,
            db.evaluations,
            id=digest([pred["id"], refs[g.id][0], record]),
            prediction=pred["id"],
            source=refs[g.id][0],
            doc=record,
        )
        # Una observación por partido en la comparación principal.
        if row and g.id not in seen:
            rows.append(row)
            seen.add(g.id)
        # El primer pronóstico puede preceder a la apertura del mercado.
        for offer in record["prices"]:
            key = (
                g.id,
                offer["provider"],
                offer["team"],
                offer["player"],
                offer["family"],
                offer["side"],
                offer["line"],
            )
            if key not in quoted:
                paper.append(dict(offer, event=g.id, forecast_id=pred["id"]))
                quoted.add(key)
    return {
        "metrics": metrics(rows),
        "by_team": segments(rows),
        "drift": drift(rows),
        "paper": paper_metrics(paper),
        "paper_records": paper,
        "results": rows,
    }


def stale(observed, cutoff, config):
    return observed < stamp(cutoff - timedelta(minutes=config.freshness_minutes))
