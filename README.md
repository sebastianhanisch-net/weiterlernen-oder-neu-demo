# Weiterlernen oder neu anfangen? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-weiterlernen-oder-neu-demo.streamlit.app/)**

Erstes Stück der Reihe **Umlernen** in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Ein Lagerroboter hat in einer Halle mit 10 × 10 Feldern gelernt, zum Ziel zu fahren. Dann ändert sich etwas: Das Ziel rückt woandershin, oder ein Regal kommt dazu.

## Warum dieses Problem

Nach einer Änderung liegt es nahe, mit dem Gelernten weiterzumachen. Ob das hilft, hängt davon ab, was sich geändert hat, und oft muss gar nicht umgelernt werden. Die Demo stellt deshalb zwei Fragen: Kommt die alte Regel schon zurecht? Und wenn nicht: alte Q-Tabelle mitnehmen oder neu anfangen?

## Modell

* Halle 10 × 10, Regale etwa 22 % (Zufalls-Seed der Halle, Hallen 0 bis 29), Start unten links, Ziel oben rechts. Vier Richtungen; in 10 % der Schritte rutscht der Roboter quer (je 5 %). Der Roboter fährt nie gegen ein Regal, das er neben sich sieht; rutschen kann er trotzdem dagegen. Das gilt beim Lernen, bei der alten Regel und im Vergleichsmaß.
* Punkte beim Lernen: −1 je Schritt, +10 am Ziel, γ = 0,99. Q-Learning mit α = 0,5 und ε = 0,1.
* **Änderungen:** *ein paar Felder weiter* (neues Ziel 1 bis 4 Schritte vom alten, kürzester Weg), *weit weg* (in der vom alten Ziel weiter entfernten Hälfte), *neues Regal* (auf einem kürzesten Weg).
* **Güte:** Welchen Teil des bestmöglichen Werts am Ziel die Regel vom Start aus erreicht (10 Punkte am Ziel, je Schritt 1 % weniger), exakt ausgerechnet. 95 % heißt ungefähr: höchstens 5 Schritte Umweg.

## Methodik

* **Alte Tabelle:** Q-Learning in der unveränderten Halle, 40 000 Schritte. **Nichts tun:** ohne Umlernen die alte Tabelle weiterfahren; führt ihre Richtung gegen das neue Regal, nimmt sie die nächstbeste erlaubte.
* **Neu** (Tabelle aus Nullen) gegen **mit alter Tabelle**: je 9 Läufe mit gleichen Zufalls-Seeds, verglichen werden die Schritte bis 95 % Güte (Median). Ein Lauf in der App endet am ersten Prüfpunkt ab 3 000 Schritten, sobald 95 % erreicht waren; in der Messreihe über die 30 Hallen erst ab 10 000 Schritten und nach 99 % (damit auch die Schwellen 90 und 99 % messbar sind). Spätestens endet jeder Lauf nach 30 000 Schritten. Die Güte wird nur an Prüfpunkten gemessen (alle 100 Schritte bis 3 000, alle 250 bis 10 000, dann alle 1 000): „100“ heißt höchstens 100.
* **Klar** schneller oder langsamer heißt: in mindestens 8 der 9 Läufe.
* Die Schritte in der alten Halle zählen nicht mit. Die alte Tabelle ist nicht geschenkt, sie ist nur schon da.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen: 30 Hallen, je Halle der Median aus 9 Läufen (`tools/wln_erzeugen.py`, Ergebnis in `wln_daten.json`, Belege in `tests/test_claims.py`).

| Änderung | alte Regel reicht schon (Güte ≥ 95 %) | dort, wo nicht: neu | mit alter Tabelle | Hallen schneller / gleich / langsamer |
|---|---|---|---|---|
| Neues Regal | 21 von 30 | 3 500 | 100 | 9 / 0 / 0 |
| Ziel ein paar Felder weiter | 9 von 30 | 2 300 | 100 | 21 / 0 / 0 |
| Ziel weit weg | 3 von 30 | 900 | 2 600 | 1 / 2 / 24 |

* Über alle 30 Hallen: Regal 3 375 (neu) gegen 0 (alte Tabelle), ein paar Felder weiter 2 300 gegen 100 (beide in 30 Hallen schneller), weit weg 750 gegen 2 550 (schneller 4, gleich 2, langsamer 24; klar schneller 2, klar langsamer 22).
* **Schwelle:** Mit 90 % oder 99 % statt 95 % ist die Richtung des Medians dieselbe. Bei 99 % und „ein paar Felder weiter“ ist die alte Tabelle in 3 Hallen langsamer.
* **Regal, warum die alte Regel oft reicht:** Von den 21 Hallen liegt das neue Regal in 18 gar nicht auf dem Weg der alten Regel (ohne Rutschen gerechnet), in 3 führt ihr Weg dorthin; sie nimmt dort die nächstbeste erlaubte Richtung der alten Tabelle und kommt trotzdem gut an. Der kürzeste Weg wird nur in 4 von 30 Hallen länger (um 2 Schritte). Wie oft die alte Regel reicht, hängt am Lernlauf der alten Tabelle: 16 bis 23 von 30 bei 5 Lernläufen.
* **Weit weg liegt oft nah am Start:** Die verlegten Ziele sind im Median 12 Schritte vom alten Ziel (9 bis 18), aber nur 8 vom Start (in 17 Hallen höchstens 8). Auch bei startfernen Zielen ist die alte Tabelle langsamer (26 von 28 Hallen), das Verhältnis der Mediane ist aber kleiner: Mit mindestens 12 Schritten vom Start (eigene Ziehung der Ziele, 28 Hallen) braucht „neu“ 2 050 Schritte, mit alter Tabelle 3 500 (1,7-mal so viele; ohne diese Bedingung 3,4-mal).
* **Andere Einstellungen** (3 Läufe je Halle): „Ein paar Felder weiter“: die alte Tabelle ist in 30 von 30 Hallen schneller bei α 0,1 und 1,0, ε 0,02 und 0,3, zweiter Ziehung des Ziels und Anfangswert von „neu“ 10, −5, −20, −100. „Weit weg“: die alte Tabelle ist in 25 bis 27 Hallen langsamer bei α 0,1, ε 0,02 und 0,3, zweiter Ziehung und Anfangswert −5 und −20; schwächer bei α 1,0 (21), Anfangswert −100 (18) und 10 (17). Regal: in 30 von 30 Hallen schneller bei Anfangswert 10, −5, −20 und −100.

