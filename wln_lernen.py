"""Lernschleife und Güte: Q-Learning mit Fahrverbot, optional mit Speicher (Wiederholung alter Schritte), und die exakt ausgerechnete Güte einer Regel.
In den Demos der Linie „Umlernen“ gleich aufgebaut.

Q-Tabellen und Speicher stehen je GITTERZELLE (0..99), damit eine Tabelle aus der alten Halle auch nach einem neuen Regal passt (die Zustände werden dort neu
nummeriert). Der i-te Zufallswert hängt nur von (Zufalls-Seed, Strom, Lauf, Zähler) ab; der Zähler ist Fahrt * 80 + Schritt in der Fahrt."""

import numpy as np

import wln_rng as rng
from wln_change import BEL, erlaubt, loese_erlaubt
from wln_world import Belohnung, rutsch_richtung

GROESSE = 10
NZ = GROESSE * GROESSE      # Gitterzellen
TEP = 80                    # Schritte je Fahrt
BLOCK = 32                  # Fahrten, deren Zufallswerte auf einmal gezogen werden (nur Tempo: die Zähler bleiben gleich)
ALPHA, EPS = 0.5, 0.1       # Schrittweite und Anteil der Zufallsschritte
TIE = 1e-9
SCHWELLE = 0.95             # „gut genug“: 95 % Güte
MESS = Belohnung(schritt=0.0, ziel=10.0, gamma=0.99)      # Gütemaß: 10 Punkte am Ziel, je Schritt 1 % weniger
STROM_REPLAY = 41           # Ziehen aus dem Speicher
STROM_ERSATZ = 51           # Ersatz für eine verbotene Zufallsaktion


def zellnr(w):
    """Gitterindex (0..99) je Zustand der Halle w."""
    return np.array([r * GROESSE + c for (r, c) in w.zellen], dtype=np.int64)


def erlaubt_zellen(w):
    """(100, 4) bool: das Fahrverbot je Gitterzelle (Regalzellen: alles erlaubt, sie werden nie betreten)."""
    out = np.ones((NZ, 4), dtype=bool)
    out[zellnr(w)] = erlaubt(w)
    return out


def gierige_politik(q, prio):
    """Unter den Aktionen mit Q >= Maximum - TIE die mit der größten Priorität. q, prio (n, 4)."""
    mask = q >= q.max(axis=-1, keepdims=True) - TIE
    return np.where(mask, prio, -1.0).argmax(axis=-1)


def v_stern(w):
    """Bestmöglicher Wert am Start unter dem Gütemaß, mit Fahrverbot."""
    return float(loese_erlaubt(w, MESS)[0][w.start])


class Guete:
    """Güte einer Regel: V_regel(Start) / V*(Start) unter dem Gütemaß, exakt (lineares Gleichungssystem), je Regel zwischengespeichert.
    Gleichstände zwischen Aktionen einer Tabelle entscheidet eine je Lauf feste Priorität."""

    def __init__(self, w, lauf=0, prio_seed=0):
        self.w = w
        self.z = zellnr(w)
        self.prio = rng.uniform(prio_seed, rng.STROM_PRIORITAET, lauf, np.arange(w.n * 4)).reshape(w.n, 4)
        self.r = MESS.tabelle(w) @ w.W.T
        self.maske = erlaubt(w)
        self.vstar = v_stern(w)
        self.cache = {}

    def von_politik(self, pi):
        """pi (n,): Aktion je Zustand der Halle."""
        key = pi.tobytes()
        if key not in self.cache:
            n, ar = self.w.n, np.arange(self.w.n)
            v = np.linalg.solve(np.eye(n) - MESS.gamma * self.w.P[ar, pi], self.r[ar, pi])
            self.cache[key] = float(v[self.w.start] / self.vstar)
        return self.cache[key]

    def von_tabelle(self, q_zellen):
        """Güte der gierigen Regel zu einer Tabelle je Gitterzelle (100, 4)."""
        q = np.where(self.maske, np.asarray(q_zellen, dtype=float)[self.z], -1e18)
        return self.von_politik(gierige_politik(q, self.prio).astype(np.int64))


def pruefpunkte(budget):
    """Schrittzahlen, an denen die Güte gemessen wird: alle 100 bis 3000, alle 250 bis 10 000, danach alle 1000."""
    p, t = [0], 0
    while t < budget:
        t += 100 if t < 3000 else (250 if t < 10000 else 1000)
        p.append(min(t, budget))
    return sorted(set(p))


def schritte_bis(punkte, guete, schwelle=SCHWELLE):
    """Erster Prüfpunkt mit Güte >= schwelle; nie erreicht: letzter Prüfpunkt + 1."""
    for p, g in zip(punkte, guete):
        if g >= schwelle - 1e-12:
            return int(p)
    return int(punkte[-1]) + 1


def _listen(w, bel):
    """Halle als Listen je Gitterzelle: Folgezelle und Belohnung je tatsächlicher Richtung, Endzelle, Startzelle."""
    z = zellnr(w)
    bew = np.tile(np.arange(NZ)[:, None], (1, 4))
    bew[z] = z[w.bewegung]
    R = np.zeros((NZ, 4))
    R[z] = bel.tabelle(w)
    term = np.zeros(NZ, dtype=bool)
    term[z] = w.endzustand
    return bew.tolist(), R.tolist(), term.tolist(), int(z[w.start])


