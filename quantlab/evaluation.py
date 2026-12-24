import numpy as np
from sklearn.calibration import calibration_curve
from sklearn.metrics import brier_score_loss, log_loss, mean_absolute_error, mean_squared_error

from quantlab.models import MODEL, REFERENCE


def metrics(rows):
    if not rows:
        return {"n": 0}
    y = np.array([r["win"] for r in rows])
    report = {"n": len(rows)}
    for model in (MODEL, REFERENCE):
        p = np.array([r[model] for r in rows], dtype=float)
        observed, predicted = calibration_curve(y, p, n_bins=5, strategy="uniform")
        bins = np.searchsorted(np.linspace(0, 1, 6)[1:-1], p)
        counts = np.bincount(bins)
        nonempty = counts[counts > 0]
        report[model] = {
            "ece_5": float(np.average(abs(observed - predicted), weights=nonempty)),
            "brier": float(brier_score_loss(y, p)),
            "log_loss": float(log_loss(y, p, labels=[0, 1])),
            "calibration": [
                {"forecast": float(f), "observed": float(o), "n": int(n)}
                for f, o, n in zip(predicted, observed, nonempty, strict=True)
            ],
        }
    actual = np.array([r["actual"] for r in rows])
    mean = [r["mean_margin"] for r in rows]
    lo, hi = np.array([r["interval"] for r in rows]).T
    report.update(
        mae=float(mean_absolute_error(actual, mean)),
        mse=float(mean_squared_error(actual, mean)),
        interval_coverage=float(np.mean((actual >= lo) & (actual <= hi))),
        simulated_brier=float(brier_score_loss(y, [r["mc_win"] for r in rows])),
    )
    return report


def score(g, fit):
    diff = g.home.score - g.away.score
    return {
        "event": g.id,
        "home": g.home.id,
        "away": g.away.id,
        "win": int(diff > 0),
        "actual": diff,
        MODEL: fit["probability"],
        REFERENCE: fit["reference"],
        "interval": fit["interval"],
        "mean_margin": fit["mean_margin"],
        "mc_win": fit["mc_win"],
    }


def segments(rows):
    return {
        team: metrics([r for r in rows if team in (r["home"], r["away"])])
        for team in sorted({v for r in rows for v in (r["home"], r["away"])})
    }


def paper_metrics(rows):
    out = {}
    for field in ("player", "team", "family", "provider"):
        grouped = {}
        for r in rows:
            if r[field] is not None:
                grouped.setdefault(r[field], []).append(r)
        out[field] = {}
        for key, group in grouped.items():
            out[field][key] = {
                "n": len(group),
                "fixed_unit_sum": sum(r["unit_return"] for r in group),
                "pushes": sum(r["outcome"] == 0 for r in group),
            }
    return out
