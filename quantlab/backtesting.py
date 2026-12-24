from datetime import timedelta

from quantlab.config import stamp
from quantlab.contracts import Game
from quantlab.evaluation import metrics, score, segments
from quantlab.features import eligible
from quantlab.models import count_scores, distribution, league


def walk_forward(games, refs, config, strict=True, observations=()):
    """Modo estricto exige observación prepartido. Reconstrucción solo con resultados previos."""
    folds = []
    finals = sorted((g for g in games if g.state == "final"), key=lambda g: g.start)
    for actual in finals:
        cutoff = actual.start - timedelta(hours=1)
        if not strict:
            prior = [g for g in finals if g.start < actual.start - timedelta(hours=24)]
        if strict:
            known = {}
            for r in sorted(
                observations, key=lambda r: (r["observed"], r["received"], r["source"])
            ):
                if max(r["observed"], r["received"]) <= stamp(cutoff):
                    known[r["event"]] = r["doc"]
            if actual.id not in known or known[actual.id]["state"] != "pre":
                continue
            scheduled = Game.model_validate(known[actual.id])
            if (
                scheduled.start,
                scheduled.home.id,
                scheduled.away.id,
                scheduled.season,
                scheduled.stage,
            ) != (actual.start, actual.home.id, actual.away.id, actual.season, actual.stage):
                continue
            prior = [Game.model_validate(doc) for doc in known.values() if doc["state"] == "final"]
            prior = [g for g in prior if g.start < actual.start - timedelta(hours=24)]
        # Exponer únicamente datos de calendario al predictor.
        target = (
            scheduled
            if strict
            else actual.model_copy(
                update={
                    "home": actual.home.model_copy(
                        update={"score": None, "stats": {}, "periods": []}
                    ),
                    "away": actual.away.model_copy(
                        update={"score": None, "stats": {}, "periods": []}
                    ),
                    "state": "pre",
                }
            )
        )
        dist = distribution(prior, target, cutoff, config)
        if dist is None:
            continue
        hist = eligible(prior, target, cutoff)
        forecast = dist.estimate(config)
        forecast["reference"] = league(hist)
        folds.append(
            {
                **score(actual, forecast),
                "cutoff": stamp(cutoff),
                "latest_start": stamp(max(g.start for g in hist)),
                "history": [g.id for g in hist],
                "counts": count_scores(hist, target, actual),
            }
        )
    counts = [s for fold in folds for s in fold["counts"]]
    summary = {"n": len(counts), "nb_distinct": sum(s["k"] is not None for s in counts)}
    if counts:
        for k in ("poisson_nll", "nb_nll", "poisson_covered", "nb_covered"):
            summary[k] = sum(s[k] for s in counts) / len(counts)
    return {
        "points": summary,
        "mode": "as_observed" if strict else "reconstructed",
        "folds": folds,
        "metrics": metrics(folds),
        "team": segments(folds),
        "excluded": len(finals) - len(folds),
    }
