"""Datei-Tools: lesen, auflisten und suchen, nur innerhalb von arbeitsbereich/.

Jeder Zugriff geht durch pfad_pruefen(). Fehler werden als Exception geworfen;
die Agent-Schleife in llm.py gibt sie als Text ans Modell weiter.
"""
from fnmatch import fnmatch
from itertools import islice

import config

# Dateien, die der Agent auch im Arbeitsbereich nie anfassen darf.
GESPERRT = (".env*", "*.key", "*.pem", ".git")
# Diese Namen sind unter Windows Geräte, keine Dateien.
GERAETE = {"con", "prn", "aux", "nul", "conin$", "conout$",
           *(f"{art}{i}" for art in ("com", "lpt") for i in range(10))}


def pfad_pruefen(eingabe):
    """Macht aus der Angabe des Modells einen sicheren Pfad oder wirft einen Fehler."""
    basis = config.ARBEITSBEREICH.resolve()
    basis.mkdir(exist_ok=True)

    # Doppelpunkt: Laufwerke (C:\...) und versteckte NTFS-Datenströme (a.txt:x).
    # Schrägstrich am Anfang: absolute Pfade und Netzwerkfreigaben (\\server\x).
    if ":" in eingabe or eingabe.startswith(("/", "\\")):
        raise PermissionError("Nur relative Pfade im Arbeitsbereich sind erlaubt.")

    # resolve() rechnet ".." aus und folgt Verknüpfungen. Erst am Ergebnis sieht
    # man, ob der Pfad wirklich noch im Arbeitsbereich liegt.
    ziel = (basis / eingabe).resolve()
    if not ziel.is_relative_to(basis):
        raise PermissionError("Der Pfad liegt außerhalb des Arbeitsbereichs.")

    # Angabe und Ergebnis prüfen: Eine Verknüpfung kann harmlos heißen und auf
    # .env zeigen. Windows ignoriert Punkte und Leerzeichen am Namensende.
    teile = [*eingabe.replace("\\", "/").split("/"), *ziel.relative_to(basis).parts]
    for teil in teile:
        name = teil.rstrip(". ").lower()
        if name.split(".")[0].rstrip() in GERAETE or any(fnmatch(name, m) for m in GESPERRT):
            raise PermissionError(f"Zugriff auf {teil} ist gesperrt.")
    return ziel


def _anzeige(pfad):
    """Pfad relativ zum Arbeitsbereich, so wie das Modell ihn angeben soll."""
    return pfad.relative_to(config.ARBEITSBEREICH.resolve()).as_posix()


def datei_lesen(pfad, ab_zeile=1, anzahl=200):
    """Gibt Zeilen einer Textdatei mit Zeilennummern zurück."""
    ziel = pfad_pruefen(pfad)
    if not ziel.is_file():
        raise FileNotFoundError(f"{pfad} ist keine Datei.")
    ab_zeile = max(1, ab_zeile)
    anzahl = max(1, min(anzahl, config.MAX_LESE_ZEILEN))

    # islice holt nur die gewünschten Zeilen, statt die ganze Datei zu laden.
    # Eine Zeile mehr verrät, ob danach noch etwas kommt.
    with open(ziel, encoding="utf-8", errors="replace") as f:
        zeilen = list(islice(f, ab_zeile - 1, ab_zeile + anzahl))
    if not zeilen:
        return "Keine Zeilen in diesem Bereich."
    ausgabe = [f"{nr}: {zeile.rstrip()}" for nr, zeile in enumerate(zeilen[:anzahl], ab_zeile)]
    if len(zeilen) > anzahl:
        ausgabe.append(f"[weitere Zeilen ab {ab_zeile + anzahl}]")
    return "\n".join(ausgabe)


def dateien_auflisten(pfad="."):
    """Listet einen Ordner auf, Unterordner enden mit /."""
    ordner = pfad_pruefen(pfad)
    if not ordner.is_dir():
        raise NotADirectoryError(f"{pfad} ist kein Ordner.")
    eintraege = [e.name + ("/" if e.is_dir() else "") for e in sorted(ordner.iterdir())]
    return "\n".join(eintraege) or "Der Ordner ist leer."


def dateien_suchen(text, pfad="."):
    """Sucht Text in allen Dateien unter pfad. Treffer: datei:zeile: Inhalt."""
    if not text:
        raise ValueError("Der Suchtext ist leer.")
    ordner = pfad_pruefen(pfad)
    treffer = []
    for datei in sorted(ordner.rglob("*")):
        # Auch jede gefundene Datei prüfen: Sie kann gesperrt sein oder als
        # Verknüpfung nach draußen zeigen. Solche Dateien überspringen wir.
        try:
            ziel = pfad_pruefen(_anzeige(datei))
            if not ziel.is_file() or ziel.stat().st_size > config.MAX_SUCH_BYTES:
                continue
            inhalt = ziel.read_text(encoding="utf-8", errors="replace")
        except OSError:  # PermissionError gehört auch dazu
            continue
        for nr, zeile in enumerate(inhalt.splitlines(), 1):
            if text.lower() in zeile.lower():
                treffer.append(f"{_anzeige(datei)}:{nr}: {zeile.strip()[:200]}")
                if len(treffer) >= config.MAX_TREFFER:
                    return "\n".join(treffer) + "\n[weitere Treffer möglich]"
    return "\n".join(treffer) or "Keine Treffer."
