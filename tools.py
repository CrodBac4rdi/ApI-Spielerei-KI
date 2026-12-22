"""Die Tools des Agenten: Python-Funktionen und ihre Beschreibung für das Modell.

FUNKTIONEN benutzt nur unser Programm: Tool-Name -> Python-Funktion.
TOOLS bekommt das Modell zu sehen: Name, Zweck und Parameter. Den Code sieht es nie.
"""
from datetime import datetime
from functools import cache

import config
from llm import LLM


@cache
def hole_arbeiter():
    """Erstellt den Arbeiter beim ersten Aufruf; @cache merkt ihn sich für später."""
    return LLM(config.MODELL_ARBEITER, denken=config.ARBEITER_DENKT)


# ---------- Die Funktionen, die das Modell aufrufen darf ----------

def uhrzeit():
    return datetime.now().strftime("%H:%M:%S")


def addieren(a, b):
    return a + b


def frage_arbeiter(aufgabe):
    print(f"[Arbeiter] {aufgabe}")
    return hole_arbeiter().frage(aufgabe, system=config.lade_prompt("arbeiter"))


FUNKTIONEN = {
    "uhrzeit": uhrzeit,
    "addieren": addieren,
    "frage_arbeiter": frage_arbeiter,
}


# ---------- Beschreibungen für das Modell ----------

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "uhrzeit",
            "description": "Gibt die aktuelle Uhrzeit zurück.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "addieren",
            "description": "Addiert zwei Zahlen exakt.",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number"},
                    "b": {"type": "number"},
                },
                "required": ["a", "b"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "frage_arbeiter",
            "description": "Delegiert einfache Textaufgaben (Übersetzen, Zusammenfassen, Umformulieren, kurze Texte) an ein schnelles, günstiges Modell.",
            "parameters": {
                "type": "object",
                "properties": {
                    "aufgabe": {
                        "type": "string",
                        "description": "Präzise, ohne Rückfragen lösbare Aufgabe inklusive gewünschtem Ausgabeformat.",
                    },
                },
                "required": ["aufgabe"],
            },
        },
    },
]
