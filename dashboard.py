"""Vista local, sin mutaciones de datos ni contenido HTML procedente de proveedores."""

from datetime import datetime, timedelta

import pandas as pd
import plotly.graph_objects as go
import sqlalchemy as sa
import streamlit as st

from quantlab.config import local, now
from quantlab.features import values
from quantlab.models import MODEL, REFERENCE
from quantlab.persistence import v1 as db
from quantlab.persistence.store import engine, unique_predictions

NAVY = "#183e65"
GREEN = "#007c72"
ORANGE = "#b96118"
st.set_page_config(page_title="Quant Lab · NBA", page_icon="◩", layout="wide")
st.html("""<style>
[data-testid=stMainBlockContainer]{max-width:1500px;padding:2.1rem 3.5rem}
[data-testid=stMetric]{background:white;border:1px solid #dbe5ed;padding:.75rem 1rem;border-radius:12px}
[data-testid=stMetricValue]{font-weight:650;letter-spacing:-.04em}
[data-testid=stHeader]{background:transparent;height:2rem}
[data-testid=stTabs] button{padding:0 14px}
.kicker{font:700 12px monospace;letter-spacing:2px;color:#007c72;margin:10px 0 0}
@media(max-width:760px){[data-testid=stMainBlockContainer]{padding:2rem 1rem}}
</style><div class="kicker">QUANT LAB &nbsp; / &nbsp; NBA &nbsp; • &nbsp; INVESTIGACIÓN</div>""")


def plot(fig, key, xtitle="", ytitle="", height=270):
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin={"t": 12, "r": 12, "b": 8, "l": 8},
        font_color=NAVY,
        xaxis_title=xtitle,
        yaxis_title=ytitle,
        hovermode="x unified",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend={"orientation": "h", "y": -0.22},
    )
    fig.update_yaxes(gridcolor="#dfe8ef")
    st.plotly_chart(fig, key=key, width="stretch", theme=None, config={"displayModeBar": False})


def table(rows):
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    else:
        st.caption("Sin registros para esta selección.")


def metrics(pairs):
    for col, (title, value) in zip(st.columns(len(pairs)), pairs, strict=True):
        col.metric(title, value)


def load():
    eng = engine()
    try:
        with eng.connect() as c:
            if not sa.inspect(c).has_table("reports"):
                return None, [], [], []
            doc = c.scalar(
                sa.select(db.reports.c.doc).order_by(db.reports.c.cutoff.desc()).limit(1)
            )
            recent = (
                c.execute(
                    sa.select(db.predictions).order_by(db.predictions.c.cutoff.desc()).limit(300)
                )
                .mappings()
                .all()
            )
            predictions = [
                {
                    "Hora de corte": local(r.cutoff),
                    "Evento": r.event,
                    "Modelo": r.model[:8],
                    "Victoria local": f"{r.doc['estimate']['probability']:.0%}"
                    if r.doc["estimate"]
                    else "Sin base colectiva",
                }
                for r in reversed(list(unique_predictions(reversed(recent))))
            ]
            issues = [
                dict(r)
                for r in c.execute(
                    sa.select(db.incidents).order_by(db.incidents.c.at.desc()).limit(50)
                ).mappings()
            ]
            jobs = [
                {"Inicio": local(r.started), "Estado": r.state, "ID": r.id[:10]}
                for r in c.execute(sa.select(db.runs).order_by(db.runs.c.started.desc()).limit(20))
            ]
            return doc, predictions, issues, jobs
    finally:
        eng.dispose()


def trend(logs, key, window):
    fig = go.Figure()
    for series, color, label in logs:
        rows = series[-window:]
        fig.add_scatter(
            x=list(range(1 - len(rows), 1)),
            y=[r["scored"] for r in rows],
            name=label,
            mode="lines+markers",
            line_color=color,
            customdata=[local(r["start"])[:10] for r in rows],
            hovertemplate="%{customdata} · %{y} pts<extra>%{fullData.name}</extra>",
        )
    plot(fig, key, "Partidos hasta el último observado", "Puntos")


