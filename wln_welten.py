"""Die Hallen und ihre drei Änderungen (neues Ziel ein paar Felder weiter, neues Ziel weit weg, ein neues Regal), die alte Tabelle und die alte Regel."""

import numpy as np

import wln_rng as rng
from wln_change import STROM_AENDERUNG, abstand_zu, erlaubt, mit_ziel, regal_dazu
from wln_lernen import GROESSE, TIE, Guete, lerne_schritte, zellnr
from wln_world import neue_welt

HALLEN = 30                 # Hallen 0 bis 29 (Zufalls-Seeds); für alle drei Änderungen sind sie definiert
P_RUTSCH = 0.1
QUELLE_SEED, QUELLE_SCHRITTE = 100, 40000      # Lernlauf in der alten Halle
NAH = 4                     # „ein paar Felder weiter“: 1 bis NAH Schritte vom alten Ziel
_ZAEHLER = {"nah": 3, "weit": 4}
ZAEHLER_STARTFERN = 5       # zweite Ziehung „weit vom alten Ziel und mindestens STARTFERN Schritte vom Start“
STARTFERN = 12
AENDERUNGEN = ("nah", "weit", "regal")


def halle(h):
    """Halle mit Zufalls-Seed h: 10 x 10, Regale etwa 22 %, Rutschen quer mit p = 0,1, Start unten links, Ziel oben rechts."""
    return neue_welt(GROESSE, seed=h, p=P_RUTSCH)


def zielkandidaten(w, art):
    """Zellen für das neue Ziel (nie Start, nie altes Ziel), Abstand als kürzester Weg ohne Rutschen.
    'nah': 1 bis 4 Schritte vom alten Ziel. 'weit': die vom alten Ziel weiter entfernte Hälfte (Abstand >= Median aller möglichen Zellen)."""
    e = abstand_zu(w, w.ziel)
    frei = (np.arange(w.n) != w.start) & (e > 0)
    if art == "nah":
        return np.flatnonzero(frei & (e <= NAH))
    if art == "weit":
        return np.flatnonzero(frei & (e >= np.median(e[frei])))
    raise ValueError("art muss 'nah' oder 'weit' sein")


def _ziehe(w, kand, seed, zaehler):
    if not len(kand):
        raise ValueError("kein passendes Ziel")
    return mit_ziel(w, int(kand[int(rng.ganzzahl(seed, STROM_AENDERUNG, w.seed, zaehler, len(kand)))]))


def ziel_neu(w, art, seed=1):
    """Neues Ziel: gleichverteilt aus den Kandidaten, fest je Halle (SplitMix64)."""
    return _ziehe(w, zielkandidaten(w, art), seed, _ZAEHLER[art])


def ziel_startfern(w, seed=1):
    """Kontrollfall: neues Ziel weit vom alten Ziel UND mindestens 12 Schritte vom Start. ValueError, wenn es in der Halle keines gibt."""
    kand = zielkandidaten(w, "weit")
    kand = kand[abstand_zu(w, w.start)[kand] >= STARTFERN]
    return _ziehe(w, kand, seed, ZAEHLER_STARTFERN)


def aendern(w, art, seed=1):
    """Die neue Halle zur Änderung 'nah', 'weit' oder 'regal' ('regal': ein Regal auf einem kürzesten Weg)."""
    if art in _ZAEHLER:
        return ziel_neu(w, art, seed)
    if art == "regal":
        return regal_dazu(w, 1)
    raise ValueError("art muss 'nah', 'weit' oder 'regal' sein")


def neue_regalzellen(w_alt, w_neu):
    """Zellen, die erst in der neuen Halle ein Regal sind."""
    return [(int(r), int(c)) for r, c in np.argwhere(w_neu.wand & ~w_alt.wand)]


def alte_tabelle(w, seed=QUELLE_SEED):
    """Die Q-Tabelle (100, 4) aus der unveränderten Halle: ein Lauf über 40 000 Schritte Q-Learning."""
    return lerne_schritte(w, QUELLE_SCHRITTE, lauf=w.seed, seed=seed, messen=False)["Q"]


def regel_aus_tabelle(w, q_zellen):
    """Gierige Regel je Zustand zu einer Tabelle, nur erlaubte Aktionen, Gleichstand: kleinster Index."""
    q = np.where(erlaubt(w), q_zellen[zellnr(w)], -1e18)
    return (q >= q.max(axis=1, keepdims=True) - TIE).argmax(axis=1).astype(np.int64)


def guete_alte_regel(w_neu, q_alt):
    """„Nichts tun“: Güte der alten Regel in der neuen Halle. Führt ihre alte Richtung dort gegen ein Regal, nimmt sie die beste erlaubte laut alter Tabelle."""
    return Guete(w_neu).von_politik(regel_aus_tabelle(w_neu, q_alt))


def wahrscheinlichster_weg(w, pi):
    """Zellen des Wegs der Regel pi ohne Rutschen (jeder Schritt geht in die gewählte Richtung): vom Start bis zum Ziel oder bis zur ersten Wiederholung."""
    s, weg = w.start, [w.start]
    for _ in range(80):
        if s == w.ziel:
            break
        s = int(w.geometrie[s, pi[s]])
        wiederholt = s in weg
        weg.append(s)
        if wiederholt:
            break
    return [w.zellen[x] for x in weg]


def regal_auf_dem_weg(w_alt, w_neu, q_alt):
    """Liegt das neue Regal auf dem Weg, den die alte Regel in der alten Halle fährt?"""
    weg = set(wahrscheinlichster_weg(w_alt, regel_aus_tabelle(w_alt, q_alt)))
    return any(z in weg for z in neue_regalzellen(w_alt, w_neu))
