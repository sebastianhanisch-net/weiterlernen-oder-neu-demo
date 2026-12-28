"""Handbeispiel (Flur mit fünf Feldern), Güte, Fahrverbot und die Änderungen an der Halle."""

import numpy as np
import pytest

import wln_change as ch
import wln_lernen as L
import wln_welten as W

N, O, S, WEST = range(4)
GAMMA = 0.99


def alte_werte():
    """Bestmögliche Werte der alten Halle (Ziel Feld 4) von Hand: V(3) = -1 + 10, sonst -1 + 0,99 * V(rechts)."""
    v = {4: 0.0, 3: -1 + 10.0}
    for s in (2, 1, 0):
        v[s] = -1 + GAMMA * v[s + 1]
    return v


def alte_tabelle_von_hand():
    v = alte_werte()
    q = np.zeros((L.NZ, 4))
    for s in range(4):                                # Feld 4 ist das alte Ziel: dort wurde nie gelernt
        q[s, O] = -1 + 10.0 if s == 3 else -1 + GAMMA * v[s + 1]
        if s > 0:
            q[s, WEST] = -1 + GAMMA * v[s - 1]
    return q


def test_handbeispiel_werte():
    v = alte_werte()
    assert (v[3], v[2], v[1]) == pytest.approx((9.0, -1 + 0.99 * 9, -1 + 0.99 * (-1 + 0.99 * 9)))
    assert v[2] == pytest.approx(7.91) and v[1] == pytest.approx(6.8309)


def test_handbeispiel_alte_werte_werden_abgetragen(flur):
    """Zwei Schritte mit alpha = 1 ohne Zufall: Feld 2 nach Osten (7,91 bleibt), Feld 3 ins alte Ziel (9 fällt auf -1); danach ist in Feld 3 West die beste Richtung."""
    _, neu = flur
    q = alte_tabelle_von_hand()
    e = L.lerne_schritte(neu, 2, q0=q, alpha=1.0, eps=0.0, messen=False)
    assert e["Q"][2, O] == pytest.approx(-1 + GAMMA * 9.0)
    assert e["Q"][3, O] == pytest.approx(-1 + GAMMA * 0.0)
    assert e["Q"][3, WEST] == pytest.approx(q[3, WEST])
    assert max(e["Q"][3, O], e["Q"][3, WEST]) == pytest.approx(-1 + GAMMA * alte_werte()[2])


def _schritte_von_hand(q, grenze=500):
    """Immer die beste Richtung, alpha = 1, Gleichstand: kleinster Index, bis Feld 0 erreicht ist."""
    q = [list(z) for z in q]
    frei = lambda s: [a for a, ok in ((O, s < 4), (WEST, s > 0)) if ok]
    s, n = 2, 0
    while n < grenze:
        a = max(frei(s), key=lambda i: (q[s][i], -i))
        s2 = s + 1 if a == O else s - 1
        ende = s2 == 0
        q[s][a] = -1 + (10 if ende else 0) + (0.0 if ende else GAMMA * max(q[s2][i] for i in frei(s2)))
        s, n = s2, n + 1
        if ende:
            return n


def test_handbeispiel_schrittzahlen_18_gegen_12(flur):
    """Mit der alten Tabelle 18 Schritte bis zum neuen Ziel, neu 12 (bei Gleichstand der kleinste Index): Die alten Werte bremsen, weil das Ziel weit weg gewandert ist."""
    assert _schritte_von_hand(alte_tabelle_von_hand()[:5]) == 18
    assert _schritte_von_hand(np.zeros((5, 4))) == 12


def test_handbeispiel_in_der_lernschleife_der_demo_mit_zufaelligem_gleichstand(flur):
    """Die Demo entscheidet Gleichstände zufällig: dann brauchen 200 Läufe mit alter Tabelle 10 bis 18 Schritte, ohne 2 bis 14, im Mittel bremst die alte Tabelle."""
    _, neu = flur
    schritte = {}
    for name, q0 in (("alt", alte_tabelle_von_hand()), ("neu", None)):
        werte = []
        for seed in range(200):
            e = L.lerne_schritte(neu, 200, seed=seed, q0=q0, alpha=1.0, eps=0.0, messen=False, aufzeichnen=True)
            werte.append(int(np.argmax(e["daten"][4])) + 1)
        schritte[name] = werte
    assert (min(schritte["alt"]), max(schritte["alt"])) == (10, 18)
    assert (min(schritte["neu"]), max(schritte["neu"])) == (2, 14)
    assert np.mean(schritte["alt"]) > np.mean(schritte["neu"])


