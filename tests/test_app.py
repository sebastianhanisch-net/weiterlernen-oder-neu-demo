"""Die App im AppTest: Voreinstellung, jedes Preset, jede Änderung, die Sätze, die auf der Seite stehen müssen, und was dort nicht stehen darf."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import wln_constants as C
import wln_evaluation as ev

APP = str(Path(__file__).resolve().parent.parent / "app.py")
ZEIT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def lauf(**qp):
    at = AppTest.from_file(APP, default_timeout=ZEIT)
    for k, v in qp.items():
        at.query_params[k] = str(v)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def seite(at):
    teile = [m.value for m in at.markdown] + [c.value for c in at.caption]
    for art in (at.success, at.warning, at.info):
        teile += [x.value for x in art]
    return "\n".join(teile)


def verdikt(at):
    return [x.value for x in (*at.success, *at.warning, *at.info)]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_per_klick_zeigt_verdikt_und_hallensatz(name):
    at = lauf()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception
    preset = C.PRESETS[name]
    a = ev.analyse(ev.Settings(preset["aenderung"], preset["halle"]))
    assert verdikt(at) == [ev.verdict_aenderung(preset["aenderung"], a.nichts, a.s_neu, a.s_alt, a.urteil, a.auf_dem_weg)[1]]
    assert ev.satz_hallen(ev.daten(), preset["aenderung"]) in seite(at)
    assert [m.value for m in at.metric] == [ev.schritte_text(a.s_neu), ev.schritte_text(a.s_alt)]


def test_pflichtsaetze_stehen_auf_der_seite():
    text = seite(lauf())
    assert "Der Roboter fährt nie gegen ein Regal,\ndas er neben sich sieht; rutschen kann er trotzdem dagegen." in text
    assert "Die Schritte in der alten Halle zählen nicht mit." in text
    assert "95 %** heißt ungefähr: höchstens 5 Schritte Umweg" in text


def test_beim_weiten_ziel_steht_der_satz_zur_lage():
    d = ev.daten()
    text = seite(lauf(a="weit", h=25))
    assert ev.satz_weit(d) in text
    assert "Die weit verlegten Ziele liegen oft nah am Start" in text and "auch bei startfernen Zielen ist die alte Tabelle langsamer (26 von 28 Hallen)" in text
    assert "Die weit verlegten Ziele" not in seite(lauf())


@pytest.mark.parametrize("art", C.AENDERUNGEN)
def test_verbotene_saetze_stehen_nirgends(art):
    text = seite(lauf(a=art, h=3))
    for verboten in ("Warmstart hilft", "Warmstart schadet", "ans andere Ende", "Warmstart = Reward Shaping", "Fahrverbot verhindert", "wegen des Fahrverbots"):
        assert verboten not in text


def test_pdf_wird_erst_auf_klick_erzeugt():
    at = lauf()
    assert not at.get("download_button")
    at.button(key="pdf_knopf").click().run()
    assert not at.exception and at.get("download_button")
    at.sidebar.slider(key="halle_slider").set_value(9).run()
    assert not at.get("download_button")                   # alter Bericht passt nicht mehr zur Einstellung


def test_regal_beschriftung():
    text = seite(lauf(a="regal", h=16))
    assert "das neue Regal" in text
