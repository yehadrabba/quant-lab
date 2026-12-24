"""Contrasta originales ya archivados con finales de otra exportación. Sin acceso a red."""

import argparse
import json
import math
from datetime import datetime
from pathlib import Path
from statistics import fmean


def verify(ok, message):
    if not ok:
        raise ValueError(message)


def time(iso):
    value = datetime.fromisoformat(iso)
    verify(value.utcoffset() is not None, "Reloj sin zona")
    return value


def render(pre, post):
    before = time(pre["cutoff"])
    after = time(post["cutoff"])
    verify(before < after, "Orden de cortes")
    finals = {g["id"]: g for g in post["games"]}
    sources = {s["id"]: s for s in post["sources"]}
    scores = post["performance"]["prospective"]
    rows = {s["event"]: s for s in scores["results"]}
    events = pre["events"]
    ids = {e["event"] for e in events}
    verify(
        len(ids) == len(events) == len(rows) == len(scores["results"]) > 0 and ids == set(rows),
        "Se requiere una sola jornada completa y sin duplicados",
    )
    output = [
        f"# Seguimiento de originales · NBA {pre['day']}",
        "",
        f"El corte prepartido de {pre['cutoff']} conserva las predicciones. La evaluación de {post['cutoff']} usa los resultados publicados después. Las horas están en UTC.",
        "",
        "El marcador figura en orden visitante–local. La probabilidad corresponde a victoria local y proviene del primer registro de cada evento. El intervalo central del 90 % se refiere al margen local en puntos.",
        "",
        "| Visitante | Local | ID original abreviado | Probabilidad local | Final | Margen | Intervalo | Dentro |",
        "|---|---|---|---:|---:|---:|---:|---|",
    ]
    brier = []
    losses = []
    wins = 0
    predicted = []
    hits = 0
    for e in events:
        k = e["event"]
        g = finals[k]
        row = rows[k]
        source = sources[post["games_sources"][k][0]]
        original = min(e["originals"], key=lambda x: time(x["cutoff"]))
        tip = time(g["start"])
        verify(
            time(original["cutoff"])
            <= before
            < tip
            < time(source["observed"])
            <= time(source["received"])
            <= after,
            "Secuencia temporal inválida",
        )
        verify(
            g["state"] == "final" and e["game"]["state"] == "pre" and time(e["tip"]) == tip,
            "Partido no conciliado",
        )
        for side in ("home", "away"):
            verify(
                g[side]["id"] == e["game"][side]["id"] == row[side]
                and e["game"][side]["score"] is None,
                "Identidad o marcador anticipado",
            )
        p = original["p"]
        verify(p == row["paired-form-v1"], "Se modificó una probabilidad")
        h = g["home"]["score"]
        a = g["away"]["score"]
        y = int(h > a)
        verify(h != a and y == row["win"] and h - a == row["actual"], "Resultado incoherente")
        low, high = row["interval"]
        covered = low <= h - a <= high
        wins += y
        hits += int(covered)
        predicted.append(p)
        brier.append((p - y) ** 2)
        losses.append(-math.log(max(p if y else 1 - p, 2**-52)))
        output.append(
            f"| {g['away']['name']} | {g['home']['name']} | {original['id'][:10]} | {p:.0%} | {a}–{h} | {h - a:+d} | {low:+.0f} a {high:+.0f} | {'Sí' if covered else 'No'} |"
        )
    metrics = scores["metrics"]
    m = metrics["paired-form-v1"]
    base = metrics["league-beta-v1"]
    n = len(rows)
    verify(
        n == metrics["n"]
        and math.isclose(fmean(brier), m["brier"], abs_tol=1e-12)
        and math.isclose(fmean(losses), m["log_loss"], abs_tol=1e-12)
        and math.isclose(hits / n, metrics["interval_coverage"], abs_tol=1e-12),
        "Métricas discordantes",
    )
    output.extend(
        [
            "",
            "## Resultados originales",
            "",
            f"Hubo {wins} victorias locales en {n} partidos ({wins / n:.1%}). La probabilidad media estimada era {fmean(predicted):.1%}. El intervalo cubrió {hits} de {n} márgenes ({hits / n:.1%}). El error absoluto medio fue de {metrics['mae']:.2f} puntos.",
            "",
            "| Estimador | Brier | Log loss | Error de calibración en cinco bandas |",
            "|---|---:|---:|---:|",
            f"| Marcadores emparejados | {m['brier']:.4f} | {m['log_loss']:.4f} | {m['ece_5']:.4f} |",
            f"| Referencia de liga | {base['brier']:.4f} | {base['log_loss']:.4f} | {base['ece_5']:.4f} |",
            "",
            "Las métricas describen una sola jornada. Las líneas del informe de validación estricta usan otro corte y pueden diferir. No se han entrenado calibradores con estos resultados.",
        ]
    )
    if not pre["prices"] and not scores["paper_records"]:
        output.extend(
            [
                "",
                "Sin precios confirmados ni registros económicos en papel. No procede estimar retorno, cierre ni rentabilidad.",
            ]
        )
    return "\n".join(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    parser.add_argument("post", type=Path)
    args = parser.parse_args()
    print(render(json.loads(args.research.read_bytes()), json.loads(args.post.read_bytes())))
