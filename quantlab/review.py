"""Reproduce una jornada sin registrar pronósticos o simular horas de creación."""

import json
from collections import Counter, defaultdict

import pandas as pd
import sqlalchemy as sa

from quantlab.acquisition.calendar import reconcile
from quantlab.agents import ContextAnalyst, IndependentAuditor, QuantAnalyst
from quantlab.config import (
    SPORT_DAY,
    VERSION,
    digest,
    home,
    implementation,
    local,
    now,
    settings,
    stamp,
)
from quantlab.persistence import v1 as db
from quantlab.persistence.store import engine, unique_predictions
from quantlab.persistence.v2 import receipts


def by_team(item, ctx, minimum):
    for side in ["home", "away"]:
        team = item["game"][side]
        tid = team["id"]
        players = {k: p for k, p in item["players"].items() if p["logs"][-1]["team"] == tid}
        injuries = [i for i in item["injuries"] if i["team"] == tid]
        logs = item[side]["logs"]
        yield {
            "event": item["event"],
            "team": tid,
            "name": team["name"],
            "side": side,
            "finals": len(logs),
            "boxes": sum(r["event"] in ctx.boxes for r in logs),
            "players": len(players),
            "enough": sum(p["n"] >= minimum for p in players.values()),
            "dnp_only": sum(not p["n"] for p in players.values()),
            "starter_changes": sum(p["starter_changed"] for p in players.values()),
            "comparable": sum(p["n"] >= 2 for p in players.values()),
            "b2b": item[side]["b2b"],
            "out": sum(i["status"].lower() == "out" for i in injuries),
            "injury_entries": len(injuries),
            "injury_only": sum(i["player"] not in players for i in injuries),
            "pending_availability": sum(i["status"].lower() != "out" for i in injuries),
        }


def matchday(c, day, cutoff, config, calendar=None, observed=None):
    if cutoff.utcoffset() is None or cutoff > now():
        raise ValueError("El corte debe incluir zona horaria y no estar en el futuro")
    ctx = ContextAnalyst(c, cutoff)
    targets = [g for g in ctx.games if g.start.astimezone(SPORT_DAY).date() == day]
    if any(g.state != "pre" or g.start <= cutoff for g in targets):
        raise ValueError("Elija un corte anterior al inicio de toda la jornada")
    check = None
    if calendar:
        if observed is None:
            raise ValueError("Se requiere la hora de observación independiente")
        check = reconcile(calendar, targets, day, observed, cutoff)
        if not check["complete"]:
            raise ValueError("Diferencia con el calendario oficial")
    saved = defaultdict(list)
    rows = c.execute(
        sa.select(db.predictions)
        .where(db.predictions.c.cutoff <= stamp(cutoff))
        .order_by(db.predictions.c.cutoff, db.predictions.c.id)
    ).mappings()
    for pred in unique_predictions(rows):
        saved[pred["event"]].append(pred)
    items = []
    teams = []
    audits = []
    for g in targets:
        item, hist = QuantAnalyst().research(ctx, g, config)
        control = IndependentAuditor().verify(item, hist, g, ctx, config)
        prior = [r for r in saved[g.id] if r["tip"] == stamp(g.start) and r["doc"]["estimate"]]
        item["originals"] = [
            {
                "id": p["id"],
                "cutoff": p["cutoff"],
                "model": p["model"],
                "p": p["doc"]["estimate"]["probability"] if p["doc"]["estimate"] else None,
            }
            for p in prior
        ]
        items.append(item)
        teams.extend(by_team(item, ctx, config.minimum))
        audits.append(control)
    captures = [
        dict(r)
        for r in c.execute(
            sa.select(db.sources, receipts.c.received)
            .join(receipts, receipts.c.source == db.sources.c.id)
            .where(db.sources.c.observed <= stamp(cutoff), receipts.c.received <= stamp(cutoff))
            .order_by(db.sources.c.observed, db.sources.c.id)
        ).mappings()
    ]
    used = set()
    for item in items:
        used.update(item["sources"].values())
        used.update(item["injury_sources"])
        for p in item["players"].values():
            used.update(row["source"] for row in p["logs"])
    if used - {s["id"] for s in captures}:
        raise ValueError("Evidencia posterior o sin fuente")
    return {
        "day": day.isoformat(),
        "cutoff": stamp(cutoff),
        "version": VERSION,
        "implementation": implementation(),
        "config": config.model_dump(),
        "kind": "point_in_time_review",
        "schedule": check,
        "sources": captures,
        "teams": teams,
        "events": items,
        "audits": audits,
        "prices": sum(p["usable"] for d in items for p in d["prices"]),
        "coverage": dict(Counter(r["state"] for d in items for r in d["coverage"])),
    }


