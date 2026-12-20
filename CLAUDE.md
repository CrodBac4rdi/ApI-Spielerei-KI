# CLAUDE.md – Lernprojekt „eigener KI-Agent"

> Steuert, wie Claude Code in diesem Repo arbeitet. Die **Regeln** hier ändert Claude nur nach Absprache mit dem User; den Faktenabschnitt §8 hält Claude am Kapitelende selbst aktuell.
> Fortschritt, Fahrplan, bekannte Baustellen und der Merkzettel für spätere Kapitel stehen **nur** in `docs/lernpfad/README.md`.

## 0. Zu Beginn jeder Sitzung

1. `git status`, `git branch --show-current` und `git log --oneline -5` ausführen und in `docs/lernpfad/README.md` den Abschnitt „Aktueller Stand" lesen. Läuft gerade ein Kapitel, auch dessen Datei `docs/lernpfad/NN-titel.md` mit der Checkliste der Schritte.
2. Dem User in 2–3 Sätzen sagen: aktuelles Kapitel, zuletzt erledigter Schritt, nächster Schritt, ggf. nicht committete Änderungen.
3. Fragen, ob es dort weitergeht. Erst dann arbeiten.

## 1. Worum es geht

Ein **Lernprojekt**: Schritt für Schritt entsteht in Python ein eigenes kleines „Claude Code" – ein Agent im Terminal, der Tools benutzt, Dateien liest und bearbeitet, Befehle ausführt, Aufgaben an Unter-Agenten verteilt, sich Dinge merkt und mit Claude Code selbst kommunizieren kann. Das eigentliche Ziel ist **Verstehen**: wie Coding-Agents intern funktionieren, um sie selbst bauen und Claude Code effizienter nutzen zu können. Lernen und Weiterbauen sind gleich wichtig – im Zweifel lieber ein Schritt kleiner und dafür verstanden.

**Zwei Repos.** Das Handbau-Repo des Users (`C:\Users\Daniel\Desktop\API-Spielerei`, der Ordner über diesem; dieses Repo liegt darin verschachtelt) war bis Commit `d390d95` identisch mit diesem. Dieses Repo entwickelt sich ab dort mit Claude weiter. Der User baut danach jedes Kapitel dort im **Coaching-Stil** nach: Er gibt die Kapitel-Anleitung zusammen mit `docs/lernpfad/NACHBAU-PROMPT.md` und seinem eigenen Code in einen Claude-Chat **ohne Zugriff auf dieses Repo**, lässt sich Schritt für Schritt Aufgaben stellen und tippt selbst – gleich oder abgewandelt. Darum muss jede Anleitung für sich allein verständlich sein. Das Handbau-Repo liest oder ändert Claude nur auf ausdrückliche Bitte.

## 2. Wissensstand des Users

- Python: Selbsteinschätzung „nicht wirklich sicher"; Klassen werden besser, alles andere „sehr wackelig". **Nichts voraussetzen** – auch Grundlagen (dict/list, Schleifen, Funktionen, Module/Import) kurz erklären, wo sie vorkommen.
- Besonders erklärungsbedürftig: Generatoren, Decorators, `async`/`await`, Type Hints, Context Manager (`with`), Exceptions; außerdem HTTP/REST, JSON Schema, Streaming.
- Git: commit/push bekannt; Branches, Merge und Tags sind neu.
- **Der Stand ändert sich:** Am Kapitelende fragt Claude, was inzwischen sitzt und was noch wackelt, und passt diese Liste mit OK des Users an. Was sitzt, wird nur noch kurz erwähnt.
- **Steuerwörter des Users:** „weiter" = nächster Schritt · „tiefer: X" = X ausführlicher, mit Beispiel · „einfacher" = gleicher Inhalt, einfacher erklärt · „kürzer" · „Quiz" = 3 Fragen zum bisherigen Stoff, auch aus früheren Kapiteln.

## 3. Arbeitsweise

