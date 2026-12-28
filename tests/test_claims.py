"""Jede Zahl aus README und App: aus `wln_daten.json` gelesen bzw. billig neu gerechnet; Stichproben der teuren Messreihen werden neu gerechnet."""

from pathlib import Path

import numpy as np
import pytest

import wln_change as ch
import wln_constants as C
import wln_evaluation as ev
import wln_messung as M
import wln_welten as W

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
D = ev.daten()


def im_readme(*teile):
    for t in teile:
        assert t in README, t


# ---------------------------------------------------------------- Stichproben gegen die Datei

def test_hauptreihe_stichprobe():
    neu = M.haupt((8, 25))
    for art in C.AENDERUNGEN:
        for schluessel, werte in neu[art].items():
            if werte:
                datei = [D["haupt"][art][schluessel][h] for h in (8, 25)]
                if schluessel == "nichts":
                    assert werte == pytest.approx(datei, abs=1e-6)
                else:
                    assert werte == datei, (art, schluessel)


def test_achsen_stichprobe():
    neu = M.achsen((3,), teile=("alpha=1|eps=0.1", "q0=-20", "ziehung2"))
    for art in neu:
        for name, eintrag in neu[art].items():
            for verfahren, werte in eintrag.items():
                if werte:
                    assert werte == [D["achsen"][art][name][verfahren][3]], (art, name, verfahren)


def test_startfern_quellen_und_presets_stichprobe():
    s = M.startfern((0, 1, 2))
    for i, h in enumerate(s["halle"]):
        j = D["startfern"]["halle"].index(h)
        for k in ("neu", "alt", "ziel_start_schritte", "ziel_alt_schritte"):
            assert s[k][i] == D["startfern"][k][j]
    q = M.quellen((4, 16), seeds=(101, 104))
    for seed, werte in q.items():
        assert werte == pytest.approx([D["quellen"][seed][h] for h in (4, 16)], abs=1e-6)
    name = "Weit weg"
    assert M.preset_pruefung((name,))[name]["urteile"] == D["presets"][name]["urteile"]


def test_datei_deckt_alle_hallen():
    for art in C.AENDERUNGEN:
        assert all(len(v) in (0, 30) for v in D["haupt"][art].values())
        assert len(D["haupt"][art]["neu"][0]) == C.LAEUFE
    assert set(D["quellen"]) == {str(s) for s in C.QUELLEN_SEEDS}


# ---------------------------------------------------------------- Zahlen in README

def test_tabelle_im_readme():
    for art, zeile in (("regal", "Neues Regal"), ("nah", "Ziel ein paar Felder weiter"), ("weit", "Ziel weit weg")):
        z = ev.zusammen(D, art)
        b = z["braucht"]
        im_readme(f"| {zeile} | {z['reicht']} von 30 | {ev.ganz(b['neu'])} | {ev.ganz(b['alt'])} | {b['schneller']} / {b['gleich']} / {b['langsamer']} |")


def test_alle_30_hallen_und_klare_urteile():
    a = {art: ev.zusammen(D, art)["alle"] for art in C.AENDERUNGEN}
    assert (a["regal"]["neu"], a["regal"]["alt"], a["regal"]["schneller"]) == (3375, 0, 30)
    assert (a["nah"]["neu"], a["nah"]["alt"], a["nah"]["schneller"]) == (2300, 100, 30)
    assert (a["weit"]["neu"], a["weit"]["alt"], a["weit"]["schneller"], a["weit"]["gleich"], a["weit"]["langsamer"]) == (750, 2550, 4, 2, 24)
    k = ev.zusammen(D, "weit")["klar"]
    assert (k["schneller"], k["langsamer"]) == (2, 22)
    im_readme("Regal 3 375 (neu) gegen 0", "weiter 2 300 gegen 100", "weit weg 750 gegen 2 550 (schneller 4, gleich 2, langsamer 24; klar schneller 2, klar langsamer 22)")


def test_schwellen():
    for art in C.AENDERUNGEN:
        assert "dieselbe" in ev.satz_schwellen(D, art)
    assert ev.schwellen_zahlen(D, "nah")[99]["langsamer"] == 3
    im_readme("in 3 Hallen langsamer", "dieselbe")


