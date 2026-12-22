# Lernpfad – Fahrplan und Stand

Das ist die **einzige Stelle**, an der der Fortschritt steht. Claude aktualisiert „Aktueller Stand" im Commit jedes Schritts.

## Aktueller Stand

Fertig in `main`: Kapitel 0, 1 und 3 (Tag `kapitel-01`), 6 und 7 ([07-dateien-schreiben.md](07-dateien-schreiben.md)) und enge Leitplanken samt Evals ([08-deterministisch.md](08-deterministisch.md); Tags `kapitel-07`, `kapitel-08`). Entschieden: immer Agent, kein Router-Modus. Ebenfalls fertig: Shell-Tool ([09-shell.md](09-shell.md), Tag `kapitel-09`). Ebenfalls fertig: Weboberfläche mit Visualisierung und Variablenwerten ([10-weboberflaeche.md](10-weboberflaeche.md), Tag `kapitel-10`). Gebaut, wartet auf Freigabe zum Merge: Kontext-Management und neues Design ([11-kontext.md](11-kontext.md), Branch `kapitel/11-kontext`). Nächster Schritt danach: Sitzungen & Gedächtnis. Die Kapiteldateien zählen fortlaufend, die Nummern im Fahrplan unten sind die ursprünglichen.

## Fahrplan

Ein Vorschlag: Die Reihenfolge ist flexibel, der User entscheidet. Jedes wackelige Konzept wird in genau einem Kapitel eingeführt, und kein Kapitel führt zwei davon gleichzeitig ein.

