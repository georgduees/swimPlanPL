# Swim Plan PL v0.1.0

Erstes Release der datengetriebenen Schwimm-Workout-Karten und Sammel-PDFs.

## Inhalt des Releases

Enthalten sind die finalen PDF-Ausgaben in drei Formaten:

- `swim-plan-pl-v0.1.0-a5-clean.pdf`
- `swim-plan-pl-v0.1.0-a5-print.pdf`
- `swim-plan-pl-v0.1.0-a6-clean.pdf`
- `swim-plan-pl-v0.1.0-a6-print.pdf`
- `swim-plan-pl-v0.1.0-a7-clean.pdf`
- `swim-plan-pl-v0.1.0-a7-print.pdf`

## Formate

- `A5`: kompakte Trainingskarten mit guter Balance aus Übersicht und Detailgrad
- `A6`: größere, besonders gut lesbare Version
- `A7`: sehr kompaktes Pooldeck-/Flaschen-Format

Jeweils enthalten:
- `clean`: Farbversion
- `print`: Graustufen-/Druckversion

## Datenquelle

Die Workout-Daten basieren auf den **Pushing Limits Trainings**.

Die technische Quelldatei im Repository ist:
- [swim-workouts-final.json](../../swim-workouts-final.json)

Diese JSON-Datei dient als kanonische Datenquelle für alle generierten Workouts.

## Merkmale

- datengetriebene Erzeugung aus einer Quelle
- klickbare Inhaltsverzeichnisse in den Sammel-PDFs
- kumulative Distanzanzeige pro Block
- Farb- und Print-Varianten
- für Poolrand-Nutzung optimierte Lesbarkeit
- bedingte Komprimierung wiederholter Segmente, aber nur wenn dadurch ein Workout tatsächlich auf eine Seite passt

## Versionierung

Dieses Release verwendet semantische Versionierung:
- `v0.1.0`

Bedeutung:
- `0`: frühe Release-Phase
- `1`: erster veröffentlichter Funktionsstand
- `0`: keine nachträglichen Patch-Anpassungen in diesem Release
