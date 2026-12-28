"""Weiterlernen oder neu anfangen? – interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein Lagerroboter hat in einer 10-mal-10-Halle gelernt, zum Ziel zu fahren. Dann ändert sich etwas (Ziel versetzt oder Regal dazu). Verglichen wird: weiterlernen mit der alten
Q-Tabelle gegen neu anfangen. Jede Ansicht rechnet 9 Läufe je Verfahren live; die Zahlen über 30 Hallen liegen in `wln_daten.json` (Neuberechnung: `tools/wln_erzeugen.py`).

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")       # ein BLAS-Thread vor dem ersten numpy-Import: gleiche Rundung auf jedem Rechner
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import wln_constants as C
import wln_evaluation as ev
from wln_layout import dunkles_design, kopf_css
from wln_pdf_export import bericht
from wln_presets import (
    andere_halle,
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    sidebar_presets,
    sync_query_params,
)
from wln_visualization import figur_guete, figur_halle

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Weiterlernen oder neu anfangen? – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False, max_entries=64)
def _analyse(aenderung, halle):
    return ev.analyse(ev.Settings(aenderung, halle))


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in wln_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🔁 Weiterlernen oder neu anfangen?")

st.markdown(
    """
Ein Lagerroboter hat gelernt, in seiner Halle zum Ziel zu fahren. Dann **ändert sich etwas**: Das Ziel rückt woandershin, oder ein Regal kommt dazu. Soll er seine alte **Q-Tabelle** (je Feld und Richtung
ein gelernter Wert) **mitnehmen** oder **neu anfangen**? Und muss er überhaupt umlernen?

