"""Erzeugt `wln_daten.json` (Messreihen über 30 Hallen) bzw. prüft sie.

    python tools/wln_erzeugen.py                        # alle Abschnitte rechnen und schreiben
    python tools/wln_erzeugen.py --nur haupt presets    # nur diese Abschnitte
    python tools/wln_erzeugen.py --check                # alles neu rechnen und mit der Datei vergleichen
    python tools/wln_erzeugen.py --check --nur quellen

Ein Rechenprozess, ein BLAS-Thread. Laufzeit für alles: je nach Rechner rund eine Stunde oder mehr."""

import json
import math
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import wln_messung as M  # noqa: E402

DATEI = WURZEL / "wln_daten.json"


def vergleiche(neu, alt, pfad, fehler):
    """Struktur und Zahlen: ganze Zahlen und Texte exakt, Gleitkommazahlen (Güte aus einem linearen System) mit Toleranz."""
    if isinstance(alt, dict):
        if not isinstance(neu, dict) or set(neu) != set(alt):
            fehler.append(f"{pfad}: andere Schlüssel")
            return
        for k in alt:
            vergleiche(neu[k], alt[k], f"{pfad}/{k}", fehler)
    elif isinstance(alt, list):
        if not isinstance(neu, list) or len(neu) != len(alt):
            fehler.append(f"{pfad}: andere Länge")
            return
        for i, (a, b) in enumerate(zip(neu, alt)):
            vergleiche(a, b, f"{pfad}[{i}]", fehler)
    elif isinstance(alt, float):
        if not isinstance(neu, (int, float)) or not math.isclose(neu, alt, rel_tol=1e-6, abs_tol=1e-9):
            fehler.append(f"{pfad}: {neu} statt {alt}")
    elif neu != alt:
        fehler.append(f"{pfad}: {neu!r} statt {alt!r}")


def lies():
    return json.loads(DATEI.read_text(encoding="utf-8")) if DATEI.exists() else {}


def main(argv):
    pruefen = "--check" in argv
    namen = [a for a in argv if not a.startswith("--")] or list(M.ABSCHNITTE)
    daten, fehler = lies(), []
    for name in namen:
        t = time.perf_counter()
        neu = json.loads(json.dumps(M.ABSCHNITTE[name]()))
        print(f"{name}: {time.perf_counter() - t:.0f} s", flush=True)
        if pruefen:
            vergleiche(neu, daten.get(name), name, fehler)
        else:
            daten = lies()
            daten[name] = neu
            DATEI.write_text(json.dumps(daten, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    for f in fehler[:40]:
        print("FEHLER", f)
    print(f"GESAMT: {len(fehler)} Abweichungen")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