| Nr | Kapitel | Inhalt | Neues Konzept | Status |
|---|---|---|---|---|
| 0 | Bestandsaufnahme | Git aufräumen; Selbsteinschätzung, was du schon erklären kannst; bestehenden Code kommentieren, **ohne das Verhalten zu ändern**; Rückblick auf die 8 bisherigen Schritte; README, Architektur, Grundlagen, Glossar, ADRs, Nachbau-Prompt | Klassen/`self`, Funktionen als Werte, `**kwargs`, `with`, Iteration über einen Stream; Git: Branch, Merge, Tag | fertig (Tag `kapitel-01`) |
| 1 | Robustheit | Baustellen 3–8; Tool- und API-Fehler gehen ans Modell, Verlaufs-Invariante, Grenze für Tool-Runden, Wiederholen nach Fehlern (Retry), Strg+C bricht nur die laufende Antwort ab, `/tokens` zeigt die Summe der Sitzung | Exceptions (`try`/`except`/`finally`), was beim `import` passiert | fertig (Tag `kapitel-01`) |
| 2 | Unter der Haube | denselben Call einmal ohne SDK als rohe HTTP-Anfrage; den Stream als SSE-Zeilen ansehen; Vergleich mit dem SDK | HTTP/REST, JSON, Streaming (SSE) | zurückgestellt |
| 3 | Datei-Tools: lesen | lesen (mit Zeilenbereich und Größenlimit), auflisten, suchen in `arbeitsbereich/`, mit Pfadprüfung | `pathlib` | fertig (Tag `kapitel-01`) |
| 4 | Tests & Type Hints | pytest, ein nachgebautes LLM statt echter API-Calls, ruff; Tests für Pfadprüfung und Verlaufs-Invariante | Type Hints | Tests vorgezogen (`unittest`), Type Hints offen |
| 5 | Kern, Oberfläche, Headless | Agent-Kern ohne `print`; zweiter Einstieg `-p "Frage" [--json]` nach dem Vorbild von `claude -p`. **Ab hier kann Claude Code deinen Agenten per Kommandozeile aufrufen.** | Callback, danach Generator (`yield`) | Kern ohne `print` fertig (Kapiteldatei 10), Headless offen |
| 6 | Berechtigungen | eine zentrale Prüfung vor jedem Tool-Aufruf; Modi „fragen", „bearbeiten erlaubt", „nur lesen"; Allow- und Deny-Regeln; „für diese Sitzung erlauben"; Ablehnung geht als Tool-Ergebnis zurück | – | fertig (Tag `kapitel-07`); Modi und „immer erlauben" offen |
| 7 | Datei-Tools: schreiben | schreiben; bearbeiten per **exakter Ersetzung** (der alte Text muss genau einmal vorkommen, die Datei muss vorher gelesen sein); Diff in der Bestätigung | `difflib` | fertig (Tag `kapitel-07`) |
| 8 | Shell-Tool | Befehle ausführen mit Bestätigung, Timeout, gekürzter Ausgabe, gefilterter Umgebung; der Systemprompt kennt Betriebssystem, Shell, Ordner und Datum | `subprocess` | fertig (Tag `kapitel-09`) |
| 9 | Tool-Registry | `@tool` erzeugt das JSON-Schema aus Signatur, Type Hints und Docstring. Erst jetzt, weil es dann viele Tools gibt | Closure → Decorator, `inspect` | offen |
| 10 | Kontext-Management | Tokens im Verhältnis zum Kontextfenster, Ausgaben kürzen, alten Verlauf zusammenfassen (wie `/compact` in Claude Code), `/clear` | – | gebaut (Kapiteldatei 11) |
| 11 | Sitzungen & Gedächtnis | Verlauf speichern und laden; Projekt-Gedächtnisdatei (wie CLAUDE.md) | JSON-Dateien lesen und schreiben | offen |
| 12 | Planung | Todo-Liste als Tool; Plan-Modus (= nur lesen) | – | offen |
| 13 | Hooks | eigene Skripte vor und nach Tool-Aufrufen (Aktion blockieren, Datei formatieren), Vorbild PreToolUse/PostToolUse | – | offen |
| 14 | Sub-Agents | Kopf/Arbeiter ausbauen: Spezialisten mit eigenem Kontext und eigenen Tools, zunächst nacheinander | – | offen |
| 15 | async & Parallelität | Sub-Agents gleichzeitig laufen lassen | `async`/`await`, `asyncio` | offen |
| 16 | Web-Recherche | Websuche und Seitenabruf, nur mit Bestätigung oder Allowlist | (HTTP aus Kapitel 2) | offen |
| 17 | MCP | Agent als MCP-Client (fremde Tools nutzen) und als MCP-Server | (async aus Kapitel 15) | offen |
| 18 | Brücke zu Claude Code | Claude Code ↔ Agent in beide Richtungen. Die Form (MCP-Server, HTTP-API oder beides) entscheiden wir zu Kapitelbeginn gemeinsam (ADR) | – | offen |
| 19 | Evals | feste Testaufgaben über den Headless-Modus, Erfolgsquote messen | – | erste Fassung (`evals.py`) |
| 20 | Frameworks im Vergleich | ein Kapitel mit OpenAI Agents SDK, Pydantic AI oder LangGraph nachbauen | – | offen |
| 21 | Weitere Provider | Ollama, Anthropic: was ist gleich, was anders | – | offen |

## Bekannte Baustellen

Vom User für die Kapitel 0 und 1 freigegeben. In Kapitel 0 werden die Code-Baustellen nur mit `# BAUSTELLE (Kapitel 1): …` markiert, nicht behoben.

