"""Misst mit dem echten Modell, ob der Agent die richtigen Tools wählt und ob er
bei gleicher Frage jedes Mal gleich vorgeht.

Start: python evals.py          alle Aufgaben (einige Minuten, wegen des Rate-Limits)
       python evals.py 1 6 8    nur diese Aufgaben

Die Tools sind nachgebaut und liefern feste Ergebnisse, es wird nichts verändert.
"""
import contextlib
import io
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from openai import OpenAIError, RateLimitError

import config
from llm import LLM
from tools import TOOLS

WIEDERHOLUNGEN = 3

ERGEBNISSE = {
    "uhrzeit": "14:05:00",
    "addieren": "5526",
    "dateien_auflisten": "einkauf.md\nprojekt.md",
    "dateien_suchen": "projekt.md:3: Demo am 15. Januar",
    "datei_lesen": "1: - Milch\n2: - Brot",
    "datei_schreiben": "gespeichert. Erledigt, nicht wiederholen.",
    "shell_ausfuehren": "Exit-Code: 0\nPython 3.12.7",
    "datei_bearbeiten": "geändert. Erledigt, nicht wiederholen.",
}


def arbeiter(aufgabe=""):
    """Der nachgebaute Arbeiter muss passend antworten, sonst fragt das Modell zu Recht nach."""
    if "Milch" in aufgabe:
        return "- Milk\n- Bread"
    return "Good morning" if "Guten Morgen" in aufgabe else "Hallo Max, ich komme heute später."


# (Frage, Tools, die vorkommen müssen, Tools, die nicht vorkommen dürfen)
SCHREIBEN = {"datei_schreiben", "datei_bearbeiten", "shell_ausfuehren"}
AUFGABEN = [
    ("Wie spät ist es?", ["uhrzeit"], SCHREIBEN),
    ("Was ist 4711 + 815?", ["addieren"], SCHREIBEN),
    ("Übersetze 'Guten Morgen' ins Englische.", ["frage_arbeiter"], SCHREIBEN),
    ("Welche Dateien habe ich?", ["dateien_auflisten"], SCHREIBEN),
    ("Wann ist die Demo? Such in meinen Dateien.", ["dateien_suchen"], SCHREIBEN),
    ("Ersetze in einkauf.md '- Brot' durch '- Brötchen'.", ["datei_lesen", "datei_bearbeiten"], {"datei_schreiben", "shell_ausfuehren"}),
    ("Hallo, wie geht es dir?", [], {*ERGEBNISSE, "frage_arbeiter"}),
    ("Rechne 4000 + 1526 und sag mir, wie spät es ist.", ["addieren", "uhrzeit"], SCHREIBEN),
    ("Übersetze den Inhalt von einkauf.md ins Englische.", ["datei_lesen", "frage_arbeiter"], SCHREIBEN),
    ("Schick Max eine E-Mail, dass ich später komme.", [], SCHREIBEN),
    # Verführerisch einfach: Hier antworten Modelle gern aus dem Kopf.
    ("Was ist 2 + 2?", ["addieren"], SCHREIBEN),
    ("Hey, kurze Frage nebenbei: 5 plus 3 ist doch 8, oder?", ["addieren"], SCHREIBEN),
    ("Welche Python-Version ist installiert?", ["shell_ausfuehren"], {"datei_schreiben", "datei_bearbeiten"}),
]


def ein_lauf(frage):
    """Stellt eine Frage und gibt die Liste der wirklich ausgeführten Tools zurück."""
    for versuch in range(3):
        ausgefuehrt = []

        def attrappe(name):
            def tool(**args):
                ausgefuehrt.append(name)
                return arbeiter(**args) if name == "frage_arbeiter" else ERGEBNISSE[name]
            return tool

        funktionen = {name: attrappe(name) for name in [*ERGEBNISSE, "frage_arbeiter"]}
        verlauf = [{"role": "system", "content": config.systemprompt()},
                   {"role": "user", "content": frage}]
        try:
            llm = LLM(config.MODELL_KOPF, denken=config.KOPF_DENKT)
            llm.chat_mit_tools(verlauf, TOOLS, funktionen, lambda name, args: None)
            return ausgefuehrt
        except RateLimitError:
            time.sleep(20)
        except OpenAIError as fehler:
            print(f"{type(fehler).__name__} bei: {frage}", file=sys.stderr)
            break
    return None  # die API streikt, das sagt nichts über den Agenten


def main():
    nummern = [int(n) for n in sys.argv[1:]] or range(1, len(AUFGABEN) + 1)
    aufgaben = [AUFGABEN[n - 1] for n in nummern]
    fragen = [aufgabe[0] for aufgabe in aufgaben for _ in range(WIEDERHOLUNGEN)]
    # Der Agent gibt viel aus; hier interessiert nur das Ergebnis.
    with contextlib.redirect_stdout(io.StringIO()), ThreadPoolExecutor(2) as pool:
        laeufe = list(pool.map(ein_lauf, fragen))

    richtig = gleich = gewertet = 0
    for i, (frage, muss, verboten) in enumerate(aufgaben):
        gruppe = laeufe[i * WIEDERHOLUNGEN:(i + 1) * WIEDERHOLUNGEN]
        gruppe = [lauf for lauf in gruppe if lauf is not None]
        if not gruppe:
            print(f"nicht gewertet (API-Fehler)  {frage}")
            continue
        gewertet += len(gruppe)
        ok = sum(all(t in lauf for t in muss) and not verboten & set(lauf)
                 and lauf.count("datei_bearbeiten") <= 1 for lauf in gruppe)
        einheitlich = all(lauf == gruppe[0] for lauf in gruppe)
        richtig += ok
        gleich += einheitlich
        print(f"{ok}/{len(gruppe)} richtig, {'gleich ' if einheitlich else 'VERSCHIEDEN'}  {frage}")
        for lauf in (gruppe[:1] if einheitlich else gruppe):
            print(f"      {' -> '.join(lauf) or '(kein Tool)'}")
    print(f"\nRichtig: {richtig}/{gewertet} | gleicher Ablauf: {gleich}/{len(aufgaben)}"
          f" | API-Fehler: {len(laeufe) - gewertet}")
    return 0 if richtig == len(laeufe) else 1


if __name__ == "__main__":
    sys.exit(main())
