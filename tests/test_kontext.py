"""Tests für das Kontext-Management: schätzen, kürzen, zusammenfassen."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

import chat_loop
import config
import datei_tools
import kontext
from tests.test_agent import FERTIG, FUNKTIONEN, TOOLS, baue, text, tools


def aufruf(nr, ergebnis, name="datei_lesen", pfad="a.txt"):
    return [{"role": "assistant", "content": "", "tool_calls": [
                {"id": f"t{nr}", "type": "function", "function": {"name": name, "arguments": f'{{"pfad": "{pfad}"}}'}}]},
            {"role": "tool", "tool_call_id": f"t{nr}", "content": ergebnis}]


def verlauf(*runden):
    """runden: (Frage, Antwort)"""
    return [{"role": "system", "content": "s"}] + [
        {"role": rolle, "content": inhalt} for runde in runden for rolle, inhalt in zip(("user", "assistant"), runde)]


class KontextTest(unittest.TestCase):
    def setUp(self):
        self.llm, _ = baue()
        self.ereignisse = []
        self.llm.melden = lambda art, **d: self.ereignisse.append((art, d))

    def arten(self):
        return [art for art, _ in self.ereignisse]

    def test_schaetzung_geht_von_der_letzten_messung_aus(self):
        n = verlauf(("Frage", "Antwort"))
        self.llm.gemessen = (2000, kontext.zeichen(n))
        self.assertEqual(kontext.belegt(self.llm, n), 2000)
        n[-1]["content"] += "x" * 350
        self.assertEqual(kontext.belegt(self.llm, n), 2100)

    def test_anfrage_misst(self):
        usage = NS(prompt_tokens=1234, completion_tokens=5, completion_tokens_details=None, model_dump=dict)
        llm, _ = baue(FERTIG, text("ok") + [NS(choices=[], usage=usage)])
        llm.melden = self.llm.melden
        llm.chat_mit_tools([{"role": "user", "content": "x"}], TOOLS, FUNKTIONEN, lambda n, a: None)
        self.assertEqual(llm.gemessen[0], 1234)

    def test_kuerzen_nur_alte_ergebnisse_und_nur_wenn_es_eng_wird(self):
        n = verlauf(("Frage",))
        for i in range(5):
            n += aufruf(i, str(i) * 5000)
        self.assertFalse(kontext.kuerzen(self.llm, n))  # noch viel Platz
        with patch.object(config, "KONTEXT_BUDGET", 1000):
            self.assertTrue(kontext.kuerzen(self.llm, n))
            self.assertFalse(kontext.kuerzen(self.llm, n))  # nichts mehr zu holen
        laengen = [len(m["content"]) for m in n if m["role"] == "tool"]
        self.assertEqual(laengen[2:], [5000] * 3)
        self.assertLess(max(laengen[:2]), 500)
        # Zu jedem Aufruf gibt es weiter genau ein Ergebnis.
        self.assertEqual([m["tool_call_id"] for m in n if m["role"] == "tool"], [f"t{i}" for i in range(5)])

    def test_nach_dem_kuerzen_darf_erneut_gelesen_werden(self):
        lang = tools(("lang", "{}"))
        plus = [tools(("plus", f'{{"a": {i}, "b": 1}}')) for i in range(3)]
        llm, _ = baue(lang, *plus, lang, FERTIG, text("ok"))
        llm.melden = self.llm.melden
        n = [{"role": "user", "content": "x"}]
        with patch.object(config, "KONTEXT_BUDGET", 1000):
            llm.chat_mit_tools(n, TOOLS, FUNKTIONEN, lambda name, args: None)
        self.assertIn("gekuerzt", self.arten())
        ergebnisse = [m["content"] for m in n if m["role"] == "tool"]
        self.assertTrue(ergebnisse[0].endswith(kontext.GEKUERZT))
        self.assertTrue(ergebnisse[-1].startswith("xxx"))

    def test_vergessene_datei_muss_neu_gelesen_werden(self):
        with tempfile.TemporaryDirectory() as ordner, \
                patch.object(config, "ARBEITSBEREICH", Path(ordner).resolve()), \
                patch.object(config, "KONTEXT_BUDGET", 1000):
            for name in ("a.txt", "b.txt"):
                (Path(ordner) / name).write_text("alt", encoding="utf-8")
                datei_tools.datei_lesen(name)
            n = verlauf(("Frage",)) + aufruf(0, "x" * 5000) + aufruf(1, "x" * 5000, pfad="b.txt")
            for i in range(2, 4):
                n += aufruf(i, "kurz", "uhrzeit")
            n += aufruf(4, "x" * 5000, pfad="b.txt")  # b.txt ist später noch einmal zu sehen
            kontext.kuerzen(self.llm, n)
            with self.assertRaises(PermissionError):
                datei_tools.datei_schreiben("a.txt", "neu")
            datei_tools.datei_schreiben("b.txt", "neu")

    def test_zusammenfassen(self):
        n = verlauf(("Ich heiße Kim", "Hallo" * 200), ("Wie spät?", "20 Uhr"))
        with patch.object(self.llm, "frage", return_value="- heißt Kim") as frage:
            kontext.zusammenfassen(self.llm, n, "befehl")
        self.assertIn("Ich heiße Kim", frage.call_args.args[0])
        self.assertNotIn("Wie spät?", frage.call_args.args[0])
        self.assertEqual([m["role"] for m in n], ["system", "user", "assistant", "user", "assistant"])
        self.assertIn("- heißt Kim", n[1]["content"])
        self.assertEqual(n[3]["content"], "Wie spät?")

    def test_einzige_frage_wird_auch_zusammengefasst(self):
        n = verlauf(("Lies alles",)) + aufruf(0, "x" * 9000) + [{"role": "assistant", "content": "fertig"}]
        with patch.object(self.llm, "frage", return_value="- alles gelesen"):
            kontext.zusammenfassen(self.llm, n, "befehl")
        self.assertEqual([m["role"] for m in n], ["system", "user", "assistant"])
        with self.assertRaises(ValueError):  # jetzt steht dort nur noch die Zusammenfassung
            kontext.zusammenfassen(self.llm, n, "befehl")

    def test_misslungene_zusammenfassung_laesst_den_verlauf_stehen(self):
        for fehler in ({"return_value": " "}, {"return_value": "länger als vorher" * 50}, {"side_effect": ConnectionError("weg")}):
            n = verlauf(("a", "b"), ("c", "d"))
            vorher = list(n)
            with patch.object(self.llm, "frage", **fehler):
                chat_loop.kompaktieren(self.llm, n, "befehl")
            self.assertEqual(n, vorher)
            self.assertEqual(self.arten()[-1], "kompakt_fehler")

    def test_automatisch_vor_der_naechsten_frage(self):
        llm, _ = baue(FERTIG, text("ok"))
        llm.melden = self.llm.melden
        n = verlauf(("a" * 9000, "b"), ("c", "d"))
        with patch.object(config, "KONTEXT_BUDGET", 2000), patch.object(llm, "frage", return_value="- kurz"):
            chat_loop.beantworten("neu", llm, n)
        self.assertEqual([m["content"] for m in n[3:]], ["c", "d", "neu", "ok"])
        self.assertLess(self.arten().index("kompakt_ende"), self.arten().index("anfrage"))

    def test_strg_c_beim_automatischen_zusammenfassen(self):
        n = verlauf(("a" * 9000, "b"), ("c", "d"))
        vorher = list(n)
        with patch.object(config, "KONTEXT_BUDGET", 2000), patch.object(self.llm, "frage", side_effect=KeyboardInterrupt):
            chat_loop.beantworten("neu", self.llm, n)
        self.assertEqual(n, vorher)
        self.assertEqual(self.ereignisse[-1], ("abgebrochen", {"verworfen": True}))


if __name__ == "__main__":
    unittest.main()