Weiter unten: **Wo die Annahmen enden** und die **Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert Weiterlernen oder neu anfangen?", expanded=True):
    st.markdown(
        """
1. **Halle:** 10 × 10 Felder, etwa 22 % Regale. Der Roboter startet unten links, fährt in vier Richtungen und **rutscht** in 10 % der Schritte zur Seite (5 % je Seite). Der Roboter fährt nie gegen ein Regal,
das er neben sich sieht; rutschen kann er trotzdem dagegen.
2. **Lernen:** **Q-Learning** merkt sich je Feld und Richtung eine Zahl, wie gut es von dort weitergeht (−1 Punkt je Schritt, +10 am Ziel). Die **Regel** ist: im Feld die Richtung mit der größten Zahl nehmen.
Beim Lernen probiert er in 10 % der Schritte eine zufällige Richtung aus.
3. **Die Änderung:** In der alten Halle hat er 40 000 Schritte gelernt. Danach gibt es drei Möglichkeiten: **nichts tun** (ohne Umlernen mit der alten Tabelle weiterfahren; führt
ihre Richtung gegen das neue Regal, nimmt sie die nächstbeste erlaubte), **neu** anfangen (Tabelle aus Nullen) oder mit der **alten Tabelle** weiterlernen.
4. **Güte:** Welchen Teil des bestmöglichen Werts am Ziel die Regel vom Start aus erreicht (10 Punkte am Ziel, je Schritt 1 % weniger), exakt ausgerechnet. **95 %** heißt ungefähr: höchstens 5 Schritte Umweg.
Gezählt wird bis zum ersten Prüfpunkt (alle 100 bis 1 000 Schritte), an dem die Regel das schafft.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    aenderung = st.radio("Änderung", C.AENDERUNGEN, key="aenderung_wahl", format_func=C.AENDERUNG_NAMEN.get,
                         help="Ein paar Felder weiter: neues Ziel 1 bis 4 Schritte vom alten. Weit weg: in der vom alten Ziel weiter entfernten Hälfte der Halle. "
                              "Neues Regal: ein Regal auf einem kürzesten Weg.")
    halle = st.slider("Halle (Zufalls-Seed)", *bounds("halle_slider"), key="halle_slider", help="Legt Regale, neues Ziel und alle Zufallswerte fest.")
    st.button("🎲 Andere Halle", width="stretch", on_click=andere_halle)

sync_query_params({"aenderung_wahl": aenderung, "halle_slider": int(halle)})

with st.spinner("18 Lernläufe werden gerechnet …"):
    a = _analyse(aenderung, int(halle))
daten = ev.daten()

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
st.markdown(f"**Schritte in der neuen Halle bis 95 % Güte** (Median aus {C.LAEUFE} Läufen)")
m1, m2 = st.columns(2)
m1.metric("Neu anfangen", ev.schritte_text(a.s_neu))
m2.metric("Mit alter Tabelle", ev.schritte_text(a.s_alt))

links, rechts = st.columns(2)
with links:
    st.plotly_chart(figur_halle(a), width="stretch", key="bild_halle")
    if aenderung == "regal":
        st.caption("Gelb „neu“: das neue Regal. Die Linie ist der Weg der alten Regel in der alten Halle, ohne Rutschen gezeichnet.")
    else:
        st.caption("Grün „neu“: das neue Ziel, grau „alt“: das alte. Die Linie ist der Weg der alten Regel zum alten Ziel, ohne Rutschen gezeichnet.")
with rechts:
    st.plotly_chart(figur_guete(a), width="stretch", key="bild_guete")
    st.caption(
        f"Güte (Anteil am bestmöglichen Wert; 95 % heißt höchstens etwa 5 Schritte Umweg) während des Lernens in der neuen Halle (Median aus {C.LAEUFE} Läufen; ein Lauf, der schon fertig ist, zählt mit seinem letzten Wert). "
        f"**Nichts tun:** Die alte Regel hat hier eine Güte von {ev.prozent_guete(a.nichts)}."
    )

kern_art, kern_text = ev.verdict_aenderung(aenderung, a.nichts, a.s_neu, a.s_alt, a.urteil, a.auf_dem_weg)
hallen_text = ev.satz_hallen(daten, aenderung)

# Der PDF-Bericht wird erst auf Klick erzeugt.
stand = (aenderung, int(halle))
if st.button("📄 PDF erstellen", key="pdf_knopf"):
    zeilen_pdf = [("Änderung", C.AENDERUNG_NAMEN[aenderung]), ("Halle (Zufalls-Seed)", str(int(halle))),
                  ("Schritte bis 95 %, neu (Median)", ev.schritte_text(a.s_neu)), ("Schritte bis 95 %, mit alter Tabelle (Median)", ev.schritte_text(a.s_alt)),
                  ("Güte ohne Umlernen", ev.prozent_guete(a.nichts))]
    st.session_state["pdf"] = (bericht("Weiterlernen oder neu anfangen?", zeilen_pdf, [kern_text, hallen_text]), stand)
if st.session_state.get("pdf", (None, None))[1] == stand:
    st.download_button("📥 PDF herunterladen", st.session_state["pdf"][0], file_name="weiterlernen-oder-neu.pdf", mime="application/pdf", key="pdf_laden")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Lohnt es sich, die alte Tabelle mitzunehmen?")
getattr(st, kern_art)(kern_text)
st.markdown(hallen_text)
if aenderung == "weit":
    st.markdown(ev.satz_weit(daten))
st.caption(
    "**Die Schritte in der alten Halle zählen nicht mit.** Die alte Tabelle ist nicht geschenkt, sie ist nur schon da. "
    f"„Klar schneller“ heißt: in mindestens {C.KLAR} der {C.LAEUFE} Läufe mit gleichem Zufalls-Seed. "
    f"{ev.satz_schwellen(daten, aenderung)} {ev.satz_achsen(daten, aenderung)}"
)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was das bedeutet | Wer setzt an |
|---|---|---|
| **Die Änderung ist bekannt** | Das Umlernen beginnt sofort nach der Änderung. Wie man sie bemerkt, kommt nicht vor. | - |
| **Eine Änderung** | Gemessen ist genau ein Wechsel. Was bei vielen Änderungen hintereinander passiert, sagt die Demo nicht. | [POET](https://sebastianhanisch-poet-demo.streamlit.app/): Umgebungen und Agenten gemeinsam entwickeln |
| **Mitgenommen werden Werte** | Man kann stattdessen Beispiele eines guten Fahrers mitnehmen. | [Verhaltensklonen](https://sebastianhanisch-verhaltensklonen-demo.streamlit.app/), [DAgger](https://sebastianhanisch-dagger-demo.streamlit.app/) |
| **Die alte Tabelle ist ein Anfangswert** | Wie stark ein Anfangswert das Lernen lenkt, zeigen eigene Stücke. Ein Tipp als Zusatzbelohnung (Shaping) ist nicht dasselbe wie eine volle Tabelle (siehe unten). | [Shaping als Anfangswert](https://sebastianhanisch-shaping-anfangswert-demo.streamlit.app/), [Zähler oder Optimismus](https://sebastianhanisch-zaehler-oder-optimismus-demo.streamlit.app/) |
| **Kleine Halle** | 10 × 10 Felder, Rutschen mit p = 0,1, Schrittweite α = 0,5. Für andere Größen und andere Störungen ist nichts gemessen. | - |

Dieselbe Frage beim linearen Optimieren, wo man nach einer Änderung von der alten Lösung aus weiterrechnet: [Dualer Simplex und Neuoptimierung](https://sebastianhanisch-dualer-simplex-demo.streamlit.app/).
"""
)

