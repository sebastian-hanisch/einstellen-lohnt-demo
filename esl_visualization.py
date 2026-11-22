"""Plotly-Abbildungen (alle Achsen gesperrt, damit Touch-Scrollen nicht am Diagramm hängen bleibt)."""

import math

import plotly.graph_objects as go

import esl_constants as C


def _fest(fig, hoehe=380, legende=True):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=40, b=10), showlegend=legende,
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0))
    return fig


def zahl(x: float, stellen: int = 2) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.{stellen}f}".replace(".", ",")


def _t0f_text(t: float) -> str:
    return f"{t:.3g}".replace(".", ",")


def build_waermebild(land: dict, raster: str, marken: dict) -> go.Figure:
    """Wärmebild der mittleren Testlücke über (Starttemperatur, Gesamtabkühlung). `marken`: {Name: (t0f, c)} werden als Rahmen eingezeichnet.

    Die Farbskala endet 2,5 Punkte über der besten Zelle; alles darüber ist gleich dunkel (sonst verschluckt die heiße Ecke das Band)."""
    zellen, mittel = land["zellen"], land["mittel"]
    ts = sorted({t for t, _ in zellen})
    cs = sorted({c for _, c in zellen})
    z = [[None] * len(cs) for _ in ts]
    for (t, c), wert in zip(zellen, mittel):
        z[ts.index(t)][cs.index(c)] = float(wert)
    xs = [zahl(c, 1 if raster == "fein" else 0) for c in cs]
    ys = [_t0f_text(t) for t in ts]
    deckel = land["beste_luecke"] + 2.5
    fig = go.Figure(go.Heatmap(
        z=z, x=xs, y=ys, zmin=land["beste_luecke"], zmax=deckel, colorscale="YlOrBr",
        colorbar=dict(title=dict(text="Testlücke in %", side="top"), nticks=4),
        hovertemplate="Starttemperatur %{y} Skalen<br>Abkühlung %{x} Zehnerpotenzen<br>mittlere Testlücke %{z:.2f} %<extra></extra>",
    ))
    if raster == "grob":
        for i, t in enumerate(ts):
            for j, c in enumerate(cs):
                fig.add_annotation(x=xs[j], y=ys[i], text=zahl(z[i][j]), showarrow=False, font=dict(size=12, color="#111" if z[i][j] < deckel - 0.6 else "#fff"))
    farben = {"Standard": C.COLOR_STANDARD, "Pilot-Wert": C.COLOR_PILOT, "beste Zelle": C.COLOR_BESTE, "Ihre Wahl": C.COLOR_WAHL}
    for name, (t, c) in marken.items():
        if t in ts and c in cs:
            i, j = ts.index(t), cs.index(c)
            fig.add_shape(type="rect", x0=j - 0.47, x1=j + 0.47, y0=i - 0.47, y1=i + 0.47, line=dict(color=farben.get(name, "#000"), width=3))
            fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", marker=dict(symbol="square-open", size=12, color=farben.get(name, "#000"), line=dict(width=3)), name=name))
    fig.update_xaxes(title="Gesamtabkühlung c (Zehnerpotenzen)", type="category")
    fig.update_yaxes(title="Starttemperatur t0f (in Skalen s)", type="category")
    return _fest(fig, 470 if raster == "fein" else 430)


