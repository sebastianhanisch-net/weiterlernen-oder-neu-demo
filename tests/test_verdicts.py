"""Verdikte als reine Funktionen: jeder Zweig, die Grenzen und die Zahlentexte."""

import pytest

import wln_evaluation as ev
import wln_lernen as L


@pytest.mark.parametrize("a, b, erwartet", [
    ([1] * 9, [2] * 9, "schneller"),
    ([1] * 8 + [3], [2] * 9, "schneller"),
    ([1] * 7 + [3, 3], [2] * 9, "unklar"),
    ([3] * 8 + [1], [2] * 9, "langsamer"),
    ([2] * 9, [2] * 9, "unklar"),
])
def test_urteil_acht_von_neun(a, b, erwartet):
    assert L.urteil(a, b) == erwartet


def test_nichts_tun_reicht_ab_95_prozent():
    assert ev.reicht(0.95) and ev.reicht(0.999)
    assert not ev.reicht(0.9499)


@pytest.mark.parametrize("art, auf_dem_weg, teil", [
    ("nah", None, "kommt schon gut ans neue Ziel"),
    ("weit", None, "kommt schon gut ans neue Ziel"),
    ("regal", False, "Das neue Regal liegt nicht auf ihrem Weg"),
    ("regal", True, "Ihr alter Weg führt dorthin; sie nimmt dort die nächstbeste erlaubte Richtung der alten Tabelle"),
])
def test_zweig_kein_umlernen_noetig(art, auf_dem_weg, teil):
    kind, text = ev.verdict_aenderung(art, 0.96, 3500, 100, "schneller", auf_dem_weg)
    assert kind == "info" and "Hier braucht es kein Umlernen" in text and teil in text
    assert "Fahrverbot" not in text


def test_zweig_hilft_bremst_unklar():
    assert ev.verdict_aenderung("nah", 0.5, 2300, 100, "schneller") == ("success", "Mitnehmen hilft: 100 statt 2 300 Schritte.")
    assert ev.verdict_aenderung("weit", 0.5, 800, 2500, "langsamer") == ("warning", "Mitnehmen bremst: 2 500 statt 800 Schritte.")
    kind, text = ev.verdict_aenderung("weit", 0.5, 900, 1000, "unklar")
    assert kind == "info" and text.startswith("Kein klarer Unterschied; die Läufe streuen.")


@pytest.mark.parametrize("s_neu, s_alt, wer", [(30001, 100, "„neu“"), (100, 30001, "die alte Tabelle"), (30001, 30001, "beide Verfahren")])
def test_zweig_95_prozent_nie_erreicht(s_neu, s_alt, wer):
    kind, text = ev.verdict_aenderung("weit", 0.5, s_neu, s_alt, "schneller")
    assert kind == "warning" and "nicht erreicht" in text and wer in text and "mehr als 30 000" in text


def test_zahlentexte():
    assert ev.ganz(30000) == "30 000" and ev.ganz(2599.6) == "2 600"
    assert ev.komma(1.25, 1) == "1,2" and ev.komma(0.9501, 3) == "0,950"
    assert ev.schritte_text(30001) == "mehr als 30 000" and ev.schritte_text(30000) == "30 000"
    assert ev.hallen_wort(1) == "1 Halle" and ev.hallen_wort(0) == "0 Hallen"


def test_vergleich_zaehlt_schneller_gleich_langsamer():
    neu = [[[1, 2, 3]] * 3, [[1, 5, 9]] * 3, [[1, 7, 9]] * 3]
    alt = [[[1, 1, 3]] * 3, [[1, 5, 9]] * 3, [[1, 8, 9]] * 3]
    v = ev.vergleich(neu, alt)
    assert (v["schneller"], v["gleich"], v["langsamer"]) == (1, 1, 1)
    assert (v["neu"], v["alt"]) == (5.0, 5.0)


def test_kurven_fuellen_beendete_laeufe_mit_dem_letzten_wert():
    a = {"punkte": [0, 100, 200], "guete": [0.0, 0.5, 1.0]}
    b = {"punkte": [0, 100], "guete": [0.0, 0.9]}
    c = {"punkte": [0, 100], "guete": [0.0, 0.3]}
    punkte, median = ev.kurven([a, b, c])
    assert punkte == [0, 100, 200] and median == pytest.approx([0.0, 0.5, 0.9])


def test_guete_in_prozent_rundet_nie_ueber_die_schwelle():
    assert ev.prozent_guete(0.99756) == "99,8 %" and ev.prozent_guete(0.95) == "95,0 %"
    assert ev.prozent_guete(0.94996) == "94,9 %" and ev.prozent_guete(0.0026) == "0,3 %"
