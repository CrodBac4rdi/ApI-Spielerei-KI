"""Tests für die Aufzeichnung der Variablen: richtige Werte, keine Geheimnisse."""
import json
import os
import unittest
from unittest.mock import patch

import config
import shell_tool
from llm import erstelle_client
from pruefung import argumente_pruefen
from tests.test_agent import FERTIG, text, tools
from tests.test_web import sitzung_mit, warte_auf
from tools import TOOLS
from web import ablauf
from web.aufzeichnung import Aufzeichnung, kopie


def werte(aufruf, name):
    return [v["kurz"] for w in aufruf["werte"] if w["name"] == name for v in w["verlauf"]]


class AufzeichnungTest(unittest.TestCase):
    def aufzeichnen(self, funktion, *args):
        a = Aufzeichnung()
        a.neuer_lauf(1)
        with a:
            try:
                funktion(*args)
            except Exception:
                pass
        return a

    def test_parameter_rueckgabe_und_fehler(self):
        schema = {"properties": {"n": {"type": "integer"}}, "required": ["n"]}
        gut = self.aufzeichnen(argumente_pruefen, {"n": 1}, schema).lesen(1, "pruefung.py:argumente_pruefen")["aufrufe"][0]
        self.assertEqual((werte(gut, "args"), werte(gut, "return")), (["{'n': 1}"], ["{'n': 1}"]))
        falsch = self.aufzeichnen(argumente_pruefen, {}, schema).lesen(1, "pruefung.py:argumente_pruefen")["aufrufe"][0]
        self.assertEqual((werte(falsch, "Fehler"), werte(falsch, "return")), (["ValueError: n fehlt"], []))

    def test_werte_gehoeren_zum_schritt(self):
        s = sitzung_mit(tools(("addieren", '{"a": 1, "b": 2}')), tools(("addieren", '{"a": 5, "b": 5}')), FERTIG, text("ok"))
        s.starten("rechne")
        warte_auf(s, "ende")
        lauf = warte_auf(s, "eingabe")["nr"]
        rechnen = s.aufzeichnung.lesen(lauf, "tools.py:addieren")["aufrufe"]
        self.assertEqual([werte(a, "return") for a in rechnen], [["3"], ["10"]])
        starts = [e["nr"] for e in s.ereignisse_ab(0) if e["art"] == "tool_start"]
        self.assertEqual([a["start"] for a in rechnen], starts)
        schleife = s.aufzeichnung.lesen(lauf, "llm.py:LLM.chat_mit_tools")["aufrufe"][0]
        self.assertEqual(werte(schleife, "runde"), ["1", "2", "3"])
        s.neu()
        self.assertEqual(s.aufzeichnung.lesen(lauf, "tools.py:addieren")["aufrufe"], [])

    def test_konstanten_von_aussen_und_eigenschaften(self):
        s = sitzung_mit(FERTIG, text("ok"))
        s.starten("hallo")
        warte_auf(s, "ende")
        a = s.aufzeichnung.lesen(0, "chat_loop.py:beantworten")["aufrufe"][0]
        aussen = {w["name"]: w["verlauf"][-1]["text"] for w in a["werte"] if w["aussen"]}
        self.assertEqual(set(aussen), {"TOOLS", "FUNKTIONEN", "config.ZUSAMMENFASSEN_AB"})
        for tool in TOOLS:  # vollständig, nicht abgeschnitten
            self.assertIn(tool["function"]["name"], aussen["FUNKTIONEN"])
            for name, p in tool["function"]["parameters"]["properties"].items():
                self.assertIn(p["type"], aussen["TOOLS"])
                self.assertIn(name, aussen["TOOLS"])
        self.assertNotIn("…", aussen["TOOLS"])
        schleife = s.aufzeichnung.lesen(0, "llm.py:LLM.chat_mit_tools")["aufrufe"][0]
        self.assertEqual(werte(schleife, "self.denken"), ["True"])
        self.assertIn("config.MAX_TOOL_RUNDEN", {w["name"] for w in schleife["werte"]})

    def test_positionen_der_namen_stimmen(self):
        """Jede markierte Stelle muss im Code wirklich so heißen, auch hinter Umlauten."""
        for b in ablauf.laden()["code"].values():
            zeilen = b["code"].split("\n")
            for zeile, von, bis, name in b["namen"]:
                self.assertEqual(zeilen[zeile - b["zeile"]][von:bis], name.split(".")[-1], b["ref"])

    def test_geheimnisse_tauchen_nie_auf(self):
        with patch.dict(os.environ, {"NVIDIA_API_KEY": "nvapi-geheim-123", "MEIN_TOKEN": "auch-geheim-456"}):
            for funktion in (erstelle_client, shell_tool._umgebung):
                a = self.aufzeichnen(funktion)
                self.assertEqual(a._laeufe[1], {}, funktion.__name__)
            # Auch wenn ein Schlüssel als normaler Wert durch den Code wandert.
            a = self.aufzeichnen(argumente_pruefen, {"x": "k nvapi-geheim-123", "y": ["auch-geheim-456"]}, {"properties": {"z": {}}})
            alles = json.dumps(a.lesen(1, "pruefung.py:argumente_pruefen"))
        self.assertIn("[geheim]", alles)
        self.assertNotIn("nvapi-geheim", alles)
        self.assertNotIn("auch-geheim", alles)

    def test_dateipfad_in_jeder_schreibweise(self):
        pfad = str(config.BASIS / "llm.py")
        for form in (pfad, pfad.replace("\\", "/"), pfad.upper()):
            self.assertEqual(Aufzeichnung._eigene_datei(form), "llm.py")
        for fremd in (config.BASIS / "web" / "server.py", os.__file__, "<string>", "<frozen os>"):
            self.assertIsNone(Aufzeichnung._eigene_datei(str(fremd)), fremd)

    def test_kopie_ist_unabhaengig_und_begrenzt(self):
        liste = [1]
        k = kopie(liste)
        liste.append(2)
        self.assertEqual(k, [1])
        self.assertLess(len(repr(kopie({"a": ["x" * 9999] * 999}))), 1_000_000)
        self.assertEqual(repr(kopie(object())), "<object>")


if __name__ == "__main__":
    unittest.main()
