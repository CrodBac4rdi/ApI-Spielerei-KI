"""Eine Unterhaltung im Browser: startet den Agenten und sammelt seine Ereignisse.

Der Agent läuft in einem eigenen Thread, also neben dem Server her. Sonst könnte
der Server keine Klicks annehmen, solange der Agent arbeitet. Alles, was der Agent
meldet, landet in einer Liste. Der Browser holt sich daraus, was er noch nicht hat,
und bekommt so auch nach dem Neuladen der Seite alles wieder. Kapitel 10.
"""
import queue
import threading
import time

import chat_loop
import config
import datei_tools
import kontext
import shell_tool
from berechtigungen import freigeben
from llm import LLM
from tools import hole_arbeiter
from web import ablauf
from web.aufzeichnung import Aufzeichnung

# Bei diesen Ereignissen ist die Arbeit schon vorbei, ein Stopp ändert nichts mehr.
NACH_DER_ARBEIT = {"fertig", "abgebrochen", "fehler", "ende"}
# Ereignisse, die im Diagramm ein eigener Schritt sind.
SCHRITTE = ablauf.schritt_ereignisse()


KOMPAKT = "/kompakt"  # der einzige Slash-Befehl, der auch im Browser geht


class Beschaeftigt(Exception):
    """Der Agent arbeitet gerade, die Aktion geht erst danach."""


class Sitzung:
    def __init__(self, kopf=None):
        # Tests geben hier ein nachgebautes Modell hinein.
        self.kopf = kopf
        if kopf:
            kopf.melden = self.melden
        self.denken = config.KOPF_DENKT
        self.aufzeichnung = Aufzeichnung()
        self.laeuft = False
        self._ereignisse = []
        self._erste_nr = 0        # Nummer des ältesten Ereignisses in der Liste
        self._sperre = threading.Lock()
        self._stopp = threading.Event()
        # Klicks auf "Ausführen" oder "Ablehnen" kommen im Server-Thread an, der
        # Agent wartet in seinem Thread darauf. Eine Queue reicht sie sicher weiter.
        self._klicks = queue.Queue()
        self._frage_nr = 0
        self._leeren()

    def _leeren(self):
        self.nachrichten = [{"role": "system", "content": config.systemprompt()}]

    # ---------- Ereignisse ----------

    def melden(self, art, **daten):
        """Nimmt ein Ereignis auf. Hier greift auch der Stopp-Knopf.

        Der Kern meldet sich ständig. Wurde Stopp gedrückt, antworten wir mit
        demselben Fehler, den Strg+C im Terminal auslöst. So gibt es für beide
        nur einen Weg, den Verlauf wieder in Ordnung zu bringen.
        """
        with self._sperre:  # nur ein Thread gleichzeitig verändert die Liste
            nr = self._erste_nr + len(self._ereignisse)
            self._ereignisse.append({"nr": nr, "zeit": time.time(), "art": art, **daten})
        if art == "eingabe":
            self.aufzeichnung.neuer_lauf(nr)
        elif art in SCHRITTE:
            self.aufzeichnung.schritt = nr
        if self._stopp.is_set() and art not in NACH_DER_ARBEIT:
            raise KeyboardInterrupt

    def ereignisse_ab(self, nr):
        with self._sperre:
            return self._ereignisse[max(0, nr - self._erste_nr):]

    # ---------- Aktionen aus dem Browser ----------

    def starten(self, text):
        """Schickt eine Nachricht an den Agenten und kehrt sofort zurück."""
        with self._sperre:
            if self.laeuft:
                raise Beschaeftigt
            self.laeuft = True
        self._stopp.clear()
        # daemon=True: Der Thread hält das Programm beim Beenden nicht auf.
        threading.Thread(target=self._lauf, args=(text,), daemon=True).start()

    def _lauf(self, text):
        try:
            self.melden("eingabe", text=text)
            if self.kopf is None:
                self.kopf = LLM(config.MODELL_KOPF, melden=self.melden)
            self.kopf.denken = self.denken
            with self.aufzeichnung:
                if text == KOMPAKT:
                    chat_loop.kompaktieren(self.kopf, self.nachrichten, "befehl")
                else:
                    chat_loop.beantworten(text, self.kopf, self.nachrichten, self._freigabe)
        except KeyboardInterrupt:  # Stopp, bevor der Agent angefangen hat
            self.melden("abgebrochen", verworfen=text != KOMPAKT)
        except Exception as fehler:  # zum Beispiel: kein API-Schlüssel
            self.melden("fehler", text=str(fehler), verworfen=True)
        finally:
            # Erst freigeben, dann melden: Auf "ende" hin darf der Browser sofort
            # die nächste Nachricht schicken.
            self.laeuft = False
            self.melden("ende", **self._verbrauch())

    def _verbrauch(self):
        modelle = [self.kopf] if self.kopf else []
        # Den Arbeiter nur mitzählen, wenn es ihn schon gibt.
        if hole_arbeiter.cache_info().currsize:
            modelle.append(hole_arbeiter())
        belegt = kontext.belegt(self.kopf, self.nachrichten) if self.kopf else 0
        return {"belegt": belegt, "budget": config.KONTEXT_BUDGET,
                "summe_rein": sum(m.tokens_rein for m in modelle),
                "summe_raus": sum(m.tokens_raus for m in modelle)}

    def stoppen(self):
        if self.laeuft:
            self._stopp.set()
            shell_tool.abbrechen()

    def neu(self):
        """Beginnt eine leere Unterhaltung."""
        with self._sperre:
            if self.laeuft:
                raise Beschaeftigt
            # Die Nummern laufen weiter, damit ein offener Browser nichts verpasst.
            self._erste_nr += len(self._ereignisse)
            self._ereignisse = []
            self._leeren()
        datei_tools.vergessen()
        self.aufzeichnung.leeren()
        self._stopp.clear()
        self.melden("neu")

    # ---------- Freigabe ----------

    def _freigabe(self, name, args):
        freigeben(name, args, fragen=self._fragen)

    def _fragen(self, vorschau):
        """Zeigt die Vorschau im Browser und wartet auf den Klick."""
        self._frage_nr += 1
        nr = self._frage_nr
        self.melden("frage", frage=nr, vorschau=vorschau)
        while True:
            if self._stopp.is_set():
                raise KeyboardInterrupt
            try:
                frage, erlaubt = self._klicks.get(timeout=0.2)
            except queue.Empty:
                continue
            # Ein alter Klick, etwa aus einem zweiten Tab, darf nie für eine
            # andere Aktion gelten als die, die dort angezeigt wurde.
            if frage == nr:
                self.melden("frage_beantwortet", frage=nr, erlaubt=erlaubt)
                return erlaubt

    def antworten(self, frage, erlaubt):
        self._klicks.put((frage, erlaubt))
