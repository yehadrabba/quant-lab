"""Se remuestrean filas de partidos completos, nunca marginales independientes."""

import numpy as np


def paired(scores, weights, samples, seed):
    x = np.asarray(scores, dtype=float)
    prob = np.asarray(weights, dtype=float)
    if (
        x.ndim != 2
        or prob.ndim != 1
        or not np.isfinite(prob).all()
        or samples <= 0
        or len(x) != len(prob)
        or (prob < 0).any()
        or prob.sum() <= 0
        or not np.isfinite(x).all()
    ):
        raise ValueError("Distribución inválida")
    rng = np.random.default_rng(seed)
    return x[rng.choice(len(x), samples, p=prob / prob.sum())]


def joint_players(logs, players, samples, seed):
    """Escenario condicionado a que todos jugaron. Sin inferir minutos simultáneos."""
    lines = [{r["event"]: r for r in logs[p] if r["played"]} for p in players]
    common = sorted(set.intersection(*(set(d) for d in lines)))
    if len(common) < 2:
        return None
    matrix = [
        [
            v
            for d in lines
            for v in (
                d[k]["minutes"],
                *(d[k]["stats"][s] for s in ("FGA", "FGM", "PTS", "REB", "AST")),
            )
        ]
        for k in common
    ]
    return paired(matrix, np.ones(len(common)), samples, seed)
