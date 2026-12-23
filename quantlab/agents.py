"""Responsabilidades deterministas del ciclo de investigación."""

import json
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

import sqlalchemy as sa

from quantlab import features
from quantlab.acquisition.espn import ESPN, SourceError
from quantlab.acquisition.prices import LocalPrices, compare, ingest_prices, quotes_at
from quantlab.backtesting import walk_forward
from quantlab.config import VERSION, digest, home, implementation, now, settings, stamp
from quantlab.contracts import Capture
from quantlab.coverage import advanced, matrix
from quantlab.models import MODEL, REFERENCE, distribution, league
from quantlab.monitoring import audit, settle, stale
from quantlab.persistence import v1 as db
from quantlab.persistence.store import (
    append,
    at,
    engine,
    exclusive,
    latest_group,
    migrate,
    prediction_key,
    save,
    snapshot,
)
from quantlab.persistence.v2 import receipts
from quantlab.reporting import export


class DataCollector:
    def __init__(self, eng):
        self.eng = eng

    def collect(self, days, events, price_path, records, summaries=False):
        source = ESPN(home() / "cache")
        count = 0
        for identifier in [*days, *events]:
            capture = (
                source.summary(identifier)
                if isinstance(identifier, str)
                else source.board(identifier)
            )
            with self.eng.begin() as c:
                count += save(c, capture, now())
        if summaries:
            t = now()
            with self.eng.connect() as c:
                current, _ = snapshot(c, t)
                boxes = latest_group(c, db.boxes, t)
            for g in current:
                recent = (
                    g.state == "final" and g.id not in boxes and t - timedelta(hours=48) < g.start
                )
                upcoming = g.state == "pre" and t < g.start <= t + timedelta(hours=12)
                if recent or upcoming:
                    try:
                        cap = source.summary(g.id)
                        with self.eng.begin() as c:
                            count += save(c, cap, now())
                    except SourceError as error:
                        if not str(error).startswith("Esquema"):
                            raise
                        with self.eng.begin() as c:
                            MaintenanceAgent().incident(c, "summary/" + g.id, error)
        if records:
            if records.stat().st_size > 16_000_000:
                raise ValueError("Archivo excesivo")
            data = json.loads(records.read_bytes())
            if not isinstance(data, list):
                raise ValueError("Se requiere lista")
            with self.eng.begin() as c:
                for item in data:
                    cap = Capture.model_validate(item)
                    if (
                        cap.observed > now()
                        or not cap.origin.startswith("local:")
                        or not cap.origin[6:].isalnum()
                        or len(cap.origin) > 100
                    ):
                        raise ValueError("Procedencia no admitida")
                    expected = digest({k: v for k, v in item.items() if k != "fingerprint"})
                    if expected != cap.fingerprint:
                        raise ValueError("Huella de archivo incorrecta")
                    count += save(c, cap, now())
        if price_path:
            with self.eng.begin() as c:
                count += ingest_prices(c, LocalPrices(price_path), now())
        return count


class ContextAnalyst:
    def __init__(self, c, cutoff):
        self.games, self.refs = snapshot(c, cutoff)
        self.boxes = latest_group(c, db.boxes, cutoff)
        self.injuries = latest_group(c, db.injuries, cutoff)
        self.quotes = quotes_at(c, cutoff)
        self.cutoff = cutoff

    def context(self, target, config):
        history = features.eligible(self.games, target, self.cutoff)
        rotations = features.rotations(history, self.boxes)
        injuries = features.available(
            self.injuries.get(target.id, []), self.cutoff, config.freshness_minutes
        )
        return history, rotations, injuries


