"""Die Messreihen über die 30 Hallen (rechnet `tools/wln_erzeugen.py`, Ergebnis in `wln_daten.json`; die Tests rechnen Stichproben davon neu).

Jede Funktion nimmt die Liste der Hallen, damit ein Test dieselbe Rechnung für wenige Hallen wiederholen kann."""

import numpy as np

import wln_constants as C
import wln_lernen as L
import wln_welten as W

SCHWELLEN = (0.90, 0.95, 0.99)
ALPHA_EPS = ((0.1, 0.1), (1.0, 0.1), (0.5, 0.02), (0.5, 0.3))       # Abweichungen von der Voreinstellung 0,5 / 0,1
ANFANGSWERTE = (10.0, -5.0, -20.0, -100.0)                          # Anfangswert der Tabelle von „neu“ statt 0
ALLE = tuple(range(C.HALLEN_MAX + 1))


def schluessel_alpha_eps(alpha, eps):
    return f"alpha={alpha:g}|eps={eps:g}"


def schluessel_q0(q0):
    return f"q0={q0:g}"


def schritte(neu_w, lauf, q0=None, alpha=L.ALPHA, eps=L.EPS, ab=C.STOP_AB, schwelle=L.SCHWELLE, schwellen=(L.SCHWELLE,)):
    """Ein Lauf in der neuen Halle: Schrittzahl je Schwelle (nie erreicht: Budget + 1)."""
    e = L.lerne_schritte(neu_w, C.BUDGET, lauf=lauf, alpha=alpha, eps=eps, q0=q0, stop=(schwelle, ab))
    return [L.schritte_bis(e["punkte"], e["guete"], s) for s in schwellen]


def gruppe(neu_w, h, n=C.LAEUFE, gruppe_nr=0, **kw):
    """n Läufe (Lauf-Seeds 1000 * gruppe_nr + n * h + r); je Lauf eine Zahl (bei mehreren Schwellen eine Liste)."""
    aus = [schritte(neu_w, 1000 * gruppe_nr + n * h + r, **kw) for r in range(n)]
    return [x[0] for x in aus] if len(kw.get("schwellen", (0,))) == 1 else aus


def haupt(hallen=ALLE):
    """Je Änderung und Halle: 9 Läufe „neu“ und 9 mit der alten Tabelle (Schritte bis 90, 95 und 99 %), „nichts tun“, Lage der Änderung."""
    aus = {art: {k: [] for k in ("neu", "alt", "nichts", "ziel_alt_schritte", "ziel_start_schritte", "auf_dem_weg")} for art in C.AENDERUNGEN}
    for h in hallen:
        w = W.halle(h)
        q = W.alte_tabelle(w)
        e_ziel, e_start = W.abstand_zu(w, w.ziel), W.abstand_zu(w, w.start)
        for art in C.AENDERUNGEN:
            neu_w = W.aendern(w, art)
            z = aus[art]
            z["nichts"].append(W.guete_alte_regel(neu_w, q))
            if art == "regal":
                z["auf_dem_weg"].append(bool(W.regal_auf_dem_weg(w, neu_w, q)))
            else:
                z["ziel_alt_schritte"].append(int(e_ziel[neu_w.ziel]))
                z["ziel_start_schritte"].append(int(e_start[neu_w.ziel]))
            kw = dict(ab=10000, schwelle=0.99, schwellen=SCHWELLEN)
            z["neu"].append(gruppe(neu_w, h, **kw))
            z["alt"].append(gruppe(neu_w, h, q0=q, **kw))
    return aus


def achsen(hallen=ALLE, n=3, teile=None):
    """Andere Werte für α und ε, anderer Anfangswert für „neu“, zweite Ziehung des neuen Ziels; 3 Läufe je Halle, Schritte bis 95 %."""
    aus = {art: {} for art in C.AENDERUNGEN}
    for art in C.AENDERUNGEN:
        namen = [schluessel_q0(q) for q in ANFANGSWERTE]
        if art != "regal":
            namen = [schluessel_alpha_eps(a, e) for a, e in ALPHA_EPS] + ["voreinstellung"] + namen + ["ziehung2"]
        else:
            namen = ["voreinstellung"] + namen
        for name in namen:
            if teile is not None and name not in teile:
                continue
            eintrag = {"neu": [], "alt": []}
            for h in hallen:
                w = W.halle(h)
                q = W.alte_tabelle(w)
                neu_w = W.aendern(w, art, seed=2 if name == "ziehung2" else 1)
                kw = {}
                if name.startswith("alpha"):
                    a, e = name.split("|")
                    kw = dict(alpha=float(a.split("=")[1]), eps=float(e.split("=")[1]))
                if name.startswith("q0"):
                    eintrag["neu"].append(gruppe(neu_w, h, n, q0=np.full((L.NZ, 4), float(name.split("=")[1]))))
                else:
                    eintrag["neu"].append(gruppe(neu_w, h, n, **kw))
                    eintrag["alt"].append(gruppe(neu_w, h, n, q0=q, **kw))
            aus[art][name] = eintrag
    return aus


def startfern(hallen=ALLE):
    """Kontrolle zum weiten Ziel: neues Ziel weit vom alten UND mindestens 12 Schritte vom Start (nur Hallen, in denen es eines gibt)."""
    aus = {"halle": [], "neu": [], "alt": [], "ziel_start_schritte": [], "ziel_alt_schritte": []}
    for h in hallen:
        w = W.halle(h)
        try:
            neu_w = W.ziel_startfern(w)
        except ValueError:
            continue
        q = W.alte_tabelle(w)
        aus["halle"].append(h)
        aus["ziel_start_schritte"].append(int(W.abstand_zu(w, w.start)[neu_w.ziel]))
        aus["ziel_alt_schritte"].append(int(W.abstand_zu(w, w.ziel)[neu_w.ziel]))
        aus["neu"].append(gruppe(neu_w, h))
        aus["alt"].append(gruppe(neu_w, h, q0=q))
    return aus


def quellen(hallen=ALLE, seeds=C.QUELLEN_SEEDS):
    """Neues Regal: Güte der alten Regel bei fünf verschiedenen Lernläufen der alten Tabelle."""
    aus = {}
    for seed in seeds:
        aus[str(seed)] = [W.guete_alte_regel(W.aendern(w, "regal"), W.alte_tabelle(w, seed)) for w in (W.halle(h) for h in hallen)]
    return aus


def preset_pruefung(namen=None):
    """Jedes Preset in 5 weiteren, unabhängigen Gruppen von je 9 Läufen: Urteil je Gruppe."""
    aus = {}
    for name, preset in C.PRESETS.items():
        if namen is not None and name not in namen:
            continue
        h, art = preset["halle"], preset["aenderung"]
        w = W.halle(h)
        q = W.alte_tabelle(w)
        neu_w = W.aendern(w, art)
        urteile = []
        for j in range(1, C.PRUEFGRUPPEN + 1):
            neu = gruppe(neu_w, h, gruppe_nr=j, ab=0)
            alt = gruppe(neu_w, h, gruppe_nr=j, q0=q, ab=0)
            urteile.append(L.urteil(alt, neu, C.KLAR))
        aus[name] = {"urteile": urteile, "nichts": W.guete_alte_regel(neu_w, q)}
    return aus


ABSCHNITTE = {"haupt": haupt, "achsen": achsen, "startfern": startfern, "quellen": quellen, "presets": preset_pruefung}