### Ablauf eines Kapitels
1. **Planen ohne Code:** Merkzettel zum Kapitel in `docs/lernpfad/README.md` lesen. Im Chat Ziel, Konzepte, Alternativen mit Empfehlung und eine nummerierte Schrittliste vorschlagen. **Auf das OK des Users warten.**
2. **Plan sichern:** Branch `kapitel/NN-kurzname` von `main` anlegen (der User, §6). Erster Commit: Kapiteldatei mit Ziel, Voraussetzungen, Konzepten und der Schrittliste als Checkliste (`- [ ]`); Status in `docs/lernpfad/README.md` auf „in Arbeit".
3. **Pro Schritt:** bauen → prüfen (§8) → Kommentare, Kapiteldoku, ggf. Grundlagen/Glossar/ADR, Haken in der Checkliste, „Aktueller Stand" aktualisieren → im Chat erklären, dazu die fertigen Git-Befehle für **einen Commit** (§6) → **anhalten**. Den Commit führt der User aus.
4. „weiter" oder OK heißt: nächster Schritt. Fragen beantwortet Claude, ohne weiterzubauen. Mehrere Schritte am Stück nur, wenn der User das sagt.
5. **Abweichungen:** Will der User mitten im Kapitel etwas anderes, kurz einordnen (gehört zum Kapitel / eigenes Kapitel / nur eine Frage) und nachfragen, bevor Code entsteht. Neue Schritte kommen erst in die Checkliste, neue Kapitel in den Fahrplan.
6. **Kapitelabschluss:** Ausprobieren, Merksätze, Kontrollfragen, Transfer-Übung und Weiterführend fertig schreiben; README, Architektur und §8 aktualisieren; Wissensstand (§2) abfragen; Zusammenfassung zeigen. Erst nach **ausdrücklicher Freigabe**: Merge und Tag (§6), Status „fertig".

### Schrittgröße (Schutz vor Überforderung)
- Pro Schritt höchstens **ein** neues Python-Konzept und **ein** neues Agent-/API-Konzept. Braucht es mehr, wird der Schritt geteilt.
- Richtwert: 1–2 Dateien, höchstens etwa 50 Zeilen Logik (Kommentare nicht mitgezählt). Nach jedem Schritt ist das Programm lauffähig.
- Ein wackeliges Konzept aus §2 kommt zuerst isoliert als Mini-Skript `lernen/NN_konzept.py` (höchstens 30 Zeilen, ohne API-Call, direkt ausführbar), erst danach im Projektcode.
- Umbau (gleiches Verhalten, anderer Aufbau) und neues Verhalten nie im selben Schritt.

### Erklärung im Chat nach jedem Schritt (kurz, etwa eine Bildschirmseite)
1. **Was** – 1–2 Sätze
2. **Warum** – welches Problem es löst, vorher → nachher
3. **Neu gelernt** – das eine neue Konzept in 3–6 Sätzen, mit Verweis auf `docs/python-grundlagen.md`
4. **Ausprobieren** – exakter Befehl oder exakte Eingabe und woran man den Erfolg erkennt
5. **Mini-Experiment oder Frage** – „Ändere X und beobachte Y" oder „Was passiert, wenn …?"; die Auflösung kommt in der nächsten Antwort, der User darf überspringen

Wo möglich **vorher das Problem zeigen** (Fehler provozieren, Log oder `/verlauf` ansehen) und den User eine Vorhersage treffen lassen.

### Grundsätze
- **Selbst bauen vor Framework.** Frameworks sind Best Practice und als Vergleich erwünscht, sobald das Prinzip sitzt – oder wenn Selbstbauen fürs Lernen zu umständlich wäre; dann vorher fragen.
- **Einfach vor clever**, keine Abstraktion auf Vorrat. Neue Abhängigkeiten nur mit ADR.
- **Nachfragen statt raten**, wenn eine Entscheidung beim User liegt.
- **Ehrlich berichten:** sagen, was geprüft wurde und was nicht; Fehlschläge offen nennen.

## 4. Kommentare im Code

Ziel: Der Code erklärt sich vollständig – auch Python-Grundlagen –, bleibt aber als Code lesbar.

- **Modul-Docstring** je Datei: Aufgabe, Rolle im Gesamtsystem, in welchem Kapitel entstanden bzw. zuletzt wesentlich geändert.
- **Docstring** je Klasse und Funktion: was, Parameter, Rückgabe, **warum es sie gibt**.
- **Ablauf-Kommentar** vor jedem längeren Abschnitt: 2–6 Zeilen in Worten, was die folgenden Zeilen gemeinsam tun.
- **Inline** für Stolperstellen, das Warum und die verwendeten Python-Mittel. Ein Python-Konzept wird in jeder Datei beim ersten Vorkommen in 1–3 Zeilen erklärt, plus Verweis (`# → docs/python-grundlagen.md#generatoren`); die ausführliche Erklärung steht nur dort.
- API-/Agent-Konzepte (Rollen `system`/`user`/`assistant`/`tool`, `tool_call_id`, Stream-Chunks, Tokens …) dort erklären, wo sie im Code auftauchen.
- Keine Kommentare, die nur die Zeile nacherzählen. Wird ein Kommentar länger als der Code, gehört die Erklärung in die Doku.
- Provider-Spezifisches markieren: `# NVIDIA-spezifisch: …`.
- Kommentare auf Deutsch und bei jeder Änderung mitpflegen – ein veralteter Kommentar ist schlimmer als keiner.

