"""Tests für das Shell-Tool mit echten, harmlosen PowerShell-Befehlen."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import berechtigungen
import config
from shell_tool import BefehlFehlgeschlagen, shell_ausfuehren


@unittest.skipUnless(sys.platform == "win32", "Das Shell-Tool braucht Windows")
class ShellToolTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.basis = Path(tmp.name).resolve() / "arbeitsbereich"
        p = patch.object(config, "ARBEITSBEREICH", self.basis)
        p.start()
        self.addCleanup(p.stop)

    def fehlschlag(self, befehl):
        with self.assertRaises(BefehlFehlgeschlagen) as fehler:
            shell_ausfuehren(befehl)
        return str(fehler.exception)

    def test_ausgabe_ordner_umlaute_anfuehrungszeichen(self):
        ergebnis = shell_ausfuehren("""Write-Output "Käse 'und' `"Brot`" → ok"; (Get-Location).Path""")
        self.assertIn("Exit-Code: 0", ergebnis)
        self.assertIn("""Käse 'und' "Brot" → ok""", ergebnis)
        self.assertIn("arbeitsbereich", ergebnis)

    def test_exit_codes(self):
        self.assertIn("Exit-Code: 3", self.fehlschlag("cmd /c exit 3"))
        fehler = self.fehlschlag("Get-Item gibtsnicht.txt")
        self.assertIn("Exit-Code: 1", fehler)
        self.assertIn("gibtsnicht.txt", fehler)
        self.assertNotIn("CLIXML", fehler)
        self.assertIn("Exit-Code: 1", self.fehlschlag("if ("))  # Syntaxfehler

    def test_geheimnisse_fehlen_in_der_umgebung(self):
        with patch.dict(os.environ, {"NVIDIA_API_KEY": "geheim-1", "MEIN_TOKEN": "geheim-2"}):
            ergebnis = shell_ausfuehren("cmd /c set | findstr /i 'PYTHONUTF8 NVIDIA TOKEN geheim'")
        self.assertIn("PYTHONUTF8", ergebnis)
        self.assertNotIn("geheim-", ergebnis)

    def test_timeout_beendet_auch_kindprozesse(self):
        # Der Kindprozess würde nach 5 Sekunden eine Datei anlegen.
        kind = "powershell -NoProfile -Command \"Start-Sleep 5; New-Item zu_spaet.txt\""
        start = time.time()
        with patch.object(config, "SHELL_TIMEOUT_S", 2):
            ergebnis = self.fehlschlag(f"Write-Output los; {kind}")
        self.assertIn("abgebrochen", ergebnis)
        self.assertIn("los", ergebnis)
        time.sleep(max(0, 7 - (time.time() - start)))
        self.assertFalse((self.basis / "zu_spaet.txt").exists())

    def test_lange_ausgabe_behaelt_anfang_und_ende(self):
        ergebnis = shell_ausfuehren("'ANFANG'; 'x' * 50000; 'ENDE'")
        self.assertLess(len(ergebnis), config.MAX_AUSGABE_ZEICHEN)
        for teil in ("ANFANG", "gekürzt", "ENDE"):
            self.assertIn(teil, ergebnis)

    def test_eingabe_haengt_nicht_und_git_sieht_das_projekt_nicht(self):
        with patch.object(config, "ARBEITSBEREICH", config.BASIS / "arbeitsbereich"):
            self.assertIn("not a git repository", self.fehlschlag("git status"))
        self.assertIn("Exit-Code: 1", self.fehlschlag("Read-Host 'Name'"))

    def test_env_gesperrt_und_rueckfrage_zeigt_ganzen_befehl(self):
        for befehl in ("type ..\\.env", "echo $env:NVIDIA_API_KEY", " "):
            with self.assertRaises((PermissionError, ValueError)):
                shell_ausfuehren(befehl)
        befehl = "echo " + "a" * 5000 + " ENDE"
        with patch("builtins.input", return_value="n"), patch("builtins.print") as ausgabe, \
                self.assertRaises(berechtigungen.Abgelehnt):
            berechtigungen.freigeben("shell_ausfuehren", {"befehl": befehl})
        self.assertIn(befehl, ausgabe.call_args[0][0])


if __name__ == "__main__":
    unittest.main()