def build_lauf(spur: list, referenz: float) -> go.Figure:
    """Ein Annealing-Lauf: Lücke der aktuellen und der besten gesehenen Tour über die Auswertungen."""
    xs = list(range(1, len(spur) + 1))
    aktuell = [(a - referenz) / referenz * 100 for a, _ in spur]
    beste = [(b - referenz) / referenz * 100 for _, b in spur]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=aktuell, mode="lines", line=dict(color=C.COLOR_GRAU, width=1), name="aktuelle Tour"))
    fig.add_trace(go.Scatter(x=xs, y=beste, mode="lines", line=dict(color=C.COLOR_WAHL, width=2.5), name="beste gesehene Tour"))
    fig.update_xaxes(title="Auswertungen", range=[0, len(spur)])
    fig.update_yaxes(title="Lücke zur besten bekannten Tour in %", range=[-2, max(60.0, min(max(aktuell[len(aktuell) // 10:], default=60.0) * 1.1, 400.0))])
    return _fest(fig, 360)


def build_tour(punkte, tour, farbe=C.COLOR_WAHL) -> go.Figure:
    """Die Tour als Karte (gleicher Maßstab auf beiden Achsen; Rand über zwei unsichtbare Marker)."""
    xs = [punkte[i][0] for i in tour] + [punkte[tour[0]][0]]
    ys = [punkte[i][1] for i in tour] + [punkte[tour[0]][1]]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[-300, 10300], y=[-300, 10300], mode="markers", marker=dict(opacity=0), hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines+markers", line=dict(color=farbe, width=2), marker=dict(size=7, color="#333"), hoverinfo="skip", showlegend=False))
    fig.update_xaxes(visible=False, autorange=True)
    fig.update_yaxes(visible=False, autorange=True, scaleanchor="x", scaleratio=1)
    return _fest(fig, 360, legende=False)


def build_strategien(zeilen: list, standard: float) -> go.Figure:
    """Je Strategie: Mittel der Testlücke mit ± Standardabweichung über die Wiederholungen und das 90. Perzentil; Linie = Standardeinstellung."""
    fig = go.Figure()
    for z in zeilen:
        fig.add_trace(go.Scatter(
            x=[z["text"]], y=[z["mittel"]], error_y=dict(type="data", array=[z["sd"]], visible=True), mode="markers",
            marker=dict(size=13, color=C.STRATEGIE_FARBE.get(z["name"], "#444")), name=z["text"], showlegend=False,
            hovertemplate="%{x}<br>Mittel %{y:.2f} %<extra></extra>",
        ))
    fig.add_trace(go.Scatter(x=[z["text"] for z in zeilen], y=[z["p90"] for z in zeilen], mode="markers", marker=dict(symbol="line-ew-open", size=22, color="#333", line=dict(width=2)),
                             name="90. Perzentil"))
    fig.add_trace(go.Scatter(x=[zeilen[0]["text"], zeilen[-1]["text"]], y=[standard, standard], mode="lines", line=dict(color=C.COLOR_STANDARD, dash="dash"), name="Standardeinstellung (Mittel)"))
    fig.update_yaxes(title="Testlücke in % (Mittel ± Standardabweichung)")
    return _fest(fig, 380)


def build_instanzzahl(reihen: dict, richtwert_text: str) -> go.Figure:
    """Testlücke gegen die Zahl der Konfigurationsinstanzen; `reihen`: {Beschriftung: (Name, [(m, Mittel)])}."""
    fig = go.Figure()
    for text, (name, punkte, gestrichelt) in reihen.items():
        fig.add_trace(go.Scatter(x=[str(m) for m, _ in punkte], y=[v for _, v in punkte], mode="lines+markers", name=text,
                                 line=dict(color=C.STRATEGIE_FARBE.get(name, "#444"), dash="dash" if gestrichelt else "solid")))
    fig.update_xaxes(title=f"Konfigurationsinstanzen m ({richtwert_text})", type="category")
    fig.update_yaxes(title="mittlere Testlücke in %")
    return _fest(fig, 360)


def build_spielmodell(zeilen: list, aktiv: tuple) -> go.Figure:
    """Spielmodell: wahrer Wert des Gewählten und Auswahlwert je Teilung des Budgets."""
    xs = [f"{z['K']} × {z['r']}" for z in zeilen]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=xs, y=[float(z["auswahl"]) for z in zeilen], name="Auswahlwert (so sieht es aus)", marker_color=C.COLOR_GRAU))
    fig.add_trace(go.Bar(x=xs, y=[float(z["wahr"]) for z in zeilen], name="wahrer Wert des Gewählten", marker_color=[C.COLOR_WAHL if (z["K"], z["r"]) == aktiv else C.COLOR_PILOT for z in zeilen]))
    fig.update_layout(barmode="group")
    fig.update_xaxes(title="Kandidaten × Läufe je Kandidat (Budget 12)", type="category")
    fig.update_yaxes(title="Lücke im Spielmodell", range=[2, 5])
    return _fest(fig, 340)


def build_rauschen(zeilen: list) -> go.Figure:
    """Auswahllücke und Testlücke je Variante (Siegerfluch = Abstand)."""
    xs = [z["text"] for z in zeilen]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=xs, y=[z["auswahl"] for z in zeilen], name="Auswahllücke (auf den Konfigurationsinstanzen)", marker_color=C.COLOR_GRAU))
    fig.add_trace(go.Bar(x=xs, y=[z["mittel"] for z in zeilen], name="Testlücke (frische Läufe)", marker_color=C.COLOR_WAHL))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title="mittlere Lücke in %")
    return _fest(fig, 340)


def log10_text(t: float) -> str:
    return zahl(math.log10(t), 2)