class QuantAnalyst:
    def research(self, ctx, target, config):
        cutoff = ctx.cutoff
        history, logs, injuries = ctx.context(target, config)
        too_old = stale(ctx.refs[target.id][1], cutoff, config)
        dist = None if too_old else distribution(history, target, cutoff, config)
        result = None
        if dist:
            result = dist.estimate(config)
            result["reference"] = league(history)
        prices = (
            compare(ctx.quotes, target, cutoff, config, dist, logs, injuries) if not too_old else []
        )
        coverage, players, joint = matrix(target, logs, prices, bool(dist), injuries, config)
        reason = (
            ""
            if result
            else "calendario obsoleto"
            if too_old
            else "sede neutral"
            if target.neutral
            else "muestra insuficiente"
        )
        item = {
            "event": target.id,
            "tip": stamp(target.start),
            "game": target.model_dump(mode="json"),
            "estimate": result,
            "coverage": coverage,
            "injuries": injuries,
            "prices": prices,
            "players": players,
            "joint": joint,
            "reason": reason,
            "home": features.team_context(history, target, target.home.id),
            "away": features.team_context(history, target, target.away.id),
            "sources": {g.id: ctx.refs[g.id][0] for g in [*history, target]},
            "injury_sources": sorted({r["source"] for r in ctx.injuries.get(target.id, [])})
            if injuries
            else [],
        }
        return item, history


class IndependentAuditor:
    def verify(self, item, history, target, ctx, config):
        expected = {}
        for g in history:
            for r in ctx.boxes.get(g.id, []):
                expected[r["player"]] = r["team"]
        expected = {
            pid: team for pid, team in expected.items() if team in (target.home.id, target.away.id)
        }
        reported = {pid: detail["logs"][-1]["team"] for pid, detail in item["players"].items()}
        if item["injuries"] != features.available(
            ctx.injuries.get(target.id, []), ctx.cutoff, config.freshness_minutes
        ):
            raise ValueError("Omisión en el parte disponible")
        if expected != reported:
            raise ValueError("Omisión en el inventario observado")
        if any(item["sources"].get(g.id) != ctx.refs[g.id][0] for g in [target, *history]):
            raise ValueError("Fuentes de evento incoherentes")
        return audit(item, history, target, ctx.refs, ctx.cutoff, config)


class PerformanceMonitor:
    def evaluate(self, c, ctx, config):
        strict = walk_forward(ctx.games, ctx.refs, config, True, at(c, db.games, ctx.cutoff))
        replay = walk_forward(ctx.games, ctx.refs, config, False)
        real = settle(c, ctx.games, ctx.refs, ctx.boxes, ctx.quotes, ctx.cutoff)
        return {"strict": strict, "replay": replay, "prospective": real}


class MaintenanceAgent:
    def incident(self, c, step, error):
        reason = str(error) if isinstance(error, SourceError) else type(error).__name__
        proposal = (
            "Revisar esquema y autorización de la fuente"
            if isinstance(error, SourceError)
            else "Reproducir en entorno aislado y añadir prueba de regresión"
        )
        append(
            c,
            db.incidents,
            id=uuid4().hex,
            at=stamp(now()),
            step=step,
            reason=reason[:120],
            proposal=proposal,
        )


