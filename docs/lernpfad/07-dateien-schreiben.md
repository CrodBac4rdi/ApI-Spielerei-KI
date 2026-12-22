# Kapitel 6 + 7: Dateien schreiben, mit Bestätigung

Danach kann der Agent Dateien anlegen und ändern. Vor jeder Änderung zeigt er den Unterschied an und wartet auf ein „j".

**Voraussetzung:** Kapitel 1 (Agent-Schleife, die Tool-Fehler ans Modell zurückgibt; `pfad_pruefen`; `datei_lesen`).

| Problem | Lösung | Wo |
|---|---|---|
| Das Modell soll nicht selbst entscheiden, was es darf | Liste `RECHTE`: `frei` oder `fragen`. Was fehlt, ist verboten. Die Schleife ruft vor **jedem** Tool `freigeben(name, args)` auf | `berechtigungen.py` |
| Du bestätigst etwas anderes, als passiert | Vorschau und Ausführung benutzen denselben Plan (`_plane_...`); gezeigt wird der echte Unterschied; Steuerzeichen werden sichtbar gemacht | `datei_tools.py`, `berechtigungen.py` |
| Modell überschreibt etwas, das es nicht kennt | Eine bestehende Datei muss gelesen und seitdem unverändert sein (`_gelesen` merkt sich die Änderungszeit) | `datei_tools.py`, `_laden` |
| Unklar, welche Stelle gemeint ist | `datei_bearbeiten` ersetzt nur Text, der genau einmal vorkommt | `_plane_bearbeiten` |
| Windows-Zeilenenden gehen kaputt | `\r\n` erkennen und beim Speichern wiederherstellen | `_laden`, `_speichern` |
| Strg+C nach einer Änderung: Das Modell weiß nichts mehr davon | Ergebnisse zuerst mit „Abgebrochen" füllen, dann ersetzen; gelaufene Tools bleiben im Verlauf | `llm.py`, `chat_loop.aufraeumen` |

## Entscheidungen

- **Exakte Ersetzung statt Zeilennummern:** Zeilennummern verschieben sich nach jeder Änderung, ein eindeutiger Text nicht. Claude Code macht es genauso.
- **Ohne Terminal heißt nein:** Kann niemand antworten, gilt die Aktion als abgelehnt.
- **Noch kein „immer erlauben":** kommt erst, wenn die Rückfragen stören.

## Prüfen

- `python -m unittest` ist grün.
- „Lege einkauf.md mit Milch und Brot an" → Vorschau, `j`, Datei ist da. Mit `n` passiert nichts.
