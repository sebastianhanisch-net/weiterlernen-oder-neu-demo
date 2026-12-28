"""Die vier Presets: Zahlen und Verdikt, Auswahlregel des vierten, Permalink-Abbildung."""

import numpy as np
import pytest

import wln_constants as C
import wln_evaluation as ev
import wln_presets as P
import wln_welten as W

ERWARTET = {
    "Ein paar Felder weiter": ((2300, 100), "success", "Mitnehmen hilft: 100 statt 2 300 Schritte."),
    "Weit weg": ((800, 2500), "warning", "Mitnehmen bremst: 2 500 statt 800 Schritte."),
    "Neues Regal": ((3500, 100), "success", "Mitnehmen hilft: 100 statt 3 500 Schritte."),
    "Die alte Regel reicht": (None, "info", "Hier braucht es kein Umlernen: Die alte Regel kommt schon gut ans neue Ziel."),
}


def test_jedes_preset_setzt_beide_regler_und_hat_eine_hilfe():
    assert list(C.PRESETS) == list(ERWARTET) == list(C.PRESET_HELP)
    for preset in C.PRESETS.values():
        assert set(preset) == set(P.PRESET_KEYS)
        assert preset["aenderung"] in C.AENDERUNGEN and 0 <= preset["halle"] <= C.HALLEN_MAX


def test_erstes_preset_ist_die_voreinstellung():
    assert next(iter(C.PRESETS.values())) == {"aenderung": C.DEFAULT_AENDERUNG, "halle": C.DEFAULT_HALLE}


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_zahlen_und_verdikt(name):
    preset = C.PRESETS[name]
    a = ev.analyse(ev.Settings(preset["aenderung"], preset["halle"]))
    zahlen, art, text = ERWARTET[name]
    if zahlen is not None:
        assert (a.s_neu, a.s_alt) == zahlen
    else:
        assert ev.reicht(a.nichts)
    assert ev.verdict_aenderung(preset["aenderung"], a.nichts, a.s_neu, a.s_alt, a.urteil, a.auf_dem_weg) == (art, text)


def test_die_alte_regel_reicht_ist_die_weite_halle_mit_der_hoechsten_guete():
    """Auswahlregel des vierten Presets: unter den Hallen, in denen beim weiten Ziel nichts zu tun ist, die mit der höchsten Güte (3 Hallen, Güte 0,998)."""
    nichts = ev.daten()["haupt"]["weit"]["nichts"]
    reichen = [h for h, g in enumerate(nichts) if ev.reicht(g)]
    assert len(reichen) == 3
    assert max(reichen, key=lambda h: nichts[h]) == C.PRESETS["Die alte Regel reicht"]["halle"]
    assert round(nichts[C.PRESETS["Die alte Regel reicht"]["halle"]], 3) == 0.998


def test_preset_urteile_stehen_in_fuenf_weiteren_gruppen():
    """Aus den Daten: jedes Preset mit Umlernen zeigt in allen 5 Gruppen zu 9 Läufen dasselbe Urteil, das vierte braucht keines."""
    d = ev.daten()["presets"]
    for name, preset in C.PRESETS.items():
        w = W.halle(preset["halle"])
        erster = ev.analyse(ev.Settings(preset["aenderung"], preset["halle"]))
        assert d[name]["nichts"] == pytest.approx(erster.nichts, abs=1e-6) and w.n > 0
        if not ev.reicht(erster.nichts):
            assert d[name]["urteile"] == [erster.urteil] * C.PRUEFGRUPPEN


def test_kurven_stehen_auf_derselben_achse():
    a = ev.analyse(ev.Settings("weit", 25))
    assert len(a.punkte) == len(a.kurve_neu) == len(a.kurve_alt)
    assert a.punkte[0] == 0 and np.all(np.diff(a.punkte) > 0)
