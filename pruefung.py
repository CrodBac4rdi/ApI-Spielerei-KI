"""Prüft die Argumente eines Tool-Aufrufs gegen die Beschreibung des Tools.

Das Modell erfindet manchmal Parameter oder verwechselt Typen. Die Meldungen
sagen ihm genau, was falsch ist, damit der nächste Versuch passt.
"""
# Name im JSON Schema -> Python-Typen
TYPEN = {"string": str, "integer": int, "number": (int, float), "boolean": bool}


def argumente_pruefen(args, schema):
    """Gibt die geprüften Argumente zurück oder wirft ValueError.

    Unterstützt nur, was unsere Tools brauchen: properties, required, type, enum.
    """
    erlaubt = schema.get("properties", {})
    # Tools ohne Parameter: Erfundenes kann hier nichts bewirken, also weglassen.
    if not erlaubt:
        return {}

    fehler = [f"{name} fehlt" for name in schema.get("required", []) if name not in args]
    for name, wert in args.items():
        if name not in erlaubt:
            fehler.append(f"{name} gibt es nicht, erlaubt: {', '.join(erlaubt)}")
            continue
        regel = erlaubt[name]
        # In Python zählt True auch als Zahl, darum wird bool extra geprüft.
        falscher_bool = isinstance(wert, bool) and regel["type"] != "boolean"
        if falscher_bool or not isinstance(wert, TYPEN[regel["type"]]):
            fehler.append(f"{name} muss vom Typ {regel['type']} sein")
        elif "enum" in regel and wert not in regel["enum"]:
            fehler.append(f"{name} muss einer dieser Werte sein: {', '.join(regel['enum'])}")
    if fehler:
        raise ValueError("; ".join(fehler))
    return args
