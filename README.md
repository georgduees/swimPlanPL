# Swim Plan PL

Eine sauber strukturierte Sammlung datengetriebener Schwimm-Workout-Karten und Sammel-PDFs auf Basis der **Pushing Limits Trainings**.

## Was dieses Repository enthält

Dieses Projekt erzeugt aus einer einzigen kanonischen JSON-Datei mehrere druckbare Workout-Formate:
- `A5` für kompakte Trainingskarten
- `A6` für besonders gut lesbare Karten
- `A7` für sehr kompakte Pooldeck- oder Flaschenformate

Alle Formate gibt es als:
- Farbversion (`clean`)
- Graustufen-/Druckversion (`print`)

Zusätzlich werden komplette Sammel-PDFs mit klickbarem Inhaltsverzeichnis erzeugt.

## Datenquelle

Die fachliche Grundlage sind die **Pushing Limits Trainings**.

Technische Source of Truth im Repository:
- [data/swim-workouts-final.json](data/swim-workouts-final.json)

Nur diese Datei soll für die Workout-Erzeugung verwendet werden.

## Vorschau

<p align="center">
	<img src="output/templates/a6-super-005.png" alt="A6 Workout Vorschau" width="48%" />
	<img src="output/templates/a7-workout-scan-006.png" alt="A7 Workout Vorschau" width="48%" />
</p>

<p align="center">
	<img src="output/templates/a7-workout-print-scan-006.png" alt="A7 Print Vorschau" width="48%" />
	<img src="output/templates/a6-super-001.png" alt="A6 Inhaltsverzeichnis Vorschau" width="48%" />
</p>

## Repository-Struktur

### Quellcode
- [scripts](scripts)

Enthält die Generatoren und Hilfsskripte:
- [scripts/generate_all_workouts_atomic.py](scripts/generate_all_workouts_atomic.py)
- [scripts/generate_all_workouts_a6.py](scripts/generate_all_workouts_a6.py)
- [scripts/generate_all_workouts_a7.py](scripts/generate_all_workouts_a7.py)
- [scripts/generate_a6_test.py](scripts/generate_a6_test.py)
- [scripts/generate_a7_test.py](scripts/generate_a7_test.py)
- [scripts/sync_atomic_templates_from_workouts.py](scripts/sync_atomic_templates_from_workouts.py)
- [scripts/export_workout_block_catalog.py](scripts/export_workout_block_catalog.py)

### Daten
- [data](data)

Wichtige Dateien:
- [data/swim-workouts-final.json](data/swim-workouts-final.json)
- [data/raw-data.html](data/raw-data.html)
- [data/swim-workouts-enriched.json](data/swim-workouts-enriched.json)
- [data/swim-workouts.json](data/swim-workouts.json)

### Referenzen
- [references](references)

Beinhaltet unterstützende Text- und Layoutreferenzen.

### Assets
- [assets](assets)

Beinhaltet Bildmaterial aus dem Arbeitsprozess.

### Templates / Legacy
- [templates](templates)

Historische oder frühere Template-Dateien liegen unter:
- [templates/legacy](templates/legacy)

### Generierte Ausgaben
- [output](output)

### Releases
- [releases](releases)

Aktuelles Release:
- [releases/v0.1.0](releases/v0.1.0)

## Wichtigste PDF-Ausgaben

Arbeitsstände:
- [output/templates/all-workouts-clean.pdf](output/templates/all-workouts-clean.pdf)
- [output/templates/all-workouts-print.pdf](output/templates/all-workouts-print.pdf)
- [output/templates/all-workouts-a6-clean.pdf](output/templates/all-workouts-a6-clean.pdf)
- [output/templates/all-workouts-a6-print.pdf](output/templates/all-workouts-a6-print.pdf)
- [output/templates/all-workouts-a7-clean.pdf](output/templates/all-workouts-a7-clean.pdf)
- [output/templates/all-workouts-a7-print.pdf](output/templates/all-workouts-a7-print.pdf)

Release-Bundle:
- [releases/v0.1.0/swim-plan-pl-v0.1.0-a5-clean.pdf](releases/v0.1.0/swim-plan-pl-v0.1.0-a5-clean.pdf)
- [releases/v0.1.0/swim-plan-pl-v0.1.0-a5-print.pdf](releases/v0.1.0/swim-plan-pl-v0.1.0-a5-print.pdf)
- [releases/v0.1.0/swim-plan-pl-v0.1.0-a6-clean.pdf](releases/v0.1.0/swim-plan-pl-v0.1.0-a6-clean.pdf)
- [releases/v0.1.0/swim-plan-pl-v0.1.0-a6-print.pdf](releases/v0.1.0/swim-plan-pl-v0.1.0-a6-print.pdf)
- [releases/v0.1.0/swim-plan-pl-v0.1.0-a7-clean.pdf](releases/v0.1.0/swim-plan-pl-v0.1.0-a7-clean.pdf)
- [releases/v0.1.0/swim-plan-pl-v0.1.0-a7-print.pdf](releases/v0.1.0/swim-plan-pl-v0.1.0-a7-print.pdf)

## Build-Kommandos

Alle A5-Workouts erzeugen:

```bash
python3 scripts/generate_all_workouts_atomic.py --both
```

Alle A6-Workouts erzeugen:

```bash
python3 scripts/generate_all_workouts_a6.py --both
```

Alle A7-Workouts erzeugen:

```bash
python3 scripts/generate_all_workouts_a7.py --both
```

Einzelnes Workout testen:

```bash
python3 scripts/generate_a6_test.py 54
python3 scripts/generate_a7_test.py 54
```

## Layout-Prinzipien

Die Karten wurden auf Poolrand-Lesbarkeit optimiert:
- hohe Kontraste
- klare Blockstruktur
- Distanzanzeige pro Block
- kumulative Distanz bis zum Ende des Blocks
- Pause direkt im Blockkopf
- Zitat direkt unter dem Titel
- klickbares Inhaltsverzeichnis in den Sammel-PDFs

Wiederholte Segmentmuster werden nur dann komprimiert, wenn dadurch ein Workout wirklich auf **eine Seite** passt.
Wenn das Workout ohnehin mehrseitig bleibt, wird die Komprimierung ignoriert.

## Release-Status

Aktueller Stand:
- 68 Workouts in der kanonischen JSON
- Generatoren für A5, A6 und A7 vorhanden
- Clean- und Print-Varianten vorhanden
- Sammel-PDFs mit Navigation erzeugt
- Release `v0.1.0` vorbereitet

## Hinweise zur Repository-Hygiene

Im Release sinnvoll:
- Generator-Skripte
- Datenquelle
- finale PDFs
- Release-Dokumentation

Nicht dauerhaft versionieren sollte man normalerweise:
- `.aux`, `.log`, `.out`
- Preview-PNGs
- temporäre Testdateien
- `__pycache__`

## Lizenz

Aktuell ist noch keine eigene Lizenzdatei im Repository enthalten. Für eine öffentliche Veröffentlichung sollte eine passende Lizenz ergänzt werden.
