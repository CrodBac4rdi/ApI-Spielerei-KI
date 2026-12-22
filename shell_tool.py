"""Shell-Tool: führt einen PowerShell-Befehl im Arbeitsbereich aus.

Eine Shell lässt sich nicht einsperren: Ein Befehl kann alles, was du am Rechner
auch darfst. Der eigentliche Schutz ist deine Bestätigung vor JEDEM Befehl
(berechtigungen.py). Alles hier begrenzt nur Unfälle.
"""
import base64
import os
import subprocess
import tempfile

import config

# Umgebungsvariablen mit diesen Wörtern im Namen bekommt der Befehl nicht zu sehen.
# Sonst könnte er zum Beispiel den NVIDIA_API_KEY ausgeben.
GEHEIM = ("KEY", "TOKEN", "SECRET", "PASS", "CREDENTIAL")

# Vor dem Befehl: Ausgabe als UTF-8 und ohne Fortschrittsbalken.
# Nach dem Befehl: Fehlschlag als Exit-Code weitergeben.
SKRIPT = """[Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
$ProgressPreference = 'SilentlyContinue'
{befehl}
$ok = $?
if ($LASTEXITCODE) {{ exit $LASTEXITCODE }}
if (-not $ok) {{ exit 1 }}
"""


# Wickelt das Skript aus, siehe shell_ausfuehren().
START = ("& ([ScriptBlock]::Create([Text.Encoding]::Unicode.GetString("
         "[Convert]::FromBase64String('{skript}'))))")


class BefehlFehlgeschlagen(Exception):
    """Der Befehl lief, endete aber mit einem Fehler oder wurde abgebrochen."""


def _pruefen(befehl):
    """Lehnt Befehle ab, die offen nach Geheimnissen greifen. Umgehbar, siehe oben."""
    if not befehl.strip():
        raise ValueError("Der Befehl ist leer.")
    for tabu in (".env", "nvidia_api_key"):
        if tabu in befehl.lower():
            raise PermissionError(f"Befehle mit {tabu} sind gesperrt.")


def _umgebung():
    """Kopie der Umgebungsvariablen ohne Geheimnisse."""
    umgebung = {name: wert for name, wert in os.environ.items()
                if not any(wort in name.upper() for wort in GEHEIM)}
    umgebung["PYTHONUTF8"] = "1"
    # Der Arbeitsbereich liegt im Projekt-Repo. Ohne diese Grenze würde
    # "git commit" dort unser eigenes Projekt verändern.
    umgebung["GIT_CEILING_DIRECTORIES"] = str(config.ARBEITSBEREICH.resolve().parent)
    return umgebung


# Der gerade laufende Befehl, damit ihn "Stopp" auf der Website beenden kann.
_laufend = None


def abbrechen():
    """Beendet den laufenden Befehl. Wird aus einem anderen Thread aufgerufen."""
    prozess = _laufend
    if prozess and prozess.poll() is None:  # None heißt: läuft noch
        _beenden(prozess)


def _beenden(prozess):
    """Beendet den Prozess samt allen Programmen, die er gestartet hat (/T)."""
    subprocess.run(["taskkill", "/T", "/F", "/PID", str(prozess.pid)], capture_output=True)
    prozess.wait()


def _kuerzen(datei):
    """Liest die Ausgabe. Bei Überlänge bleiben Anfang und Ende, denn die
    entscheidende Fehlermeldung steht meistens ganz unten."""
    haelfte = config.MAX_SHELL_BYTES // 2
    groesse = datei.seek(0, os.SEEK_END)
    datei.seek(0)
    if groesse <= 2 * haelfte:
        roh = datei.read()
    else:
        anfang = datei.read(haelfte)
        datei.seek(-haelfte, os.SEEK_END)
        roh = anfang + b"\n[... gek\xc3\xbcrzt ...]\n" + datei.read()
    return roh.decode("utf-8", errors="replace").replace("\r\n", "\n").strip()


def vorschau_shell(befehl):
    _pruefen(befehl)
    return f"BEFEHL AUSFÜHREN (PowerShell, in {config.ARBEITSBEREICH})\n\n{befehl}"


def shell_ausfuehren(befehl):
    """Führt den Befehl aus und gibt die Ausgabe zurück. Exit-Code ungleich 0 ist ein Fehler."""
    global _laufend  # sonst wäre _laufend hier nur eine lokale Variable
    _pruefen(befehl)
    config.ARBEITSBEREICH.mkdir(exist_ok=True)
    # Base64 erspart alle Probleme mit Anführungszeichen im Befehl.
    skript = base64.b64encode(SKRIPT.format(befehl=befehl).encode("utf-16-le")).decode()

    # Ausgabe in eine Datei statt in eine Pipe: Startet der Befehl ein Programm im
    # Hintergrund, würde eine Pipe warten, bis auch das fertig ist.
    with tempfile.TemporaryFile() as ausgabe:
        prozess = subprocess.Popen(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", START.format(skript=skript)],
            cwd=config.ARBEITSBEREICH,
            env=_umgebung(),
            stdin=subprocess.DEVNULL,  # Befehle, die auf Eingaben warten, hängen nicht
            stdout=ausgabe,
            stderr=subprocess.STDOUT,
        )
        _laufend = prozess
        try:
            code = prozess.wait(timeout=config.SHELL_TIMEOUT_S)
            status = f"Exit-Code: {code}"
        except subprocess.TimeoutExpired:
            _beenden(prozess)
            code = None
            status = f"Nach {config.SHELL_TIMEOUT_S} Sekunden abgebrochen."
        except BaseException:  # vor allem Strg+C: aufräumen, dann weiterreichen
            _beenden(prozess)
            raise
        finally:
            _laufend = None
        ergebnis = f"{status}\n{_kuerzen(ausgabe) or '(keine Ausgabe)'}"
    if code != 0:
        raise BefehlFehlgeschlagen(ergebnis)
    return ergebnis
