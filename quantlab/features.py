import itertools
from datetime import timedelta

import numpy as np

from quantlab.config import SPORT_DAY, stamp
from quantlab.contracts import Game


def frequency(values, line):
    return {"hits": sum(int(x > line) for x in values), "n": len(values)}


def describe(values):
    if not values:
        return {"n": 0}
    x = np.asarray(values, dtype=float)
    q = np.quantile(x, [0.1, 0.25, 0.5, 0.75, 0.9])
    return {
        "n": len(x),
        "mean": float(x.mean()),
        "median": float(q[2]),
        "sd": float(x.std(ddof=1)) if len(x) > 1 else None,
        "q10": float(q[0]),
        "q90": float(q[4]),
        "iqr": float(q[3] - q[1]),
        "weighted": float(np.average(x, weights=2.0 ** (np.arange(1 - len(x), 1) / 5))),
    }


def windows(xs):
    return {str(k): describe(xs[-k:]) for k in (5, 10, 20)} | {"season_observed": describe(xs)}


def values(s):
    if not s:
        return {}
    p, r, a = s["PTS"], s["REB"], s["AST"]
    double = sum(s[k] >= 10 for k in ("PTS", "REB", "AST", "BLK", "STL"))
    return {
        **s,
        "PR": p + r,
        "PA": p + a,
        "RA": r + a,
        "PRA": p + r + a,
        "DD": int(double >= 2),
        "TD": int(double >= 3),
    }


def eligible(games, target, cutoff):
    return sorted(
        (
            g
            for g in games
            if g.state == "final"
            and g.id != target.id
            and (g.season, g.stage) == (target.season, target.stage)
            and g.start < min(cutoff, target.start)
        ),
        key=lambda g: (g.start, g.id),
    )


def team_log(games: list[Game], team):
    rows = []
    for g in games:
        if team not in (g.home.id, g.away.id) or g.state != "final":
            continue
        at_home = team == g.home.id
        t, opp = (g.home, g.away) if at_home else (g.away, g.home)
        rows.append(
            {
                "event": g.id,
                "start": stamp(g.start),
                "opponent": opp.id,
                "home": at_home,
                "scored": t.score,
                "allowed": opp.score,
                "margin": t.score - opp.score,
                **t.stats,
            }
        )
    return rows


def team_context(history, target, team):
    logs = team_log(history, team)
    last = next((g for g in reversed(history) if team in (g.home.id, g.away.id)), None)
    days = (
        (target.start.astimezone(SPORT_DAY).date() - last.start.astimezone(SPORT_DAY).date()).days
        if last
        else None
    )
    return {
        "logs": logs,
        "points": windows([r["scored"] for r in logs]),
        "margin": windows([r["margin"] for r in logs]),
        "home": describe([r["scored"] for r in logs if r["home"]]),
        "away": describe([r["scored"] for r in logs if not r["home"]]),
        "days_off": max(days - 1, 0) if days is not None else None,
        "b2b": days == 1 if days is not None else None,
        "h2h_observed": [
            r["event"] for r in logs if r["opponent"] in (target.home.id, target.away.id)
        ],
        "abs_margin_20": frequency([abs(r["margin"]) for r in logs], 19.5),
    }


def player_context(logs):
    played = [r for r in logs if r["played"]]
    stats = [values(r["stats"]) for r in played]

    def ratio(num, den):
        d = sum(s[den] for s in stats)
        return sum(s[num] for s in stats) / d if d else None

    return {
        "n": len(played),
        "dnp": len(logs) - len(played),
        "minutes": windows([r["minutes"] for r in played]),
        "series": {
            k: {
                str(length): describe([s[k] for s in stats[-length:] if k in s])
                for length in (5, 10, 20)
            }
            | {"season_observed": describe([s[k] for s in stats if k in s])}
            for k in sorted(set().union(*(s.keys() for s in stats)))
        },
        "usage_estimated": describe(
            [r["usage_estimated"] for r in played if r.get("usage_estimated") is not None]
        ),
        "starts": sum(r["starter"] for r in played),
        "minutes_delta_5": (
            sum(r["minutes"] for r in played[-5:]) - sum(r["minutes"] for r in played[-10:-5])
        )
        / 5
        if len(played) >= 10
        else None,
        "starter_transitions": sum(
            a["starter"] != b["starter"] for a, b in itertools.pairwise(played)
        ),
        "fg": ratio("FGM", "FGA"),
        "three": ratio("3PM", "3PA"),
        "ft": ratio("FTM", "FTA"),
        "five_fouls": frequency([s["PF"] for s in stats], 4.5),
        "starter_changed": len(played) > 1 and played[-2]["starter"] != played[-1]["starter"],
    }


def possessions(lines, opponents):
    def poss(side):
        return sum(s["FGA"] + 0.44 * s["FTA"] - s["OREB"] + s["TO"] for s in side)

    if not lines or not opponents or any("OREB" not in s for s in lines + opponents):
        return {}
    n = (poss(lines) + poss(opponents)) / 2
    if n <= 0:
        return {}
    return {
        "estimated_possessions": n,
        "off_rating": 100 * sum(s["PTS"] for s in lines) / n,
        "def_rating": 100 * sum(s["PTS"] for s in opponents) / n,
    }


def rotations(history, boxes):
    logs = {}
    for g in history:
        usage = usage_estimates(boxes.get(g.id, []))
        for r in boxes.get(g.id, []):
            p = r["doc"]
            logs.setdefault(p["player"], []).append(
                dict(
                    p,
                    event=g.id,
                    start=stamp(g.start),
                    source=r["source"],
                    usage_estimated=usage.get(p["player"]),
                )
            )
    # Un regreso a un equipo no debe mezclar dos etapas separadas.
    for pid, rows in logs.items():
        split = max((i + 1 for i, r in enumerate(rows) if r["team"] != rows[-1]["team"]), default=0)
        logs[pid] = rows[split:]
    return logs


def available(injuries, cutoff, max_age):
    return [
        r["doc"]
        for r in injuries
        if r["observed"] >= stamp(cutoff - timedelta(minutes=max_age))
        and r["observed"] <= stamp(cutoff)
    ]


def usage_estimates(rows):
    """Aproximación de USG% mediante minutos de equipo, sin minutos simultáneos."""

    def endings(stats):
        return stats["FGA"] + 0.44 * stats["FTA"] + stats["TO"]

    result = {}
    for team in {r["team"] for r in rows}:
        active = [r["doc"] for r in rows if r["team"] == team and r["doc"]["played"]]
        minutes = sum(p["minutes"] for p in active)
        total = sum(endings(p["stats"]) for p in active)
        if minutes < 230 or not total:
            continue
        for p in active:
            if p["minutes"] > 0:
                result[p["player"]] = (
                    100 * endings(p["stats"]) * minutes / (5 * p["minutes"] * total)
                )
    return result
