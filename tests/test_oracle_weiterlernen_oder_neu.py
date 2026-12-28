"""Orakel: eine zweite Lernschleife und Güterechnung in reinem Python (eigenes SplitMix64, eigene Halle aus der Wandmatrix, Gauß-Seidel statt linearem Gleichungssystem).

Verglichen werden die Q-Tabellen (gleiche Rechenreihenfolge: exakt) und die Güte an jedem Prüfpunkt (Toleranz)."""

import numpy as np
import pytest

import wln_lernen as L
import wln_welten as W

MASK = (1 << 64) - 1
SCHRITT = ((-1, 0), (0, 1), (1, 0), (0, -1))


def splitmix(seed, idx):
    z = (seed + (idx + 1) * 0x9E3779B97F4A7C15) & MASK
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
    return z ^ (z >> 31)


def uniform(seed, strom, lauf, zaehler):
    return (splitmix(seed, (strom << 48) | (lauf << 32) | zaehler) >> 11) / (1 << 53)


def ganzzahl(seed, strom, lauf, zaehler, n):
    return ((splitmix(seed, (strom << 48) | (lauf << 32) | zaehler) >> 32) * n) >> 32


class Halle:
    """Die Halle nur aus Wandmatrix, Start- und Zielzelle."""

    def __init__(self, w):
        self.zellen = list(w.zellen)
        frei = {z for z in self.zellen}
        self.start, self.ziel = w.zellen[w.start], w.zellen[w.ziel]
        self.folge = {(z, d): ((z[0] + SCHRITT[d][0], z[1] + SCHRITT[d][1]) if (z[0] + SCHRITT[d][0], z[1] + SCHRITT[d][1]) in frei else z)
                      for z in self.zellen for d in range(4)}
        self.erlaubt = {(r, c): [0, 1, 2, 3] for r in range(10) for c in range(10)}      # Zellen ohne Zustand (Regal, abgeschnitten): alles erlaubt
        self.erlaubt.update({z: ([d for d in range(4) if self.folge[z, d] != z] or [0, 1, 2, 3]) for z in self.zellen})
        self.p = w.p

    def nr(self, z):
        return 10 * z[0] + z[1]

    def guete(self, q, lauf, seed):
        """Regel: unter den erlaubten Richtungen mit Q >= Maximum - 1e-9 die mit der größten festen Priorität; Güte = V(Start) / V*(Start)."""
        pi = {}
        for i, z in enumerate(self.zellen):
            zeile = q.get(z, [0.0] * 4)
            grenze = max(zeile[d] for d in self.erlaubt[z]) - 1e-9
            pi[z] = max((d for d in self.erlaubt[z] if zeile[d] >= grenze), key=lambda d: uniform(seed, 14, lauf, i * 4 + d))

        def wert(aktionen):
            v = {z: 0.0 for z in self.zellen}
            for _ in range(20000):
                delta = 0.0
                for z in self.zellen:
                    if z == self.ziel:
                        continue
                    werte = []
                    for a in aktionen(z):
                        g = 0.0
                        for d, prob in ((a, 1 - self.p), ((a + 1) % 4, self.p / 2), ((a + 3) % 4, self.p / 2)):
                            z2 = self.folge[z, d]
                            g += prob * ((10.0 if z2 == self.ziel and z2 != z else 0.0) + 0.99 * v[z2])
                        werte.append(g)
                    neu = max(werte)
                    delta, v[z] = max(delta, abs(neu - v[z])), neu
                if delta < 1e-11:
                    return v[self.start]
            raise AssertionError("keine Konvergenz")

        return wert(lambda z: [pi[z]]) / wert(lambda z: self.erlaubt[z])


