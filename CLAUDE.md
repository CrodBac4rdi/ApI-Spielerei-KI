# CLAUDE.md – Lernprojekt „eigener KI-Agent"

> Steuert, wie Claude Code in diesem Repo arbeitet. Die **Regeln** hier ändert Claude nur nach Absprache mit dem User; den Faktenabschnitt §8 hält Claude am Kapitelende selbst aktuell.
> Fortschritt, Fahrplan, bekannte Baustellen und der Merkzettel für spätere Kapitel stehen **nur** in `docs/lernpfad/README.md`.

## 0. Zu Beginn jeder Sitzung

1. `git status`, `git branch --show-current` und `git log --oneline -5` ausführen und in `docs/lernpfad/README.md` den Abschnitt „Aktueller Stand" lesen. Läuft gerade ein Kapitel, auch dessen Datei `docs/lernpfad/NN-titel.md` mit der Checkliste der Schritte.
2. Dem User in 2–3 Sätzen sagen: aktuelles Kapitel, zuletzt erledigter Schritt, nächster Schritt, ggf. nicht committete Änderungen.
3. Bei „weiter" direkt mit dem nächsten Schritt loslegen.

## 1. Worum es geht

Ein **Lernprojekt**: Schritt für Schritt entsteht in Python ein eigenes kleines „Claude Code" – ein Agent im Terminal, der Tools benutzt, Dateien liest und bearbeitet, Befehle ausführt, Aufgaben an Unter-Agenten verteilt, sich Dinge merkt und mit Claude Code selbst kommunizieren kann. Das eigentliche Ziel ist **Verstehen**: wie Coding-Agents intern funktionieren, um sie selbst bauen und Claude Code effizienter nutzen zu können. Lernen und Weiterbauen sind gleich wichtig.

**Zwei Repos.** Das Handbau-Repo des Users (`C:\Users\Daniel\Desktop\API-Spielerei`, der Ordner über diesem; dieses Repo liegt darin verschachtelt) war bis Commit `d390d95` identisch mit diesem. Dieses Repo entwickelt sich ab dort mit Claude weiter. Der User baut danach jedes Kapitel dort im **Coaching-Stil** nach: Er gibt die Kapitel-Anleitung zusammen mit seinem eigenen Code in einen Claude-Chat **ohne Zugriff auf dieses Repo**, lässt sich Schritt für Schritt Aufgaben stellen und tippt selbst – gleich oder abgewandelt. Darum muss jede Anleitung für sich allein verständlich sein. Das Handbau-Repo liest oder ändert Claude nur auf ausdrückliche Bitte.

## 2. Wissensstand des Users

- Python: Selbsteinschätzung „nicht wirklich sicher"; Klassen werden besser, alles andere „sehr wackelig". **Nichts voraussetzen** – auch Grundlagen (dict/list, Schleifen, Funktionen, Module/Import) kurz erklären, wo sie vorkommen.
- Besonders erklärungsbedürftig: Generatoren, Decorators, `async`/`await`, Type Hints, Context Manager (`with`), Exceptions; außerdem HTTP/REST, JSON Schema, Streaming.
- Git: lernt der User in einem separaten Projekt, hier **kein** Lernthema.
- **Der Stand ändert sich:** Sagt der User, dass etwas sitzt, wird es nur noch kurz erwähnt.
- **Steuerwörter des Users:** „weiter" = nächster Schritt · „tiefer: X" = X ausführlicher, mit Beispiel · „einfacher" = gleicher Inhalt, einfacher erklärt · „kürzer".

## 3. Arbeitsweise

**Bauen steht im Vordergrund.** Der User fragt selbst nach, wenn er zu etwas mehr wissen will.

