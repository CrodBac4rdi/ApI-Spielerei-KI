"""Tests für die Agent-Schleife mit einem nachgebauten Modell (keine API-Calls)."""
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch

import chat_loop
import config
from berechtigungen import Abgelehnt
from llm import LLM
from pruefung import argumente_pruefen


def text(inhalt):
    return [NS(choices=[NS(delta=NS(content=inhalt, tool_calls=None))])]


def tools(*aufrufe):
    """aufrufe: (name, argumente) – die Argumente kommen wie echt in zwei Stücken."""
    chunks = []
    for i, (name, args) in enumerate(aufrufe):
        for id_, n, stueck in ((f"id{i}", name, args[:3]), (None, None, args[3:])):
            tc = NS(index=i, id=id_, function=NS(name=n, arguments=stueck))
            chunks.append(NS(choices=[NS(delta=NS(content=None, tool_calls=[tc]))]))
    return chunks


class FakeClient:
    """Spielt vorbereitete Antworten der Reihe nach ab."""

    def __init__(self, *antworten):
        self.antworten = list(antworten)
        self.chat = NS(completions=self)

    def create(self, **_):
        antwort = self.antworten.pop(0)
        if isinstance(antwort, BaseException):
            raise antwort
        return antwort


def baue(*antworten):
    logs = []
    return LLM("fake", client=FakeClient(*antworten), logger=NS(log=logs.append)), logs


def kaputt():
    raise OSError("Platte voll")


FERTIG = tools(("abschliessen", '{"grund": "erledigt"}'))


def beschreibung(name, *zahlen):
    props = {z: {"type": "number"} for z in zahlen}
    return {"type": "function", "function": {
        "name": name, "parameters": {"type": "object", "properties": props, "required": list(zahlen)}}}


TOOLS = [beschreibung("plus", "a", "b"), beschreibung("kaputt"), beschreibung("lang")]
FUNKTIONEN = {"plus": lambda a, b: a + b, "kaputt": kaputt, "lang": lambda: "x" * 99_999}