**Presets** (Schritte neu / mit alter Tabelle): „Ein paar Felder weiter“ (Halle 8) 2 300 / 100; „Weit weg“ (Halle 25) 800 / 2 500; „Neues Regal“ (Halle 16) 3 500 / 100; „Die alte Regel reicht“ (weit, Halle 14): die alte Regel hat schon 99,8 % Güte. Die ersten drei zeigen dasselbe Urteil in 5 weiteren Gruppen zu je 9 Läufen.

## Ehrliche Grenzen

* Nur 10 × 10 Felder, Rutschen p = 0,1, α = 0,5; die Zahlen gelten für diesen Simulator.
* Genau eine Änderung, und der Roboter lernt sofort danach um. Wie man eine Änderung bemerkt, kommt nicht vor.
* Die alte Tabelle stammt aus einem Lernlauf über 40 000 Schritte; wie oft die alte Regel nach einem neuen Regal reicht, schwankt mit diesem Lauf.
* Ob die alte Tabelle hilft, hängt davon ab, was sich geändert hat: Beim weiten Ziel bremst sie meist, aber nicht in jeder Halle.

## Befunde und Korrekturen gegenüber dem Plan

* Die geplanten Kernzahlen wurden mit der App-Lernschleife neu gerechnet und sind unverändert.
* Die Kontrolle mit startfernen Zielen wurde neu gemessen (9 Läufe, 28 Hallen): 2 050 gegen 3 500, also 1,7-mal; der Plan nannte etwa 1,7-fach aus einer Messung mit 3 Läufen.
* Bei 99 % statt 95 % bleibt die Richtung des Medians gleich, einzelne Hallen drehen (3 bei „ein paar Felder weiter“).

## Verifikation

* **Zweiter Rechenweg** (`tests/test_oracle_weiterlernen_oder_neu.py`): eigene Lernschleife in reinem Python mit eigenem SplitMix64, Güte mit Gauß-Seidel statt linearem Gleichungssystem.
* **Handbeispiel:** Flur mit fünf Feldern, das Ziel wandert von Feld 4 nach Feld 0: mit alten Werten 18 Schritte bis zum neuen Ziel, ohne 12 (bei Gleichstand gewinnt die Richtung mit dem kleinsten Index). Wählt man bei Gleichstand zufällig wie die Demo, sind es in 200 Läufen 10 bis 18 gegen 2 bis 14 Schritte.
* **Fahrverbot:** Keine Regel und kein Lernschritt wählt eine Richtung gegen Rand oder Regal.
* **Zahlen:** `tools/wln_erzeugen.py --check` rechnet alle Messreihen neu; `tests/test_claims.py` rechnet Stichproben und prüft diesen Text.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `wln_lernen.py` | Lernschleife (Q-Learning mit Fahrverbot) und Güte |
| `wln_welten.py` | Hallen, Änderungen, alte Tabelle, alte Regel |
| `wln_evaluation.py` | Auswertung einer Ansicht, Verdikte, Sätze über die 30 Hallen |
| `wln_messung.py`, `tools/wln_erzeugen.py`, `wln_daten.json` | Messreihen über 30 Hallen |
| `wln_world.py`, `wln_change.py`, `wln_solver.py`, `wln_rng.py`, `wln_grid.py` | gemeinsamer Kern der Reihe (Halle, Änderungen, Lösung, Zufall, Hallenbild) |
| `wln_visualization.py`, `wln_pdf_export.py`, `wln_presets.py`, `wln_constants.py`, `wln_layout.py` | Bilder, PDF, Presets und Permalink, Konstanten, fester Kopf |
| `modul_frisch.py` | lädt geänderte Module nach einem Update neu |
| `tests/` | Tests |

## Bewusst nicht umgesetzt

* Der Fall, dass die Welt nach der Änderung einfacher wird (Regal weg).
* Andere Hallengrößen, andere Rutschwahrscheinlichkeiten, ein Regler für α.
* Reward Shaping als Vergleichsverfahren: siehe [Shaping als Anfangswert](https://sebastianhanisch-shaping-anfangswert-demo.streamlit.app/).
* Verwandt: [Zähler oder Optimismus](https://sebastianhanisch-zaehler-oder-optimismus-demo.streamlit.app/), [Verhaltensklonen](https://sebastianhanisch-verhaltensklonen-demo.streamlit.app/), [DAgger](https://sebastianhanisch-dagger-demo.streamlit.app/), [POET](https://sebastianhanisch-poet-demo.streamlit.app/) und [Dualer Simplex und Neuoptimierung](https://sebastianhanisch-dualer-simplex-demo.streamlit.app/).

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
