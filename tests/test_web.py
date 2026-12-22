"""Tests für die Weboberfläche: Zugriffsschutz, Freigabe, Stopp und das Diagramm."""
import re
import time
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch

from fastapi.testclient import TestClient

import config
from berechtigungen import RECHTE
from llm import LLM
from tests.test_agent import FERTIG, FakeClient, text, tools
from tools import TOOLS
from web import ablauf
from web.server import COOKIE, erstelle_app
from web.sitzung import Beschaeftigt, Sitzung


def sitzung_mit(*antworten):
    return Sitzung(LLM("fake", client=FakeClient(*antworten), logger=NS(log=lambda e: None)))


def warte_auf(sitzung, art, ab=0):
    """Wartet, bis das Ereignis kommt, und gibt es zurück."""
    ende = time.time() + 5
    while time.time() < ende:
        for e in sitzung.ereignisse_ab(ab):
            if e["art"] == art:
                return e
        time.sleep(0.01)
    raise AssertionError(f"{art} kam nicht: {[e['art'] for e in sitzung.ereignisse_ab(ab)]}")


class SitzungTest(unittest.TestCase):
    SCHREIBEN = ("datei_schreiben", '{"pfad": "a.txt", "inhalt": "x"}')

    def setUp(self):
        self.geschrieben = []
        # Kein Test soll wirklich etwas in den Arbeitsbereich schreiben.
        for p in (patch.dict("berechtigungen.VORSCHAU", {"datei_schreiben": lambda **a: "VORSCHAU"}),
                  patch.dict("tools.FUNKTIONEN", {"datei_schreiben": lambda **a: self.geschrieben.append(a) or "ok"})):
            p.start()
            self.addCleanup(p.stop)

    def test_erlauben(self):
        s = sitzung_mit(tools(self.SCHREIBEN), FERTIG, text("gespeichert"))
        s.starten("schreib")
        frage = warte_auf(s, "frage")
        self.assertEqual((frage["vorschau"], self.geschrieben), ("VORSCHAU", []))
        s.antworten(frage["frage"], True)
        warte_auf(s, "ende")
        self.assertEqual(len(self.geschrieben), 1)
        self.assertEqual(s.nachrichten[-1]["content"], "gespeichert")

    def test_ablehnen(self):
        s = sitzung_mit(tools(self.SCHREIBEN), text("abgelehnt"))
        s.starten("schreib")
        s.antworten(warte_auf(s, "frage")["frage"], False)
        warte_auf(s, "ende")
        self.assertEqual(self.geschrieben, [])

    def test_alter_klick_gilt_nicht_fuer_neue_frage(self):
        s = sitzung_mit(tools(self.SCHREIBEN), text("ok"))
        s.antworten(0, True)
        s.antworten(99, True)
        s.starten("schreib")
        warte_auf(s, "frage")
        time.sleep(0.1)
        self.assertEqual((s.laeuft, self.geschrieben), (True, []))
        s.stoppen()
        warte_auf(s, "ende")

    def test_stopp_bei_der_rueckfrage(self):
        s = sitzung_mit(tools(self.SCHREIBEN), tools(("uhrzeit", "{}")), FERTIG, text("weiter"))
        s.starten("schreib")
        warte_auf(s, "frage")
        with self.assertRaises(Beschaeftigt):
            s.starten("noch eine")
        s.stoppen()
        ende = warte_auf(s, "ende")
        self.assertEqual(self.geschrieben, [])
        self.assertEqual([n["role"] for n in s.nachrichten], ["system", "user", "assistant", "tool", "assistant"])
        self.assertEqual(s.nachrichten[3]["content"], "Abgebrochen")
        # Danach geht es ganz normal weiter.
        s.starten("weiter")
        warte_auf(s, "ende", ende["nr"] + 1)
        self.assertEqual(s.nachrichten[-1]["content"], "weiter")

    def test_fehlender_schluessel_wird_gemeldet(self):
        s = Sitzung()
        with patch("web.sitzung.LLM", side_effect=RuntimeError("NVIDIA_API_KEY fehlt.")):
            s.starten("hallo")
            self.assertIn("NVIDIA_API_KEY", warte_auf(s, "fehler")["text"])
            warte_auf(s, "ende")
        self.assertFalse(s.laeuft)

    def test_kompakt_aus_dem_browser(self):
        s = sitzung_mit(FERTIG, text("eins" * 200), FERTIG, text("zwei"))
        for frage in ("a", "b", "/kompakt"):
            ab = len(s.ereignisse_ab(0))
            with patch.object(s.kopf, "frage", return_value="- kurz"):
                s.starten(frage)
                warte_auf(s, "ende", ab)
        self.assertEqual(warte_auf(s, "kompakt_ende")["text"], "- kurz")
        self.assertEqual([n["role"] for n in s.nachrichten], ["system", "user", "assistant", "user", "assistant"])

    def test_stopp_beim_zusammenfassen_aendert_nichts(self):
        s = sitzung_mit(FERTIG, text("eins" * 200), FERTIG, text("zwei"))
        for frage in ("a", "b"):
            ab = len(s.ereignisse_ab(0))
            s.starten(frage)
            warte_auf(s, "ende", ab)
        vorher = list(s.nachrichten)
        with patch.object(s.kopf, "frage", side_effect=lambda *a, **k: s.stoppen() or "- kurz"):
            s.starten("/kompakt")
            self.assertFalse(warte_auf(s, "abgebrochen")["verworfen"])
        self.assertEqual(s.nachrichten, vorher)

    def test_neu_leert_den_verlauf_und_zaehlt_weiter(self):
        s = sitzung_mit(FERTIG, text("hallo"))
        s.starten("hallo")
        ende = warte_auf(s, "ende")
        s.neu()
        self.assertEqual(len(s.nachrichten), 1)
        self.assertEqual([(e["nr"], e["art"]) for e in s.ereignisse_ab(0)], [(ende["nr"] + 1, "neu")])


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.sitzung = sitzung_mit(FERTIG, text("hallo"))
        app = erstelle_app(8765, "geheim", self.sitzung)
        self.fremd = TestClient(app, base_url="http://127.0.0.1:8765", follow_redirects=False)
        self.client = TestClient(app, base_url="http://127.0.0.1:8765", cookies={COOKIE: "geheim"})

    def test_ohne_schluessel_kein_zugriff(self):
        for pfad in ("/", "/api/ablauf", "/api/ereignisse", "/static/app.js", "/?schluessel=falsch"):
            with self.subTest(pfad):
                self.assertEqual(self.fremd.get(pfad).status_code, 403)
        self.assertEqual(self.fremd.post("/api/nachricht", json={"text": "x"}).status_code, 403)

    def test_link_setzt_cookie(self):
        antwort = self.fremd.get("/?schluessel=geheim")
        self.assertEqual((antwort.status_code, antwort.headers["location"]), (303, "/"))
        self.assertIn("HttpOnly", antwort.headers["set-cookie"])
        self.assertIn("samesite=strict", antwort.headers["set-cookie"].lower())

    def test_fremde_website_kommt_nicht_durch(self):
        for kopf in ({"origin": "http://boese.example"}, {"origin": "http://127.0.0.1:9999"}, {"origin": "null"},
                     {"host": "boese.example"}, {"host": "127.0.0.1:9999"}):
            with self.subTest(kopf):
                antwort = self.client.post("/api/nachricht", json={"text": "x"}, headers=kopf)
                self.assertEqual(antwort.status_code, 403)
        self.assertFalse(self.sitzung.ereignisse_ab(0))

    def test_nachricht(self):
        self.assertEqual(self.client.post("/api/nachricht", json={"text": "  "}).status_code, 422)
        self.assertEqual(self.client.post("/api/nachricht", json={"text": "hallo"}).status_code, 202)
        warte_auf(self.sitzung, "ende")

    def test_seite_und_kopfzeilen(self):
        antwort = self.client.get("/")
        self.assertEqual(antwort.status_code, 200)
        self.assertIn("default-src 'self'", antwort.headers["content-security-policy"])


