"""Gemeinsame Vorbereitung: Wurzelordner im Importpfad und die Mini-Halle „Flur“ aus dem Handbeispiel."""

import os
import sys
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from wln_change import mit_ziel  # noqa: E402
from wln_world import neue_welt  # noqa: E402


@pytest.fixture
def flur():
    """Fünf Felder in einer Reihe (0 bis 4), ohne Rutschen. Alte Halle: Ziel in Feld 4. Neue Halle: Ziel in Feld 0. Gestartet wird in Feld 2."""
    alt = neue_welt(1, 5, seed=0, anteil=0.0)
    return replace(alt, start=2), replace(mit_ziel(alt, 0), start=2)
