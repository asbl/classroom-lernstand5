# Classroom-Lernstand 5

In-Process-Plugin für Lernstand 5 Mathematik: Erhebungen, Fördergruppen, persönliche
Förderaufträge, Verläufe und Förderberichte sowie die Browser-App für Förderhefte und
Elternbriefe.

## Installation

```sh
python -m pip install classroom-lernstand5
# Standardmäßig aktiv, sobald das Paket installiert ist:
export OM_PLUGINS=lernstand       # ausdrücklich einschalten
export OM_PLUGINS=-lernstand      # abschalten
```

Das Paket pinnt derzeit auf `classroom-core==0.5.0` und `classroom-frontend==0.5.0`, weil es
vorhandene Host-Helfer für Anmeldung, Katalog, Aufträge und Bereichskonten verwendet. Diese
private Host-API ist eine ausdrückliche Versionsabhängigkeit, noch keine unabhängige öffentliche
Fassade.

Tabellen, Migrationen, Provisionierung und datenschutzrechtliche Löschfristen bleiben im Host.
Dadurch werden vorhandene Schülerdaten auch bei einem abgeschalteten oder deinstallierten Plugin
fristgerecht gelöscht. Die allgemeine Bereichskonten-Verwaltung bleibt ebenfalls im Host; dieses
Paket registriert nur den Bereich `lernstand`.

## Förderhefte-App

Der vollständige Vite-Quelltext liegt in [`lernstand-app/`](lernstand-app/README.md). Generated
Files sind nicht Teil des Repositories:

```sh
cd lernstand-app
npm ci --allow-remote=root
npm run build
npm test
```

Classroom liefert den Build aus dem absoluten Pfad in `OM_LERNSTAND_APP` (Vorgabe
`/app/lernstand`) unter `/classroom/lernstand/` aus. Das Fördermaterial bleibt extern und wird
aus `OM_LERNSTAND_MATERIAL` gelesen. Beide Pfade und das Dateiformat beschreibt die App-README.

## Tests

```sh
python -m pytest tests
node --test tests/erhebungen.test.js
```

Die Python-Tests werden mit dem gebauten Wheel, den gepinnten Host-Ständen und für die
Kursintegration zusätzlich mit `classroom-kursplanung==0.1.0` ausgeführt. Der optionale
Gesamtabnahmetest benötigt `TEST_LERNSTAND_BUILD`, Playwright/Chromium und `pdftotext`.
