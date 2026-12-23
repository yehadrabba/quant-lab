from dataclasses import dataclass
from datetime import datetime

import numpy as np
from scipy.stats import beta

from quantlab.config import Config
from quantlab.features import eligible, frequency, team_log
from quantlab.simulations import paired

MODEL = "paired-form-v1"
REFERENCE = "league-beta-v1"


@dataclass(frozen=True)
class Distribution:
    scores: np.ndarray
    weights: np.ndarray
    games: list[str]
    counts: tuple[int, int]

    def quantile(self, x, q):
        order = np.argsort(x)
        return float(x[order[np.searchsorted(self.weights[order].cumsum(), q)]])

    def estimate(self, config):
        home, away = self.scores.T
        margin = home - away
        p = float(np.clip(self.weights @ (margin > 0), 0, 1))
        draws = paired(self.scores, self.weights, config.samples, config.seed)
        sim = draws[:, 0] - draws[:, 1]
        win = sim > 0
        return {
            "probability": p,
            "home_n": self.counts[0],
            "away_n": self.counts[1],
            "mean_margin": float(self.weights @ margin),
            "interval": [self.quantile(margin, q) for q in (0.05, 0.95)],
            "mc_win": float(win.mean()),
            "mc_se": float(np.sqrt(p * (1 - p) / len(sim))),
            "mc_interval": [float(x) for x in np.quantile(sim, [0.05, 0.95])],
            "mc_joint_win_and_above_mean_total": float(
                np.mean(win & (draws.sum(axis=1) > self.weights @ (home + away)))
            ),
            "mc_histogram": np.histogram(np.clip(sim, -110, 110), bins=np.arange(-110, 111, 5))[
                0
            ].tolist(),
            "events": self.games,
        }


def distribution(games, target, cutoff: datetime, config: Config):
    history = eligible(games, target, cutoff)
    if target.neutral or not history:
        return None
    rows = []
    mass = []
    ids = []
    counts = []
    for is_home, t in [(True, target.home), (False, target.away)]:
        log = team_log(history, t.id)[-20:]
        if len(log) < config.minimum:
            return None
        counts.append(len(log))
        for i, r in enumerate(log):
            pair = (r["scored"], r["allowed"])
            rows.append(pair if is_home else pair[::-1])
            ids.append(r["event"])
            mass.append(2 ** ((i + 1 - len(log)) / 10) * (1.0 if is_home == r["home"] else 0.7))
    # Regularización con 6 partidos equivalentes del mismo torneo.
    for g in history:
        ids.append(g.id)
        rows.append((g.home.score, g.away.score))
        mass.append(6 / len(history))
    return Distribution(np.array(rows), np.array(mass) / sum(mass), ids, tuple(counts))


def league(history):
    k = sum(g.home.score > g.away.score for g in history)
    return float(beta.mean(k + 1, len(history) - k + 1))


def player_projection(values, line):
    f = frequency(values, line)
    n = f["n"]
    tied = values.count(line)
    above = f["hits"]
    # Prior uniforme sobre ambos lados. Misma masa previa en cada umbral.
    denominator = n + 2
    return {
        "over": (above + 1) / denominator,
        "under": (n - above - tied + 1) / denominator,
        "push": tied / denominator,
        "historical": f,
    }


def count_scores(history, target, actual):
    """Log score marginal de puntos. El marcador real solo entra al puntuar."""
    from scipy.stats import nbinom, poisson

    rows = []
    for t in (target.home, target.away):
        xs = np.array([r["scored"] for r in team_log(history, t.id)[-20:]], dtype=float)
        if len(xs) < 2 or xs.mean() <= 0:
            continue
        mu = float(xs.mean())
        var = float(xs.var(ddof=1))
        # Varianza <= media implica el límite Poisson de la binomial negativa.
        k = mu * mu / (var - mu) if var > mu else None
        score = actual.home.score if t.id == actual.home.id else actual.away.score
        lp = float(poisson.logpmf(score, mu))
        lo, hi = poisson.interval(0.90, mu)
        ln = float(nbinom.logpmf(score, k, k / (k + mu))) if k is not None else lp
        a, b = nbinom.interval(0.90, k, k / (k + mu)) if k is not None else (lo, hi)
        rows.append(
            {
                "team": t.id,
                "n": len(xs),
                "mu": mu,
                "k": k,
                "observed": score,
                "poisson_nll": -lp,
                "nb_nll": -ln,
                "poisson_covered": bool(lo <= score <= hi),
                "nb_covered": bool(a <= score <= b),
            }
        )
    return rows