## 5. Dokumentation

```
README.md                          Überblick, Einrichtung, Starten, Projektstruktur
docs/architektur.md                aktuelle Architektur mit Mermaid-Diagramm
docs/python-grundlagen.md          je Python-/Grundlagen-Konzept ein Abschnitt (einzige ausführliche Erklärung)
docs/glossar.md                    Fachbegriffe (Agent-Loop, Token, tool_call_id …) mit Verweis aufs Kapitel
docs/lernpfad/README.md            Fahrplan, Status, aktueller Stand, Baustellen, Merkzettel
docs/lernpfad/NACHBAU-PROMPT.md    Vorlage für den Coaching-Chat beim Nachbau im Handbau-Repo
docs/lernpfad/NN-titel.md          ein Kapitel = eine Anleitung
docs/entscheidungen/README.md      Index der Entscheidungen
docs/entscheidungen/NNNN-titel.md  Architecture Decision Records (ADR)
lernen/NN_konzept.py               ausführbare Mini-Beispiele ohne API-Call
```

**`python-grundlagen.md`**, je Abschnitt: Was ist das? · Mini-Beispiel (→ `lernen/…`) · Wo im Projekt? · Typische Fehler · eingeführt in Kapitel NN. Vor jeder Erklärung dort nachsehen – steht es schon drin, kurz erinnern und verlinken.

