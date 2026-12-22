# Eigener KI-Agent

Ein kleines „Claude Code" zum Selberbauen: ein Agent im Terminal und im Browser, der Tools benutzt und Dateien liest und bearbeitet und Befehle ausführt. Er läuft mit Nemotron über die NVIDIA-API, ohne Agent-Framework.

## Einrichten (PowerShell)

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Dann eine Datei `.env` anlegen: `NVIDIA_API_KEY=dein-schlüssel`

## Benutzen

```powershell
python web_start.py    # im Browser, mit Visualisierung
python chat_loop.py    # im Terminal
```

Im Browser zeigt der Tab **Visualisierung** als Linienplan, welchen Weg deine Nachricht nimmt. Drüberfahren erklärt eine Station, ein Klick zeigt Details und Code. Unter dem Code steht, was bei deiner Nachricht wirklich in den Variablen war, im Code siehst du es beim Drüberfahren. Fertige Läufe kannst du abspielen.

Im Terminal gibt es diese Befehle:

| Befehl | Wirkung |
|---|---|
| `/hilfe` | alle Befehle |
| `/verlauf` | alle Nachrichten anzeigen |
| `/denken` | Denken an- oder ausschalten |
| `/tokens` | Verbrauch der Sitzung |
| `/kontext` | wie voll der Verlauf ist |
| `/kompakt` | alten Verlauf zusammenfassen (im Browser: Knopf „Zusammenfassen“) |
| `/neu` | Verlauf leeren |
| `/exit` | beenden |
| Strg+C | laufende Antwort abbrechen |

Die Datei-Tools arbeiten nur im Ordner `arbeitsbereich/`, alles außerhalb ist gesperrt. Lesen darf er frei. Vor jeder Änderung zeigt er den Unterschied an und wartet auf dein `j`.

**Vorsicht bei Befehlen:** Auch sie laufen erst nach deinem `j`, sind aber nicht auf den Ordner beschränkt. Lies sie, bevor du bestätigst.

## Aufbau

| Datei | Aufgabe |
|---|---|
| `chat_loop.py` | Terminal-Oberfläche, hält den Verlauf |
| `web_start.py`, `web/` | Weboberfläche: Server, Sitzung, Diagramm |
| `anzeige.py` | macht aus den Meldungen des Agenten Text im Terminal |
| `llm.py` | API-Calls, Streaming, Agent-Schleife |
| `kontext.py` | hält den Verlauf klein: messen, kürzen, zusammenfassen |
| `tools.py` | Tools und ihre Beschreibung für das Modell |
| `datei_tools.py` | Dateien lesen, suchen, schreiben, bearbeiten; Pfadprüfung |
| `shell_tool.py` | PowerShell-Befehle ausführen |
| `berechtigungen.py` | welches Tool frei ist und welches fragt |
| `pruefung.py` | prüft die Argumente jedes Tool-Aufrufs |
| `config.py`, `prompts/` | Einstellungen, Grenzen, Systemprompts |
| `logger.py` | jeder Call als JSON-Zeile in `logs/calls.jsonl` |
| `modelle.py` | verfügbare Modelle auflisten |

Tests (ohne API-Calls): `python -m unittest`

Messen, ob das echte Modell die richtigen Tools wählt: `python evals.py`

Fahrplan und Stand: [docs/lernpfad/README.md](docs/lernpfad/README.md)
