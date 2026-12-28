"""Die Auswertung einer Ansicht (9 Läufe je Verfahren), die Verdikte (reine Funktionen) und die Sätze über die 30 Hallen aus `wln_daten.json`."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

import wln_constants as C
import wln_lernen as L
import wln_welten as W

DATEI = Path(__file__).resolve().parent / "wln_daten.json"


# ---------------------------------------------------------------- Zahlen als Text

def ganz(x) -> str:
    """Ganze Zahl mit Leerzeichen als Tausendertrennung: 30 000."""
    return f"{int(round(x)):,}".replace(",", " ")


def komma(x, stellen=1) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")


def schritte_text(x, budget=C.BUDGET) -> str:
    """Schrittzahl; über dem Budget: nie erreicht."""
    return f"mehr als {ganz(budget)}" if x > budget else ganz(x)


# ---------------------------------------------------------------- eine Ansicht

@dataclass(frozen=True)
class Settings:
    aenderung: str = C.DEFAULT_AENDERUNG
    halle: int = C.DEFAULT_HALLE


@dataclass
class Analysis:
    settings: Settings
    alt_w: object
    neu_w: object
    weg: list               # Zellen des Wegs der alten Regel in der alten Halle
    nichts: float           # Güte der alten Regel in der neuen Halle
    auf_dem_weg: object     # bei 'regal': liegt das neue Regal auf dem Weg der alten Regel (sonst None)
    laeufe_neu: list        # je Lauf die Schritte bis 95 %
    laeufe_alt: list
    s_neu: int              # Median aus den 9 Läufen
    s_alt: int
    urteil: str             # 'schneller' | 'langsamer' | 'unklar' (alte Tabelle gegen neu)
    punkte: list            # gemeinsame Schrittachse der Kurven
    kurve_neu: list         # Median-Güte je Schritt über die 9 Läufe
    kurve_alt: list


def kurven(ergebnisse):
    """Median der Güte je Prüfpunkt über die Läufe; ein Lauf, der früher endete, zählt danach mit seinem letzten Wert."""
    laengster = max(ergebnisse, key=lambda e: len(e["punkte"]))
    punkte = laengster["punkte"]
    voll = [list(e["guete"]) + [e["guete"][-1]] * (len(punkte) - len(e["guete"])) for e in ergebnisse]
    return punkte, np.median(np.array(voll), axis=0).tolist()


def _auf_punkte(punkte_a, werte_a, punkte_b, werte_b):
    """Zwei Kurven auf dieselbe (längere) Achse: die kürzere behält danach ihren letzten Wert."""
    if len(punkte_a) >= len(punkte_b):
        return punkte_a, werte_a, werte_b + [werte_b[-1]] * (len(punkte_a) - len(punkte_b))
    return punkte_b, werte_a + [werte_a[-1]] * (len(punkte_b) - len(punkte_a)), werte_b


def analyse(settings: Settings) -> Analysis:
    w = W.halle(settings.halle)
    q = W.alte_tabelle(w)
    neu_w = W.aendern(w, settings.aenderung)
    erg = {}
    for name, q0 in (("neu", None), ("alt", q)):
        erg[name] = [L.lerne_schritte(neu_w, C.BUDGET, lauf=C.LAEUFE * w.seed + r, q0=q0, stop=(L.SCHWELLE, C.STOP_AB)) for r in range(C.LAEUFE)]
    s = {name: [L.schritte_bis(e["punkte"], e["guete"]) for e in es] for name, es in erg.items()}
    punkte_neu, kurve_neu = kurven(erg["neu"])
    punkte_alt, kurve_alt = kurven(erg["alt"])
    punkte, kurve_neu, kurve_alt = _auf_punkte(punkte_neu, kurve_neu, punkte_alt, kurve_alt)
    return Analysis(
        settings, w, neu_w, W.wahrscheinlichster_weg(w, W.regel_aus_tabelle(w, q)), W.guete_alte_regel(neu_w, q),
        bool(W.regal_auf_dem_weg(w, neu_w, q)) if settings.aenderung == "regal" else None,
        s["neu"], s["alt"], int(np.median(s["neu"])), int(np.median(s["alt"])), L.urteil(s["alt"], s["neu"], C.KLAR),
        punkte, kurve_neu, kurve_alt,
    )


# ---------------------------------------------------------------- Verdikt

def prozent_guete(g: float) -> str:
    """Güte in Prozent mit einer Nachkommastelle; unter der Schwelle wird nie auf 95,0 % aufgerundet."""
    p = round(g * 1000) / 10
    if not reicht(g) and p >= 100 * L.SCHWELLE:
        p = 94.9
    return komma(p, 1) + " %"


def reicht(nichts: float) -> bool:
    """„Nichts tun“ reicht: Die alte Regel hat in der neuen Halle schon mindestens 95 % Güte."""
    return nichts >= L.SCHWELLE - 1e-12


def verdict_aenderung(art: str, nichts: float, s_neu: int, s_alt: int, urteil: str, auf_dem_weg=None, budget: int = C.BUDGET) -> tuple[str, str]:
    """Verdikt als (Art, Text): a) nichts tun reicht, e) 95 % nicht erreicht, b) Mitnehmen hilft, c) Mitnehmen bremst, d) kein klarer Unterschied."""
    if reicht(nichts):
        if art == "regal":
            grund = ("Das neue Regal liegt nicht auf ihrem Weg." if not auf_dem_weg
                     else "Ihr alter Weg führt dorthin; sie nimmt dort die nächstbeste erlaubte Richtung der alten Tabelle.")
            return "info", f"Hier braucht es kein Umlernen: Die alte Regel kommt trotz neuem Regal noch gut ans Ziel. {grund}"
        return "info", "Hier braucht es kein Umlernen: Die alte Regel kommt schon gut ans neue Ziel."
    x, y = schritte_text(s_alt, budget), schritte_text(s_neu, budget)
    if s_neu > budget or s_alt > budget:
        wer = "beide Verfahren" if (s_neu > budget and s_alt > budget) else ("„neu“" if s_neu > budget else "die alte Tabelle")
        return "warning", f"95 % Güte wird in {ganz(budget)} Schritten nicht erreicht ({wer}): mit alter Tabelle {x} Schritte, neu {y}."
    if urteil == "schneller":
        return "success", f"Mitnehmen hilft: {x} statt {y} Schritte."
    if urteil == "langsamer":
        return "warning", f"Mitnehmen bremst: {x} statt {y} Schritte."
    return "info", f"Kein klarer Unterschied; die Läufe streuen. Mit alter Tabelle {x} Schritte, neu {y} (Median)."


# ---------------------------------------------------------------- 30 Hallen

def daten() -> dict:
    return json.loads(DATEI.read_text(encoding="utf-8"))


def _je_halle(liste, k=1):
    """Median je Halle aus den Läufen; k = 0, 1, 2 steht für 90, 95, 99 % (haupt), bei den Achsen gibt es nur eine Zahl je Lauf."""
    a = np.array(liste, dtype=float)
    return np.median(a[:, :, k] if a.ndim == 3 else a, axis=1)


def vergleich(neu, alt, k=1) -> dict:
    """Aus den Läufen je Halle: Median über die Hallen (je Halle Median), schneller/gleich/langsamer der alten Tabelle."""
    b, a = _je_halle(neu, k), _je_halle(alt, k)
    return dict(n=len(a), neu=float(np.median(b)), alt=float(np.median(a)), schneller=int((a < b).sum()), gleich=int((a == b).sum()),
                langsamer=int((a > b).sum()))


def klar(neu, alt) -> dict:
    """Zahl der Hallen je Urteil „klar“ (in mindestens 8 von 9 Läufen) bei 95 %."""
    u = [L.urteil([x[1] for x in a], [x[1] for x in b], C.KLAR) for a, b in zip(alt, neu)]
    return {k: u.count(k) for k in ("schneller", "langsamer", "unklar")}


def zusammen(d: dict, art: str) -> dict:
    """Die Zahlen des Satzes über die 30 Hallen: in wie vielen reicht die alte Regel, was gilt in den übrigen."""
    z = d["haupt"][art]
    r = [reicht(g) for g in z["nichts"]]
    rest = [i for i, x in enumerate(r) if not x]
    aus = dict(reicht=sum(r), rest=len(rest), alle=vergleich(z["neu"], z["alt"]), klar=klar(z["neu"], z["alt"]))
    if rest:
        aus["braucht"] = vergleich([z["neu"][i] for i in rest], [z["alt"][i] for i in rest])
    if art == "regal":
        drin = [i for i, x in enumerate(r) if x]
        aus["nicht_auf_dem_weg"] = sum(1 for i in drin if not z["auf_dem_weg"][i])
        aus["weicht_aus"] = sum(1 for i in drin if z["auf_dem_weg"][i])
        spanne = [sum(reicht(g) for g in werte) for werte in d["quellen"].values()]
        aus["spanne"] = (min(spanne), max(spanne))
    return aus


def hallen_wort(n: int) -> str:
    return f"{n} Halle" if n == 1 else f"{n} Hallen"


def satz_hallen(d: dict, art: str) -> str:
    z = zusammen(d, art)
    b = z.get("braucht")
    text = f"**Über 30 Hallen** (je 9 Läufe, Median): In {hallen_wort(z['reicht'])} reicht die alte Regel schon."
    if b:
        text += (f" In den übrigen {z['rest']} braucht „neu“ im Median {ganz(b['neu'])} Schritte, mit alter Tabelle {ganz(b['alt'])}. "
                 f"Die Tabelle ist in {hallen_wort(b['schneller'])} schneller, in {b['gleich']} gleich, in {b['langsamer']} langsamer.")
    if art == "regal":
        lo, hi = z["spanne"]
        text += (f" Von den {z['reicht']} Hallen, in denen sie reicht, liegt das neue Regal in {z['nicht_auf_dem_weg']} gar nicht auf dem Weg der alten Regel, in {z['weicht_aus']} "
                 f"führt ihr Weg dorthin und sie nimmt dort die nächstbeste erlaubte Richtung der alten Tabelle. Wie oft die alte Regel reicht, hängt am Lernlauf der alten Tabelle: {lo} bis {hi} von 30 bei {len(d['quellen'])} Lernläufen.")
    return text


def startfern_zahlen(d: dict) -> dict:
    """Weites Ziel: Lage im Hauptfall und Kontrolle mit mindestens 12 Schritten vom Start."""
    z = d["haupt"]["weit"]
    s = d["startfern"]
    es = np.array(z["ziel_start_schritte"])
    return dict(start_median=float(np.median(es)), nah_am_start=int((es <= 8).sum()), haupt=vergleich(z["neu"], z["alt"]),
                fern=vergleich(s["neu"], s["alt"]), fern_hallen=len(s["halle"]))


def satz_weit(d: dict) -> str:
    z = startfern_zahlen(d)
    h, f = z["haupt"], z["fern"]
    return (f"Die weit verlegten Ziele liegen oft nah am Start (Median {ganz(z['start_median'])} Schritte, in {z['nah_am_start']} von 30 Hallen höchstens 8); "
            f"auch bei startfernen Zielen ist die alte Tabelle langsamer ({f['langsamer']} von {z['fern_hallen']} Hallen), das Verhältnis der Mediane ist aber kleiner: "
            f"Mit mindestens 12 Schritten vom Start (eigene Ziehung der Ziele, {z['fern_hallen']} Hallen) braucht „neu“ im "
            f"Median {ganz(f['neu'])} Schritte, mit alter Tabelle {ganz(f['alt'])} ({komma(f['alt'] / f['neu'])}-mal so viele; ohne diese Bedingung "
            f"{komma(h['alt'] / h['neu'])}-mal).")


def achsen_zahlen(d: dict, art: str) -> dict:
    """Je Variante: Hallen, in denen die alte Tabelle langsamer bzw. schneller ist (3 Läufe je Halle). 'voreinstellung' ist α 0,5, ε 0,1, Anfangswert 0."""
    a = d["achsen"][art]
    basis_alt = a["voreinstellung"]["alt"]
    aus = {}
    for name, e in a.items():
        alt = e["alt"] if e["alt"] else basis_alt      # anderer Anfangswert: nur „neu“ ändert sich
        aus[name] = vergleich(e["neu"], alt)
    return aus


NAMEN_ACHSEN = {"alpha=0.1|eps=0.1": "α = 0,1", "alpha=1|eps=0.1": "α = 1", "alpha=0.5|eps=0.02": "ε = 0,02", "alpha=0.5|eps=0.3": "ε = 0,3",
                "q0=10": "Anfangswert 10", "q0=-5": "Anfangswert −5", "q0=-20": "Anfangswert −20", "q0=-100": "Anfangswert −100", "ziehung2": "zweite Ziehung des Ziels"}


def satz_achsen(d: dict, art: str) -> str:
    """Wie stabil ist das Ergebnis gegen die versteckten Einstellungen (Hallenzahl, in denen die Tabelle schneller bzw. langsamer ist)."""
    z = achsen_zahlen(d, art)
    z.pop("voreinstellung")
    zusatz = " Der andere Anfangswert gilt nur für die Tabelle von „neu“."
    richtung = "langsamer" if art == "weit" else "schneller"
    werte = {NAMEN_ACHSEN[k]: v[richtung] for k, v in z.items()}
    lo, hi = min(werte.values()), max(werte.values())
    if art != "weit":
        wie_viele = "allen 30 Hallen" if lo == hi == 30 else f"{lo} bis {hi} von 30 Hallen"
        return f"Andere Einstellungen ({', '.join(werte)}; 3 Läufe): Die Tabelle ist in {wie_viele} schneller.{zusatz}"
    schwach = [f"{k}: {v}" for k, v in werte.items() if v < 25]
    stark = [v for v in werte.values() if v >= 25]
    text = f"Andere Einstellungen (3 Läufe): Die Tabelle ist in {min(stark)} bis {max(stark)} von 30 Hallen langsamer" if stark else "Andere Einstellungen (3 Läufe):"
    if schwach:
        text += f"; schwächer ist der Nachteil bei {', '.join(schwach)} (Zahl der Hallen, in denen sie langsamer ist)"
    return text + "." + zusatz


def schwellen_zahlen(d: dict, art: str) -> dict:
    z = d["haupt"][art]
    return {s: vergleich(z["neu"], z["alt"], k) for k, s in enumerate((90, 95, 99))}


def satz_schwellen(d: dict, art: str) -> str:
    """Bleibt die Richtung (Median über die Hallen) gleich, wenn die Schwelle 90 oder 99 % statt 95 % ist?"""
    z = schwellen_zahlen(d, art)
    richtung = {s: (v["alt"] > v["neu"]) - (v["alt"] < v["neu"]) for s, v in z.items()}
    if len(set(richtung.values())) == 1:
        return "Mit 90 % oder 99 % statt 95 % ist die Richtung über die 30 Hallen dieselbe."
    andere = " und ".join(f"{s} %" for s in (90, 99) if richtung[s] != richtung[95])
    return f"Bei {andere} statt 95 % ist die Richtung über die 30 Hallen eine andere."
