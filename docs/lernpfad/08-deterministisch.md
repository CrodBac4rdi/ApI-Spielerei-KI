# Kapitel 8: Agent mit engen Leitplanken

Der Agent entscheidet weiter selbst, Schritt für Schritt. Aber der Code gibt vor, was in jedem Schritt möglich ist. Das Modell wählt aus und formuliert, alles andere macht der Code.

**Voraussetzung:** Agent-Schleife mit Fehlern als Tool-Ergebnis (Kapitel 1) und `freigeben()` vor jedem Tool (Kapitel 7).

## Ablauf

1. **Wählen** (`tool_choice="required"`): Das Modell muss ein Tool nehmen. Aufhören ist auch ein Tool: `abschliessen` mit einem Grund aus fester Liste.
2. **Prüfen:** Gibt es das Tool, stimmen die Argumente, ist es erlaubt, war es schon dran? Dann ausführen und zurück zu 1.
3. **Formulieren** (`tool_choice="none"`): Tools sind verboten. Das Modell schreibt nur noch die Antwort aus den Ergebnissen.

## Leitplanken

| Problem | Lösung | Wo |
|---|---|---|
| Modell antwortet aus dem Kopf | Tool-Pflicht, freier Text wird in Phase 1 nicht angezeigt | `llm.py`, `chat_mit_tools` |
| Erfundene Parameter, falsche Typen | Prüfung gegen das Schema mit genauer Fehlermeldung | `pruefung.py` |
| Gleicher Aufruf doppelt | wird nicht noch einmal ausgeführt | `gelungen` in `chat_mit_tools` |
| Tool-Pflicht verführt zu Endlosrunden | Obergrenze pro Tool und Eingabe (`MAX_ERFOLGE`), weitere Aufrufe lehnt der Code ab | `config.py` |
| Modell dreht sich im Fehler | nach 3 Fehlern in Folge muss es antworten | `MAX_FEHLER_IN_FOLGE` |
| Modell umgeht ein Nein | eine Ablehnung beendet die Arbeit sofort | `chat_mit_tools` |
| Antwort behauptet etwas Falsches | Zeile `[Ausgeführt: ...]` kommt vom Code | `protokoll` |
| Gleiche Frage, anderer Ablauf | `temperature=0` und fester `seed` | `config.py` |

> **Stolperstein:** Tool-Pflicht allein machte es schlechter. Das Modell rief bis zu neunmal den Arbeiter auf, statt aufzuhören. Erst die Obergrenze pro Tool und ein klares „nicht_moeglich" haben das behoben.

> **Stolperstein:** Aufgebrauchte Tools aus der Auswahl zu nehmen war eine schlechte Idee. Das Modell hielt `uhrzeit` dann für erfunden und holte die Zeit noch einmal über die Shell. Tools bleiben deshalb sichtbar, der Code sagt nur Nein.

## Grenzen

- Ganz deterministisch wird ein Modell auf fremden Servern nie. Fest ist nur, was der Code erzwingt.
- Jede Eingabe braucht mindestens zwei Anfragen (wählen, formulieren), also mehr Tokens und Rate-Limit.
- Auch ein erlaubtes Tool kann das falsche sein. Darum wird gemessen.

## Prüfen

- `python -m unittest`: Regeln des Codes, ohne API.
- `python evals.py`: Verhalten des echten Modells. Jede Frage läuft dreimal, gezählt werden richtige Tools und gleicher Ablauf. Nach jeder Änderung an Prompt, Modell oder Tools laufen lassen.
