# Bewerbungs-Tracker mit Skill-Abgleich

Eine Web-App, die Bewerbungen als **Kanban-Board** verwaltet und den Text einer
Stellenanzeige gegen das **eigene Skill-Profil** abgleicht: Welche geforderten
Technologien bringe ich mit, welche fehlen mir?

Entstanden aus dem eigenen Bewerbungsprozess – verteilt über Notizen, E-Mails und
PDFs verliert man schnell den Überblick, und man merkt erst im Gespräch, welche
Anforderung man übersehen hat.

![Kanban-Board mit fünf Statusspalten und Deadline-Warnungen](docs/kanban-board.png)

Der Skill-Abgleich zeigt pro Bewerbung, welche geforderten Technologien abgedeckt sind
und welche fehlen:

![Skill-Abgleich mit Match-Score, abgedeckten und fehlenden Technologien](docs/skill-abgleich.png)

## Features

- **Kanban-Board** mit Drag & Drop über fünf Statusspalten
- **Skill-Abgleich** – Match-Score, abgedeckte und fehlende Technologien pro Anzeige
- **Automatische Timeline** – jeder Statuswechsel wird als Ereignis festgehalten
- **Deadline-Warnung** auf der Karte, ab 3 Tagen farblich hervorgehoben
- **Suche** über Firma und Rolle
- **Skill-Profil** frei pflegbar, inkl. Schreibvarianten (z.B. `postgres` für PostgreSQL)
- **REST-API** mit OpenAPI-Dokumentation unter `/docs`

## Tech-Stack

| Bereich | Technologie |
|---|---|
| Backend | Python 3.11, FastAPI, SQLAlchemy, Pydantic |
| Datenbank | SQLite |
| Frontend | HTML, CSS, Vanilla JavaScript (kein Build-Step) |
| Tests | pytest |

## Setup

```bash
cd backend
python -m venv .venv
.venv/Scripts/activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python seed.py                # optional: Skill-Profil + Beispielbewerbungen
python -m uvicorn app.main:app --reload --port 8200
```

App: <http://localhost:8200> · API-Docs: <http://localhost:8200/docs>

## Tests

```bash
cd backend
.venv/Scripts/python -m pytest
```

23 Tests, Schwerpunkt auf der Matching-Engine und der Status-Historie.

## Wie der Skill-Abgleich funktioniert

Der naive Ansatz wäre: prüfen, welche der eigenen Skills im Anzeigentext vorkommen.
Der Score wäre damit aber wertlos – eine Java-Anzeige erwähnt naturgemäss die meisten
eigenen Skills nicht, was jede Bewerbung schlecht aussehen liesse.

Deshalb läuft der Abgleich in **zwei Schritten**:

1. Aus dem Anzeigentext werden anhand eines kuratierten Vokabulars (~120 Technologien
   und Fachbegriffe, jeweils mit Schreibvarianten) die *geforderten* Technologien extrahiert.
2. Diese Anforderungen werden gegen das eigene Skill-Profil gehalten.

Der Score ist damit *"Anteil der geforderten Technologien, die ich mitbringe"* – die Zahl,
die für eine Bewerbung tatsächlich relevant ist.

### Warum Wortgrenzen hier das eigentliche Problem sind

Ein `\b`-Wortgrenzen-Regex scheitert an fast jedem realen Technologienamen. Die
Erkennung musste deshalb vier Fälle gleichzeitig abdecken:

| Fall | Beispiel | Problem |
|---|---|---|
| Symbole im Namen | `C++`, `C#`, `.NET` | `+`, `#`, `.` sind keine Wortzeichen |
| Namen als Präfix | `JavaScript` | darf **nicht** als `Java` zählen |
| Deutsche Komposita | `Deutsch- und Englischkenntnisse`, `Java-Entwicklung` | Begriff klebt am Bindestrich |
| Satzzeichen | `… arbeiten wir mit Python.` | Punkt ist mal Namensteil (`Node.js`), mal Satzende |

Gelöst über Lookarounds mit zwei unterschiedlichen Zeichenklassen: Vor dem Treffer
zählt der Punkt als Namensbestandteil, dahinter nur dann, wenn ein weiteres Zeichen
folgt. Die Fälle sind alle als Tests hinterlegt (`tests/test_matching.py`).

### Bewusste Grenze

Kein NLP, keine Embeddings, kein LLM. Ein kuratiertes Vokabular ist für diesen Zweck
nachvollziehbar, deterministisch und ohne Laufzeitkosten – und die Ergebnisse sind
erklärbar, was bei einem Score, der Bewerbungsentscheidungen beeinflusst, wichtiger ist
als ein paar Prozentpunkte Trefferquote. Zusammengesetzte Wörter ohne Bindestrich
(`Pythonkenntnisse`) werden nicht erkannt; häufige Fälle wie `Englischkenntnisse` sind
als Schreibvariante hinterlegt.

## Datenmodell

```
Company 1 ──── n Application 1 ──── n StatusEvent
                     │
Skill (eigenes Profil, unabhängig)
```

Firmen werden beim Anlegen einer Bewerbung automatisch erstellt oder wiederverwendet
(case-insensitiv), damit man denselben Arbeitgeber nicht doppelt pflegt.

**Status-Historie:** `StatusEvent` wird zentral im CRUD-Layer geschrieben – egal ob der
Wechsel aus dem Formular oder per Drag & Drop kommt. So können Board und Timeline nicht
auseinanderlaufen. Ein Wechsel auf denselben Status erzeugt bewusst keinen Eintrag.

## API

| Methode | Endpoint | Beschreibung |
|---|---|---|
| `GET` | `/api/applications` | Alle Bewerbungen (Filter: `status`, `search`) |
| `GET` | `/api/applications/board` | Nach Status gruppiert für das Kanban-Board |
| `POST` | `/api/applications` | Bewerbung anlegen |
| `GET/PUT/DELETE` | `/api/applications/{id}` | Lesen (inkl. Timeline) / ändern / löschen |
| `PATCH` | `/api/applications/{id}/status` | Status wechseln (Drag & Drop) |
| `GET` | `/api/applications/{id}/match` | Skill-Abgleich für die hinterlegte Anzeige |
| `POST` | `/api/match` | Beliebigen Text ad-hoc prüfen |
| `GET/POST` | `/api/skills` | Skill-Profil lesen / erweitern |

## Mögliche Erweiterungen

- Stellenanzeige direkt per URL einlesen statt Text einfügen
- Erinnerungen bei ablaufenden Deadlines
- Export der Bewerbungsübersicht als PDF
