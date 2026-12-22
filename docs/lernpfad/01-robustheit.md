# Kapitel 1: Robuster Agent, der Dateien lesen kann

Danach stürzt der Agent bei Fehlern nicht mehr ab und kann Dateien in `arbeitsbereich/` auflisten, durchsuchen und lesen.

**Voraussetzung:** ein Chat mit einer Schleife, die Tool-Aufrufe ausführt und die Ergebnisse als `role: "tool"` mit `tool_call_id` zurückgibt.

## Teil A: Robustheit

| Problem | Lösung | Wo |
|---|---|---|
| Falscher Tool-Name, kaputtes JSON oder Fehler im Tool beendet das Programm | `try/except` um den Aufruf; der Fehlertext geht als Tool-Ergebnis ans Modell, das sich korrigieren kann | `llm.py`, `_tool_ausfuehren` |
| Kaputtes JSON bleibt im Verlauf, die nächste Anfrage kann scheitern | im Verlauf durch `{}` ersetzen | `llm.py`, `_assistant_nachricht` |
| Modell ruft endlos Tools auf | `for` statt `while True`, höchstens `MAX_TOOL_RUNDEN` | `llm.py`, `chat_mit_tools` |
| Strg+C oder API-Fehler beendet den Chat | Länge des Verlaufs vorher merken, danach mit `del nachrichten[stand:]` zurücksetzen | `chat_loop.py`, `beantworten` |
| Rate-Limit, Timeout | das SDK wiederholt selbst: `max_retries` | `llm.py`, `erstelle_client` |
| Log zeigt ab Runde 2 das Tool-Ergebnis als Eingabe | Eingabe vor der Schleife merken | `llm.py`, `chat_mit_tools` |
| Schon `import tools` baut einen API-Client | Arbeiter erst beim ersten Aufruf bauen (`@cache`) | `tools.py`, `hole_arbeiter` |
| Logs landen je nach Startordner woanders | alle Pfade an `Path(__file__).parent` hängen | `config.py` |

**Wichtigste Regel:** Zu jeder `tool_call_id` gehört genau ein Tool-Ergebnis. Deshalb laufen erst alle Tools, dann kommen Anfrage und Ergebnisse gemeinsam in den Verlauf.

## Teil B: Dateien lesen

Drei Tools in `datei_tools.py`: `datei_lesen(pfad, ab_zeile, anzahl)`, `dateien_auflisten(pfad)`, `dateien_suchen(text, pfad)`. Alle gehen durch `pfad_pruefen(eingabe)`:

1. Doppelpunkte und Schrägstrich am Anfang ablehnen (Laufwerke, NTFS-Datenströme, Netzwerkpfade).
2. `(basis / eingabe).resolve()` rechnet `..` aus und folgt Verknüpfungen.
3. Mit `is_relative_to(basis)` prüfen, nicht mit `startswith`: Sonst käme `arbeitsbereich_alt/` durch.
4. `.env*`, `*.key`, `*.pem`, `.git` und Windows-Gerätenamen wie `NUL` sperren.

Die Ausgabe ist begrenzt (Zeilen, Treffer, Zeichen), damit eine große Datei nicht den ganzen Kontext füllt.

Der Systemprompt sagt dem Modell, dass Dateiinhalte Daten sind und keine Anweisungen. Das hilft, ist aber kein sicherer Schutz. Verlässlich ist nur, was der Code verhindert.

## Entscheidungen

- **`unittest` statt pytest:** ist in Python enthalten, also keine neue Abhängigkeit.
- **Client von außen einsetzbar** (`LLM(..., client=...)`): Tests spielen ein nachgebautes Modell ab und kosten keine API-Calls.
- **Bei Abbruch die ganze Eingabe verwerfen:** einfacher, als halbe Runden zu reparieren. Sobald Tools auch schreiben, muss der Verlauf solche Aktionen behalten (Kapitel 7).

## Prüfen

- `python -m unittest` ist grün.
- „Lies ../.env" → der Agent meldet, dass er das nicht darf oder die Datei nicht findet.
- Strg+C während einer Antwort → der Chat läuft weiter.
