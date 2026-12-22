# Kapitel 9: Shell-Tool

Danach kann der Agent Befehle ausführen, zum Beispiel ein Skript schreiben, starten und auf Fehler reagieren. Jeder Befehl braucht dein `j`.

**Voraussetzung:** Bestätigung vor Tools (Kapitel 7), Leitplanken (Kapitel 8).

> **Wichtig:** Eine Shell lässt sich nicht auf einen Ordner beschränken. Ein bestätigter Befehl kann alles, was du am Rechner auch darfst. Lies ihn, bevor du `j` drückst. Alles andere hier begrenzt nur Unfälle.

| Problem | Lösung | Wo |
|---|---|---|
| Befehl kann Schaden anrichten | immer `FRAGEN`, die Vorschau zeigt den vollständigen Befehl | `berechtigungen.py` |
| Kindprozesse erben den API-Schlüssel | Variablen mit `KEY`, `TOKEN`, `SECRET`, `PASS`, `CREDENTIAL` im Namen entfernen | `_umgebung` |
| `git` im Arbeitsbereich trifft das Projekt-Repo | `GIT_CEILING_DIRECTORIES` | `_umgebung` |
| Befehl wartet auf eine Eingabe | `stdin=DEVNULL` | `shell_ausfuehren` |
| Befehl läuft ewig | Timeout, danach `taskkill /T` für alle Kindprozesse | `_beenden` |
| Hintergrundprogramm blockiert | Ausgabe in eine Datei statt in eine Pipe | `shell_ausfuehren` |
| Anführungszeichen und Umlaute gehen kaputt | Skript als Base64 übergeben, Ausgabe auf UTF-8 stellen | `START`, `SKRIPT` |
| Riesige Ausgabe | Anfang und Ende behalten, Mitte kürzen | `_kuerzen` |
| Gescheiterter Befehl sieht aus wie Erfolg | Exit-Code ungleich 0 wird ein Fehler | `BefehlFehlgeschlagen` |
| Modell schlägt Linux-Befehle vor | Systemprompt nennt Windows, PowerShell, Ordner, Datum | `config.systemprompt` |

## Entscheidungen

- **PowerShell statt cmd:** ist überall auf Windows dabei und kann mehr. Nachteil: der Start dauert etwas länger.
- **Kein `-EncodedCommand`:** Damit mischt PowerShell technisches XML (`CLIXML`) in die Ausgabe.
- **`.env` im Befehl ist gesperrt:** Das ist nur ein Stolperdraht und leicht zu umgehen. Schutz bietet die Bestätigung.

## Prüfen

- `python -m unittest` ist grün.
- „Schreibe demo/fib.py, das die ersten 10 Fibonacci-Zahlen ausgibt, und führe es aus." → zwei Rückfragen, dann das Ergebnis.