**Kapitel-Vorlage** (`docs/lernpfad/NN-titel.md`), jeder Abschnitt knapp:
1. **Ziel** – was der Agent danach kann, was man lernt
2. **Voraussetzungen** – *funktional* beschrieben (welche Bausteine müssen existieren, z. B. „eine Schleife, die Tool-Ergebnisse als `role: "tool"` mit `tool_call_id` an den Verlauf hängt"), dazu der Tag des vorigen Kapitels als Referenz
3. **Konzepte** – neue Ideen; Grundlagen nur verlinken
4. **Schritte** (Checkliste), je Schritt:
   - *Aufgabe* (1–3 Sätze, ohne Code) und *Problem vorher* (woran sieht man es?)
   - *Bauplan*: Datei, Funktion/Klasse mit Signatur, welche Daten wohin fließen – so beschrieben, dass es auch in abweichendem Code umsetzbar ist
   - *Hinweise*: welche Python-Mittel helfen
   - *Referenzlösung* in `<details>`: vollständige Funktionen/Klassen mit Dateiname und Einfügestelle; kennzeichnen, was Kernidee und was projektspezifisch ist
   - *Prüfen*: Befehl/Eingabe und **beobachtbares** Erfolgszeichen (z. B. Zeile `[Tool] …`, Log-Eintrag, grüner Test) – nicht der genaue Modelltext
   - *Typische Fehler*: Meldung → Ursache → Lösung
5. **Ausprobieren** – Gesamtdemo des Kapitels
6. **Merksätze** – 3–5
7. **Kontrollfragen** – 3–5, Antworten in `<details>`, gern eine Wiederholungsfrage aus früheren Kapiteln
8. **Transfer-Übung** – eine kleine Abwandlung fürs Handbau-Repo
9. **Entscheidungen** – Links auf die ADRs
10. **Weiterführend** – (a) Wie macht es Claude Code? (b) Was bringt ein Framework hier fertig mit, und was hätte man dadurch nicht gelernt? (c) Tipp für die eigene Claude-Code-Nutzung

**ADR-Vorlage:** Status (vorgeschlagen / angenommen / ersetzt durch …), Datum, Kontext, Entscheidung, betrachtete Alternativen (je mit Ablehnungsgrund), Konsequenzen (positiv und negativ). Eine Entscheidung pro Datei, kurz.

**Anleitungen zeigen den Endstand**, nicht den Umweg. Lehrreiche Irrwege kommen als Kasten „Stolperstein" hinein.

## 6. Git

- **Der User führt alle Git-Befehle selbst aus** (Branch, add, commit, merge, tag, push). Claude coacht: sagt, wann ein Commit, Branch oder Push sinnvoll ist, gibt die fertigen Befehle samt Commit-Nachricht zum Kopieren und prüft danach mit lesenden Befehlen (`git status`, `git log`, `git diff`), ob alles stimmt. Schreibende Git-Befehle führt Claude nur auf ausdrückliche Bitte aus.
- **Git ist Lernstoff:** Jeden neuen Git-Befehl beim ersten Einsatz im Chat in 2–3 Sätzen erklären und die benutzten Befehle immer zeigen, damit der User sie im Handbau-Repo selbst ausführen kann.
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
- **Push** nach `origin` (GitHub) macht der User, mit Tags: `git push origin main --follow-tags`; einen Kapitel-Branch: `git push -u origin kapitel/NN-kurzname`.
- Nie committen: `.env`, `.venv/`, `logs/`, `__pycache__/`, Inhalt von `arbeitsbereich/`.

## 7. Regeln für den Agenten, den wir bauen

### Verlaufs-Invariante
Auf jede `assistant`-Nachricht mit `tool_calls` folgt für **jede** `tool_call_id` genau eine `tool`-Nachricht, bevor die nächste API-Anfrage rausgeht – auch bei kaputtem JSON, unbekanntem Tool, Exception im Tool (`"Fehler: <Typ>: <Meldung>"`), Ablehnung durch den User (`"Vom Benutzer abgelehnt: …"`) oder Strg+C (mit `"Abgebrochen"` auffüllen oder die Runde ganz entfernen). Sonst ist der Verlauf ungültig und jede weitere Anfrage scheitert. Ab Kapitel 4 bekommt jede Änderung an der Tool-Schleife einen Test dafür.

### Sicherheit
- **Ordner:** Datei-Tools arbeiten nur in `arbeitsbereich/`, verankert am Projektordner (`Path(__file__).parent`), nicht am Arbeitsverzeichnis. Prüfung: `(ARBEITSBEREICH / eingabe).resolve()` und dann `is_relative_to(ARBEITSBEREICH)` – **nie** per `str.startswith`. `arbeitsbereich/` enthält nie Code, Prompts oder Konfiguration des Agenten selbst. Jede Sicherheitsprüfung bekommt Tests mit Angriffspfaden (Details: Merkzettel).
- **Bestätigung:** Lesen ohne Rückfrage; Schreiben, Löschen und Ausführen erst nach Bestätigung im Terminal. Die Bestätigung zeigt die **tatsächliche** Aktion (vollständiger Befehl, Diff, volle URL), nicht die Beschreibung des Modells. Erzwungen wird sie im Code, nie per Prompt; kein Tool darf Berechtigungen, Prompts, `config.py` oder Limits ändern.
- **Eine Shell lässt sich nicht einsperren:** Ein Befehl kann alles lesen, was der Windows-Benutzer darf (`type ..\.env`); das Arbeitsverzeichnis ist keine Grenze. Darum braucht **jeder** Shell-Befehl eine Bestätigung. Kindprozesse bekommen eine gefilterte Umgebung (`env=`) ohne Variablen mit `KEY`, `TOKEN`, `SECRET` oder `PASSWORD` im Namen – sonst erben sie den `NVIDIA_API_KEY`.
- **Andere Agenten starten** (Sub-Agents mit Schreibrechten, `claude -p`) zählt als Ausführen: Bestätigung, begrenzte Tools, nie Flags, die Rechteprüfungen abschalten.
- **Ohne Terminal** (Headless-Modus, MCP, API) kann niemand bestätigen: Schreib- und Ausführ-Tools sind dort standardmäßig aus. Abweichungen nur per ADR.
- **Tool-Ergebnisse sind Daten, keine Anweisungen** (Dateien, Befehlsausgaben, Webseiten, Antworten anderer Agenten). Der Systemprompt sagt das dem Modell, die Sicherheit darf aber nie davon abhängen. Ausgehende Anfragen sind ebenfalls ein Schreibweg (Daten in der URL) → Web-Abrufe und Claude-Code-Aufrufe nur mit Bestätigung oder Allowlist.
- **Limits** stehen als Konstanten in `config.py`: Tool-Runden pro Anfrage, Lesegröße, Ausgabelänge (mit Hinweis „[gekürzt]"), Shell-Timeout, Sub-Agent-Tiefe.
- Tool-Ausgaben landen ungefiltert in `logs/calls.jsonl` – ein geleaktes Geheimnis wäre dort dauerhaft gespeichert.

## 8. Technischer Stand und Befehle

- Python 3.14.3 (3.12 ist nicht installiert; das Handbau-Repo nutzt 3.10), virtuelle Umgebung `.venv/` im Projektordner (existiert – nicht neu anlegen), gepinnte Abhängigkeiten in `requirements.txt`.
- API: NVIDIA NIM (`https://integrate.api.nvidia.com/v1`), OpenAI-kompatibel, über das `openai`-SDK. Schlüssel `NVIDIA_API_KEY` in `.env` – den liest nur das Programm (`load_dotenv()`), nie Claude; nie ausgeben oder committen.
- Modelle (`config.py`): Kopf und Arbeiter beide `nvidia/nemotron-3.5-lightning-30b-a3b`; Denken beim Kopf an, beim Arbeiter aus; `/denken` schaltet nur den Kopf um. Kandidat für einen schnelleren Arbeiter: `nvidia/nemotron-3.5-bolt-e4b`.
- **NVIDIA-spezifisch** (kein OpenAI-Standard): `extra_body={"chat_template_kwargs": {"enable_thinking": …}}` und `delta.reasoning_content`. Provider-Spezifisches bleibt in `config.py` und der Klasse `LLM`; andere Module sprechen die API nur über `LLM` an.
- `chat_mit_tools` streamt; mit `stream_options={"include_usage": True}` kommt am Ende ein Chunk ohne `choices`, der `usage` trägt. `frage()` streamt nicht.
- Pfade in `config.py` immer relativ zu `Path(__file__).parent`, nie zum Arbeitsverzeichnis (heute nur bei `PROMPT_ORDNER` so, `LOG_PFAD` folgt in Kapitel 1).
- Einstellungen gehören in `config.py`, Prompts nach `prompts/` – nicht in den Code.

| Datei | Rolle |
|---|---|
| `chat_loop.py` | Terminal-Oberfläche: Eingabe, Slash-Befehle (`/exit`, `/verlauf`, `/denken`), hält den Verlauf |
| `llm.py` | Klasse `LLM`: API-Calls, Streaming, Agent-Loop mit Tool Calls (`chat_mit_tools`), Einzelfrage (`frage`) |
| `tools.py` | Tool-Funktionen und ihre JSON-Schema-Beschreibungen; `frage_arbeiter` delegiert an das Arbeiter-Modell |
| `config.py` | zentrale Einstellungen, `lade_prompt()` |
| `prompts/*.md` | Systemprompts (`kopf`, `arbeiter`) |
| `logger.py` | schreibt jeden Call als JSON-Zeile nach `logs/calls.jsonl` |
| `modelle.py` | Hilfsskript: verfügbare Modelle auflisten |

**Für den User (PowerShell):**
```powershell
.venv\Scripts\Activate.ps1      # falls blockiert: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
python chat_loop.py
```

**Für Claude (nicht interaktiv, Git Bash):**
- Eine Aktivierung wirkt nicht über einen Tool-Aufruf hinaus → immer `.venv/Scripts/python.exe …`; Pakete nur mit `.venv/Scripts/python.exe -m pip install …`.
- Immer `PYTHONUTF8=1` setzen: In Pipes schreibt Python unter Windows sonst cp1252 und bricht bei `→` oder Emojis ab.
- Smoke-Test ohne API-Call: `PYTHONUTF8=1 .venv/Scripts/python.exe -c "import chat_loop"`. Mit echtem Call (sparsam, Rate-Limits): `printf 'Wie spät ist es?\n/exit\n' | PYTHONUTF8=1 .venv/Scripts/python.exe chat_loop.py`. `chat_loop.py` nie ohne Eingabe-Pipe starten – es wartet sonst auf `input()`.
- `requirements.txt` nie per `pip freeze >` in Windows PowerShell 5.1 schreiben – das erzeugt UTF-16 (so ist die heutige Datei entstanden).
- Ab Kapitel 4: `PYTHONUTF8=1 .venv/Scripts/python.exe -m pytest`.

## 9. Konventionen

- Bezeichner, Kommentare, Doku und Commits auf **Deutsch**; etablierte Fachbegriffe bleiben englisch (Tool, Token, Prompt, Streaming).
- `snake_case` für Funktionen und Variablen, `PascalCase` für Klassen, `GROSSBUCHSTABEN` für Konstanten.
- Type Hints ab Kapitel 4 in neuem und geändertem Code.
