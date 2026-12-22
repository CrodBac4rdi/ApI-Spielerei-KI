# Kapitel 11: Kontext-Management

Danach bleibt der Verlauf von selbst klein: Der Agent misst, wie voll er ist, kürzt alte Tool-Ergebnisse und fasst alte Nachrichten zusammen, wie `/compact` in Claude Code.

**Voraussetzung:** Agent-Schleife mit Tools (Kapitel 1), Datei-Tools mit „erst lesen, dann ändern" (Kapitel 7).

**Warum überhaupt?** Das Modell hat kein Gedächtnis. Jede Anfrage schickt den ganzen Verlauf noch einmal mit. Bei 20 Runden bezahlst du eine gelesene Datei also bis zu 20-mal, und in einem langen Verlauf übersieht das Modell leichter etwas.

## Bausteine

| Problem | Lösung | Wo |
|---|---|---|
| Wie voll ist es? Tokens zählt nur die API, und erst nach der Anfrage | letzte Messung (`usage.prompt_tokens`) merken und nur schätzen, was seitdem dazukam: 3,5 Zeichen sind etwa ein Token | `kontext.belegt`, `LLM.gemessen` |
| Alte Tool-Ergebnisse sind lang und meist erledigt | ab halb vollem Budget nur die ersten 300 Zeichen behalten, die neuesten drei bleiben ganz. Das kostet keinen Modell-Aufruf | `kontext.kuerzen`, vor jeder Runde in `chat_mit_tools` |
| Reicht das nicht, muss auch das Gespräch schrumpfen | ab drei Vierteln schreibt das Modell eine Zusammenfassung. Sie ersetzt alles zwischen Systemprompt und letzter Frage. Gibt es nur eine Frage, wird auch sie zusammengefasst, sonst bliebe ein Verlauf mit einer riesigen Aufgabe immer voll | `kontext.zusammenfassen`, vor jeder neuen Eingabe in `beantworten` |
| Von Hand auslösen | `/kompakt`, im Browser der Knopf „Zusammenfassen"; `/kontext` zeigt den Füllstand, `/neu` leert den Verlauf | `chat_loop.py` |

## Fallen

- **Nachricht nie löschen, nur ihren Inhalt kürzen.** Zu jeder `tool_call_id` muss es genau ein Ergebnis geben, sonst lehnt die API alles Weitere ab. Beim Zusammenfassen fallen Aufruf und Ergebnis immer gemeinsam weg, weil an einer Benutzer-Frage geschnitten wird.
- **Vergessene Dateien.** Fällt der Inhalt einer Datei aus dem Verlauf, muss das Modell sie vor dem Ändern neu lesen (`datei_tools.vergessen`). Und die Sperre gegen doppelte Aufrufe wird gelöst, sonst dürfte es das gar nicht.
- **Zusammenfassung als `user`, nicht als `system`.** Darin steckt auch, was in Dateien stand. Das soll nie so viel Gewicht haben wie der eigene Systemprompt.
- **Erst fertig, dann tauschen.** Scheitert die Zusammenfassung, wird sie abgebrochen oder ist sie länger als das Original, bleibt der alte Verlauf stehen.
- **`nachrichten[:] = neu` statt `nachrichten = neu`.** Das erste ändert die Liste selbst (ABAP: `lt_nachrichten = lt_neu` bei einem `CHANGING`-Parameter), das zweite hängt nur den Namen in der Funktion um.

## Entscheidung: eigenes Budget

Das Modell verträgt je nach Quelle 262.000 bis 1 Million Tokens. Das Budget steht trotzdem auf 32.000 (`KONTEXT_BUDGET`): günstiger, und du siehst den Mechanismus arbeiten. Eine Zusammenfassung verliert immer Details. Wer mehr behalten will, setzt den Wert höher.

## Prüfen

- `python -m unittest` ist grün, neu ist `tests/test_kontext.py`.
- `KONTEXT_BUDGET` kurz auf 4000 setzen und ein paar Fragen stellen: In der Visualisierung fährt der Agent dann über „Platz schaffen".
- Etwas über dich erzählen, ein paar andere Fragen stellen, „Zusammenfassen" drücken und danach fragen.
