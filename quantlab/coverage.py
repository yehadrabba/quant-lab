import numpy as np

from quantlab.contracts import PLAYER
from quantlab.features import player_context, possessions
from quantlab.simulations import joint_players


def matrix(target, logs, price_rows, ready, injuries, config):
    rows = []

    def add(team, pid, name, family, enough):
        matched = [
            p for p in price_rows if (p["team"], p["player"], p["family"]) == (team, pid, family)
        ]
        reason = ""
        if pid and any(i["player"] == pid and i["status"].lower() == "out" for i in injuries):
            status = "excluido"
            reason = "baja informada por la fuente"
        elif not enough:
            status = "sin datos"
            reason = "muestra insuficiente"
        elif any(p["usable"] and "probability" in p for p in matched):
            status = "revisado"
        elif matched and all(p["state"] == "unavailable" for p in matched):
            status = "no disponible"
        elif any(p["usable"] for p in matched):
            status = "pendiente"
        else:
            status = "sin precio confirmado"
        rows.append(
            {
                "event": target.id,
                "team": team,
                "player": pid,
                "name": name,
                "family": family,
                "state": status,
                "reason": reason,
            }
        )

    add(None, None, "Partido", "TOTAL", ready)
    players = {}
    joint = {}
    for t in (target.home, target.away):
        for family in ("WIN", "TEAM_PTS"):
            add(t.id, None, t.name, family, ready)
        pool = {pid: log for pid, log in sorted(logs.items()) if log[-1]["team"] == t.id}
        if not pool:
            rows.append(
                {
                    "event": target.id,
                    "team": t.id,
                    "player": None,
                    "name": t.name,
                    "family": "ROTATION",
                    "state": "sin datos",
                    "reason": "sin box scores",
                }
            )
        for pid, log in pool.items():
            detail = player_context(log)
            players[pid] = {"logs": log, **detail}
            for family in PLAYER:
                add(t.id, pid, log[-1]["name"], family, detail["n"] >= config.minimum)
        for injury in injuries:
            if injury["team"] == t.id and injury["player"] not in pool:
                for family in PLAYER:
                    add(t.id, injury["player"], injury["name"], family, False)
                    rows[-1]["reason"] += " · sin historial del equipo"
        top = sorted(
            (pid for pid, log in pool.items() if players[pid]["n"] >= config.minimum),
            key=lambda pid: -sum(r["minutes"] or 0 for r in pool[pid]),
        )[:2]
        if len(top) == 2:
            sim = joint_players(pool, top, config.samples, config.seed)
            if sim is not None:
                by_player = [
                    {r["event"]: r["stats"]["PTS"] for r in pool[pid] if r["played"]} for pid in top
                ]
                shared = sorted(by_player[0].keys() & by_player[1].keys())
                series = np.array([[rows[e] for e in shared] for rows in by_player])
                corr = (
                    float(np.corrcoef(series)[0, 1])
                    if len(shared) >= 3 and np.all(series.std(axis=1) > 0)
                    else None
                )
                joint[t.id] = {
                    "shared_games": shared,
                    "observed_points_correlation": corr,
                    "conditional_on_both_playing": True,
                    "players": top,
                    "points_covariance": float(np.cov(sim[:, 3], sim[:, 9])[0, 1]),
                    "points_sum_interval": np.quantile(
                        sim[:, 3] + sim[:, 9], [0.05, 0.95]
                    ).tolist(),
                }
    return rows, players, joint


def advanced(boxes):
    result = {}
    for event, rows in boxes.items():
        line = {}
        for r in rows:
            if r["doc"]["played"]:
                line.setdefault(r["team"], []).append(r["doc"]["stats"])
        if len(line) == 2:
            a, b = line
            result[event] = {a: possessions(line[a], line[b]), b: possessions(line[b], line[a])}
            minutes = sum(r["doc"]["minutes"] or 0 for r in rows)
            for estimates in result[event].values():
                if estimates and minutes >= 460:
                    estimates["estimated_pace_per_48"] = (
                        480 * estimates["estimated_possessions"] / minutes
                    )
    return result