def show(doc, predictions, issues, jobs):
    st.title("Jornada de investigación")
    if not doc:
        st.info("Sin informe. Ejecute python -m quantlab run para generar el primer corte.")
        table(issues)
        return
    st.caption(
        f"Corte del {local(doc['cutoff'])} · Santiago de Chile    /    Modelo {MODEL}    /    Uso privado"
    )
    if now() - datetime.fromisoformat(doc["cutoff"]) > timedelta(
        minutes=doc["model"]["config"]["freshness_minutes"]
    ):
        st.warning(
            "El informe es histórico. La vigencia del calendario y de los precios requiere una nueva captura."
        )
    details = doc["details"]
    rows = [r for d in details for r in d["coverage"]]
    metrics(
        [
            ("Partidos observados", len(doc["games"])),
            ("Estimaciones prepartido", sum(bool(d["estimate"]) for d in details)),
            ("Box scores", doc["box_count"]),
            ("Precios vigentes al corte", sum(p["usable"] for d in details for p in d["prices"])),
        ]
    )
    tabs = st.tabs(["Partidos", "Cobertura", "Jugadores", "Precios", "Validación", "Operación"])
    selected = None
    if details:
        with tabs[0]:
            days = sorted({local(d["tip"])[:10] for d in details})
            left, right = st.columns([1, 3])
            day = left.selectbox("Fecha en Santiago", days)
            options = {d["event"]: d for d in details if local(d["tip"])[:10] == day}

            def label(e):
                d = options[e]
                g = d["game"]
                return f"{local(d['tip'])[11:16]}  ·  {g['away']['name']} en {g['home']['name']}"

            selected = options[right.selectbox("Partido", list(options), format_func=label)]
            g = selected["game"]
            fit = selected["estimate"]
            left, right = st.columns([1.25, 1])
            with left, st.container(border=True):
                st.badge("Observado", color="blue")
                st.subheader("Puntos por partido")
                w = (
                    st.segmented_control(
                        "Ventana",
                        [5, 10, 20],
                        default=10,
                        format_func=lambda x: f"Últimos {x}",
                        selection_mode="single",
                    )
                    or 10
                )
                trend(
                    [
                        (selected[k]["logs"], col, g[k]["name"])
                        for k, col in (("away", NAVY), ("home", GREEN))
                    ],
                    "trend",
                    w,
                )
                st.caption("La serie usa solo los finales disponibles de esta fase y temporada.")
            with right, st.container(border=True):
                st.badge("Estimación experimental", color="orange")
                st.subheader("Margen del equipo local")
                if fit:
                    lo, hi = fit["interval"]
                    st.write(
                        f"**{fit['probability']:.0%}** de victoria local · Intervalo del 90 % entre **{lo:+.0f}** y **{hi:+.0f}** puntos"
                    )
                    bars = fit["mc_histogram"]
                    x = [-107.5 + 5 * i for i, n in enumerate(bars) if n]
                    y = [n for n in bars if n]
                    fig = go.Figure(
                        go.Bar(
                            x=x,
                            y=y,
                            marker_color=[GREEN if m > 0 else NAVY for m in x],
                            width=4.5,
                        )
                    )
                    fig.add_vline(x=0, line_color=ORANGE, line_width=2)
                    plot(fig, "dist", "Margen en puntos", "Simulaciones")
                    st.caption(
                        f"Monte Carlo · {fit['mc_win']:.0%} de victorias locales. Sin calibración prospectiva."
                    )
                else:
                    st.warning(selected["reason"])
            st.subheader("Disponibilidad informada")
            if selected["injuries"]:
                table(
                    [
                        {
                            "Jugador": i["name"],
                            "Equipo": i["team"],
                            "Estado": i["status"],
                            "Publicación": local(i["published"]),
                        }
                        for i in selected["injuries"]
                    ]
                )
            else:
                st.warning("Sin parte vigente. No se puede inferir disponibilidad.")
    else:
        tabs[0].info("Sin partidos en la ventana prepartido.")
    with tabs[0], st.expander("Calendario observado"):
        table(
            [
                {
                    "Inicio": local(g["start"]),
                    "Equipo local": g["home"]["name"],
                    "Visitante": g["away"]["name"],
                    "Estado": g["state"],
                    "Evento": g["id"],
                }
                for g in doc["games"]
            ]
        )
    with tabs[1]:
        if rows:
            f = pd.DataFrame(rows)
            teams = {
                d["game"][s]["id"]: d["game"][s]["name"] for d in details for s in ("home", "away")
            }
            f["team"] = f.team.map(teams).fillna("Partido")
            f["fecha"] = f.event.map({d["event"]: local(d["tip"])[:10] for d in details})
            for col, k, name in zip(
                st.columns(5),
                ["fecha", "event", "team", "name", "family"],
                ["Fecha", "Evento", "Equipo", "Jugador o entidad", "Mercado"],
                strict=True,
            ):
                picked = col.multiselect(name, sorted(f[k].unique()))
                if picked:
                    f = f[f[k].isin(picked)]
            st.caption(
                f"{len(f)} filas · La rotación se infiere de partidos observados. Un DNP no equivale a cero puntos."
            )
            st.dataframe(
                f.rename(
                    columns={
                        "event": "Evento",
                        "team": "Equipo",
                        "player": "ID",
                        "name": "Entidad",
                        "family": "Familia",
                        "state": "Cobertura",
                        "reason": "Motivo",
                    }
                ),
                hide_index=True,
                width="stretch",
            )
        else:
            st.info("Sin cobertura prepartido.")
    with tabs[2]:
        if selected and selected["players"]:
            pool = selected["players"]
            pid = st.selectbox(
                "Jugador del partido seleccionado",
                sorted(pool),
                format_func=lambda p: pool[p]["logs"][-1]["name"],
            )
            data = pool[pid]
            metrics(
                [
                    ("Partidos con minutos", data["n"]),
                    ("Sin jugar", data["dnp"]),
                    ("FG observado", f"{data['fg']:.1%}" if data["fg"] is not None else "—"),
                ]
            )
            if "starts" in data:
                st.caption(
                    f"Titular en {data['starts']} participaciones · {data['starter_transitions']} cambios observados entre partidos jugados."
                )
                if data["usage_estimated"]["n"]:
                    st.write(f"Uso medio estimado · {data['usage_estimated']['mean']:.1f} %")
            if data["n"]:
                fam = st.selectbox(
                    "Variable", ["PTS", "PRA", "REB", "AST", "3PM", "FGA", "FTA", "PF"]
                )
                series = [values(r["stats"])[fam] for r in data["logs"] if r["played"]]
                fig = go.Figure(
                    go.Bar(x=list(range(1, len(series) + 1)), y=series, marker_color=GREEN)
                )
                for q in selected["prices"]:
                    if q["player"] == pid and q["family"] == fam and q["usable"]:
                        fig.add_hline(y=q["line"], line_color=ORANGE)
                plot(fig, "player", "Partido observado", fam)
                table([{"Ventana": k, **v} for k, v in data["series"][fam].items()])
            for result in selected["joint"].values():
                if pid in result["players"] and "shared_games" in result:
                    n = len(result["shared_games"])
                    corr = result["observed_points_correlation"]
                    label = f"{corr:.2f}" if corr is not None else "sin base suficiente"
                    st.write(f"Correlación de puntos en {n} partidos comunes · {label}")
            st.caption("Los partidos compartidos no demuestran minutos simultáneos.")
        else:
            st.info("Faltan registros individuales para el partido seleccionado.")
    with tabs[3]:
        history = doc["price_history"]
        if history:
            groups = {}
            for p in history:
                groups.setdefault(
                    " · ".join(
                        str(p[k]) for k in ("provider", "event", "team", "player", "family", "side")
                    ),
                    [],
                ).append(p)
            series = groups[st.selectbox("Serie observada", list(groups))]
            for field, title in (("decimal", "Cuota decimal"), ("line", "Línea")):
                plot(
                    go.Figure(
                        go.Scatter(
                            x=[local(p["captured"]) for p in series],
                            y=[p[field] for p in series],
                            mode="lines+markers",
                            line_color=GREEN,
                        )
                    ),
                    field,
                    "Captura",
                    title,
                )
            table(series)
        else:
            st.info("Sin precios importados. Betano Chile no está conectado.")
    with tabs[4]:
        group = st.radio(
            "Muestra",
            ["prospective", "strict", "replay"],
            horizontal=True,
            format_func=lambda x: {
                "prospective": "Originales resueltas",
                "strict": "Cortes estrictos",
                "replay": "Reconstrucción histórica",
            }[x],
        )
        m = doc["performance"][group]["metrics"]
        if group == "replay":
            st.warning(
                "Capturas posteriores a los encuentros. No acreditan rendimiento prospectivo."
            )
        if m["n"]:
            metrics(
                [
                    ("Partidos", m["n"]),
                    ("MAE del margen", f"{m['mae']:.1f}"),
                    ("Cobertura del intervalo", f"{m['interval_coverage']:.0%}"),
                ]
            )
            table(
                [
                    {"Modelo": k, "Brier": m[k]["brier"], "Log loss": m[k]["log_loss"]}
                    for k in (MODEL, REFERENCE)
                ]
            )
            fig = go.Figure()
            fig.add_scatter(
                x=[0, 1], y=[0, 1], line_dash="dot", name="Referencia ideal", line_color="#a9b6c6"
            )
            for k, color in ((MODEL, GREEN), (REFERENCE, NAVY)):
                pairs = m[k]["calibration"]
                fig.add_scatter(
                    x=[v["forecast"] for v in pairs],
                    y=[v["observed"] for v in pairs],
                    name=k,
                    line_color=color,
                )
            plot(fig, "cal", "Estimación media", "Fracción observada", 350)
        else:
            st.info("Aún no hay resultados elegibles para esta muestra.")
        st.subheader("Predicciones prepartido")
        table(predictions)
    with tabs[5]:
        st.caption(
            "La conexión a la base responde. Los horarios del planificador no certifican ejecución remota."
        )
        for title, data in (
            ("Incidencias", issues),
            ("Ejecuciones", jobs),
            ("Auditoría", doc["checks"]),
            ("Fuentes", doc["sources"]),
        ):
            st.subheader(title)
            table(data)


show(*load())
