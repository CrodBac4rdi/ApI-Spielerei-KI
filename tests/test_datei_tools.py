"""Tests für die Datei-Tools, vor allem: Kommt der Agent aus seinem Ordner heraus?"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import config
import berechtigungen
import tools
from datei_tools import (
    datei_bearbeiten, datei_lesen, datei_schreiben, dateien_auflisten, dateien_suchen, pfad_pruefen,
)


class DateiToolsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.wurzel = Path(tmp.name)
        self.basis = self.wurzel / "arbeitsbereich"
        (self.basis / "notizen").mkdir(parents=True)
        (self.basis / "notizen" / "todo.md").write_text("Milch\nBrot\nKäse\n", encoding="utf-8")
        (self.basis / ".env").write_text("GEHEIM=milch", encoding="utf-8")
        (self.wurzel / "geheim.txt").write_text("milch", encoding="utf-8")
        nachbar = self.wurzel / "arbeitsbereich_alt"
        nachbar.mkdir()
        (nachbar / "a.txt").write_text("milch", encoding="utf-8")
        p = patch.object(config, "ARBEITSBEREICH", self.basis)
        p.start()
        self.addCleanup(p.stop)

    def test_angriffspfade(self):
        for pfad in ("../geheim.txt", "..\\geheim.txt", "notizen/../../geheim.txt",
                     "../arbeitsbereich_alt/a.txt", "C:\\Windows\\win.ini", "D:x", "/etc/passwd",
                     "\\\\server\\x", "notizen/todo.md:strom", "NUL", "con.txt", "COM1",
                     ".env", ".ENV", ".env.local", ".env.", "x/.git/config", "a.pem", "b.key"):
            with self.subTest(pfad), self.assertRaises(PermissionError):
                pfad_pruefen(pfad)

    @unittest.skipUnless(sys.platform == "win32", "Junctions gibt es nur unter Windows")
    def test_junction_nach_aussen(self):
        subprocess.run(["cmd", "/c", "mklink", "/J", str(self.basis / "link"),
                        str(self.wurzel / "arbeitsbereich_alt")], check=True, capture_output=True)
        with self.assertRaises(PermissionError):
            datei_lesen("link/a.txt")
        self.assertNotIn("link", dateien_suchen("milch"))

    def test_lesen(self):
        self.assertEqual(datei_lesen("notizen/todo.md", 2, 1), "2: Brot\n[weitere Zeilen ab 3]")
        self.assertEqual(datei_lesen("notizen\\todo.md", 3), "3: Käse")
        self.assertIn("Keine Zeilen", datei_lesen("notizen/todo.md", 99))
        with self.assertRaises(FileNotFoundError):
            datei_lesen("fehlt.txt")

    def test_auflisten_und_suchen(self):
        self.assertIn("notizen/", dateien_auflisten())
        self.assertEqual(dateien_suchen("MILCH"), "notizen/todo.md:1: Milch")
        self.assertEqual(dateien_suchen("gibtsnicht"), "Keine Treffer.")

    def test_schreiben_und_bearbeiten(self):
        datei_schreiben("neu/a.txt", "eins\nzwei\n")
        datei_bearbeiten("neu/a.txt", "zwei", "drei")
        self.assertEqual((self.basis / "neu/a.txt").read_bytes(), b"eins\ndrei\n")

    def test_windows_zeilenenden_bleiben(self):
        (self.basis / "w.txt").write_bytes(b"a\r\nb\r\nc\r\n")
        datei_lesen("w.txt")
        datei_bearbeiten("w.txt", "a\nb", "x\ny")
        self.assertEqual((self.basis / "w.txt").read_bytes(), b"x\r\ny\r\nc\r\n")

    def test_nur_gelesene_und_unveraenderte_dateien(self):
        datei = self.basis / "notizen/todo.md"
        with self.assertRaises(PermissionError):
            datei_schreiben("notizen/todo.md", "weg")
        datei_lesen("notizen/todo.md")
        datei.write_text("vom Benutzer", encoding="utf-8")
        os.utime(datei, ns=(1, 1))
        with self.assertRaises(PermissionError):
            datei_bearbeiten("notizen/todo.md", "vom", "x")
        self.assertEqual(datei.read_text(encoding="utf-8"), "vom Benutzer")

    def test_bearbeiten_braucht_genau_einen_treffer(self):
        datei_schreiben("d.txt", "ja ja")
        for alt in ("ja", "nein", ""):
            with self.assertRaises(ValueError):
                datei_bearbeiten("d.txt", alt, "x")

    def test_schreiben_nach_aussen_gesperrt(self):
        for pfad in ("../x.txt", ".env", ".git/hooks/pre-commit"):
            with self.assertRaises(PermissionError):
                datei_schreiben(pfad, "x")

    def test_rueckfrage(self):
        args = {"pfad": "x.txt", "inhalt": "a\x1b[2Kb"}
        for eingabe, erlaubt in (("j", True), ("n", False), ("", False), (EOFError(), False)):
            with patch("builtins.input", side_effect=[eingabe]), patch("builtins.print") as ausgabe:
                if erlaubt:
                    berechtigungen.freigeben("datei_schreiben", args)
                else:
                    with self.assertRaises(berechtigungen.Abgelehnt):
                        berechtigungen.freigeben("datei_schreiben", args)
            self.assertNotIn("\x1b", ausgabe.call_args[0][0])
        self.assertFalse((self.basis / "x.txt").exists())

    def test_jedes_tool_hat_beschreibung_und_recht(self):
        beschrieben = {t["function"]["name"] for t in tools.TOOLS}
        self.assertEqual(beschrieben, set(tools.FUNKTIONEN))
        self.assertEqual(beschrieben, set(berechtigungen.RECHTE))
        with self.assertRaises(PermissionError):
            berechtigungen.freigeben("unbekannt", {})


if __name__ == "__main__":
    unittest.main()