st.markdown("---")

# --- Mathematik -----------------------------------------------------------------------------------------------------------------------------

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist eine Halle als Raster mit Start, Ziel und Rutschen. Gesucht ist eine Regel (je Feld eine Richtung), die vom Start möglichst schnell zum Ziel führt. Der Lerner kennt die Halle nicht, er sieht nur Feld, Richtung,
Punkte und Folgefeld.

| Symbol | Bedeutung |
|---|---|
| $s$, $a$ | Feld, Richtung (nur erlaubte: nicht gegen Wand oder Regal) |
| $Q(s,a)$ | gelernter Wert der Richtung $a$ im Feld $s$ |
| $r$ | Punkte des Schritts: $-1$, am Ziel $-1+10$ |
| $\alpha = 0{,}5$ | Schrittweite |
| $\varepsilon = 0{,}1$ | Anteil zufälliger Schritte beim Lernen |
| $\gamma = 0{,}99$ | Abzinsung je Schritt |
| $p = 0{,}1$ | Wahrscheinlichkeit zu rutschen |

**Lernschritt** (Q-Learning): $\;Q(s,a) \leftarrow Q(s,a) + \alpha\,\big(r + \gamma \max_{a'} Q(s',a') - Q(s,a)\big)$. Am Ziel entfällt der Folgeterm. Eine Fahrt endet am Ziel oder nach 80 Schritten.

**Güte.** Für die Regel $\pi$ (größter Wert je Feld) wird ihr Wert unter einer Messbelohnung ausgerechnet (nur $+10$ am Ziel): $V^{\pi} = (I - \gamma P_{\pi})^{-1} r_{\pi}$. Die Güte ist $V^{\pi}(\text{Start}) / V^{*}(\text{Start})$, mit $V^{*}$ für die bestmögliche Regel.

**Alte Tabelle.** Beim Weiterlernen startet $Q$ mit den Werten aus der alten Halle. Nach Wiewiora (2003, Satz 1 und 2) verhält sich ein Anfangswert, der nur vom Feld abhängt, wie eine potenzialbasierte Zusatzbelohnung (Shaping), bei
gleicher Folge von Erfahrungen. Die alte Tabelle hängt auch von der Richtung ab; dass ein Warmstart mit ihr deshalb kein Shaping mit einem Potenzial über Feldern ist, ist **unsere Folgerung** daraus, nicht sein Satz.

**Einordnung.** Taylor und Stone (2009, Abschnitt 2) unterscheiden, ob die Zeit in der alten Aufgabe mitgezählt wird (hier nicht). Dass Mitnehmen auch bremsen kann, heißt dort „negative transfer“ (Abschnitt 9.2); wann er auftritt, ließ sich 2009 für
beliebige Aufgabenpaare nicht vorhersagen. Sutton und Barto (2018, Abschnitt 2.6): Bei fester Schrittweite wird der Einfluss eines Anfangswerts kleiner, verschwindet aber nie ganz.

**Literatur.** M. E. Taylor, P. Stone: *Transfer Learning for Reinforcement Learning Domains: A Survey*, Journal of Machine Learning Research 10, 2009.
E. Wiewiora: *Potential-Based Shaping and Q-Value Initialization are Equivalent*, Journal of Artificial Intelligence Research 19, 2003.
R. S. Sutton, A. G. Barto: *Reinforcement Learning: An Introduction*, 2. Auflage, MIT Press 2018.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