@patch("builtins.print")
class AgentTest(unittest.TestCase):
    def starte(self, *antworten):
        llm, logs = baue(*antworten)
        verlauf = [{"role": "user", "content": "Frage"}]
        antwort = llm.chat_mit_tools(verlauf, TOOLS, FUNKTIONEN, lambda name, args: None)
        self.pruefe_verlauf(verlauf)
        return antwort, verlauf, logs

    def pruefe_verlauf(self, verlauf):
        """Zu jeder tool_call_id muss direkt danach genau ein Ergebnis stehen."""
        for i, n in enumerate(verlauf):
            ids = [tc["id"] for tc in n.get("tool_calls", [])]
            folgende = [m.get("tool_call_id") for m in verlauf[i + 1:i + 1 + len(ids)]]
            self.assertEqual(ids, folgende)

    def test_tool_ergebnis_und_log(self, _):
        antwort, verlauf, logs = self.starte(tools(("plus", '{"a": 2, "b": 3}')), FERTIG, text("fünf"))
        self.assertEqual(antwort, "fünf")
        self.assertEqual(verlauf[2]["content"], "5")
        self.assertEqual([e["input"] for e in logs], ["Frage"] * 3)

    def test_fehler_gehen_ans_modell(self, _):
        _, verlauf, _ = self.starte(
            tools(("gibtsnicht", "{}"), ("plus", '{"a": '), ("plus", '{"x": 1}'), ("kaputt", "{}"), ("plus", "[1]")),
            text("ok"))  # fünf Fehler: Die Schleife endet ohne "abschliessen"
        for nachricht in verlauf[2:7]:
            self.assertTrue(nachricht["content"].startswith("Fehler: "), nachricht)
        self.assertEqual(verlauf[1]["tool_calls"][1]["function"]["arguments"], "{}")

    def test_lange_ausgabe_wird_gekuerzt(self, _):
        _, verlauf, _ = self.starte(tools(("lang", '{"erfunden": 1}')), FERTIG, text("ok"))
        self.assertTrue(verlauf[2]["content"].endswith("[gekürzt]"))

    def test_grenze_fuer_tool_runden(self, _):
        with patch.object(config, "MAX_TOOL_RUNDEN", 3):
            aufrufe = [tools(("plus", f'{{"a": {i}, "b": 1}}')) for i in range(3)]
            antwort, _, logs = self.starte(*aufrufe, text("nicht fertig"))
        self.assertEqual(antwort, "nicht fertig")
        self.assertEqual(len(logs), 4)

    def test_erst_tool_pflicht_dann_tools_verboten(self, _):
        llm, _ = baue(tools(("plus", '{"a": 1, "b": 1}')), FERTIG, text("zwei"))
        with patch.object(llm.client, "create", wraps=llm.client.create) as create:
            llm.chat_mit_tools([{"role": "user", "content": "x"}], TOOLS, FUNKTIONEN, lambda n, a: None)
        self.assertEqual([c.kwargs["tool_choice"] for c in create.call_args_list], ["required", "required", "none"])

    def test_wiederholung_wird_nicht_ausgefuehrt(self, _):
        aufruf = tools(("plus", '{"a": 1, "b": 1}'))
        nochmal = tools(("plus", '{"b":1,"a":1}'))
        _, verlauf, _ = self.starte(aufruf, nochmal, FERTIG, text("ok"))
        self.assertEqual(verlauf[2]["content"], "2")
        self.assertIn("schon gelungen", verlauf[4]["content"])

    def test_aufgebrauchtes_tool_verschwindet(self, _):
        llm, _ = baue(tools(("plus", '{"a": 1, "b": 1}')), FERTIG, text("zwei"))
        with patch.object(config, "MAX_ERFOLGE", {"plus": 1}), \
                patch.object(llm.client, "create", wraps=llm.client.create) as create:
            llm.chat_mit_tools([{"role": "user", "content": "x"}], TOOLS, FUNKTIONEN, lambda n, a: None)
        angebot = [[t["function"]["name"] for t in c.kwargs["tools"]] for c in create.call_args_list]
        self.assertIn("plus", angebot[0])
        self.assertNotIn("plus", angebot[1])

    def test_ablehnung_beendet_sofort(self, _):
        verlauf = [{"role": "user", "content": "x"}]
        zwei = tools(("plus", '{"a": 1, "b": 1}'), ("plus", '{"a": 2, "b": 1}'))
        with patch.object(chat_loop, "freigeben", side_effect=Abgelehnt("nein")) as frage:
            llm, logs = baue(zwei, text("nichts geändert"))
            llm.chat_mit_tools(verlauf, TOOLS, FUNKTIONEN, frage)
        self.pruefe_verlauf(verlauf)
        self.assertEqual((frage.call_count, len(logs)), (1, 2))

    def test_argumente_pruefen(self, _):
        schema = {"properties": {"n": {"type": "integer"}, "s": {"type": "string", "enum": ["a"]}}, "required": ["n"]}
        self.assertEqual(argumente_pruefen({"n": 1, "s": "a"}, schema), {"n": 1, "s": "a"})
        for falsch in ({}, {"n": "1"}, {"n": True}, {"n": 1, "x": 1}, {"n": 1, "s": "b"}):
            with self.subTest(falsch), self.assertRaises(ValueError):
                argumente_pruefen(falsch, schema)

    def test_abbruch_vor_dem_ersten_tool_verwirft_die_eingabe(self, _):
        for fehler in (KeyboardInterrupt(), ConnectionError("weg")):
            verlauf = [{"role": "system", "content": "s"}]
            chat_loop.beantworten("Frage", baue(fehler)[0], verlauf)
            self.assertEqual(verlauf, [{"role": "system", "content": "s"}])

    def test_abbruch_nach_einem_tool_behaelt_es_im_verlauf(self, _):
        verlauf = []
        chat_loop.beantworten("Frage", baue(tools(("addieren", '{"a": 1, "b": 2}')), KeyboardInterrupt())[0], verlauf)
        self.pruefe_verlauf(verlauf)
        self.assertEqual([n["role"] for n in verlauf], ["user", "assistant", "tool", "assistant"])

    def test_strg_c_bei_der_rueckfrage(self, _):
        verlauf = []
        antwort = tools(("addieren", '{"a": 1, "b": 2}'), ("addieren", '{"a": 5, "b": 2}'))
        with patch("chat_loop.freigeben", side_effect=[None, KeyboardInterrupt()]):
            chat_loop.beantworten("Frage", baue(antwort)[0], verlauf)
        self.pruefe_verlauf(verlauf)
        self.assertEqual([n["content"] for n in verlauf[2:4]], ["3", "Abgebrochen"])


if __name__ == "__main__":
    unittest.main()
