"""Zeichnet auf, was beim Beantworten einer Nachricht in den Variablen steht.

Python kann eine Funktion aufrufen, bevor es die nächste Codezeile ausführt
(sys.settrace). So arbeiten auch Debugger. Wir vergleichen dabei die Variablen mit
dem Stand davor und merken uns, welche Zeile was geändert hat.

Aufgezeichnet wird nur unser eigener Code und nur im Thread des Agenten. Die Werte
sind gekürzte Kopien und liegen nur im Arbeitsspeicher. Entstanden in Kapitel 10.
"""
import os
import sys
import threading
from pathlib import Path
from pprint import pformat
from types import ModuleType, SimpleNamespace

import config
from shell_tool import GEHEIM
from web import ablauf

# In diesen Funktionen stehen Geheimnisse in Variablen. Sie bleiben ganz außen vor.
GESPERRT = {"llm.py:erstelle_client", "shell_tool.py:_umgebung"}

MAX_LAEUFE = 50              # ältere Nachrichten verlieren ihre Werte
MAX_AUFRUFE = 200            # pro Funktion und Nachricht
MAX_ZEILEN = 20_000          # pro Aufruf, danach zählt nur noch das Ergebnis
MAX_TEXT, MAX_TEXT_INNEN = 20_000, 4_000
MAX_ELEMENTE, MAX_TIEFE = 200, 10
GROSS = 1_500                # ab dieser Textlänge gilt ein Wert als groß
UNVERAENDERLICH = (str, int, float, bool, type(None))


class _Kurz:
    """Platzhalter für etwas, das wir nur beschreiben. Erscheint ohne Anführungszeichen."""

    def __init__(self, text):
        self.text = text

    def __repr__(self):  # legt fest, wie das Objekt als Text aussieht
        return self.text


def _geheimnisse():
    """Die Werte aller Umgebungsvariablen, deren Name nach einem Geheimnis klingt."""
    return [wert for name, wert in os.environ.items()
            if len(wert) >= 8 and any(wort in name.upper() for wort in GEHEIM)]


def _offen(wert):
    """Darf man in dieses Objekt hineinsehen? Nur eigene Objekte und die Antworten der API."""
    modul = type(wert).__module__
    return modul in {"llm", "logger"} or modul.startswith("openai.types") or isinstance(wert, SimpleNamespace)


def kopie(wert, geheim=(), tiefe=0):
    """Macht eine gekürzte Kopie, die sich später nicht mehr verändert.

    Fremde Objekte werden nur mit ihrem Typ genannt. Ihr repr() aufzurufen könnte
    etwas auslösen oder Geheimnisse zeigen.
    """
    if isinstance(wert, str):
        for g in geheim:  # vor dem Kürzen, sonst bliebe ein halber Schlüssel stehen
            wert = wert.replace(g, "[geheim]")
        grenze = MAX_TEXT_INNEN if tiefe else MAX_TEXT
        return wert if len(wert) <= grenze else f"{wert[:grenze]} … [{len(wert)} Zeichen]"
    if isinstance(wert, UNVERAENDERLICH):
        return wert
    if isinstance(wert, Path):
        return _Kurz(f"Pfad({kopie(str(wert), geheim, 1)!r})")
    if isinstance(wert, BaseException):
        return _Kurz(kopie(f"{type(wert).__name__}: {wert}", geheim, 1))
    if tiefe >= MAX_TIEFE:
        return _Kurz("…")
    if isinstance(wert, dict):
        teile = list(wert.items())
        neu = {kopie(k, geheim, tiefe + 1): kopie(v, geheim, tiefe + 1) for k, v in teile[:MAX_ELEMENTE]}
        if len(teile) > MAX_ELEMENTE:
            neu[_Kurz("…")] = _Kurz(f"{len(teile) - MAX_ELEMENTE} weitere")
        return neu
    if isinstance(wert, (list, tuple, set, frozenset)):
        neu = [kopie(v, geheim, tiefe + 1) for v in list(wert)[:MAX_ELEMENTE]]
        if len(wert) > MAX_ELEMENTE:
            neu.append(_Kurz(f"… {len(wert) - MAX_ELEMENTE} weitere"))
        if isinstance(wert, tuple):
            return tuple(neu)
        return neu if isinstance(wert, list) else _Kurz("{" + ", ".join(sorted(map(repr, neu))) + "}" if neu else "set()")
    if callable(wert) and hasattr(wert, "__name__"):
        return _Kurz(f"<Funktion {wert.__name__}>")
    if _offen(wert):
        teile = ", ".join(f"{k}={kopie(v, geheim, tiefe + 1)!r}" for k, v in vars(wert).items())
        return _Kurz(f"{type(wert).__name__}({teile})")
    return _Kurz(f"<{type(wert).__name__}>")


