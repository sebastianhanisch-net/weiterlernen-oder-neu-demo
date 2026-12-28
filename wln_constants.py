"""Regler-Grenzen, feste Annahmen, Farben und Presets."""

HALLEN_MAX = 29                 # Hallen 0 bis 29
LAEUFE = 9                      # Läufe je Halle und Verfahren
KLAR = 8                        # „klar schneller/langsamer“: in mindestens so vielen der 9 Läufe
BUDGET = 30000                  # höchstens so viele Schritte je Lauf (30 000 Schritte brauchen wenige Sekunden je Ansicht)
STOP_AB = 3000                  # ein Lauf endet am ersten Prüfpunkt ab hier, sobald er einmal 95 % Güte hatte
PRUEFGRUPPEN = 5                # weitere Neuner-Gruppen, in denen jedes Preset geprüft ist
QUELLEN_SEEDS = (100, 101, 102, 103, 104)      # Lernläufe der alten Tabelle für die Spanne beim Regal

AENDERUNGEN = ("nah", "weit", "regal")
AENDERUNG_NAMEN = {"nah": "Ziel ein paar Felder weiter", "weit": "Ziel weit weg", "regal": "Neues Regal"}
DEFAULT_AENDERUNG, DEFAULT_HALLE = "nah", 8

FARBE_NEU = "#4c78a8"
FARBE_ALT = "#e45756"
FARBE_NICHTS = "#888888"
FARBE_WEG = "#2F6B65"

PRESETS = {
    "Ein paar Felder weiter": {"aenderung": "nah", "halle": 8},
    "Weit weg": {"aenderung": "weit", "halle": 25},
    "Neues Regal": {"aenderung": "regal", "halle": 16},
    "Die alte Regel reicht": {"aenderung": "weit", "halle": 14},
}
PRESET_HELP = {
    "Ein paar Felder weiter": "Halle 8, neues Ziel wenige Schritte vom alten: Die alte Tabelle spart hier viele Schritte.",
    "Weit weg": "Halle 25, neues Ziel weit vom alten: Hier bremst die alte Tabelle.",
    "Neues Regal": "Halle 16, ein Regal auf einem kürzesten Weg: Die alte Regel reicht nicht, die alte Tabelle hilft.",
    "Die alte Regel reicht": "Halle 14, Ziel weit weg und trotzdem kein Umlernen nötig: unter den 3 Hallen dieser Art die mit der höchsten Güte.",
}
