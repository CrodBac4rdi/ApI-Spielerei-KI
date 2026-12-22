"""Schreibt jeden API-Call als eine JSON-Zeile (Format: JSONL) in eine Datei."""
import json
from datetime import datetime
from pathlib import Path


class CallLogger:
    def __init__(self, dateipfad):
        self.dateipfad = Path(dateipfad)
        self.dateipfad.parent.mkdir(parents=True, exist_ok=True)

    def log(self, eintrag):
        """Hängt einen Eintrag (dict) mit Zeitstempel an die Datei an."""
        # {**eintrag, ...} baut ein neues dict, das Original bleibt unverändert.
        eintrag = {**eintrag, "zeit": datetime.now().isoformat()}
        # "a" hängt an, statt zu überschreiben. `with` schließt die Datei am Ende
        # des Blocks automatisch, auch bei einem Fehler.
        with open(self.dateipfad, "a", encoding="utf-8") as f:
            f.write(json.dumps(eintrag, ensure_ascii=False) + "\n")
