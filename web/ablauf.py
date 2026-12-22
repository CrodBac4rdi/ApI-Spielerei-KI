"""Liefert alles für das Diagramm: Stationen, Gleise und den echten Quelltext.

Von Hand gepflegt ist nur ablauf.json (Erklärungen, Wege, Positionen). Code, Tools
und Rechte liest diese Datei bei jedem Neuladen frisch aus dem Projekt. Neue
Funktionen tauchen dadurch von selbst auf, zunächst ohne Station. Kapitel 10.
"""
import ast
import importlib
import json
from pathlib import Path

import config

DATEI = Path(__file__).resolve().parent / "ablauf.json"
# Hilfsskripte, die beim Beantworten einer Nachricht keine Rolle spielen.
AUSGELASSEN = {"evals.py", "modelle.py", "web_start.py"}


def _namen_finden(knoten, zeilen):
    """Wo im Code welche Variable steht: [Zeile, von, bis, Name], für das Drüberfahren.

    Bei "config.SEED" gibt es zwei Einträge: "config" und für den hinteren Teil
    "config.SEED".
    """
    funde = []

    def aufnehmen(zeile, von, bis, name):
        # ast zählt Bytes, der Browser Zeichen. Ein "ü" sind zwei Bytes.
        roh = zeilen[zeile - 1].encode("utf-8")
        funde.append([zeile, len(roh[:von].decode("utf-8")), len(roh[:bis].decode("utf-8")), name])

    for k in ast.walk(knoten):
        if isinstance(k, ast.Name):
            aufnehmen(k.lineno, k.col_offset, k.end_col_offset, k.id)
        elif isinstance(k, ast.arg):  # Parameter in der def-Zeile
            aufnehmen(k.lineno, k.col_offset, k.col_offset + len(k.arg.encode("utf-8")), k.arg)
        elif isinstance(k, ast.Attribute) and isinstance(k.value, ast.Name):
            ende = k.end_col_offset
            aufnehmen(k.end_lineno, ende - len(k.attr.encode("utf-8")), ende, f"{k.value.id}.{k.attr}")
    return funde


def namen_je_funktion():
    """Funktion -> alle Namen, die in ihrem Code vorkommen."""
    return {b["ref"]: {n[3] for n in b["namen"]} for datei in config.BASIS.glob("*.py")
            if datei.name not in AUSGELASSEN for b in _bausteine_lesen(datei)[1]}


def _bausteine_lesen(datei):
    """Zerlegt eine Python-Datei in ihre Klassen, Funktionen und Konstanten.

    ast ("abstract syntax tree") liest Python-Code als Baum ein, ohne ihn
    auszuführen. Daher wissen wir, in welcher Zeile was anfängt und aufhört.
    """
    text = datei.read_text(encoding="utf-8")
    zeilen = text.splitlines()
    baum = ast.parse(text)
    gefunden = []

    def aufnehmen(knoten, name, art):
        # Decorators wie @cache stehen über der eigentlichen Funktion.
        anfang = min([knoten.lineno, *(d.lineno for d in getattr(knoten, "decorator_list", []))])
        doku = ast.get_docstring(knoten) if art != "konstante" else None
        gefunden.append({
            "ref": f"{datei.name}:{name}", "datei": datei.name, "name": name, "art": art, "zeile": anfang,
            "doku": (doku or "").split("\n\n")[0],
            "code": "\n".join(zeilen[anfang - 1:knoten.end_lineno]),
            "namen": _namen_finden(knoten, zeilen) if art == "funktion" else [],
        })

    for knoten in baum.body:
        if isinstance(knoten, ast.FunctionDef):
            aufnehmen(knoten, knoten.name, "funktion")
        elif isinstance(knoten, ast.ClassDef):
            aufnehmen(knoten, knoten.name, "klasse")
            for teil in knoten.body:
                if isinstance(teil, ast.FunctionDef):
                    aufnehmen(teil, f"{knoten.name}.{teil.name}", "funktion")
        elif isinstance(knoten, ast.Assign) and isinstance(knoten.targets[0], ast.Name):
            aufnehmen(knoten, knoten.targets[0].id, "konstante")
    return (ast.get_docstring(baum) or "").split("\n\n")[0], gefunden


def _tools_lesen():
    # reload liest tools.py nicht neu ein, solange der Server läuft: Der Agent
    # benutzt ja auch noch den alten Stand. Neue Tools zeigt erst ein Neustart.
    tools = importlib.import_module("tools")
    rechte = importlib.import_module("berechtigungen").RECHTE
    liste = []
    for eintrag in tools.TOOLS:
        f = eintrag["function"]
        funktion = tools.FUNKTIONEN[f["name"]]
        liste.append({
            "name": f["name"], "text": f["description"], "recht": rechte.get(f["name"], "verboten"),
            "parameter": list(f["parameters"].get("properties", {})),
            "ref": f"{Path(funktion.__code__.co_filename).name}:{funktion.__name__}",
        })
    return liste


def schritt_ereignisse():
    """Namen der Ereignisse, die zu einer Station gehören."""
    plan = json.loads(DATEI.read_text(encoding="utf-8"))
    return {art for art, station in plan["ereignisse"].items() if station}


def laden():
    """Baut das Paket für den Browser zusammen."""
    plan = json.loads(DATEI.read_text(encoding="utf-8"))
    dateien, code = [], {}
    # Nur *.py direkt im Projektordner und die Prompts. .env, logs/ und der
    # Arbeitsbereich können so gar nicht erst im Paket landen.
    for datei in sorted(config.BASIS.glob("*.py")):
        if datei.name in AUSGELASSEN:
            continue
        doku, bausteine = _bausteine_lesen(datei)
        code.update({b["ref"]: b for b in bausteine})
        dateien.append({"name": datei.name, "doku": doku, "refs": [b["ref"] for b in bausteine]})
    prompts = sorted(config.PROMPT_ORDNER.glob("*.md"))
    for datei in prompts:
        ref = f"prompts/{datei.name}"
        code[ref] = {"ref": ref, "datei": ref, "name": datei.stem, "art": "prompt", "zeile": 1,
                     "doku": "Systemprompt", "namen": [],
                     "code": datei.read_text(encoding="utf-8").strip()}
    dateien.append({"name": "prompts/", "doku": "Systemprompts: Anweisungen, die das Modell immer mitbekommt.",
                    "refs": [f"prompts/{d.name}" for d in prompts]})

    tools = _tools_lesen()
    benutzt = {ref for s in plan["stationen"] for schritt in s["schritte"] for ref in schritt["code"]}
    benutzt |= {t["ref"] for t in tools}
    # Konstanten sind Einstellungen und brauchen keine eigene Erklärung.
    offen = [ref for ref, b in code.items() if ref not in benutzt and b["art"] == "funktion"]
    return {**plan, "code": code, "dateien": dateien, "tools": tools, "ohne_station": offen}