def lerne(w, budget, lauf, seed, q0=None, k=None, alt=(), punkte=()):
    h = Halle(w)
    q = {(r, c): (list(map(float, q0[10 * r + c])) if q0 is not None else [0.0] * 4) for r in range(10) for c in range(10)}      # je Gitterzelle
    speicher, werte = [], []
    if 0 in punkte:
        werte.append(h.guete(q, lauf, seed))
    s, t, ep = h.start, 0, 0

    def ziel_wert(r, z2, ende):
        return r if ende else r + 0.99 * max(q[z2][d] for d in h.erlaubt[z2])

    for g in range(budget):
        z = ep * 80 + t
        wahl = h.erlaubt[s]
        if uniform(seed, 10, lauf, z) < 0.1:
            a = ganzzahl(seed, 11, lauf, z, 4)
            if a not in wahl:
                a = wahl[int(uniform(seed, 51, lauf, g) * len(wahl))]
        else:
            grenze = max(q[s][d] for d in wahl) - 1e-9
            a = max((d for d in wahl if q[s][d] >= grenze), key=lambda d: uniform(seed, 13, lauf, z * 4 + d))
        u = uniform(seed, 12, lauf, z)
        richtung = (a + 1) % 4 if u < h.p / 2 else ((a + 3) % 4 if u < h.p else a)
        s2 = h.folge[s, richtung]
        r = -1.0 + (10.0 if s2 == h.ziel and s2 != s else 0.0)
        ende = s2 == h.ziel
        q[s][a] += 0.5 * (ziel_wert(r, s2, ende) - q[s][a])
        if k is not None:
            speicher.append((s, a, r, s2, ende))
            anzahl = len(alt) + g + 1
            for j in range(g * k, g * k + k):
                i = int(uniform(seed, 41, lauf, j) * anzahl)
                x, b, rr, y, f = alt[i] if i < len(alt) else speicher[i - len(alt)]
                q[x][b] += 0.5 * (ziel_wert(rr, y, f) - q[x][b])
        t, s = t + 1, s2
        if ende or t >= 80:
            s, t, ep = h.start, 0, ep + 1
        if g + 1 in punkte:
            werte.append(h.guete(q, lauf, seed))
    tabelle = np.zeros((100, 4))
    for zelle, zeile in q.items():
        tabelle[h.nr(zelle)] = zeile
    return tabelle, werte


def test_splitmix_referenzwerte():
    assert (splitmix(0, 0), splitmix(0, 1), splitmix(0, 2)) == (0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F)


@pytest.mark.parametrize("h, art, lauf", [(8, "nah", 72), (25, "weit", 230), (16, "regal", 149), (3, "weit", 5)])
@pytest.mark.parametrize("mit_alt", [False, True])
def test_lernschleife_und_guete_gegen_reines_python(h, art, lauf, mit_alt):
    w = W.halle(h)
    q0 = W.alte_tabelle(w) if mit_alt else None
    neu = W.aendern(w, art)
    punkte = (0, 100, 500, 1500, 3000)
    mein = L.lerne_schritte(neu, 3000, lauf=lauf, q0=q0)
    q, werte = lerne(neu, 3000, lauf, 0, q0=q0, punkte=punkte)
    assert np.array_equal(mein["Q"], q)
    assert [mein["guete"][mein["punkte"].index(p)] for p in punkte] == pytest.approx(werte, abs=1e-7)


def test_alte_tabelle_gegen_reines_python():
    """Die alte Tabelle: 40 000 Schritte in der alten Halle mit dem Zufalls-Seed 100 des Lernlaufs."""
    w = W.halle(11)
    q, _ = lerne(w, 40000, w.seed, 100)
    assert np.array_equal(W.alte_tabelle(w), q)


def test_nichts_tun_gegen_reines_python():
    """Güte der alten Regel (nur erlaubte Richtungen, Gleichstand: kleinster Index) in der neuen Halle."""
    for h, art in ((14, "weit"), (16, "regal"), (8, "nah")):
        w = W.halle(h)
        q = W.alte_tabelle(w)
        neu = W.aendern(w, art)
        halle = Halle(neu)
        # Regel mit festem kleinsten Index: Q-Zeile so verschieben, dass die Priorität keine Rolle spielt
        zeilen = {}
        for z in halle.zellen:
            zeile = q[halle.nr(z)]
            beste = max(zeile[d] for d in halle.erlaubt[z]) - 1e-9
            erste = min(d for d in halle.erlaubt[z] if zeile[d] >= beste)
            zeilen[z] = [1.0 if d == erste else 0.0 for d in range(4)]
        assert W.guete_alte_regel(neu, q) == pytest.approx(halle.guete(zeilen, 0, 0), abs=1e-7)


@pytest.mark.parametrize("k", [1, 4])
def test_speicherwiederholung_gegen_reines_python(k):
    """Die gemeinsame Lernschleife kann auch alte Schritte wiederholen (nutzt die Schwester-Demo); hier mit einem kleinen alten Speicher geprüft."""
    w = W.halle(19)
    daten = L.lerne_schritte(w, 300, lauf=w.seed, seed=100, messen=False, aufzeichnen=True)["daten"]
    neu = W.aendern(w, "weit")
    alt = [((int(s) // 10, int(s) % 10), int(a), float(r), (int(s2) // 10, int(s2) % 10), bool(e)) for s, a, r, s2, e in zip(*daten)]
    mein = L.lerne_schritte(neu, 600, lauf=4, k=k, alt=daten, messen=False)
    q, _ = lerne(neu, 600, 4, 0, k=k, alt=alt)
    assert np.array_equal(mein["Q"], q)
