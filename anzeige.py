"""Zeigt Ereignisse des Agenten im Terminal an.

Der Agent-Kern (llm.py) gibt selbst nichts aus. Er meldet nur, was gerade
passiert: melden("tool_start", name="uhrzeit", ...). Wer zuhört, entscheidet, was
daraus wird: diese Datei macht Text im Terminal daraus, web/sitzung.py schickt
dieselben Ereignisse an den Browser. Entstanden in Kapitel 10.
"""


def im_terminal(art, **daten):
    """Gibt ein Ereignis aus. Unbekannte Ereignisse werden still übergangen.

    art:   Name des Ereignisses
    daten: alles Weitere. ** sammelt benannte Argumente in einem dict:
           melden("text", text="Hallo") kommt hier als {"text": "Hallo"} an.
    """
    if art == "anfrage" and daten["wahl"] == "required":
        print(f"\n[{daten['modell']} wählt ...]")
    elif art == "denken":
        # end="" und flush=True: ohne Zeilenumbruch und sofort sichtbar, damit
        # die Stücke des Streams zu einem fortlaufenden Text werden.
        print("\n[Denken]\n" if daten["erster"] else "", daten["text"], sep="", end="", flush=True)
    elif art == "text":
        print("\nKI: " if daten["erster"] else "", daten["text"], sep="", end="", flush=True)
    elif art == "anfrage_ende" and daten["tokens_rein"] is not None:
        print(f"\n[Tokens: rein {daten['tokens_rein']} | raus {daten['tokens_raus']}"
              f" | davon Denken {daten['tokens_denken']}]")
    elif art == "tool_gewaehlt":
        print(f"\n[Tool] {daten['name']}({daten['argumente'][:200]!r})")
    elif art == "tool_start" and daten["name"] == "frage_arbeiter":
        print(f"[Arbeiter] {daten['args']['aufgabe']}")
    elif art == "tool_fehler":
        print(f"[{daten['text']}]")
    elif art == "gekuerzt":
        print(f"\n[Platz geschaffen: {daten['anzahl']} alte Ergebnisse gekürzt, "
              f"etwa {daten['vorher']} -> {daten['nachher']} Tokens]")
    elif art == "kompakt_start":
        print(f"\n[Fasse {daten['anzahl']} alte Nachrichten zusammen ...]")
    elif art == "kompakt_ende":
        print(f"{daten['text']}\n[Zusammengefasst: etwa {daten['vorher']} -> {daten['nachher']} Tokens]")
    elif art == "kompakt_fehler":
        print(f"[Nicht zusammengefasst: {daten['text']}]")
    elif art == "fertig" and daten["protokoll"]:
        # Das Protokoll kommt vom Code, nicht vom Modell. Behauptet die Antwort
        # etwas anderes, stimmt das Protokoll.
        print(f"[Ausgeführt: {' | '.join(daten['protokoll'])}]")
    elif art == "abgebrochen":
        print("\n[Abgebrochen]")
    elif art == "fehler":
        print(f"\n[Fehler: {daten['text']}]")
