"""Das Hallenbild der Linie „Umlernen“ (Plotly), in allen Demos der Linie wortgleich.

Zellen sind Paare (Zeile, Spalte), Zeile 0 oben. Alles ist optional: Regale, Start, Ziele (mit Beschriftung), Gefahrzellen, hervorgehobene Zellen, Wege,
Punkte (Größe nach Anzahl), Pfeile oder Kurztexte in Feldern."""

import plotly.graph_objects as go

FARBE_FELD = "#f4f4f5"
FARBE_REGAL = "#3f3f46"
FARBE_START = "#dbeafe"
FARBE_ZIEL = "#dcfce7"
FARBE_ALT = "#e4e4e7"
FARBE_GEFAHR = "#fecaca"
FARBE_MARKE = "#fef3c7"
PFEILE = ("↑", "→", "↓", "←")        # Aktionen Norden, Osten, Süden, Westen


def hallenbild(zeilen, spalten, regale=(), start=None, ziele=(), gefahr=(), marken=(), wege=(), punkte=None, texte=None, titel=None, hoehe_px=330):
    """regale, gefahr, marken: Zellen (r, c). ziele: Liste (Zelle, Beschriftung), das erste grün, weitere grau (zum Beispiel das alte Ziel).
    wege: Liste (Zellenfolge, Farbe, Name). punkte: {Zelle: Anzahl} (Kreise, Fläche nach Anzahl, Name „gemerkte Schritte“). texte: {Zelle: kurzer Text}."""
    regale, gefahr, marken = set(map(tuple, regale)), set(map(tuple, gefahr)), set(map(tuple, marken))
    ziel_farbe = {tuple(z): (FARBE_ZIEL if i == 0 else FARBE_ALT) for i, (z, _) in enumerate(ziele)}
    fig = go.Figure()
    formen, schrift = [], []        # gesammelt und in einem Schritt gesetzt: einzeln angehängt braucht ein Bild Sekunden
    for r in range(zeilen):
        for c in range(spalten):
            z = (r, c)
            if z in regale:
                farbe = FARBE_REGAL
            elif z in ziel_farbe:
                farbe = ziel_farbe[z]
            elif start is not None and z == tuple(start):
                farbe = FARBE_START
            elif z in gefahr:
                farbe = FARBE_GEFAHR
            elif z in marken:
                farbe = FARBE_MARKE
            else:
                farbe = FARBE_FELD
            formen.append({"type": "rect", "x0": c - 0.47, "x1": c + 0.47, "y0": r - 0.47, "y1": r + 0.47, "fillcolor": farbe, "line": {"width": 0}, "layer": "below"})
    if start is not None:
        schrift.append({"x": start[1], "y": start[0], "text": "Start", "showarrow": False, "font": {"size": 10, "color": "#1e3a8a"}})
    for zelle, name in ziele:
        schrift.append({"x": zelle[1], "y": zelle[0], "text": name, "showarrow": False, "font": {"size": 10, "color": "#14532d"}})
    if punkte:
        groesste = max(punkte.values())
        fig.add_trace(go.Scatter(x=[z[1] for z in punkte], y=[z[0] for z in punkte], mode="markers", name="gemerkte Schritte",
                                 marker={"size": [5 + 17 * (v / groesste) ** 0.5 for v in punkte.values()], "color": "#f59e0b", "opacity": 0.55},
                                 customdata=list(punkte.values()), hovertemplate="%{customdata} gemerkte Schritte<extra></extra>"))
    for i, (zellen, farbe, name) in enumerate(wege):
        versatz = (i - (len(wege) - 1) / 2) * 0.14
        fig.add_trace(go.Scatter(x=[c + versatz for _, c in zellen], y=[r + versatz for r, _ in zellen], mode="lines", name=name,
                                 line={"color": farbe, "width": 4}, hoverinfo="skip"))
    for zelle, text in (texte or {}).items():
        schrift.append({"x": zelle[1], "y": zelle[0], "text": text, "showarrow": False, "font": {"size": 18 if len(text) == 1 else 11, "color": "#18181b"}})
    if not fig.data:       # Plotly braucht eine Spur, damit die Achsen gezeichnet werden
        fig.add_trace(go.Scatter(x=[0], y=[0], mode="markers", marker={"opacity": 0}, hoverinfo="skip", showlegend=False))
    fig.update_xaxes(range=[-0.55, spalten - 0.45], visible=False, fixedrange=True, constrain="domain")
    fig.update_yaxes(range=[zeilen - 0.45, -0.55], visible=False, fixedrange=True, scaleanchor="x")
    fig.update_layout(shapes=formen, annotations=schrift, height=hoehe_px, margin={"l": 0, "r": 0, "t": 30 if titel else 4, "b": 4}, plot_bgcolor="rgba(0,0,0,0)",
                      showlegend=bool(wege), legend={"orientation": "h", "y": -0.02}, title={"text": titel, "font": {"size": 14}} if titel else None)
    return fig
