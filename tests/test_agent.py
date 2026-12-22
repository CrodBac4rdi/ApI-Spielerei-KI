"""Tests für die Agent-Schleife mit einem nachgebauten Modell (keine API-Calls)."""
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch

import chat_loop
import config
from llm import LLM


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


FUNKTIONEN = {"plus": lambda a, b: a + b, "kaputt": kaputt, "lang": lambda: "x" * 99_999}


@patch("builtins.print")
class AgentTest(unittest.TestCase):
    def starte(self, *antworten):
        llm, logs = baue(*antworten)
        verlauf = [{"role": "user", "content": "Frage"}]
        antwort = llm.chat_mit_tools(verlauf, [], FUNKTIONEN, lambda name, args: None)
        self.pruefe_verlauf(verlauf)
        return antwort, verlauf, logs

    def pruefe_verlauf(self, verlauf):
        """Zu jeder tool_call_id muss direkt danach genau ein Ergebnis stehen."""
        for i, n in enumerate(verlauf):
            ids = [tc["id"] for tc in n.get("tool_calls", [])]
            folgende = [m.get("tool_call_id") for m in verlauf[i + 1:i + 1 + len(ids)]]
            self.assertEqual(ids, folgende)

    def test_tool_ergebnis_und_log(self, _):
        antwort, verlauf, logs = self.starte(tools(("plus", '{"a": 2, "b": 3}')), text("fünf"))
        self.assertEqual(antwort, "fünf")
        self.assertEqual(verlauf[2]["content"], "5")
        self.assertEqual([e["input"] for e in logs], ["Frage", "Frage"])

    def test_fehler_gehen_ans_modell(self, _):
        _, verlauf, _ = self.starte(
            tools(("gibtsnicht", "{}"), ("plus", '{"a": '), ("plus", '{"x": 1}'), ("kaputt", "{}"), ("plus", "[1]")),
            text("ok"))
        for nachricht in verlauf[2:7]:
            self.assertTrue(nachricht["content"].startswith("Fehler: "), nachricht)
        self.assertEqual(verlauf[1]["tool_calls"][1]["function"]["arguments"], "{}")

    def test_lange_ausgabe_wird_gekuerzt(self, _):
        _, verlauf, _ = self.starte(tools(("lang", "{}")), text("ok"))
        self.assertTrue(verlauf[2]["content"].endswith("[gekürzt]"))

    def test_grenze_fuer_tool_runden(self, _):
        with patch.object(config, "MAX_TOOL_RUNDEN", 3):
            antwort, _, logs = self.starte(*[tools(("plus", '{"a": 1, "b": 1}'))] * 9)
        self.assertIn("Grenze", antwort)
        self.assertEqual(len(logs), 3)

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
        antwort = tools(("addieren", '{"a": 1, "b": 2}'), ("addieren", '{"a": 1, "b": 2}'))
        with patch("chat_loop.freigeben", side_effect=[None, KeyboardInterrupt()]):
            chat_loop.beantworten("Frage", baue(antwort)[0], verlauf)
        self.pruefe_verlauf(verlauf)
        self.assertEqual([n["content"] for n in verlauf[2:4]], ["3", "Abgebrochen"])


if __name__ == "__main__":
    unittest.main()
