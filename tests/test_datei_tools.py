"""Tests für die Datei-Tools, vor allem: Kommt der Agent aus seinem Ordner heraus?"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import config
from datei_tools import datei_lesen, dateien_auflisten, dateien_suchen, pfad_pruefen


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


if __name__ == "__main__":
    unittest.main()