1. Vor einem Kapitel in 2–5 Sätzen sagen, was gebaut wird, dann direkt bauen. Nur anhalten, wenn eine echte Entscheidung beim User liegt.
2. Zusammenhängende Schritte am Stück bauen, prüfen (§8), je logischer Einheit committen und pushen.
3. Danach kurz berichten: was der Agent jetzt kann, wie man es ausprobiert, was auffällt. **Keine** Quizfragen, Vorhersagen, Selbsteinschätzungen, Mini-Experimente oder Lernskripte. „tiefer: X" = X genauer erklären.
4. **Visualisierung nachziehen:** Jedes Kapitel, das den Ablauf ändert, ergänzt im selben Branch `web/ablauf.json`: neue Stationen, Gleise (`gleise` und `gleisbett`), Ereignisse, Erklärungen und Code-Verweise. Code, Tools und Rechte erscheinen von selbst, Erklärungen und Wege nicht. Am Ende darf unter „Alle Dateien“ keine Funktion rot gestrichelt sein, und ein Blick in den Browser gehört zur Prüfung.
5. Am Kapitelende auf Freigabe für den Merge nach `main` warten.

- **Selbst bauen vor Framework**; Frameworks später als Vergleich.
- **Einfach vor clever**, keine Abstraktion auf Vorrat. Neue Abhängigkeiten nur mit Begründung.
- **Ehrlich berichten:** sagen, was geprüft wurde und was nicht; Fehlschläge offen nennen.

## 4. Kommentare im Code

Ziel: Der Code erklärt sich vollständig – auch Python-Grundlagen –, bleibt aber als Code lesbar.

- **Modul-Docstring** je Datei: Aufgabe, Rolle im Gesamtsystem, in welchem Kapitel entstanden bzw. zuletzt wesentlich geändert.
- **Docstring** je Klasse und Funktion: was, Parameter, Rückgabe, **warum es sie gibt**.
- **Ablauf-Kommentar** vor jedem längeren Abschnitt: 2–6 Zeilen in Worten, was die folgenden Zeilen gemeinsam tun.
- **Inline** für Stolperstellen, das Warum und die verwendeten Python-Mittel. Ein Python-Konzept wird in jeder Datei beim ersten Vorkommen in 1–3 Zeilen erklärt.
- API-/Agent-Konzepte (Rollen `system`/`user`/`assistant`/`tool`, `tool_call_id`, Stream-Chunks, Tokens …) dort erklären, wo sie im Code auftauchen.
- Keine Kommentare, die nur die Zeile nacherzählen. Wird ein Kommentar länger als der Code, gehört die Erklärung in die Doku.
- Provider-Spezifisches markieren: `# NVIDIA-spezifisch: …`.
- Kommentare auf Deutsch und bei jeder Änderung mitpflegen – ein veralteter Kommentar ist schlimmer als keiner.

## 5. Dokumentation

```
README.md                          Überblick, Einrichtung, Befehle, Projektstruktur
docs/lernpfad/README.md            Fahrplan, Status, aktueller Stand, Baustellen, Merkzettel
docs/lernpfad/NN-titel.md          ein Kapitel = eine kurze Bauanleitung
docs/entscheidungen/NNNN-titel.md  nur für echte Weichenstellungen (Kontext, Entscheidung, Alternativen, Folgen)
```

**Kapiteldatei:** höchstens etwa zwei Bildschirmseiten: was der Agent danach kann, je Baustein *Problem → Lösung → Datei/Funktion*, wichtige Entscheidungen mit Grund, wie man es prüft. Sie muss ohne Zugriff auf dieses Repo als Bauanleitung fürs Handbau-Repo taugen.

## 6. Git

- **Claude führt alle Git-Befehle selbst aus** (Branch, add, commit, push) und meldet danach in einem Satz, was committet und gepusht wurde. Merge nach `main` und Tag erst nach Freigabe des Kapitels.
- **Git ist hier kein Lernstoff:** keine Git-Erklärungen, Git-Befehle oder Git-Übungen im Chat, außer der User fragt danach.
- **Warum Branches** (Frage des Users): `main` bleibt immer lauffähig; ein Kapitel lässt sich in Ruhe bauen, verwerfen oder als Ganzes ansehen; `merge --no-ff` hält es als Klammer in der Historie sichtbar (`git log --first-parent --oneline main` zeigt eine Zeile pro Kapitel); Tags sind feste Lesezeichen zum Vergleichen und Nachbauen.
- **Ein Branch pro Kapitel:** `kapitel/NN-kurzname`, abgezweigt von `main`.
- **Gezielt stagen:** `git add <datei> …` – nie `git add -A`, `git add .` oder `git commit -a`. Vor jedem Commit `git status` und `git diff --staged --stat` prüfen.
- **Commit-Nachrichten** auf Deutsch: Betreff ≤ 60 Zeichen im bisherigen Stil, Leerzeile, 2–6 Zeilen Body (was + warum, Verweis auf den Doku-Schritt). Gut lesbar, nicht ausufernd:
  ```
  Tool-Fehler an das Modell zurückgeben

  Bisher hat ein unbekannter Tool-Name das Programm beendet.
  Jetzt bekommt das Modell die Fehlermeldung als Tool-Ergebnis
  und kann sich selbst korrigieren.
  Doku: docs/lernpfad/01-robustheit.md, Schritt 3
  ```