def render(doc):
    teams = doc["teams"]
    games = doc["events"]
    cfg = doc["config"]
    lines = [
        f"# NBA · Jornada del {doc['day']}",
        f"Corte de Santiago **{local(doc['cutoff'])}** · {doc['cutoff']} UTC.",
        "Reproducción de investigación en modo lectura. Cada dato debe estar observado y recibido al corte. Los pronósticos originales se muestran aparte. No se usaron marcadores de la jornada.",
        "## Evidencia",
    ]
    if doc["schedule"]:
        s = doc["schedule"]
        lines.append(
            f"**NBA.com** y ESPN coinciden en los {len(s['matches'])} emparejamientos, localías y horas. El contraste se limita al calendario. La disponibilidad procede de ESPN y carece de confirmación oficial individual."
        )
    else:
        lines.append("Sin contraste de calendario en este corte.")
    if not games:
        lines.append(
            "Sin calendario conocido para esta jornada al corte. No se imputaron partidos."
        )
    lines.extend(
        [
            f"Hay {len(games)} eventos, {len(teams)} equipos, {sum(t['players'] for t in teams)} jugadores en los box scores seleccionados y {sum(t['enough'] for t in teams)} con al menos {cfg['minimum']} participaciones. Las plantillas son inferidas.",
            f"Se observaron {sum(t['injury_entries'] for t in teams)} entradas de disponibilidad, de las cuales {sum(t['out'] for t in teams)} figuran como baja y {sum(t['injury_only'] for t in teams)} carecen de historial individual con ese equipo. Una ausencia de reporte no implica alta.",
            "## Seguimiento en papel",
            f"Precios confirmados vigentes al corte · {doc['prices']}. "
            + (
                "Sin cuotas válidas no se estiman margen, brecha, cierre ni retorno."
                if not doc["prices"]
                else "El detalle de cada precio figura en el JSON."
            ),
            f"Pronósticos originales disponibles para {sum(bool(g['originals']) for g in games)} partidos. La columna original corresponde al registro más antiguo de cada encuentro. Cero resultados resueltos al corte prepartido.",
            "## Estimaciones de victoria local",
            "| Inicio en Santiago | Visitante | Local | Original | Recalculada | MC | Margen medio | Intervalo central 90 % |",
            "|---|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for d in games:
        f = d["estimate"]
        orig = d["originals"][0]["p"] if d["originals"] else None
        p = f"{orig:.0%}" if orig is not None else "—"
        data = (
            f"{f['probability']:.0%} | {f['mc_win']:.0%} | {f['mean_margin']:+.1f} | {f['interval'][0]:+.0f} a {f['interval'][1]:+.0f}"
            if f
            else d["reason"] + " | — | — | —"
        )
        lines.append(
            f"| {local(d['tip'])[5:16]} | {d['game']['away']['name']} | {d['game']['home']['name']} | {p} | {data} |"
        )
    lines.extend(
        [
            f"Se usaron {cfg['samples']} remuestreos conjuntos de marcadores por estimación con semilla {cfg['seed']}. El modelo es experimental y no ajusta las probabilidades colectivas por lesiones. Los intervalos son para el margen en puntos. El tamaño de cada ventana se limita a la muestra observada.",
            "## Cobertura por equipo",
            "Las columnas Cambio y Base indican cuántos jugadores cambiaron de titularidad entre sus dos últimas participaciones y cuántos tenían al menos dos apariciones comparables. Las bajas se cuentan por fuente. No se infieren minutos simultáneos.",
            "| Equipo | Finales | Box scores | Jugadores | Muestra suficiente | Solo DNP | Cambio | Base | Bajas |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for t in teams:
        lines.append(
            "| "
            + " | ".join(
                str(t[k])
                for k in (
                    "name",
                    "finals",
                    "boxes",
                    "players",
                    "enough",
                    "dnp_only",
                    "starter_changes",
                    "comparable",
                    "out",
                )
            )
            + " |"
        )
    lines.extend(
        [
            "## Auditoría",
            f"Se recalcularon de manera independiente los pronósticos auditables de {len(doc['audits'])} partidos. El inventario abarca las familias implementadas para cada jugador observado.",
        ]
    )
    lines.extend(f"- {k.capitalize()} · {v}" for k, v in doc["coverage"].items())
    lines.extend(
        [
            "## Fuentes y límites",
            "ESPN Scoreboard y Summary aportan los datos deportivos. El JSON contiene las horas de captura y recepción, las huellas, los identificadores de los pronósticos y las disponibilidades individuales. Los datos de ESPN pueden ser revisados. No se ha comprobado el derecho de reutilización continua. Sin precios de Betano Chile ni recomendaciones monetarias.",
        ]
    )
    return (
        "\n".join(text + ("\n" if not text.startswith(("|", "-")) else "") for text in lines) + "\n"
    )


def review(day, cutoff, calendar=None, observed=None):
    eng = engine()
    try:
        with eng.connect() as c:
            if c.dialect.name == "sqlite":
                c.exec_driver_sql("PRAGMA query_only=ON")
            else:
                c.exec_driver_sql("SET TRANSACTION READ ONLY")
            doc = matchday(c, day, cutoff, settings(), calendar, observed)
    finally:
        eng.dispose()
    root = home() / "reviews" / digest(doc)
    root.mkdir(parents=True, exist_ok=True)
    (root / "research.json").write_text(
        json.dumps(doc, ensure_ascii=False, sort_keys=True, allow_nan=False), encoding="utf8"
    )
    (root / "research.md").write_text(render(doc), encoding="utf8")
    pd.DataFrame(doc["teams"]).to_parquet(root / "teams.parquet", index=False)
    pd.DataFrame([r for d in doc["events"] for r in d["coverage"]]).to_parquet(
        root / "coverage.parquet", index=False
    )
    return root