def test_regal_weg_und_spanne():
    z = ev.zusammen(D, "regal")
    assert (z["reicht"], z["nicht_auf_dem_weg"], z["weicht_aus"], z["spanne"]) == (21, 18, 3, (16, 23))
    laenger = []
    for h in range(30):
        w = W.halle(h)
        laenger.append(len(ch.kuerzester_weg(W.aendern(w, "regal"))) - len(ch.kuerzester_weg(w)))
    assert sum(x > 0 for x in laenger) == 4 and set(laenger) == {0, 2}
    im_readme("in 18 gar nicht auf dem Weg", "in 3 führt ihr Weg dorthin","in 4 von 30 Hallen länger (um 2 Schritte)", "16 bis 23 von 30 bei 5 Lernläufen")


def test_lage_des_weiten_ziels():
    z = D["haupt"]["weit"]
    alt, start = np.array(z["ziel_alt_schritte"]), np.array(z["ziel_start_schritte"])
    assert (np.median(alt), alt.min(), alt.max(), np.median(start), int((start <= 8).sum())) == (12, 9, 18, 8, 17)
    s = ev.startfern_zahlen(D)
    assert (s["fern_hallen"], s["fern"]["neu"], s["fern"]["alt"]) == (28, 2050, 3500)
    assert round(s["fern"]["alt"] / s["fern"]["neu"], 1) == 1.7 and round(s["haupt"]["alt"] / s["haupt"]["neu"], 1) == 3.4
    assert s["fern"]["alt"] > s["fern"]["neu"]                                  # „auch bei startfernen ist die alte Tabelle langsamer“
    assert (s["fern"]["langsamer"], s["fern"]["n"]) == (26, 28)
    assert min(D["startfern"]["ziel_start_schritte"]) >= W.STARTFERN
    im_readme("im Median 12 Schritte vom alten Ziel (9 bis 18)", "nur 8 vom Start (in 17 Hallen höchstens 8)", "langsamer (26 von 28 Hallen)",
              "28 Hallen) braucht „neu“ 2 050 Schritte, mit alter Tabelle 3 500 (1,7-mal",
              "ohne diese Bedingung 3,4-mal")


def test_andere_einstellungen():
    nah, weit, regal = (ev.achsen_zahlen(D, art) for art in ("nah", "weit", "regal"))
    assert all(v["schneller"] == 30 for v in nah.values()) and all(v["schneller"] == 30 for v in regal.values())
    fest = ("alpha=0.1|eps=0.1", "alpha=0.5|eps=0.02", "alpha=0.5|eps=0.3", "ziehung2", "q0=-5", "q0=-20")
    assert (min(weit[n]["langsamer"] for n in fest), max(weit[n]["langsamer"] for n in fest)) == (25, 27)
    assert (weit["alpha=1|eps=0.1"]["langsamer"], weit["q0=-100"]["langsamer"], weit["q0=10"]["langsamer"]) == (21, 18, 17)
    im_readme("in 25 bis 27 Hallen langsamer", "α 1,0 (21), Anfangswert −100 (18) und 10 (17)")


def test_presets_im_readme():
    for name, zahlen in (("Ein paar Felder weiter", "(Halle 8) 2 300 / 100"), ("Weit weg", "(Halle 25) 800 / 2 500"), ("Neues Regal", "(Halle 16) 3 500 / 100")):
        preset = C.PRESETS[name]
        a = ev.analyse(ev.Settings(preset["aenderung"], preset["halle"]))
        assert zahlen == f"(Halle {preset['halle']}) {ev.ganz(a.s_neu)} / {ev.ganz(a.s_alt)}"
        im_readme(f"„{name}“ {zahlen}")
    assert ev.prozent_guete(D["haupt"]["weit"]["nichts"][14]) == "99,8 %"
    im_readme("99,8 % Güte")


def test_app_saetze_ueber_die_30_hallen():
    assert "In 9 Hallen reicht die alte Regel schon. In den übrigen 21 braucht „neu“ im Median 2 300 Schritte, mit alter Tabelle 100." in ev.satz_hallen(D, "nah")
    assert "In 3 Hallen reicht die alte Regel schon. In den übrigen 27 braucht „neu“ im Median 900 Schritte, mit alter Tabelle 2 600." in ev.satz_hallen(D, "weit")
    assert "in 1 Halle schneller, in 2 gleich, in 24 langsamer" in ev.satz_hallen(D, "weit")
    assert "16 bis 23 von 30 bei 5 Lernläufen" in ev.satz_hallen(D, "regal")
    assert "in allen 30 Hallen schneller" in ev.satz_achsen(D, "nah") and "in 25 bis 27 von 30 Hallen langsamer" in ev.satz_achsen(D, "weit")
    assert "α = 1: 21" in ev.satz_achsen(D, "weit")
