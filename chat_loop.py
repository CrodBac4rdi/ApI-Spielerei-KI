"""Terminal-Oberfläche: liest Eingaben, führt Befehle aus und hält den Verlauf."""
import json

import config
import datei_tools
import kontext
from berechtigungen import freigeben
from llm import LLM
from tools import FUNKTIONEN, TOOLS, hole_arbeiter

HILFE = """/hilfe    diese Übersicht
/verlauf  alle Nachrichten anzeigen
/denken   Denken an- oder ausschalten
/tokens   Verbrauch dieser Sitzung
/kontext  wie voll der Verlauf ist
/kompakt  alten Verlauf zusammenfassen
/neu      von vorn anfangen, der Verlauf ist weg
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
    elif eingabe == "/kontext":
        tokens = kontext.belegt(kopf, nachrichten)
        print(f"Etwa {tokens} von {config.KONTEXT_BUDGET} Tokens belegt ({tokens / config.KONTEXT_BUDGET:.0%}), "
              f"{len(nachrichten)} Nachrichten")
    elif eingabe == "/kompakt":
        try:
            kompaktieren(kopf, nachrichten, "befehl")
        except KeyboardInterrupt:
            print("\n[Abgebrochen, der Verlauf ist unverändert]")
    elif eingabe == "/neu":
        del nachrichten[1:]  # der Systemprompt an Stelle 0 bleibt
        datei_tools.vergessen()
        print("Neuer Verlauf.")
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


def kompaktieren(kopf, nachrichten, grund):
    """Fasst den alten Verlauf zusammen. Klappt es nicht, geht es mit dem alten weiter."""
    try:
        kontext.zusammenfassen(kopf, nachrichten, grund)
    except Exception as fehler:
        kopf.melden("kompakt_fehler", text=str(fehler))


def beantworten(eingabe, kopf, nachrichten, freigabe=None):
    """Schickt eine Eingabe an den Kopf. Geht etwas schief, bleibt der Verlauf gültig.

    freigabe: ersetzt die Rückfrage im Terminal, benutzt von der Website.
    """
    # Das Modell hat kein Gedächtnis: Es kennt nur, was in `nachrichten` steht.
    stand = len(nachrichten)
    try:
        if kontext.voll(kopf, nachrichten, config.ZUSAMMENFASSEN_AB):
            kompaktieren(kopf, nachrichten, "automatisch")
            stand = len(nachrichten)
        nachrichten.append({"role": "user", "content": eingabe})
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