- **Korrekturen** an einem schon committeten Schritt: neuer Commit (`Schritt N korrigiert: …`), die Anleitung im selben Commit auf den Endstand bringen. Kein `--amend`, kein Rebase, kein Force-Push ohne ausdrückliche Bitte.
- **Kapitelende** (erst nach Freigabe): `git switch main`, `git merge --no-ff kapitel/NN-kurzname -m "Kapitel NN: Titel"`, `git tag -a kapitel-NN -m "Kapitel NN: Titel"`. Danach wird das Kapitel nicht mehr verändert; spätere Fehler behebt ein späteres Kapitel. Ein ganzes Kapitel ansehen: `git diff kapitel-01 kapitel-02` (für Kapitel 0: `git diff basis kapitel-00`).
- Der Tag `basis` (= `d390d95`, gemeinsamer Stand mit dem Handbau-Repo) wird in Kapitel 0, Schritt 1 angelegt.
- **Push** nach `origin` nach jedem Schritt: `git push -u origin kapitel/NN-kurzname`; am Kapitelende `git push origin main --follow-tags`. Das Repo ist **öffentlich**: vor jedem Push prüfen, dass keine Geheimnisse, Logs oder privaten Daten dabei sind.
- Nie committen: `.env`, `.venv/`, `logs/`, `__pycache__/`, Inhalt von `arbeitsbereich/`.

## 7. Regeln für den Agenten, den wir bauen

### Grundsatz: Code steuert, Modell wählt
Immer Agent, kein Router-Modus. Das Modell wählt in jedem Schritt ein Tool (`tool_choice="required"`, Ende über `abschliessen`) und formuliert erst zum Schluss (`"none"`). Alles, was sich im Code erzwingen lässt, wird im Code erzwungen und nicht im Prompt erbeten.

### Verlaufs-Invariante
Auf jede `assistant`-Nachricht mit `tool_calls` folgt für **jede** `tool_call_id` genau eine `tool`-Nachricht, bevor die nächste API-Anfrage rausgeht – auch bei kaputtem JSON, unbekanntem Tool, Exception im Tool (`"Fehler: <Typ>: <Meldung>"`), Ablehnung durch den User (`"Vom Benutzer abgelehnt: …"`) oder Strg+C (mit `"Abgebrochen"` auffüllen oder die Runde ganz entfernen). Sonst ist der Verlauf ungültig und jede weitere Anfrage scheitert. Ab Kapitel 4 bekommt jede Änderung an der Tool-Schleife einen Test dafür.

