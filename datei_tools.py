"""Datei-Tools: lesen, suchen, schreiben und bearbeiten, nur innerhalb von arbeitsbereich/.

Jeder Zugriff geht durch pfad_pruefen(). Fehler werden als Exception geworfen;
die Agent-Schleife in llm.py gibt sie als Text ans Modell weiter.
"""
from difflib import unified_diff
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
    _merken(ziel)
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


# ---------- Schreiben ----------
# Jedes Tool hat zwei Teile: _plane_... prüft alles und berechnet das Ergebnis,
# ohne etwas zu ändern. Vorschau und Ausführung benutzen denselben Plan.

# Merkt sich zu jeder gelesenen Datei ihren Stand (Zeit der letzten Änderung).
_gelesen = {}


def _merken(ziel):
    _gelesen[ziel] = ziel.stat().st_mtime_ns


def vergessen(pfade=None):
    """Das Modell kennt diese Dateien nicht mehr (ohne Angabe: alle).

    Nötig, wenn ihr Inhalt aus dem Verlauf fällt. Sonst könnte das Modell eine Datei
    überschreiben, an deren Inhalt es sich gar nicht mehr erinnert.
    """
    if pfade is None:
        _gelesen.clear()
        return
    for pfad in pfade:
        try:
            _gelesen.pop(pfad_pruefen(pfad), None)
        except (OSError, TypeError, ValueError):
            pass  # der Aufruf war schon damals ungültig


def _laden(ziel, pfad):
    """Gibt (Text, Zeilenende) zurück. Nur, wenn das Modell den aktuellen Stand kennt."""
    if ziel not in _gelesen:
        raise PermissionError(f"Lies {pfad} zuerst mit datei_lesen.")
    if _gelesen[ziel] != ziel.stat().st_mtime_ns:
        raise PermissionError(f"{pfad} wurde inzwischen geändert. Lies die Datei neu.")
    text = ziel.read_bytes().decode("utf-8")
    # Windows beendet Zeilen mit \r\n, das Modell schreibt \n. Intern rechnen wir
    # mit \n und stellen beim Speichern das alte Zeilenende wieder her.
    # Bei gemischten Zeilenenden bleibt der Text, wie er ist.
    if "\n" in text and text.count("\r\n") == text.count("\n"):
        return text.replace("\r\n", "\n"), "\r\n"
    return text, "\n"


def _speichern(ziel, text, zeilenende):
    if zeilenende != "\n":
        text = text.replace("\n", zeilenende)
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_bytes(text.encode("utf-8"))
    _merken(ziel)


def _diff(pfad, alt, neu):
    """Unterschied zwischen zwei Texten: - fällt weg, + kommt dazu."""
    zeilen = unified_diff(alt.split("\n"), neu.split("\n"), "vorher", "nachher", lineterm="")
    return f"Datei: {pfad}\n" + "\n".join(zeilen)


def _plane_schreiben(pfad, inhalt):
    ziel = pfad_pruefen(pfad)
    if len(inhalt) > config.MAX_SCHREIB_ZEICHEN:
        raise ValueError(f"Höchstens {config.MAX_SCHREIB_ZEICHEN} Zeichen pro Datei.")
    if ziel.is_dir():
        raise IsADirectoryError(f"{pfad} ist ein Ordner.")
    alt, zeilenende = _laden(ziel, pfad) if ziel.exists() else ("", "\n")
    if ziel.exists() and alt == inhalt:
        raise ValueError("Der Inhalt ist schon genau so.")
    return ziel, alt, inhalt, zeilenende


def _plane_bearbeiten(pfad, alt, neu):
    ziel = pfad_pruefen(pfad)
    if not ziel.is_file():
        raise FileNotFoundError(f"{pfad} ist keine Datei.")
    text, zeilenende = _laden(ziel, pfad)
    if not alt or alt == neu:
        raise ValueError("alt darf nicht leer und nicht gleich neu sein.")
    # Genau ein Treffer: Sonst wäre unklar, welche Stelle gemeint ist.
    anzahl = text.count(alt)
    if anzahl != 1:
        raise ValueError(f"alt kommt {anzahl}-mal vor, muss aber genau einmal vorkommen. "
                         "Übernimm den Text exakt, ohne Zeilennummern, mit mehr Umgebung.")
    ergebnis = text.replace(alt, neu)
    if len(ergebnis) > config.MAX_SCHREIB_ZEICHEN:
        raise ValueError(f"Höchstens {config.MAX_SCHREIB_ZEICHEN} Zeichen pro Datei.")
    return ziel, text, ergebnis, zeilenende


def vorschau_schreiben(pfad, inhalt):
    ziel, alt, neu, _ = _plane_schreiben(pfad, inhalt)
    art = "ÜBERSCHREIBEN" if ziel.exists() else "NEUE DATEI"
    return f"{art}\n{_diff(_anzeige(ziel), alt, neu)}"


def vorschau_bearbeiten(pfad, alt, neu):
    ziel, vorher, nachher, _ = _plane_bearbeiten(pfad, alt, neu)
    return f"BEARBEITEN\n{_diff(_anzeige(ziel), vorher, nachher)}"


def datei_schreiben(pfad, inhalt):
    """Legt eine Datei an oder ersetzt ihren ganzen Inhalt."""
    ziel, _, neu, zeilenende = _plane_schreiben(pfad, inhalt)
    _speichern(ziel, neu, zeilenende)
    return f"{_anzeige(ziel)} gespeichert. Erledigt, nicht wiederholen."


def datei_bearbeiten(pfad, alt, neu):
    """Ersetzt eine genau einmal vorkommende Textstelle."""
    ziel, _, nachher, zeilenende = _plane_bearbeiten(pfad, alt, neu)
    _speichern(ziel, nachher, zeilenende)
    return f"{_anzeige(ziel)} geändert. Erledigt, nicht wiederholen."
