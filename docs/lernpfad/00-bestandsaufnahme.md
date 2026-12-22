# Kapitel 0: Bestandsaufnahme

## 1. Ziel

Danach verhält sich der Agent **genauso wie vorher**, aber jede Datei ist ausführlich kommentiert, Git ist aufgeräumt, und die Doku-Struktur steht. Du kannst jede Datei mit eigenen Worten erklären und weißt, welche Schwachstellen in Kapitel 1 behoben werden.

Du lernst dabei: wie der bestehende Agent intern zusammenhängt, und mit Git Branch, Tag und Merge.

## 2. Voraussetzungen

- Ein Chat-Programm im Terminal, das den Verlauf als Liste von Nachrichten (`role` + `content`) hält und an ein OpenAI-kompatibles Modell schickt.
- Eine Schleife, die Tool-Aufrufe des Modells ausführt und die Ergebnisse als `role: "tool"` mit `tool_call_id` an den Verlauf hängt.
- Ein Tool, das Aufgaben an ein zweites Modell (den „Arbeiter“) weitergibt.
- Referenzstand: Tag `basis` (= Commit `d390d95`, gemeinsamer Stand mit dem Handbau-Repo).

## 3. Konzepte

- **Python:** Klassen und `self`, Funktionen als Werte, `**kwargs`, Context Manager (`with`), Iteration über einen Stream → Details in `docs/python-grundlagen.md`.
- **Agent/API:** Nachrichten-Rollen, Tool-Beschreibung als JSON Schema, Agent-Loop, Stream-Chunks, Log als JSONL.
- **Git:** Branch, Tag, Merge mit `--no-ff`; gezieltes Stagen; Dateien mit `git rm --cached` aus Git nehmen, ohne sie zu löschen.

## 4. Schritte

- [x] **Schritt 1 – Kapitel starten:** Tag `basis` auf `d390d95` setzen, Branch `kapitel/00-bestandsaufnahme` anlegen, diese Kapiteldatei committen.
- [x] **Schritt 2 – Git aufräumen:** `.gitignore` um `arbeitsbereich/` ergänzen, `requirements.txt` auf UTF-8 umstellen. (Tippfehler in `.gitignore` und `__pycache__` aus Git nehmen: schon erledigt in `ce19819`.)
- [x] **Schritt 3 – Selbsteinschätzung:** jede Datei mit eigenen Worten erklären, Wissensstand festhalten (ohne Code).
- [ ] **Schritt 4 – `config.py`, `logger.py`, `modelle.py` kommentieren** (Konzept: `with`).
- [ ] **Schritt 5 – `tools.py` kommentieren** (Konzept: Funktionen als Werte; Tool-Schema).
- [ ] **Schritt 6 – `llm.py` Teil 1: Klasse `LLM`, `__init__`, `frage()`** (Konzept: Klassen/`self`; Rollen).
- [ ] **Schritt 7 – `llm.py` Teil 2: `_stream_ausgeben`** (Konzept: Iteration über einen Stream; Chunks).
- [ ] **Schritt 8 – `llm.py` Teil 3: `chat_mit_tools`** (Konzept: `**kwargs`; Agent-Loop, `tool_call_id`).
- [ ] **Schritt 9 – `chat_loop.py` kommentieren** (Eingabeschleife, Slash-Befehle, Verlauf).
- [ ] **Schritt 10 – Rückblick auf die 8 bisherigen Commits** (`git log`, `git show`).
- [ ] **Schritt 11 – Doku:** README, Architektur, Glossar, ADRs, Nachbau-Prompt.
- [ ] **Schritt 12 – Abschluss:** Merksätze, Kontrollfragen, Transfer-Übung; Merge und Tag `kapitel-00`.

In Kapitel 0 wird **kein Verhalten geändert**. Gefundene Schwachstellen werden nur mit `# BAUSTELLE (Kapitel 1): …` markiert.

### Schritt 1 – Kapitel starten

*Aufgabe:* Den gemeinsamen Ausgangspunkt mit dem Handbau-Repo als Tag festhalten und für das Kapitel einen eigenen Branch anlegen.

*Problem vorher:* Ohne Lesezeichen muss man sich die Commit-Nummer `d390d95` merken. Und ohne Branch landet halbfertige Arbeit direkt auf `main`.

*Befehle:*
```powershell
git tag -a basis d390d95 -m "Gemeinsamer Stand mit dem Handbau-Repo"
git switch -c kapitel/00-bestandsaufnahme
git add CLAUDE.md docs/lernpfad/README.md docs/lernpfad/00-bestandsaufnahme.md
git status
git diff --staged --stat
git commit -m "Kapitel 0 planen" -m "Kapiteldatei mit Ziel und Checkliste anlegen, Status auf in Arbeit."
```

*Prüfen:* `git tag` zeigt `basis`. `git branch --show-current` zeigt `kapitel/00-bestandsaufnahme`. `git log --oneline -1` zeigt den neuen Commit.

*Typische Fehler:*
- `fatal: tag 'basis' already exists` → Der Tag ist schon da. Mit `git show basis` prüfen, ob er auf `d390d95` zeigt.
- `git switch -c` meldet, dass lokale Änderungen überschrieben würden → Das passiert hier nicht: Nicht committete Änderungen wandern beim Anlegen eines neuen Branches einfach mit.

### Schritt 2 – Git aufräumen

*Aufgabe:* Git soll Änderungen an `requirements.txt` lesbar anzeigen und den späteren Arbeitsordner des Agenten ignorieren.