@pytest.mark.parametrize("h", [0, 8, 14, 25, 29])
def test_bestmoegliche_regel_hat_guete_eins(h):
    w = W.halle(h)
    pi = ch.loese_erlaubt(w, L.MESS)[2]
    assert L.Guete(w).von_politik(pi) == pytest.approx(1.0, abs=1e-9)


def test_guete_alte_regel_in_alter_halle_ist_eine_gute_regel():
    w = W.halle(8)
    assert W.guete_alte_regel(w, W.alte_tabelle(w)) > 0.95


@pytest.mark.parametrize("h", range(30))
def test_fahrverbot_keine_regel_waehlt_eine_verbotene_richtung(h):
    """Die alte Regel, die bestmögliche Regel und die Regel aus einer Null-Tabelle wählen nie eine Richtung gegen Rand oder Regal, auch in den neuen Hallen."""
    w = W.halle(h)
    q = W.alte_tabelle(w)
    for art in W.AENDERUNGEN:
        neu = W.aendern(w, art)
        erl = ch.erlaubt(neu)
        for pi in (W.regel_aus_tabelle(neu, q), W.regel_aus_tabelle(neu, np.zeros((L.NZ, 4))), ch.loese_erlaubt(neu, L.MESS)[2]):
            assert erl[np.arange(neu.n), pi].all()


@pytest.mark.parametrize("art", W.AENDERUNGEN)
def test_fahrverbot_auch_beim_lernen(art):
    """Kein aufgezeichneter Schritt (auch kein Zufallsschritt) wählt eine verbotene Richtung."""
    w = W.aendern(W.halle(3), art)
    erl = L.erlaubt_zellen(w)
    s, a = L.lerne_schritte(w, 3000, lauf=7, messen=False, aufzeichnen=True)["daten"][:2]
    assert erl[s, a].all()
    assert len(set(zip(s.tolist(), a.tolist()))) > 50          # es wurde wirklich viel probiert


@pytest.mark.parametrize("h", range(30))
def test_aenderungen_sind_wie_beschrieben(h):
    w = W.halle(h)
    e = ch.abstand_zu(w, w.ziel)
    nah, weit, regal = (W.aendern(w, art) for art in W.AENDERUNGEN)
    assert 1 <= e[nah.ziel] <= 4 and nah.ziel not in (w.start, w.ziel)
    frei = e[(np.arange(w.n) != w.start) & (e > 0)]
    assert e[weit.ziel] >= np.median(frei) and weit.ziel not in (w.start, w.ziel)
    zellen = W.neue_regalzellen(w, regal)
    assert len(zellen) == 1 and zellen[0] in ch.kuerzester_weg(w)          # ein Regal, auf einem kürzesten Weg
    assert regal.zellen[regal.ziel] == w.zellen[w.ziel]


def test_guete_priorität_bricht_gleichstaende_je_lauf_fest():
    w = W.halle(5)
    null = np.zeros((L.NZ, 4))
    a, b = L.Guete(w, lauf=1), L.Guete(w, lauf=1)
    assert a.von_tabelle(null) == b.von_tabelle(null)


def test_pruefpunkte_und_schritte_bis():
    p = L.pruefpunkte(30000)
    assert p[:3] == [0, 100, 200] and p[-1] == 30000 and 3000 in p and 3250 in p and 10000 in p and 11000 in p
    assert L.schritte_bis([0, 100, 200], [0.1, 0.96, 0.2]) == 100
    assert L.schritte_bis([0, 100, 200], [0.1, 0.2, 0.3]) == 201


def test_stop_beendet_den_lauf_am_ersten_pruefpunkt_nach_der_grenze():
    w = W.aendern(W.halle(8), "nah")
    e = L.lerne_schritte(w, 30000, lauf=72, stop=(0.95, 3000))
    assert e["punkte"][-1] >= 3000 and max(e["guete"]) >= 0.95
    assert e["punkte"][-1] == min(p for p, _ in zip(e["punkte"], e["guete"]) if p >= 3000 and max(e["guete"][: e["punkte"].index(p) + 1]) >= 0.95)