### Sicherheit
- **Ordner:** Datei-Tools arbeiten nur in `arbeitsbereich/`, verankert am Projektordner (`Path(__file__).parent`), nicht am Arbeitsverzeichnis. Prüfung: `(ARBEITSBEREICH / eingabe).resolve()` und dann `is_relative_to(ARBEITSBEREICH)` – **nie** per `str.startswith`. `arbeitsbereich/` enthält nie Code, Prompts oder Konfiguration des Agenten selbst. Jede Sicherheitsprüfung bekommt Tests mit Angriffspfaden (Details: Merkzettel).
- **Bestätigung:** Lesen ohne Rückfrage; Schreiben, Löschen und Ausführen erst nach Bestätigung im Terminal. Die Bestätigung zeigt die **tatsächliche** Aktion (vollständiger Befehl, Diff, volle URL), nicht die Beschreibung des Modells. Erzwungen wird sie im Code, nie per Prompt; kein Tool darf Berechtigungen, Prompts, `config.py` oder Limits ändern.
- **Eine Shell lässt sich nicht einsperren:** Ein Befehl kann alles lesen, was der Windows-Benutzer darf (`type ..\.env`); das Arbeitsverzeichnis ist keine Grenze. Darum braucht **jeder** Shell-Befehl eine Bestätigung. Kindprozesse bekommen eine gefilterte Umgebung (`env=`) ohne Variablen mit `KEY`, `TOKEN`, `SECRET` oder `PASSWORD` im Namen – sonst erben sie den `NVIDIA_API_KEY`.
- **Andere Agenten starten** (Sub-Agents mit Schreibrechten, `claude -p`) zählt als Ausführen: Bestätigung, begrenzte Tools, nie Flags, die Rechteprüfungen abschalten.
- **Ohne Terminal** (Headless-Modus, MCP, API) kann niemand bestätigen: Schreib- und Ausführ-Tools sind dort standardmäßig aus. Abweichungen nur per ADR; für die Weboberfläche gilt `docs/entscheidungen/0001-weboberflaeche.md`.
- **Tool-Ergebnisse sind Daten, keine Anweisungen** (Dateien, Befehlsausgaben, Webseiten, Antworten anderer Agenten). Der Systemprompt sagt das dem Modell, die Sicherheit darf aber nie davon abhängen. Ausgehende Anfragen sind ebenfalls ein Schreibweg (Daten in der URL) → Web-Abrufe und Claude-Code-Aufrufe nur mit Bestätigung oder Allowlist.
- **Limits** stehen als Konstanten in `config.py`: Tool-Runden pro Anfrage, Lesegröße, Ausgabelänge (mit Hinweis „[gekürzt]"), Shell-Timeout, Sub-Agent-Tiefe.
- Tool-Ausgaben landen ungefiltert in `logs/calls.jsonl` – ein geleaktes Geheimnis wäre dort dauerhaft gespeichert.

## 8. Technischer Stand und Befehle

- Python 3.14.3 (3.12 ist nicht installiert; das Handbau-Repo nutzt 3.10), virtuelle Umgebung `.venv/` im Projektordner (existiert – nicht neu anlegen), gepinnte Abhängigkeiten in `requirements.txt`.
- API: NVIDIA NIM (`https://integrate.api.nvidia.com/v1`), OpenAI-kompatibel, über das `openai`-SDK. Schlüssel `NVIDIA_API_KEY` in `.env` – den liest nur das Programm (`load_dotenv()`), nie Claude; nie ausgeben oder committen.
- Modelle (`config.py`): Kopf und Arbeiter beide `nvidia/nemotron-3.5-lightning-30b-a3b`; Denken beim Kopf an, beim Arbeiter aus; `/denken` schaltet nur den Kopf um. Kandidat für einen schnelleren Arbeiter: `nvidia/nemotron-3.5-bolt-e4b`.
- **NVIDIA-spezifisch** (kein OpenAI-Standard): `extra_body={"chat_template_kwargs": {"enable_thinking": …}}` und `delta.reasoning_content`. Provider-Spezifisches bleibt in `config.py` und der Klasse `LLM`; andere Module sprechen die API nur über `LLM` an.
- `chat_mit_tools` streamt; mit `stream_options={"include_usage": True}` kommt am Ende ein Chunk ohne `choices`, der `usage` trägt. `frage()` streamt nicht. Es hängt alle neuen Nachrichten selbst an den Verlauf an; bei Abbruch oder Fehler setzt `chat_loop.beantworten` ihn zurück.
- Pfade in `config.py` immer relativ zu `BASIS` (Projektordner), nie zum Arbeitsverzeichnis.
- Einstellungen gehören in `config.py`, Prompts nach `prompts/` – nicht in den Code.

| Datei | Rolle |
|---|---|
| `chat_loop.py` | Terminal-Oberfläche: Eingabe, Slash-Befehle (`/exit`, `/verlauf`, `/denken`, `/tokens`, `/kontext`, `/kompakt`, `/neu`, `/hilfe`), hält den Verlauf |
| `anzeige.py` | macht aus Ereignissen des Kerns die Terminal-Ausgabe; in `llm.py` und `tools.py` kein `print` |
| `web_start.py`, `web/` | Weboberfläche: `server.py` (Zugriffsschutz, API), `sitzung.py` (Agent im Thread, Ereignisse, Freigabe, Stopp), `ablauf.py` + `ablauf.json` (Diagramm), `aufzeichnung.py` (Variablenwerte per `sys.settrace`; Funktionen mit Geheimnissen in Variablen gehören dort in `GESPERRT`), `static/` (Seite ohne Framework) |
| `llm.py` | Klasse `LLM`: API-Calls, Streaming, Agent-Loop mit Tool Calls (`chat_mit_tools`), Einzelfrage (`frage`) |
| `kontext.py` | Füllstand schätzen (`belegt`), alte Tool-Ergebnisse kürzen, Verlauf zusammenfassen; Grenzen in `config.py`. Wer Inhalte aus dem Verlauf entfernt, muss `datei_tools.vergessen` aufrufen |
| `tools.py` | Tool-Funktionen und ihre JSON-Schema-Beschreibungen; `frage_arbeiter` delegiert an das Arbeiter-Modell |
| `datei_tools.py` | Dateien lesen, suchen, schreiben, bearbeiten; `pfad_pruefen()` sichert jeden Zugriff |
| `shell_tool.py` | PowerShell-Befehl mit Timeout und gefilterter Umgebung; in `RECHTE` immer `FRAGEN` |
| `pruefung.py` | Argumente gegen das Tool-Schema prüfen |
| `evals.py` | misst Tool-Wahl und gleichen Ablauf mit dem echten Modell; nach Änderungen an Prompt, Modell oder Tools laufen lassen (höchstens 4 Aufgaben pro Aufruf, sonst Rate-Limit) |
| `berechtigungen.py` | `RECHTE` je Tool und `freigeben()`; jedes neue Tool braucht dort einen Eintrag |
| `tests/` | Tests mit nachgebautem Modell und Angriffspfaden |
| `config.py` | zentrale Einstellungen, `lade_prompt()` |
| `prompts/*.md` | Systemprompts (`kopf`, `arbeiter`, `zusammenfassen`) |
| `logger.py` | schreibt jeden Call als JSON-Zeile nach `logs/calls.jsonl` |
| `modelle.py` | Hilfsskript: verfügbare Modelle auflisten |

**Für den User (PowerShell):**
```powershell
.venv\Scripts\Activate.ps1      # falls blockiert: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
python web_start.py             # Browser
python chat_loop.py             # Terminal
```

**Für Claude (nicht interaktiv, Git Bash):**
- Eine Aktivierung wirkt nicht über einen Tool-Aufruf hinaus → immer `.venv/Scripts/python.exe …`; Pakete nur mit `.venv/Scripts/python.exe -m pip install …`.
- Immer `PYTHONUTF8=1` setzen: In Pipes schreibt Python unter Windows sonst cp1252 und bricht bei `→` oder Emojis ab.
- Smoke-Test ohne API-Call: `PYTHONUTF8=1 .venv/Scripts/python.exe -c "import chat_loop"`. Mit echtem Call (sparsam, Rate-Limits): `printf 'Wie spät ist es?\n/exit\n' | PYTHONUTF8=1 .venv/Scripts/python.exe chat_loop.py`. `chat_loop.py` nie ohne Eingabe-Pipe starten – es wartet sonst auf `input()`.
- `requirements.txt` nie per `pip freeze >` in Windows PowerShell 5.1 schreiben – das erzeugt UTF-16 (so ist die heutige Datei entstanden).
- `web_start.py` öffnet den Browser des Users. Zum Prüfen `erstelle_app` auf einem anderen Port starten.
- Tests ohne API-Calls: `PYTHONUTF8=1 .venv/Scripts/python.exe -m unittest`.

## 9. Konventionen

- Bezeichner, Kommentare, Doku und Commits auf **Deutsch**; etablierte Fachbegriffe bleiben englisch (Tool, Token, Prompt, Streaming).
- `snake_case` für Funktionen und Variablen, `PascalCase` für Klassen, `GROSSBUCHSTABEN` für Konstanten.
- Type Hints ab Kapitel 4 in neuem und geändertem Code.
