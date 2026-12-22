"""Hilfsskript: listet alle Modelle auf, die der API-Schlüssel nutzen darf."""
from llm import erstelle_client

# Nur ausführen, wenn die Datei direkt gestartet wird, nicht beim Import.
if __name__ == "__main__":
    for modell in erstelle_client().models.list():
        print(modell.id)
