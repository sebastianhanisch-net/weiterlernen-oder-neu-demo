"""Die beiden Bilder: die Halle mit Änderung und Weg der alten Regel, und die Güte über die Schritte. Alle Achsen sind fest (fixedrange)."""

import plotly.graph_objects as go

import wln_constants as C
from wln_grid import hallenbild
from wln_lernen import SCHWELLE
from wln_welten import neue_regalzellen


def figur_halle(a):
    """Alte Halle mit dem Weg der alten Regel; neues Ziel (grün) und altes Ziel (grau) bzw. das neue Regal (gelb)."""
    w, n = a.alt_w, a.neu_w
    regale = [(int(r), int(c)) for r, c in zip(*w.wand.nonzero())]
    start, alt_ziel, neu_ziel = w.zellen[w.start], w.zellen[w.ziel], n.zellen[n.ziel]
    if a.settings.aenderung == "regal":
        ziele, marken = [(alt_ziel, "Ziel")], neue_regalzellen(w, n)
        texte = {z: "neu" for z in marken}
    else:
        ziele, marken, texte = [(neu_ziel, "neu"), (alt_ziel, "alt")], (), None
    fig = hallenbild(w.zeilen, w.spalten, regale=regale, start=start, ziele=ziele, marken=marken, wege=[(a.weg, C.FARBE_WEG, "Weg der alten Regel")],
                     texte=texte, hoehe_px=360)
    return fig


def figur_guete(a):
    """Güte (Median über 9 Läufe) über die Schritte; waagerecht „nichts tun“, gestrichelt die 95-%-Linie."""
    x = a.punkte
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=[100 * g for g in a.kurve_neu], name="neu (ohne alte Tabelle)", line=dict(color=C.FARBE_NEU, width=3),
                             hovertemplate="%{x} Schritte: %{y:.0f} %<extra>neu</extra>"))
    fig.add_trace(go.Scatter(x=x, y=[100 * g for g in a.kurve_alt], name="mit alter Tabelle", line=dict(color=C.FARBE_ALT, width=3),
                             hovertemplate="%{x} Schritte: %{y:.0f} %<extra>alte Tabelle</extra>"))
    fig.add_trace(go.Scatter(x=[x[0], x[-1]], y=[100 * a.nichts] * 2, name="nichts tun (alte Regel)", mode="lines",
                             line=dict(color=C.FARBE_NICHTS, width=2, dash="dot"), hovertemplate="nichts tun: %{y:.0f} %<extra></extra>"))
    fig.add_hline(y=100 * SCHWELLE, line=dict(color="#111111", width=1, dash="dash"), annotation_text="95 %", annotation_position="bottom right")
    fig.update_xaxes(title_text="Schritte in der neuen Halle", fixedrange=True)
    fig.update_yaxes(title_text="Güte in %", range=[-2, 105], fixedrange=True)
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.25), plot_bgcolor="rgba(0,0,0,0)")
    return fig
