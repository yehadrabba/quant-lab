import argparse
import os
from datetime import date, datetime, timedelta
from pathlib import Path

from quantlab.agents import Supervisor
from quantlab.config import LOCAL, SPORT_DAY, home, now, settings
from quantlab.persistence.store import engine, exclusive, migrate, snapshot


def schedule(t, config):
    local = t.astimezone(LOCAL)
    current = local.strftime("%H:%M")
    for task, clock in sorted(config.steps.items(), key=lambda x: x[1]):
        if task == "weekly" and local.weekday() != 6:
            continue
        if current >= clock:
            yield task, f"{local.date()}-{task}"


def live_windows(games, t):
    # Una revisión por ventana aunque el runner despierte más de una vez.
    for g in games:
        if g.state not in ("pre", "live"):
            continue
        gap = (g.start - t).total_seconds() / 60
        if 0 < gap <= 60:
            yield g, "before"
        if -360 <= gap <= -120:
            yield g, "after-" + str(int(-gap // 60))


def due_checks(t):
    eng = engine()
    with exclusive(eng):
        migrate(eng)
        with eng.connect() as c:
            games, _ = snapshot(c, t)
    eng.dispose()
    groups = {}
    for g, check in live_windows(games, t):
        day = g.start.astimezone(SPORT_DAY).date()
        slot = f"{day}-{check}-{g.start.isoformat()}"
        groups.setdefault((slot, day), []).append(g.id)
    return groups


def main():
    parser = argparse.ArgumentParser(description="Quant Lab · investigación NBA")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    review_cmd = sub.add_parser("review")
    review_cmd.add_argument("--date", type=date.fromisoformat, required=True)
    review_cmd.add_argument("--as-of", type=datetime.fromisoformat, required=True)
    review_cmd.add_argument("--calendar", type=Path)
    review_cmd.add_argument("--calendar-observed", type=datetime.fromisoformat)
    run = sub.add_parser("run")
    run.add_argument("--records", type=Path)
    run.add_argument("--prices", type=Path)
    sync = sub.add_parser("sync")
    sync.add_argument("--date", type=date.fromisoformat, default=now().astimezone(SPORT_DAY).date())
    sync.add_argument("--days", type=int, choices=range(1, 32), default=1)
    sync.add_argument("--event", action="append", default=[])
    sync.add_argument("--summaries", action="store_true")
    sub.add_parser("scheduled")
    args = parser.parse_args()
    if args.command == "init":
        eng = engine()
        with exclusive(eng):
            migrate(eng)
        return
    if args.command == "review":
        from quantlab.review import review

        print(review(args.date, args.as_of, args.calendar, args.calendar_observed))
        return
    worker = Supervisor()
    if args.command == "run":
        rid = worker.run(records=args.records, prices=args.prices)
    else:
        if os.getenv("QL_ESPN_AUTHORIZED") != "1":
            parser.error("La red está deshabilitada. Se requiere permiso de uso de la fuente.")
        if args.command == "sync":
            rid = worker.run(
                days=[args.date - timedelta(days=i) for i in range(args.days)],
                events=args.event,
                summaries=args.summaries,
            )
        else:
            t = now()
            today = t.astimezone(SPORT_DAY).date()
            for task, slot in schedule(t, settings()):
                days = (
                    [today - timedelta(days=1), today]
                    if task in ("evaluate", "collect", "refresh", "model", "report")
                    else []
                )
                print(
                    task,
                    worker.run(
                        days=days, slot=slot, summaries=task in ("evaluate", "model", "report")
                    ),
                )
            for (slot, day), ids in due_checks(t).items():
                print(slot, worker.run(days=[day], events=ids, slot=slot))
            return
    print(home() / "reports" / rid / "report.md")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001 — la CLI oculta datos de errores externos
        raise SystemExit(
            f"Proceso detenido · {type(e).__name__}. Revise incidencias y configuración."
        ) from None
