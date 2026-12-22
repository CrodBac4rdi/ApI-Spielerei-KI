"""Terminal-Oberfläche: liest Eingaben, führt Befehle aus und hält den Verlauf."""
import json

import config
from berechtigungen import freigeben
from llm import LLM
from tools import FUNKTIONEN, TOOLS, hole_arbeiter

HILFE = """/hilfe    diese Übersicht
/verlauf  alle Nachrichten anzeigen
/denken   Denken an- oder ausschalten
/tokens   Verbrauch dieser Sitzung
/exit     beenden
Strg+C    laufende Antwort abbrechen"""


def befehl_ausfuehren(eingabe, kopf, nachrichten):
    """Führt einen Slash-Befehl aus. /exit behandelt die Hauptschleife selbst."""
    if eingabe == "/hilfe":
        print(HILFE)
    elif eingabe == "/verlauf":
        print(json.dumps(nachrichten, indent=2, ensure_ascii=False))
    elif eingabe == "/denken":
        kopf.denken = not kopf.denken
        print(f"Denken ist jetzt {'an' if kopf.denken else 'aus'}")
    elif eingabe == "/tokens":
        for name, modell in (("Kopf", kopf), ("Arbeiter", hole_arbeiter())):
            print(f"{name}: rein {modell.tokens_rein} | raus {modell.tokens_raus}")
    else:
        print(f"{eingabe} ist ein unbekannter Befehl, /hilfe zeigt alle")


def aufraeumen(nachrichten, stand):
    """Bringt den Verlauf nach einem Abbruch in Ordnung. True = Eingabe verworfen.

    Liefen schon Tools, bleiben sie im Verlauf: Vielleicht wurde eine Datei
    geändert, und das Modell muss davon wissen. Sonst wird die Eingabe verworfen.
    """
    if len(nachrichten) > stand + 1:
        nachrichten.append({"role": "assistant", "content": "[Antwort abgebrochen]"})
        return False
    del nachrichten[stand:]
    return True


def beantworten(eingabe, kopf, nachrichten, freigabe=None):
    """Schickt eine Eingabe an den Kopf. Geht etwas schief, bleibt der Verlauf gültig.

    freigabe: ersetzt die Rückfrage im Terminal, benutzt von der Website.
    """
    # Das Modell hat kein Gedächtnis: Es kennt nur, was in `nachrichten` steht.
    stand = len(nachrichten)
    nachrichten.append({"role": "user", "content": eingabe})
    try:
        kopf.chat_mit_tools(nachrichten, TOOLS, FUNKTIONEN, freigabe or freigeben)
    except KeyboardInterrupt:
        kopf.melden("abgebrochen", verworfen=aufraeumen(nachrichten, stand))
    except Exception as fehler:
        kopf.melden("fehler", verworfen=aufraeumen(nachrichten, stand),
                    text=f"{type(fehler).__name__}: {fehler}")


def main():
    try:
        kopf = LLM(config.MODELL_KOPF, denken=config.KOPF_DENKT)
    except RuntimeError as fehler:
        print(fehler)
        return
    nachrichten = [{"role": "system", "content": config.systemprompt()}]
    print("Bereit. /hilfe zeigt alle Befehle.")

    while True:
        try:
            eingabe = input("\nDu: ").strip()
        except (EOFError, KeyboardInterrupt):  # Eingabe zu Ende oder Strg+C
            break
        if not eingabe:
            continue
        if eingabe == "/exit":
            break
        if eingabe.startswith("/"):
            befehl_ausfuehren(eingabe, kopf, nachrichten)
        else:
            beantworten(eingabe, kopf, nachrichten)


if __name__ == "__main__":
    main()
