"""Änderungen an der Halle (neues Ziel, neues Regal), Mitnehmen einer Tabelle und das Fahrverbot der Linie „Umlernen“:
Eine Aktion, deren gewollte Richtung gegen Rand oder Regal führt, ist nicht wählbar; das Rutschen dagegen bleibt stehen."""

from collections import deque
from dataclasses import replace

import numpy as np

import wln_rng as rng
from wln_solver import politik_iteration, wert_stationaer
from wln_world import Belohnung, Welt, _uebergang, baue_welt

BEL = Belohnung()           # Schritt -1, Ziel +10, gamma 0,99
STROM_AENDERUNG = 30


def abstand_zu(w: Welt, ziel: int) -> np.ndarray:
    """Kürzeste Schrittzahl jedes Zustands zum Zustand `ziel` über die Geometrie (-1: nicht erreichbar)."""
    vor = [[] for _ in range(w.n)]
    for s in range(w.n):
        for d in range(4):
            if w.geometrie[s, d] != s:
                vor[w.geometrie[s, d]].append(s)
    ent = np.full(w.n, -1, dtype=np.int64)
    ent[ziel] = 0
    schlange = deque([ziel])
    while schlange:
        x = schlange.popleft()
        for y in vor[x]:
            if ent[y] < 0:
                ent[y] = ent[x] + 1
                schlange.append(y)
    return ent


def mit_ziel(w: Welt, ziel: int) -> Welt:
    """Dieselbe Welt mit dem Zustand `ziel` als Ziel (absorbierend); das alte Ziel wird eine gewöhnliche Zelle."""
    ende = np.zeros(w.n, dtype=bool)
    ende[ziel] = True
    if w.gefahr_absorbierend:
        ende |= w.gefahr
    bew = w.geometrie.copy()
    bew[ende, :] = np.flatnonzero(ende)[:, None]
    z = w.zellen[ziel]
    manhattan = np.array([abs(r - z[0]) + abs(c - z[1]) for (r, c) in w.zellen], dtype=float)
    return replace(w, ziel=ziel, bewegung=bew, endzustand=ende, P=_uebergang(bew, w.W), manhattan=manhattan, entfernung=abstand_zu(w, ziel))


def kuerzester_weg(w: Welt) -> list:
    """Zellen eines kürzesten Wegs vom Start zum Ziel (ohne Rutschen), erste Richtung mit kleinstem Index."""
    ent = abstand_zu(w, w.ziel)
    s, weg = w.start, [w.zellen[w.start]]
    while s != w.ziel:
        s = next(int(w.geometrie[s, d]) for d in range(4) if ent[w.geometrie[s, d]] == ent[s] - 1)
        weg.append(w.zellen[s])
    return weg


def regal_dazu(w: Welt, seed: int = 0) -> Welt:
    """Ein zusätzliches Regal auf dem kürzesten Weg (nicht Start, nicht Ziel). Bevorzugt Zellen, deren Sperrung den Weg verlängert; das Ziel bleibt erreichbar.
    Gibt ValueError, wenn keine Zelle des Wegs gesperrt werden kann."""
    weg = kuerzester_weg(w)
    lang = len(weg) - 1
    kand = []
    for zelle in weg[1:-1]:
        wand = w.wand.copy()
        wand[zelle] = True
        try:
            neu = baue_welt(wand, p=w.p, rutschen=w.rutschen, seed=w.seed)
        except ValueError:
            continue
        kand.append((len(kuerzester_weg(neu)) - 1 > lang, neu))
    if not kand:
        raise ValueError("Keine Zelle des Wegs lässt sich sperren.")
    besser = [n for laenger, n in kand if laenger] or [n for _, n in kand]
    return besser[int(rng.ganzzahl(seed, STROM_AENDERUNG, w.seed, 1, len(besser)))]


def erlaubt(w: Welt) -> np.ndarray:
    """(S, 4) bool: das Fahrverbot, die Regel der Welt dieser Linie (2026-12-27). Eine Aktion ist nicht wählbar, wenn ihre gewollte Richtung gegen
    Rand oder Regal führt; das Rutschen dagegen bleibt wie bisher stehen. Eine Zelle ohne jede erlaubte Richtung (eingemauert, vom Start nie erreicht):
    alles erlaubt. Maßgeblich ist die Geometrie, nicht `bewegung` (die im Ziel absorbiert), damit die Maske nicht von der Lage des Ziels abhängt."""
    e = w.geometrie != np.arange(w.n)[:, None]
    e[~e.any(axis=1)] = True
    return e


def gierig_erlaubt(q: np.ndarray, maske: np.ndarray, tol: float = 1e-9) -> np.ndarray:
    """Gierige Aktion unter den erlaubten; Gleichstand: kleinster Index."""
    qm = np.where(maske, q, -np.inf)
    return (qm >= qm.max(axis=1, keepdims=True) - tol).argmax(axis=1)


def loese_erlaubt(w: Welt, bel: Belohnung = BEL, tol: float = 1e-9, max_iter: int = 500):
    """Exakte Lösung mit Fahrverbot (Politik-Iteration über die erlaubten Aktionen). Rückgabe (V, Q, pi); Q verbotener Aktionen ist -inf."""
    maske = erlaubt(w)
    R = bel.erwartet(w)
    ar = np.arange(w.n)
    pi = maske.argmax(axis=1)
    for _ in range(max_iter):
        V = wert_stationaer(w, bel, pi)
        Q = R + bel.gamma * (w.P @ V)
        Q[w.endzustand, :] = 0.0
        Q = np.where(maske, Q, -np.inf)
        best = Q.max(axis=1)
        schlechter = Q[ar, pi] < best - tol
        if not schlechter.any():
            return V, Q, gierig_erlaubt(Q, maske, tol)
        pi = np.where(schlechter, gierig_erlaubt(Q, maske, tol), pi)
    raise RuntimeError("Politik-Iteration ohne Abschluss")


def q_uebertragen(q_alt: np.ndarray, alt: Welt, neu: Welt, fuell: float = 0.0) -> np.ndarray:
    """Q-Tabelle nach Zellkoordinaten übertragen; Zellen, die es in der alten Welt nicht gab, bekommen `fuell`."""
    index = {z: i for i, z in enumerate(alt.zellen)}
    out = np.full((neu.n, 4), float(fuell))
    for i, z in enumerate(neu.zellen):
        if z in index:
            out[i] = q_alt[index[z]]
    return out
