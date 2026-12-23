import json
import os
from collections import Counter
from pathlib import Path

import pandas as pd

from quantlab.config import local
from quantlab.models import MODEL, REFERENCE


def pct(p):
    return f"{p:.0%}"


def markdown(doc):
    games = doc["games"]
    states = Counter(g["state"] for g in games)
    details = doc["details"]
    estimates = sum(bool(d["estimate"]) for d in details)
    coverage = Counter(r["state"] for d in details for r in d["coverage"])
    offers = sum(p["usable"] for d in details for p in d["prices"])
    perf = doc["performance"]
    cfg = doc["model"]["config"]
    out = [
        "# Quant Lab · NBA",
        f"Corte en Santiago **{local(doc['cutoff'])}** · {len(games)} partidos únicos · {estimates} estimaciones prepartido",
        "Investigación privada. Las estimaciones son experimentales. No se ejecutan operaciones monetarias.",
        "## Evidencia observada",
        f"Hay {states['final']} finales, {states['pre']} programados, {states['live']} en curso y {states['inactive']} inactivos. Se recibieron {doc['box_count']} box scores con {doc['player_lines']} registros individuales, incluidos jugadores sin minutos.",
        f"Se validaron estructura e invariantes de {len(doc['sources'])} capturas. No se acreditó una verificación independiente de cada resultado. Las plantillas se infieren de los box scores disponibles. Las lesiones ausentes no implican disponibilidad.",
        f"Se encontraron {offers} precios vigentes con confirmación declarada. La falta de un precio impide comparar ese mercado. La importación no autentica al proveedor.",
        "## Estimaciones prepartido",
        "| Santiago | Visitante | Local | n visitante / local | Victoria local | Margen local medio | Intervalo central 90 % | Simulación |\n|---|---|---|---:|---:|---:|---:|---:|",
    ]
    rows = []
    for d in details:
        g = d["game"]
        f = d["estimate"]
        prefix = f"| {local(d['tip'])[5:16]} | {g['away']['name']} | {g['home']['name']} | "
        if f:
            lo, hi = f["interval"]
            rows.append(
                prefix
                + f"{f['away_n']} / {f['home_n']} | {pct(f['probability'])} | {f['mean_margin']:+.1f} | {lo:+.0f} a {hi:+.0f} | {pct(f['mc_win'])} |"
            )
        else:
            rows.append(prefix + d["reason"] + " | — | — | — | — |")
    out[-1] += "\n" + "\n".join(rows or ["| Sin partidos en ventana | — | — | — | — | — | — | — |"])
    out.extend(
        [
            f"La distribución combina pares de marcadores recientes con el historial de liga. Mínimo de {cfg['minimum']} por equipo. Cada simulación utiliza {cfg['samples']} remuestreos con semilla {cfg['seed']}. El intervalo se refiere al margen de puntos y no mide la certeza de la probabilidad. No se ajusta por lesiones ni se ha calibrado.",
            "## Cobertura y controles",
            f"El auditor revisó {len(doc['checks'])} partidos. La matriz contiene {sum(coverage.values())} filas.",
        ]
    )
    out.append(
        "\n".join(f"- {k.capitalize()} · {v}" for k, v in coverage.items())
        or "Sin mercados en ventana."
    )
    copies = sum(len(r.get("equivalent_records", [])) for r in doc["checks"])
    if copies:
        out.append(
            f"Se conservan {copies} registros equivalentes generados antes de normalizar el orden de las filas. La evaluación cuenta cada original una sola vez. Las referencias están en el campo checks de report.json."
        )
    out.append("## Desempeño")
    for key, title in (
        ("prospective", "Predicciones originales ya resueltas"),
        ("strict", "Validación con capturas anteriores"),
        ("replay", "Reconstrucción retrospectiva"),
    ):
        m = perf[key]["metrics"]
        out.append(f"### {title} · n = {m['n']}")
        if m["n"]:
            out.extend(
                [
                    "| Modelo | Brier | Log loss |\n|---|---:|---:|\n"
                    + "\n".join(
                        f"| {name} | {m[name]['brier']:.3f} | {m[name]['log_loss']:.3f} |"
                        for name in (MODEL, REFERENCE)
                    ),
                    f"Margen local con MAE {m['mae']:.1f}, MSE {m['mse']:.1f} y cobertura {pct(m['interval_coverage'])}. Brier de la simulación {m['simulated_brier']:.3f}.",
                ]
            )
        else:
            out.append("Aún no hay observaciones elegibles.")
        points = perf[key].get("points", {})
        if points.get("n"):
            out.append(
                f"Puntos por equipo · {points['n']} observaciones emparejadas. Pérdida logarítmica media de Poisson {points['poisson_nll']:.3f} y binomial negativa {points['nb_nll']:.3f}. La segunda ajustó dispersión adicional en {points['nb_distinct']} casos y coincidió con Poisson en los demás."
            )
    out.extend(
        [
            "La reconstrucción usa solo resultados de partidos iniciados más de 24 horas antes. La captura posterior no demuestra qué versión se conocía en aquel momento. No se usa para acreditar rendimiento prospectivo.",
            "## Procedencia e incidencias",
            f"Se incluyen las {len(doc['incidents'])} incidencias más recientes en el JSON. El detalle de cada fuente y su huella están en sources.parquet.",
        ]
    )
    for origin in sorted({r["origin"].split("?")[0] for r in doc["sources"]}):
        out.append(f"- `{origin}`")
    out.extend(
        [f"Ejecución `{doc['run']}` · modelo `{doc['model_id']}`", f"Corte UTC `{doc['cutoff']}`"]
    )
    return "\n\n".join(out) + "\n"


def export(doc, dest: Path):
    dest.mkdir(parents=True, exist_ok=True)
    with (dest / "report.json.tmp").open("w", encoding="utf8") as f:
        json.dump(doc, f, ensure_ascii=False, sort_keys=True, allow_nan=False)
    (dest / "report.md.tmp").write_text(markdown(doc), encoding="utf8")
    for name, records in (
        ("games", [dict(g, source_id=doc["games_sources"][g["id"]][0]) for g in doc["games"]]),
        ("coverage", [r for d in doc["details"] for r in d["coverage"]]),
        ("sources", doc["sources"]),
        ("replay", doc["performance"]["replay"]["folds"]),
    ):
        pd.json_normalize(records).to_parquet(dest / (name + ".parquet.tmp"), index=False)
    for tmp in dest.glob("*.tmp"):
        os.replace(tmp, tmp.with_suffix(""))