class _Aufruf:
    """Ein einzelner Aufruf einer Funktion."""

    def __init__(self, start):
        self.start, self.ende = start, None
        # (Zeile, Variable) -> Liste von (Schritt, Typ, Kopie)
        self.werte = {}
        self.aussen = set()    # Namen, die nicht zur Funktion gehören, etwa TOOLS
        self.laeufe = {}       # Zeile -> wie oft ausgeführt
        self.gekuerzt = False


class Aufzeichnung:
    def __init__(self):
        self.schritt = 0       # Nummer des letzten Ereignisses, das im Diagramm ein Schritt ist
        self._laeufe = {}      # Nummer der Eingabe -> {Funktion -> [Aufrufe]}
        self._aktuell = {}
        self._sperre = threading.Lock()
        self._namen = ablauf.namen_je_funktion()
        self._dateien = {}     # Pfad, wie Python ihn nennt -> Dateiname oder None

    def neuer_lauf(self, nr):
        with self._sperre:
            self.schritt = nr
            self._aktuell = self._laeufe[nr] = {}
            while len(self._laeufe) > MAX_LAEUFE:
                del self._laeufe[next(iter(self._laeufe))]  # der älteste steht vorn

    def leeren(self):
        with self._sperre:
            self._laeufe.clear()

    # `with aufzeichnung:` schaltet beim Betreten ein und beim Verlassen sicher aus,
    # auch bei einem Fehler. Dafür sorgen diese beiden Methoden.
    def __enter__(self):
        sys.settrace(self._bei_aufruf)  # gilt nur für den Thread, der das ausführt
        return self

    def __exit__(self, *_):
        sys.settrace(None)

    @staticmethod
    def _eigene_datei(pfad):
        """Dateiname, wenn der Code direkt aus unserem Projektordner kommt, sonst None."""
        # Je nach Start steht im Pfad / oder \, groß oder klein. normcase gleicht das an.
        ordner, name = os.path.split(os.path.normcase(os.path.abspath(pfad)))
        eigene = {p.name for p in config.BASIS.glob("*.py")}
        # Eingebauter Code heißt zum Beispiel "<frozen os>" und ist keine Datei.
        return name if ordner == os.path.normcase(config.BASIS) and name in eigene else None

    def _bei_aufruf(self, frame, art, _):
        """Python ruft das bei JEDEM Funktionsaufruf auf, darum zuerst schnell aussortieren.

        frame ist der "Arbeitsplatz" des Aufrufs: aktuelle Zeile und alle Variablen.
        """
        code = frame.f_code
        try:
            datei = self._dateien[code.co_filename]
        except KeyError:
            datei = self._dateien[code.co_filename] = self._eigene_datei(code.co_filename)
        if datei is None or art != "call" or code.co_name.startswith("<"):
            return None
        ref = f"{datei}:{code.co_qualname}"
        if ref in GESPERRT:
            return None
        with self._sperre:
            aufrufe = self._aktuell.setdefault(ref, [])
            if len(aufrufe) >= MAX_AUFRUFE:
                return None
            aufruf = _Aufruf(self.schritt)
            aufrufe.append(aufruf)
        return self._zeilen_verfolger(frame, aufruf, self._namen.get(ref, ()))

    def _zeilen_verfolger(self, frame, aufruf, namen):
        """Baut die Funktion, die Python vor jeder Zeile dieses Aufrufs ruft."""
        geheim = _geheimnisse()
        bekannt = {}           # Variable -> (Original oder None, Text der Kopie, Merkmal)
        zeile = frame.f_code.co_firstlineno
        gezaehlt = 0
        fehler_offen = False

        def merken(name, wert, inhalt):
            verlauf = aufruf.werte.setdefault((zeile, name), [])
            eintrag = (self.schritt, type(wert).__name__, inhalt)
            # Innerhalb eines Schritts zählt der letzte Wert. So bleibt die Menge
            # auch bei Schleifen mit tausend Durchläufen klein.
            if verlauf and verlauf[-1][0] == self.schritt:
                verlauf[-1] = eintrag
            else:
                verlauf.append(eintrag)

        def vergleichen(variablen, alles=False):
            for name, wert in variablen.items():
                alt = bekannt.get(name)
                fest = isinstance(wert, UNVERAENDERLICH)
                if alt and fest and alt[0] is wert:
                    continue
                # Große Listen vor jeder Zeile neu zu kopieren wäre viel zu langsam.
                # Darum nur, wenn sich eines dieser Merkmale geändert hat.
                merkmal = (id(wert), self.schritt, len(wert) if hasattr(wert, "__len__") else 0)
                if alt and not fest and not alles and len(alt[1]) > GROSS and alt[2] == merkmal:
                    continue
                inhalt = kopie(wert, geheim)
                text = repr(inhalt)
                if alt is None or alt[1] != text:
                    merken(name, wert, inhalt)
                bekannt[name] = (wert if fest else None, text, merkmal)

        code = frame.f_code
        eigene = {*code.co_varnames, *code.co_cellvars, *code.co_freevars}
        # "self.denken" -> ("self.denken", "self", "denken")
        mit_punkt = [(n, *n.split(".")) for n in namen if "." in n]
        eigenschaften = [t for t in mit_punkt if t[1] in eigene]

        def innen(frame):
            """Die Variablen der Funktion und die benutzten Eigenschaften ihrer Objekte."""
            alle = dict(frame.f_locals)
            for name, objekt, eigenschaft in eigenschaften:
                # vars() liest nur, was gespeichert ist, und führt keinen Code aus.
                if _offen(alle.get(objekt)) and eigenschaft in vars(alle[objekt]):
                    alle[name] = vars(alle[objekt])[eigenschaft]
            return alle

        def aussen(frame):
            """Was die Funktion von außerhalb benutzt: Konstanten wie TOOLS oder config.SEED."""
            alle = {n: frame.f_globals[n] for n in namen if n not in eigene and n in frame.f_globals}
            if frame.f_globals.get("config") is config:
                alle |= {n: vars(config)[teil] for n, basis, teil in mit_punkt if basis == "config" and teil in vars(config)}
            # Module, Klassen und Funktionen sind keine Daten, ihr Code steht woanders.
            alle = {n: w for n, w in alle.items() if not callable(w) and not isinstance(w, ModuleType)}
            aufruf.aussen.update(alle)
            return alle

        def verfolgen(frame, art, wert):
            # nonlocal: Diese Variablen gehören der äußeren Funktion.
            nonlocal zeile, gezaehlt, fehler_offen
            with self._sperre:
                vergleichen(innen(frame), alles=art == "return")
                if art == "line":
                    zeile = frame.f_lineno
                    aufruf.laeufe[zeile] = aufruf.laeufe.get(zeile, 0) + 1
                    fehler_offen = False
                    gezaehlt += 1
                    if gezaehlt >= MAX_ZEILEN:
                        frame.f_trace_lines = False  # ab jetzt nur noch das Ende melden
                        aufruf.gekuerzt = True
                elif art == "exception" and wert[0] is not StopIteration:
                    fehler_offen = True
                    merken("Fehler", wert[1], kopie(wert[1], geheim))
                elif art == "return":
                    if not fehler_offen:
                        merken("return", wert, kopie(wert, geheim))
                    vergleichen(aussen(frame), alles=True)  # könnte sich geändert haben, etwa _gelesen
                    aufruf.ende = self.schritt
            return verfolgen

        vergleichen(innen(frame))  # die Parameter stehen schon beim Start fest
        vergleichen(aussen(frame))
        return verfolgen

    def lesen(self, lauf, ref):
        """Alle Aufrufe einer Funktion bei einer Nachricht, fertig für den Browser."""
        with self._sperre:
            roh = [(set(a.aussen), a.start, a.ende, a.gekuerzt, dict(a.laeufe), [(k, list(v)) for k, v in a.werte.items()])
                   for a in self._laeufe.get(lauf, {}).get(ref, [])]
        return {"gesperrt": ref in GESPERRT, "aufrufe": [{
            "start": start, "ende": ende, "gekuerzt": gekuerzt, "laeufe": laeufe,
            "werte": [{"zeile": zeile, "name": name, "aussen": name in aussen, "verlauf": [
                {"schritt": s, "typ": typ, "kurz": repr(inhalt)[:120],
                 "text": inhalt if isinstance(inhalt, str) else pformat(inhalt, width=90, sort_dicts=False)}
                for s, typ, inhalt in verlauf]} for (zeile, name), verlauf in werte],
        } for aussen, start, ende, gekuerzt, laeufe, werte in roh]}