| Nr | Wo | Problem | Kapitel |
|---|---|---|---|
| 1 | `.gitignore` | ~~Tippfehler `__pycahce__/`, deshalb waren `__pycache__/*.pyc` eingecheckt~~ (vom User behoben in `ce19819`). `arbeitsbereich/` ergänzt in Kapitel 0, Schritt 2. Logs bleiben draußen. | 0 |
| 2 | `requirements.txt` | ~~UTF-16 (durch `pip freeze >` in PowerShell), git zeigt keine Diffs~~ (auf UTF-8 umgestellt in Kapitel 0, Schritt 2) | 0 |
| 3 | `llm.py`, `chat_mit_tools` | ~~`while True` ohne Grenze für Tool-Runden~~ (behoben) | 1 |
| 4 | `llm.py` | ~~Unbekannter Tool-Name, kaputtes JSON, Exception im Tool oder API-Fehler beenden das Programm~~ (behoben) | 1 |
| 5 | `llm.py:37` | ~~loggt ab der 2. Runde das Tool-Ergebnis statt der User-Eingabe~~ (behoben) | 1 |
| 6 | `tools.py`, `llm.py` | ~~Seiteneffekte beim Import (`arbeiter = LLM(...)`, `load_dotenv()`)~~ (behoben) | 1 |
| 7 | `modelle.py` | ~~eigene `base_url` statt `config.BASE_URL`~~ (behoben) | 1 |
| 8 | `config.py` | ~~`LOG_PFAD` hängt vom Arbeitsverzeichnis ab statt vom Projektordner~~ (behoben) | 1 |

## Merkzettel für spätere Kapitel

Beim Planen eines Kapitels lesen. Angaben zu externen Tools vorher gegen die aktuelle Doku prüfen.

- **Kapitel 3, Pfadprüfung unter Windows:** Zusätzlich ablehnen: `:` im relativen Pfad (NTFS-Datenströme wie `datei.txt:x`), Gerätenamen (`CON`, `NUL`, `COM1` …), `.env*`, `*.key`, `*.pem`, jedes Schreiben in `.git/`. Testpfade: `..\.env`, `C:\Windows\win.ini`, `D:x`, `\\server\x`, `datei:strom`, eine Junction nach außen.
- **Kapitel 5, Headless-Modus:** Auf stdout kommt nur das Ergebnis, alles andere (Denken, Tool-Anzeigen) auf stderr. Exit-Code ungleich 0 bei Fehlern. JSON zum Beispiel `{"antwort", "tool_calls", "tokens", "fehler"}`.
- **Kapitel 8, Shell unter Windows:** `subprocess.run([...], cwd=ARBEITSBEREICH, env=gefiltert, stdin=subprocess.DEVNULL, capture_output=True, timeout=…)`. Die Kodierung ausdrücklich setzen, weil PowerShell 5.1 in Pipes die OEM-Codepage nutzt. Bei einem Timeout den ganzen Prozessbaum beenden (`taskkill /T /F /PID …`). PowerShell oder cmd: Das wird eine ADR.
- **Kapitel 9:** `FastMCP` mit `@mcp.tool()` baut das Schema genauso aus Type Hints und Docstring. Guter Vergleich.
- **Kapitel 17/18, MCP und Claude Code:**
  - Bei MCP über stdio gehört stdout dem Protokoll. Jedes `print` zerstört die Verbindung.
  - Den MCP-Server lokal eintragen (`claude mcp add …`, Scope `local`), nicht in die `.mcp.json` des Repos.
  - `claude -p … --output-format json`: zuerst `is_error` auswerten, dann `result`. Folgefragen mit `--resume <session_id>`.
  - Nur gezielte Freigaben (`--allowedTools`, `--permission-mode plan`), dazu eine Kostenbremse und ein Timeout für den Subprozess.
  - Schutz vor Endlosschleifen: Agent → Claude Code → Agent darf nicht immer weiter gehen.
  - `claude -p` lädt CLAUDE.md auch aus übergeordneten Ordnern, also auch diese Datei. Die Rolle deshalb per `--append-system-prompt` klarstellen.
  - Weiterführend: Claude Agent SDK statt Subprozess.
- **Kapitel 21:** Deine Annahme prüfen: „Ein Providerwechsel ändert nur die Instanziierung bzw. den Modellnamen." Für OpenAI-kompatible Endpunkte wie Ollama stimmt das fast. Bei Anthropic ist das Nachrichtenformat ein anderes: Der Systemprompt ist ein eigener Parameter, Tool-Aufrufe laufen über `tool_use`- und `tool_result`-Blöcke statt über die Rolle `tool`. Schon heute sind `enable_thinking` und `reasoning_content` NVIDIA-spezifisch.
