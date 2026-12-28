"""Randfälle: alle Reglerenden, unbrauchbare Permalink-Werte, eine Halle ohne passendes Ziel."""

import os
from pathlib import Path

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

import wln_constants as C
import wln_evaluation as ev
import wln_presets as P
import wln_welten as W

APP = str(Path(__file__).resolve().parent.parent / "app.py")
ZEIT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


@pytest.mark.parametrize("halle", [0, C.HALLEN_MAX])
@pytest.mark.parametrize("art", C.AENDERUNGEN)
def test_reglerenden_in_der_app(art, halle):
    at = AppTest.from_file(APP, default_timeout=ZEIT)
    at.query_params["a"] = art
    at.query_params["h"] = str(halle)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.sidebar.radio(key="aenderung_wahl").value == art
    assert at.sidebar.slider(key="halle_slider").value == halle
    assert len(at.metric) == 2 and all(m.value for m in at.metric)


@pytest.mark.parametrize("parameter, roh, key, erwartet", [
    ("h", "999", "halle_slider", C.HALLEN_MAX),
    ("h", "-4", "halle_slider", 0),
    ("h", "abc", "halle_slider", C.DEFAULT_HALLE),
    ("a", "unsinn", "aenderung_wahl", C.DEFAULT_AENDERUNG),
])
def test_permalink_werte_werden_begrenzt(parameter, roh, key, erwartet):
    at = AppTest.from_file(APP, default_timeout=ZEIT)
    at.query_params[parameter] = roh
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.session_state[key] == erwartet


def test_andere_halle_waehlt_nie_dieselbe():
    for _ in range(3):
        at = AppTest.from_file(APP, default_timeout=ZEIT)
        at.run()
        vorher = at.sidebar.slider(key="halle_slider").value
        next(b for b in at.sidebar.button if b.label == "🎲 Andere Halle").click().run()
        assert at.sidebar.slider(key="halle_slider").value != vorher


def test_begrenze_nimmt_nur_gueltige_werte():
    spec = P.SETTING_SPECS["halle_slider"]
    assert P.begrenze(spec, "1e9") is None and P.begrenze(spec, None) is None and P.begrenze(spec, "12") == 12


def test_alle_hallen_haben_alle_drei_aenderungen():
    for h in range(C.HALLEN_MAX + 1):
        w = W.halle(h)
        for art in C.AENDERUNGEN:
            assert W.aendern(w, art).n >= 2


def test_ziel_startfern_ohne_kandidaten_meldet_es():
    """Nicht jede Halle hat ein Feld, das weit vom alten Ziel und mindestens 12 Schritte vom Start liegt: dort ein klarer Fehler, sonst ein passendes Ziel."""
    hat = []
    for h in range(C.HALLEN_MAX + 1):
        w = W.halle(h)
        try:
            neu = W.ziel_startfern(w)
        except ValueError as fehler:
            assert "kein passendes Ziel" in str(fehler)
            continue
        assert W.abstand_zu(w, w.start)[neu.ziel] >= W.STARTFERN
        hat.append(h)
    assert 0 < len(hat) <= C.HALLEN_MAX + 1


def test_unbekannte_aenderung():
    with pytest.raises(ValueError):
        W.aendern(W.halle(0), "boden")


def test_pdf_hat_inhalt_und_ersetzt_sonderzeichen():
    from wln_pdf_export import bericht, latin1

    assert latin1("α ≥ 95 → „x“") == 'alpha >= 95 -> "x"'
    pdf = bericht("Titel", [("Änderung", "Ziel weit weg")], [ev.verdict_aenderung("weit", 0.2, 800, 2500, "langsamer")[1]])
    assert pdf[:4] == b"%PDF" and len(pdf) > 800


def test_wahrscheinlichster_weg_bricht_bei_schleife_ab():
    w = W.halle(2)
    pi = np.zeros(w.n, dtype=np.int64)                    # immer nach Norden: läuft in eine Wand und steht
    weg = W.wahrscheinlichster_weg(w, pi)
    assert 2 <= len(weg) <= w.n + 1