def lerne_schritte(w, budget, lauf=0, seed=0, alpha=ALPHA, eps=EPS, q0=None, k=None, alt=None, aufzeichnen=False, messen=True, stop=None, bel=BEL):
    """Ein Q-Learning-Lauf über `budget` Schritte in der Halle w (Fahrverbot: auch Zufallsschritte und Zielwerte nur über erlaubte Aktionen).

    q0: Starttabelle (100, 4) oder Zahl (ohne: null). k: so viele Wiederholungs-Updates je Schritt aus dem Speicher (None: kein Speicher).
    alt: (s, a, r, s2, ende) alter Schritte je Gitterzelle; sie werden gleich oft gezogen wie die neuen.
    stop: (schwelle, ab) beendet den Lauf am ersten Prüfpunkt >= ab, sobald die Güte einmal >= schwelle war.
    Rückgabe: punkte, guete (Güte an den Prüfpunkten), Q (100, 4), daten (bei aufzeichnen: die eigenen Schritte)."""
    bew, R, term, start = _listen(w, bel)
    Q = [[0.0] * 4 for _ in range(NZ)]
    if q0 is not None:
        Q = (np.zeros((NZ, 4)) + q0).tolist()
    gamma = bel.gamma
    punkte = pruefpunkte(budget)
    mess = Guete(w, lauf, seed) if messen else None
    guete, pk = [], 0
    erl = [[i for i in range(4) if zeile[i]] for zeile in erlaubt_zellen(w).tolist()]
    u_ersatz = rng.uniform(seed, STROM_ERSATZ, lauf, np.arange(budget)).tolist()
    if messen:
        guete.append(mess.von_tabelle(Q))
        pk = 1

    U_rep, speicher, alt_liste = None, [], []
    if k is not None:
        U_rep = rng.uniform(seed, STROM_REPLAY, lauf, np.arange(budget * k)).tolist()
        if alt is not None:
            alt_liste = list(zip(*[np.asarray(x).tolist() for x in alt]))
    n_alt = len(alt_liste)
    rec = [] if aufzeichnen else None

    vier = np.arange(4, dtype=np.uint64)[None, :]
    richtungen = np.arange(4)[None, :]
    s, t, ep, ab = start, 0, 0, 0
    muenze = zufall = richtung = tiebreak = None
    for g in range(budget):
        if t == 0:                                   # neue Fahrt; ab: Beginn ihrer 80 Werte im Block
            ab = (ep % BLOCK) * TEP
        if t == 0 and ab == 0:
            z = np.uint64(ep * TEP) + np.arange(BLOCK * TEP, dtype=np.uint64)
            muenze = rng.uniform(seed, rng.STROM_ERKUNDEN, lauf, z).tolist()
            zufall = rng.ganzzahl(seed, rng.STROM_ZUFALLSAKTION, lauf, z, 4).tolist()
            rutsch = rng.uniform(seed, rng.STROM_RUTSCHEN, lauf, z)
            richtung = rutsch_richtung(richtungen, rutsch[:, None], w.p, "quer").tolist()          # [Schritt][Aktion] -> Richtung
            tiebreak = rng.uniform(seed, rng.STROM_TIEBREAK, lauf, z[:, None] * np.uint64(4) + vier).tolist()
        q, wahl = Q[s], erl[s]
        if muenze[ab + t] < eps:
            a = zufall[ab + t]
            if a not in wahl:
                a = wahl[int(u_ersatz[g] * len(wahl))]
        else:
            grenze = max(map(q.__getitem__, wahl)) - TIE
            beste, a, tie = -1.0, 0, tiebreak[ab + t]
            for i in wahl:
                if q[i] >= grenze and tie[i] > beste:
                    beste, a = tie[i], i
        d = richtung[ab + t][a]
        s2, r = bew[s][d], R[s][d]
        e = term[s2]
        ziel = r if e else r + gamma * max(map(Q[s2].__getitem__, erl[s2]))
        q[a] += alpha * (ziel - q[a])
        if rec is not None:
            rec.append((s, a, r, s2, e))
        if k is not None:
            speicher.append((s, a, r, s2, e))
            anzahl = n_alt + g + 1
            for j in range(g * k, g * k + k):
                i = int(U_rep[j] * anzahl)
                x, b, rr, y, f = alt_liste[i] if i < n_alt else speicher[i - n_alt]
                zz = rr if f else rr + gamma * max(map(Q[y].__getitem__, erl[y]))
                qx = Q[x]
                qx[b] += alpha * (zz - qx[b])
        t += 1
        s = s2
        if e or t >= TEP:
            s, t = start, 0
            ep += 1
        if messen and pk < len(punkte) and g + 1 == punkte[pk]:
            guete.append(mess.von_tabelle(Q))
            pk += 1
            if stop is not None and g + 1 >= stop[1] and max(guete) >= stop[0]:
                break
    daten = None
    if rec is not None:
        sp = list(zip(*rec))
        daten = (np.array(sp[0], np.int64), np.array(sp[1], np.int64), np.array(sp[2], float), np.array(sp[3], np.int64), np.array(sp[4], bool))
    return dict(punkte=punkte[:len(guete)], guete=guete, Q=np.array(Q), daten=daten)


def urteil(a, b, mind=8):
    """Vergleich zweier Verfahren über gepaarte Läufe (Schrittzahlen, gleiche Lauf-Seeds): 'schneller' (a braucht in >= mind Läufen weniger Schritte als b),
    'langsamer' (in >= mind Läufen mehr) oder 'unklar'."""
    a, b = np.asarray(a), np.asarray(b)
    if int((a < b).sum()) >= mind:
        return "schneller"
    if int((a > b).sum()) >= mind:
        return "langsamer"
    return "unklar"
