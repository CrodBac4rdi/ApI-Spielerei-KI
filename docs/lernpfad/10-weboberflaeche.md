# Kapitel 10: Weboberfläche und Visualisierung

Danach bedienst du den Agenten auch im Browser und siehst in einem Gleisbild live, welchen Weg deine Nachricht nimmt.

**Voraussetzung:** Agent-Schleife mit Bestätigung vor Tools (Kapitel 7), Leitplanken (Kapitel 8), Shell-Tool (Kapitel 9).

**Zum Nachbauen** lohnen sich nur Teil 1 und 2. HTML, CSS und JavaScript sagen wenig über Agenten, die kannst du kopieren.

## Teil 1: Der Kern meldet, statt zu drucken

| Problem | Lösung | Wo |
|---|---|---|
| `print` mitten in der Agent-Schleife passt nur zum Terminal | Der Kern ruft `melden(art, **daten)` auf, zum Beispiel `melden("tool_start", name=...)`. Diese Funktion bekommt er beim Erstellen übergeben (Callback) | `LLM.__init__` |
| Das Terminal soll aussehen wie vorher | eine Funktion, die aus Ereignissen wieder Text macht | `anzeige.im_terminal` |
| Die Rückfrage benutzt `input()` | `freigeben` bekommt die Frage-Funktion als Parameter. Ob gefragt wird, entscheidet weiter `freigeben` | `berechtigungen.py` |

## Teil 2: Der Server

| Problem | Lösung | Wo |
|---|---|---|
| Solange der Agent arbeitet, könnte der Server nichts annehmen | Der Agent läuft in einem eigenen Thread | `Sitzung.starten` |
| Der Browser soll alles sofort sehen, auch nach dem Neuladen | Ereignisse landen nummeriert in einer Liste, der Browser bekommt sie als Server-Sent Events | `Sitzung.melden`, `/api/ereignisse` |
| Der Agent muss auf deinen Klick warten | eine `Queue` zwischen den Threads. Jede Frage hat eine Nummer, alte Klicks gelten nicht | `Sitzung._fragen` |
| Stopp soll wirken wie Strg+C | `melden` wirft `KeyboardInterrupt`, sobald Stopp gedrückt ist. Ein laufender Befehl wird beendet | `Sitzung.melden`, `shell_tool.abbrechen` |
| Fremde Websites könnten den Agenten steuern | Schlüssel pro Start, Prüfung von `Host` und `Origin` | `web/server.py`, [Entscheidung 0001](../entscheidungen/0001-weboberflaeche.md) |

## Teil 3: Das Gleisbild

| Problem | Lösung | Wo |
|---|---|---|
| Das Diagramm soll nicht veralten | Code, Tools und Rechte kommen direkt aus dem Projekt. `ast` zerlegt die Dateien, ohne sie auszuführen | `web/ablauf.py` |
| Erklärungen kann kein Programm erraten | Sie stehen in einer eigenen Datei und werden in jedem Kapitel ergänzt | `web/ablauf.json` |
| Umbenannter Code, vergessene Ereignisse | Ein Test vergleicht Diagramm und Code | `AblaufTest` |
| Der Code ist zu schnell zum Zusehen | Jeder Schritt bleibt mindestens 0,4 Sekunden stehen, danach kannst du den Lauf abspielen | `diagramm.js` |

## Teil 4: Was steht in den Variablen?

| Problem | Lösung | Wo |
|---|---|---|
| Der Code allein zeigt nicht, was wirklich drinsteht | `sys.settrace`: Python ruft vor jeder Zeile unsere Funktion auf, sie vergleicht die Variablen mit dem Stand davor. So arbeiten auch Debugger | `web/aufzeichnung.py` |
| Listen ändern sich später noch. Ein Verweis (in ABAP: Feldsymbol) würde für jeden Schritt den Endstand zeigen | Kopie, aber nur wenn sich der Wert geändert hat. Sonst gilt der vom letzten Schritt weiter | `kopie`, `vergleichen` |
| `TOOLS` oder `config.SEED` gehören nicht zur Funktion | `ast` findet alle benutzten Namen, die Werte kommen aus `frame.f_globals` | `aussen` |
| Große Listen vor jeder Zeile zu kopieren dauert ewig | nur bei neuem Schritt, anderer Länge, neuem Objekt oder am Ende der Funktion | `merkmal` |
| Schleifen erzeugen riesige Mengen | pro Schritt im Diagramm bleibt nur der letzte Wert je Zeile | `merken` |
| Geheimnisse könnten sichtbar werden | `erstelle_client` und `_umgebung` werden nie aufgezeichnet, bekannte Schlüssel überall ersetzt | `GESPERRT`, `_geheimnisse` |

## Grenzen

- Das Aufzeichnen kostet etwas Zeit, meist ein paar Millisekunden pro Schritt. Bei sehr langen Schleifen fehlen Zwischenwerte. Im Terminal läuft es nicht mit.

- Stopp wirkt erst, wenn das nächste Stück vom Modell kommt. Schweigt das Modell, kann das etwas dauern.
- Neue Tools erscheinen nach einem Neustart des Servers, geänderter Code schon nach dem Neuladen der Seite.

## Prüfen

- `python -m unittest` ist grün.
- `python web_start.py`, Tab „Visualisierung“, dann „Schreib eine Einkaufsliste mit Milch und Brot in einkauf.md“. Das Signal wird rot, bis du klickst.
- Auf „Modell wählt“ klicken: Dort stehen die Nachrichten, die das Modell in dieser Runde bekommen hat.
