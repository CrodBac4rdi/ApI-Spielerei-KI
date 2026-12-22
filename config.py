"""Zentrale Einstellungen. Alles, was man mal ändern will, steht hier."""
from datetime import date
from pathlib import Path

# Ordner, in dem diese Datei liegt. Alle Pfade hängen daran, damit das Programm
# aus jedem Verzeichnis heraus dieselben Dateien findet.
BASIS = Path(__file__).resolve().parent

# API
BASE_URL = "https://integrate.api.nvidia.com/v1"
TIMEOUT_S = 120
# So oft wiederholt das SDK eine Anfrage bei Timeout, Rate-Limit (429) oder
# Serverfehler (5xx). Die Wartezeit wächst dabei von Versuch zu Versuch.
MAX_WIEDERHOLUNGEN = 3

# Modelle
MODELL_KOPF = "nvidia/nemotron-3.5-lightning-30b-a3b"
MODELL_ARBEITER = "nvidia/nemotron-3.5-lightning-30b-a3b"
KOPF_DENKT = True
ARBEITER_DENKT = False

# Gleiche Frage, möglichst gleicher Ablauf: Temperatur 0 nimmt immer das
# wahrscheinlichste Wort, SEED legt den restlichen Zufall fest. Ganz
# deterministisch wird ein Modell auf fremden Servern trotzdem nicht.
TEMPERATUR = 0
SEED = 42

# Grenzen für den Agenten
# So oft darf ein Tool pro Eingabe gelingen. Weitere Aufrufe lehnt der Code
# ab. Ohne Eintrag gilt nur MAX_TOOL_RUNDEN.
MAX_ERFOLGE = {"uhrzeit": 1, "frage_arbeiter": 3}
MAX_FEHLER_IN_FOLGE = 3         # danach muss der Agent antworten
MAX_TOOL_RUNDEN = 20            # Anfragen pro Eingabe, danach ist Schluss
MAX_AUSGABE_ZEICHEN = 10_000    # längere Tool-Ergebnisse werden gekürzt

# Kontext: So viele Tokens darf der Verlauf brauchen. Das ist unser eigenes Budget,
# das Modell könnte viel mehr. Aber jede Anfrage schickt alles noch einmal mit, und
# in einem langen Verlauf übersieht das Modell leichter etwas.
KONTEXT_BUDGET = 32_000
KUERZEN_AB = 0.5                # ab halb voll: alte Tool-Ergebnisse kürzen
ZUSAMMENFASSEN_AB = 0.75        # ab drei Vierteln: alten Verlauf zusammenfassen
ERGEBNISSE_BEHALTEN = 3         # die neuesten Tool-Ergebnisse bleiben vollständig
KURZ_ZEICHEN = 300              # so viel bleibt von einem gekürzten Ergebnis
PROTOKOLL_ZEICHEN = 1_500       # pro Tool-Ergebnis in der Vorlage zum Zusammenfassen
ZEICHEN_PRO_TOKEN = 3.5         # Faustregel für Deutsch, nur zum Schätzen

# Datei-Tools: Nur in diesem Ordner darf der Agent arbeiten.
ARBEITSBEREICH = BASIS / "arbeitsbereich"
MAX_LESE_ZEILEN = 500           # pro Aufruf von datei_lesen
MAX_TREFFER = 50                # pro Aufruf von dateien_suchen
MAX_SUCH_BYTES = 1_000_000      # größere Dateien überspringt die Suche
MAX_SCHREIB_ZEICHEN = 100_000

# Shell-Tool
SHELL_TIMEOUT_S = 60
MAX_SHELL_BYTES = 8_000         # längere Ausgaben: nur Anfang und Ende

# Weboberfläche
WEB_PORT = 8765                 # http://127.0.0.1:8765, nur von diesem Rechner erreichbar

# Logging
LOG_PFAD = BASIS / "logs" / "calls.jsonl"

# Prompts liegen als Textdateien im Ordner prompts/
PROMPT_ORDNER = BASIS / "prompts"


def lade_prompt(name):
    """Liest prompts/<name>.md und gibt den Text zurück."""
    return (PROMPT_ORDNER / f"{name}.md").read_text(encoding="utf-8").strip()


def systemprompt():
    """Prompt des Kopfs plus Angaben zur Umgebung.

    Ohne sie schlägt das Modell Linux-Befehle vor und rät beim Datum.
    """
    umgebung = (f"Umgebung: Windows, PowerShell 5.1, Arbeitsordner {ARBEITSBEREICH}, "
                f"heute ist der {date.today():%d.%m.%Y}.")
    return f"{lade_prompt('kopf')}\n\n{umgebung}"
