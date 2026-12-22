"""Hält den Verlauf klein genug: messen, alte Ergebnisse kürzen, zusammenfassen.

Das Modell hat kein Gedächtnis, darum schickt jede Anfrage den ganzen Verlauf mit.
Der wächst mit jeder Nachricht. Das kostet Tokens, macht das Modell unaufmerksam,
und irgendwann passt es nicht mehr hinein. Entstanden in Kapitel 11.

Zwei Mittel, das billige zuerst:
  kuerzen()          reiner Code, wirft den Inhalt alter, langer Tool-Ergebnisse weg
  zusammenfassen()   ein Modell-Aufruf, ersetzt alte Nachrichten durch eine kurze
"""
import json

import config
import datei_tools

GEKUERZT = "\n[älteres Ergebnis gekürzt, bei Bedarf das Tool erneut aufrufen]"
# Damit beginnt die Nachricht, die den alten Verlauf ersetzt.
ZUSAMMENFASSUNG = "[Zusammenfassung des bisherigen Gesprächs, vom Programm erstellt]"
DATEI_TOOLS = {"datei_lesen", "datei_schreiben", "datei_bearbeiten"}


def zeichen(nachrichten):
    """Länge des Verlaufs in Zeichen, samt Tool-Aufrufen."""
    return len(json.dumps(nachrichten, ensure_ascii=False))


def belegt(kopf, nachrichten):
    """Schätzt, wie viele Tokens der Verlauf jetzt braucht.

    Genau weiß es nur die API, und auch die erst nach einer Anfrage. Darum nehmen
    wir ihre letzte Messung und rechnen nur dazu, was sich seitdem geändert hat.
    Das klappt auch, wenn der Verlauf inzwischen kürzer geworden ist.
    """
    tokens, laenge = kopf.gemessen
    return max(0, round(tokens + (zeichen(nachrichten) - laenge) / config.ZEICHEN_PRO_TOKEN))


def voll(kopf, nachrichten, anteil):
    """Ist mehr als dieser Anteil (0.5 = die Hälfte) des Budgets belegt?"""
    return belegt(kopf, nachrichten) > config.KONTEXT_BUDGET * anteil


def kuerzen(kopf, nachrichten):
    """Kürzt alte Tool-Ergebnisse, sobald es eng wird. True = etwas wurde gekürzt.

    Die Nachricht selbst bleibt stehen, nur ihr Inhalt schrumpft: Zu jedem Aufruf
    muss es weiter genau ein Ergebnis geben, sonst lehnt die API den Verlauf ab.
    """
    if not voll(kopf, nachrichten, config.KUERZEN_AB):
        return False
    ergebnisse = [n for n in nachrichten if n["role"] == "tool"]
    # [:-3] heißt: alle außer den letzten drei. Die braucht das Modell gerade noch.
    alte = [n for n in ergebnisse[:-config.ERGEBNISSE_BEHALTEN]
            if len(n["content"]) > config.KURZ_ZEICHEN + len(GEKUERZT)]
    if not alte:
        return False
    vorher = belegt(kopf, nachrichten)
    for n in alte:
        n["content"] = n["content"][:config.KURZ_ZEICHEN] + GEKUERZT
    _dateien_vergessen(nachrichten, {n["tool_call_id"] for n in alte})
    kopf.melden("gekuerzt", anzahl=len(alte), vorher=vorher, nachher=belegt(kopf, nachrichten))
    return True


def zusammenfassen(kopf, nachrichten, grund):
    """Ersetzt alles vor der letzten Frage durch eine Zusammenfassung des Modells.

    Der Systemprompt und die letzte Frage samt Antwort bleiben wörtlich stehen. Gibt
    es nur eine Frage, wird auch sie zusammengefasst.
    grund: "automatisch" oder "befehl", nur für die Anzeige.
    Wirft einen Fehler, wenn es nichts zu tun gibt, nichts spart oder das Modell nichts liefert.
    Der Verlauf ist dann unverändert.
    """
    fragen = [i for i, n in enumerate(nachrichten)
              if n["role"] == "user" and not n["content"].startswith(ZUSAMMENFASSUNG)]
    if not fragen:
        raise ValueError("Es gibt noch nichts zusammenzufassen.")
    # Gibt es nur eine Frage, kommt auch sie dran. Sonst bliebe ein Verlauf, den eine
    # einzige Aufgabe gefüllt hat, für immer voll.
    schnitt = fragen[-1] if len(fragen) > 1 else len(nachrichten)
    alt = nachrichten[1:schnitt]
    vorher = belegt(kopf, nachrichten)
    kopf.melden("kompakt_start", grund=grund, anzahl=len(alt), vorher=vorher)

    text = kopf.frage(_als_text(alt), system=config.lade_prompt("zusammenfassen"), denken=False)
    if not (text or "").strip():
        raise ValueError("Das Modell hat keine Zusammenfassung geliefert.")

    # Als user-Nachricht, nicht als system: In der Zusammenfassung steckt auch, was in
    # Dateien stand. Das darf nie so viel Gewicht bekommen wie unser Systemprompt.
    neu = [nachrichten[0],
           {"role": "user", "content": f"{ZUSAMMENFASSUNG}\n{text.strip()}"},
           {"role": "assistant", "content": "Verstanden, ich mache damit weiter."},
           *nachrichten[schnitt:]]
    nachher = belegt(kopf, neu)
    if nachher >= vorher:
        raise ValueError("Der Verlauf ist noch so kurz, dass eine Zusammenfassung nichts spart.")
    # Erst melden, dann ersetzen: Hier greift der Stopp-Knopf, und bis dahin ist
    # noch nichts verändert.
    kopf.melden("kompakt_ende", text=text.strip(), anzahl=len(alt), vorher=vorher, nachher=nachher)
    _dateien_vergessen(alt)
    # [:] tauscht den Inhalt der Liste aus. "nachrichten = neu" würde nur den Namen
    # hier in der Funktion umhängen, der Aufrufer behielte die alte Liste.
    nachrichten[:] = neu


def _als_text(nachrichten):
    """Macht aus dem Verlauf einen Text, wie ein Protokoll zum Lesen."""
    zeilen = []
    for n in nachrichten:
        inhalt = n["content"]
        if n["role"] == "tool" and len(inhalt) > config.PROTOKOLL_ZEICHEN:
            inhalt = inhalt[:config.PROTOKOLL_ZEICHEN] + " [gekürzt]"
        for tc in n.get("tool_calls", []):
            inhalt += f"{tc['function']['name']}({tc['function']['arguments'][:config.PROTOKOLL_ZEICHEN]})"
        zeilen.append(f"{n['role']}: {inhalt}")
    return "\n\n".join(zeilen)


def _dateien_vergessen(nachrichten, ids=None):
    """Was das Modell nicht mehr sieht, muss es vor dem Ändern neu lesen.

    ids: nur die Aufrufe mit diesen Kennungen, ohne Angabe alle.
    """
    pfade = {True: set(), False: set()}  # weggefallen? -> Pfade
    for n in nachrichten:
        for tc in n.get("tool_calls", []):
            if tc["function"]["name"] in DATEI_TOOLS:
                weg = ids is None or tc["id"] in ids
                pfade[weg].add(json.loads(tc["function"]["arguments"]).get("pfad"))
    # Wurde die Datei danach noch einmal gelesen, kennt das Modell sie weiterhin.
    datei_tools.vergessen(pfade[True] - pfade[False])