def analyze(c, run_id, config, cutoff):
    ctx = ContextAnalyst(c, cutoff)
    model = {
        "name": MODEL,
        "reference": REFERENCE,
        "version": VERSION,
        "implementation": implementation(),
        "config": config.model_dump(),
    }
    mid = digest(model)
    append(c, db.models, id=mid, doc=model)
    details = []
    checks = []
    for g in ctx.games:
        if g.state != "pre" or not cutoff < g.start <= cutoff + timedelta(
            hours=config.horizon_hours
        ):
            continue
        item, history = QuantAnalyst().research(ctx, g, config)
        check = IndependentAuditor().verify(item, history, g, ctx, config)
        checks.append(check)
        if item["estimate"] or any("probability" in p for p in item["prices"]):
            pid = prediction_key(mid, item)
            prior = c.execute(
                sa.select(db.predictions)
                .filter_by(event=g.id, model=mid)
                .order_by(db.predictions.c.cutoff)
            ).mappings()
            equivalents = [row["id"] for row in prior if prediction_key(mid, row["doc"]) == pid]
            check["original"] = equivalents[0] if equivalents else pid
            check["equivalent_records"] = equivalents[1:]
            if equivalents:
                details.append(item)
                continue
            append(
                c,
                db.predictions,
                id=pid,
                event=g.id,
                model=mid,
                tip=stamp(g.start),
                cutoff=stamp(cutoff),
                doc=item,
            )
        details.append(item)
    performance = PerformanceMonitor().evaluate(c, ctx, config)
    append(
        c,
        db.experiments,
        id=digest([mid, performance, ctx.refs]),
        cutoff=stamp(cutoff),
        doc={"model": mid, "refs": ctx.refs, **performance},
    )
    if performance["prospective"]["drift"]["status"] == "revisar":
        append(
            c,
            db.incidents,
            id=digest(performance["prospective"]),
            at=stamp(cutoff),
            step="drift",
            reason="Brier aumenta más de 0,05",
            proposal="Revisar el cambio antes de promover modelos",
        )
    sources = [
        dict(r)
        for r in c.execute(
            sa.select(db.sources, receipts.c.received)
            .join(receipts, receipts.c.source == db.sources.c.id)
            .where(db.sources.c.observed <= stamp(cutoff), receipts.c.received <= stamp(cutoff))
            .order_by(db.sources.c.observed)
        ).mappings()
    ]
    report = {
        "run": run_id,
        "model": model,
        "model_id": mid,
        "cutoff": stamp(cutoff),
        "games": [g.model_dump(mode="json") for g in ctx.games],
        "sources": sources,
        "games_sources": ctx.refs,
        "details": details,
        "checks": checks,
        "performance": performance,
        "advanced": advanced(ctx.boxes),
        "price_history": [p.model_dump(mode="json") for p in ctx.quotes],
        "box_count": len(ctx.boxes),
        "player_lines": sum(len(v) for v in ctx.boxes.values()),
        "incidents": [
            dict(r)
            for r in c.execute(
                sa.select(db.incidents)
                .where(db.incidents.c.at <= stamp(cutoff))
                .order_by(db.incidents.c.at.desc())
                .limit(25)
            ).mappings()
        ],
    }
    append(
        c, db.audits, id=run_id, at=stamp(cutoff), doc={"checks": checks, "sources": len(sources)}
    )
    append(c, db.reports, id=run_id, run_id=run_id, cutoff=stamp(cutoff), doc=report)
    return report


class Supervisor:
    def run(
        self,
        *,
        days=(),
        events=(),
        prices: Path | None = None,
        records: Path | None = None,
        slot=None,
        summaries=False,
    ):
        eng = engine()
        with exclusive(eng):
            migrate(eng)
            config = settings()
            started = now()
            rid = digest(slot) if slot else uuid4().hex
            with eng.begin() as c:
                previous = c.execute(sa.select(db.runs).filter_by(id=rid)).mappings().first()
                if previous and previous["state"] == "done":
                    return rid
                if not previous:
                    append(
                        c,
                        db.runs,
                        id=rid,
                        state="running",
                        started=stamp(started),
                        doc={"config": config.model_dump(), "slot": slot},
                    )
            step = "acquisition"
            try:
                count = DataCollector(eng).collect(days, events, prices, records, summaries)
                step = "research"
                with eng.begin() as c:
                    report = c.scalar(sa.select(db.reports.c.doc).filter_by(id=rid))
                    if not report:
                        report = analyze(c, rid, config, now())
                step = "export"
                export(report, home() / "reports" / rid)
                with eng.begin() as c:
                    c.execute(
                        db.runs.update()
                        .filter_by(id=rid)
                        .values(
                            state="done",
                            doc={
                                "added": count,
                                "slot": slot,
                                "finished": stamp(now()),
                                "config": config.model_dump(),
                            },
                        )
                    )
                return rid
            except Exception as e:
                with eng.begin() as c:
                    c.execute(db.runs.update().filter_by(id=rid).values(state="failed"))
                    MaintenanceAgent().incident(c, step, e)
                raise
            finally:
                eng.dispose()