class AblaufTest(unittest.TestCase):
    """Schlägt an, wenn das Diagramm nicht mehr zum Code passt."""

    def setUp(self):
        self.plan = ablauf.laden()

    def test_alle_verweise_gibt_es(self):
        for station in self.plan["stationen"]:
            for schritt in station["schritte"]:
                for ref in schritt["code"]:
                    self.assertIn(ref, self.plan["code"], f"{station['id']} zeigt auf fehlenden Code")
        for tool in self.plan["tools"]:
            self.assertIn(tool["ref"], self.plan["code"])

    def test_jedes_ereignis_ist_eingeordnet(self):
        gemeldet = set()
        for datei in ("llm.py", "chat_loop.py", "kontext.py", "web/sitzung.py"):
            gemeldet |= set(re.findall(r'melden\("(\w+)"', (config.BASIS / datei).read_text(encoding="utf-8")))
        self.assertEqual(gemeldet, set(self.plan["ereignisse"]))

    def test_gleise_und_ereignisse_fuehren_zu_stationen(self):
        ids = {s["id"] for s in self.plan["stationen"]}
        for gleis in self.plan["gleise"]:
            self.assertLessEqual({gleis["von"], gleis["nach"]}, ids)
        self.assertLessEqual(set(self.plan["ereignisse"].values()) - {None}, ids)

    def test_tools_und_rechte(self):
        self.assertEqual({t["name"]: t["recht"] for t in self.plan["tools"]}, RECHTE)
        self.assertEqual(len(self.plan["tools"]), len(TOOLS))

    def test_keine_geheimnisse(self):
        self.assertFalse([ref for ref in self.plan["code"] if ".env" in ref or "logs" in ref])


if __name__ == "__main__":
    unittest.main()
