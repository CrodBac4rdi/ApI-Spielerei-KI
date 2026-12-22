"""Türsteher vor jedem Tool-Aufruf. Hier entscheidet der Code, nie das Modell.

Jedes Tool braucht einen Eintrag in RECHTE. Was dort fehlt, ist verboten.
"""
from datei_tools import vorschau_bearbeiten, vorschau_schreiben
from shell_tool import vorschau_shell

FREI = "frei"        # läuft ohne Rückfrage
FRAGEN = "fragen"    # läuft erst nach einem "j" im Terminal

RECHTE = {
    "uhrzeit": FREI,
    "addieren": FREI,
    "frage_arbeiter": FREI,
    "datei_lesen": FREI,
    "dateien_auflisten": FREI,
    "dateien_suchen": FREI,
    "datei_schreiben": FRAGEN,
    "datei_bearbeiten": FRAGEN,
    "shell_ausfuehren": FRAGEN,  # muss immer FRAGEN bleiben, siehe shell_tool.py
}

# Zeigt, was ein Tool tun wird, ohne es zu tun.
VORSCHAU = {
    "datei_schreiben": vorschau_schreiben,
    "datei_bearbeiten": vorschau_bearbeiten,
    "shell_ausfuehren": vorschau_shell,
}


class Abgelehnt(Exception):
    """Der Benutzer hat die Aktion nicht erlaubt."""


def _sichtbar(text):
    """Macht unsichtbare Zeichen sichtbar.

    Steuerzeichen könnten sonst Zeilen im Terminal überschreiben. Dann würdest du
    etwas anderes bestätigen, als wirklich passiert.
    """
    return "".join(z if z.isprintable() or z in "\n\t" else f"\\u{ord(z):04x}" for z in text)


def im_terminal_fragen(vorschau):
    """Zeigt die Vorschau und wartet auf die Eingabe. Gibt True bei "j" zurück."""
    print("\n" + vorschau)
    try:
        antwort = input("\nAusführen? [j/N] ").strip().lower()
    except EOFError:  # niemand da, der bestätigen kann
        return False
    return antwort in ("j", "ja")


def freigeben(name, args, fragen=im_terminal_fragen):
    """Kehrt zurück, wenn das Tool laufen darf. Sonst wird ein Fehler geworfen.

    fragen: bekommt die Vorschau als Text und gibt True oder False zurück. Die
            Website setzt hier ihre eigene Funktion mit zwei Buttons ein. Ob
            gefragt wird, entscheidet aber immer diese Funktion.
    """
    recht = RECHTE.get(name)
    if recht == FREI:
        return
    if recht != FRAGEN:
        raise PermissionError(f"{name} ist nicht freigegeben.")

    # Ungültige Aufrufe scheitern schon in der Vorschau, dann wird nicht gefragt.
    if not fragen(_sichtbar(VORSCHAU[name](**args))):
        raise Abgelehnt("Der Benutzer hat das abgelehnt.")
