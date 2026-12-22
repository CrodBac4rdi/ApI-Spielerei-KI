"""Die Tools des Agenten: Python-Funktionen und ihre Beschreibung für das Modell.

FUNKTIONEN benutzt nur unser Programm: Tool-Name -> Python-Funktion.
TOOLS bekommt das Modell zu sehen: Name, Zweck und Parameter. Den Code sieht es nie.
"""
from datetime import datetime
from functools import cache

import config
from datei_tools import (
    datei_bearbeiten, datei_lesen, datei_schreiben, dateien_auflisten, dateien_suchen,
)
from llm import LLM
from shell_tool import shell_ausfuehren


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
    "datei_lesen": datei_lesen,
    "dateien_auflisten": dateien_auflisten,
    "dateien_suchen": dateien_suchen,
    "datei_schreiben": datei_schreiben,
    "datei_bearbeiten": datei_bearbeiten,
    "shell_ausfuehren": shell_ausfuehren,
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
    {
        "type": "function",
        "function": {
            "name": "datei_lesen",
            "description": "Liest eine Textdatei aus dem Arbeitsbereich, mit Zeilennummern.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pfad": {"type": "string", "description": "Relativer Pfad, z. B. notizen/todo.md"},
                    "ab_zeile": {"type": "integer", "description": "Erste Zeile, Standard 1"},
                    "anzahl": {"type": "integer", "description": "Wie viele Zeilen, Standard 200"},
                },
                "required": ["pfad"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "dateien_auflisten",
            "description": "Listet Dateien und Unterordner eines Ordners im Arbeitsbereich auf.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pfad": {"type": "string", "description": "Relativer Ordner, Standard ist der ganze Arbeitsbereich"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "dateien_suchen",
            "description": "Sucht einen Text in allen Dateien des Arbeitsbereichs. Groß- und Kleinschreibung ist egal.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Gesuchter Text"},
                    "pfad": {"type": "string", "description": "Nur in diesem Ordner suchen"},
                },
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "datei_schreiben",
            "description": "Legt eine neue Textdatei an oder ersetzt eine ganze Datei. Für kleine Änderungen datei_bearbeiten nehmen.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pfad": {"type": "string", "description": "Relativer Pfad"},
                    "inhalt": {"type": "string", "description": "Der vollständige neue Inhalt"},
                },
                "required": ["pfad", "inhalt"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "datei_bearbeiten",
            "description": "Ersetzt eine Textstelle in einer Datei. Die Datei muss vorher gelesen sein.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pfad": {"type": "string", "description": "Relativer Pfad"},
                    "alt": {"type": "string", "description": "Bisheriger Text, exakt und ohne Zeilennummern. Muss genau einmal vorkommen."},
                    "neu": {"type": "string", "description": "Der neue Text"},
                },
                "required": ["pfad", "alt", "neu"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "shell_ausfuehren",
            "description": "Führt einen PowerShell-Befehl im Arbeitsbereich aus, z. B. ein Skript oder Tests. Nur wenn kein anderes Tool passt.",
            "parameters": {
                "type": "object",
                "properties": {
                    "befehl": {"type": "string", "description": "Der PowerShell-Befehl. Er darf nicht auf Eingaben warten."},
                },
                "required": ["befehl"],
            },
        },
    },
]