*Problem vorher:* Eine Zeile in `requirements.txt` ändern und `git diff` aufrufen. Es erscheint nur `Binary files a/requirements.txt and b/requirements.txt differ`. Die Datei ist in UTF-16 gespeichert (Windows PowerShell 5.1 macht das bei `>`), und Git hält sie deshalb für binär.

*Bauplan:* `requirements.txt` mit gleichem Inhalt als UTF-8 speichern. In `.gitignore` die Zeile `arbeitsbereich/` ergänzen.

*Hinweise:* In VS Code geht das ohne Code: unten rechts auf `UTF-16 LE` klicken → „Mit Codierung speichern“ → `UTF-8`.

<details><summary>Referenzlösung</summary>

`.gitignore` (Kernidee: ein Muster pro Zeile, `/` am Ende heißt „Ordner“):
```
.env
.venv/
__pycache__/
*.jsonl

# Arbeitsordner des Agenten (ab Kapitel 3): Inhalt ist nur Spielmaterial
arbeitsbereich/
```

`requirements.txt` in PowerShell umstellen:
```powershell
$zeilen = Get-Content requirements.txt
[IO.File]::WriteAllLines("$PWD\requirements.txt", $zeilen)
```
</details>

*Prüfen:*
- `git check-ignore -v arbeitsbereich/test.txt` nennt die passende Zeile aus `.gitignore`.
- Nach dem Commit eine Zeile in `requirements.txt` ändern: `git diff` zeigt jetzt `+` und `-` Zeilen. Danach `git restore requirements.txt`.

*Typische Fehler:*
- Der Diff **dieses** Commits zeigt noch einmal „Binary files differ“ → normal, weil die alte Seite des Vergleichs noch UTF-16 ist. Ab dem nächsten Commit ist er lesbar.
- Eine Datei wird trotz `.gitignore` weiter verfolgt → `.gitignore` wirkt nur auf Dateien, die Git noch nicht kennt. Mit `git rm --cached <datei>` herausnehmen.

### Schritt 3 – Selbsteinschätzung

*Aufgabe:* Jede Frage in ein, zwei Sätzen beantworten, ohne in die Doku zu schauen, und sich eine Note geben: 1 = kann ich erklären, 2 = ungefähr, 3 = unklar. Erst danach mit der Musterantwort vergleichen.

*Problem vorher:* Ohne Selbsttest merkt man nicht, welche Teile des eigenen Codes man nur ungefähr versteht.

| | Frage | Selbst | Nach Vergleich | Darauf achten beim Kommentieren |
|---|---|---|---|---|
| A | `config.py`: Warum eine eigene Datei, was macht `lade_prompt`? | 1 | 1 | – |
| B | `logger.py`: Was machen `with open(...)` und `"a"`? | 1 | 2 | `with` schließt die Datei automatisch |
| C | `tools.py`: Warum `FUNKTIONEN` und `TOOLS`? | 1 | 2 | `TOOLS` ist die Beschreibung fürs Modell |
| D | `llm.py`: Was ist `self`, was passiert bei `LLM(...)`? | 1 | 2 | `self` ist das Objekt, nicht die Klasse |
| E | `llm.py`: Warum setzt `_stream_ausgeben` Stücke zusammen? | 1 | 1 | – |
| F | `llm.py`: Warum die Schleife in `chat_mit_tools`, wann endet sie? | 1 | 1 | auch ein einzelner Tool-Aufruf braucht eine zweite Runde |
| G | `chat_loop.py`: Warum immer die ganze Liste `nachrichten`? | 1 | 2 | das Modell hat kein Gedächtnis |

<details><summary>Musterantworten</summary>

- **A:** Alles, was man ändern will, steht an einer Stelle. `lade_prompt` liest einen Prompt aus `prompts/` als Text ein.
- **B:** `open` öffnet die Datei, `"a"` hängt hinten an, statt zu überschreiben. `with` schließt die Datei am Ende des Blocks automatisch, auch bei einem Fehler.
- **C:** `TOOLS` bekommt das Modell: Name, Beschreibung und Parameter. `FUNKTIONEN` benutzt nur unser Programm: Es ordnet dem Namen die echte Python-Funktion zu. Das Modell sieht den Code nie und führt nichts selbst aus.
- **D:** Die Klasse ist der Bauplan, `LLM(...)` baut daraus ein Objekt und ruft `__init__` auf. `self` ist das Objekt, mit dem gerade gearbeitet wird.
- **E:** Beim Streaming kommt die Antwort in kleinen Stücken (Chunks), auch die Argumente der Tool-Aufrufe.
- **F:** Nach jedem Tool-Aufruf muss das Modell das Ergebnis sehen, also braucht es eine weitere Anfrage. Schluss ist, wenn eine Antwort keine Tool-Aufrufe mehr enthält.
- **G:** Das Modell merkt sich zwischen zwei Anfragen nichts. Es kennt nur, was in dieser Anfrage steht.
</details>

*Prüfen:* Zu jeder Frage mit Note 2 oder 3 weißt du, was in deiner Antwort gefehlt hat.

## 5. Ausprobieren

*(folgt am Kapitelende)*

## 6. Merksätze

*(folgt am Kapitelende)*

## 7. Kontrollfragen

*(folgt am Kapitelende)*

## 8. Transfer-Übung

*(folgt am Kapitelende)*

## 9. Entscheidungen

*(folgt in Schritt 11)*

## 10. Weiterführend

*(folgt am Kapitelende)*
