"""Verbindung zum Sprachmodell: API-Calls, Streaming und die Agent-Schleife.

Alles, was nur bei NVIDIA so funktioniert, bleibt in dieser Datei.
Hier steht kein print(): Der Kern meldet Ereignisse, anzeigen tun sie andere
(anzeige.py im Terminal, web/ im Browser).
"""
import json
import os
import time
from collections import Counter

from dotenv import load_dotenv
from openai import OpenAI

import config
import kontext
from anzeige import im_terminal
from berechtigungen import FRAGEN, RECHTE, Abgelehnt
from logger import CallLogger
from pruefung import argumente_pruefen
from shell_tool import BefehlFehlgeschlagen

# Mit diesem Tool sagt das Modell "ich brauche kein weiteres Tool". So ist auch
# das Aufhören eine geprüfte Auswahl aus einer festen Liste und kein freier Text.
ABSCHLIESSEN = {
    "type": "function",
    "function": {
        "name": "abschliessen",
        "description": "Beendet die Arbeit, danach wird dem Benutzer geantwortet. Nur wählen, wenn kein "
                       "anderes Tool mehr hilft oder die Eingabe gar kein Tool braucht.",
        "parameters": {
            "type": "object",
            "properties": {
                "grund": {
                    "type": "string",
                    "enum": ["erledigt", "rueckfrage", "nicht_moeglich", "gespraech"],
                    "description": "erledigt: Aufgabe fertig. rueckfrage: Angaben fehlen. nicht_moeglich: "
                                   "kein Tool kann genau das. gespraech: Begrüßung oder Plauderei.",
                },
            },
            "required": ["grund"],
        },
    },
}

ANTWORT_AUFTRAG = (
    "Antworte dem Benutzer jetzt kurz auf Deutsch. Du kannst keine Tools mehr benutzen. Stütze dich nur "
    "auf die Tool-Ergebnisse und den Verlauf, erfinde nichts und behaupte nichts, was dort nicht steht.")
GRUENDE = {
    "erledigt": "Nenne das Ergebnis.",
    "rueckfrage": "Stelle die eine Rückfrage, die du für die Aufgabe brauchst.",
    "nicht_moeglich": "Sage, dass du das mit deinen Tools nicht kannst.",
    "gespraech": "Antworte freundlich in einem Satz.",
    "abgelehnt": "Der Benutzer hat die letzte Aktion abgelehnt, sie wurde nicht ausgeführt. Sage das und nenne, was "
                 "davor schon gelungen ist.",
    "grenze": "Die Aufgabe wurde nicht fertig. Sage, was geklappt hat und woran es hakt.",
}


def erstelle_client():
    """Baut den API-Client. Den Schlüssel holt load_dotenv() aus der Datei .env."""
    load_dotenv(config.BASIS / ".env")
    schluessel = os.environ.get("NVIDIA_API_KEY")
    if not schluessel:
        raise RuntimeError("NVIDIA_API_KEY fehlt. Lege eine Datei .env mit NVIDIA_API_KEY=... an.")
    return OpenAI(
        base_url=config.BASE_URL,
        api_key=schluessel,
        timeout=config.TIMEOUT_S,
        max_retries=config.MAX_WIEDERHOLUNGEN,
    )


class LLM:
    """Ein Modell mit seinen Einstellungen. Kopf und Arbeiter sind je ein Objekt."""

    def __init__(self, model, denken=True, client=None, logger=None, melden=im_terminal):
        # client und logger lassen sich von außen vorgeben. So können Tests ein
        # nachgebautes Modell einsetzen und brauchen keine echte API.
        # melden ist eine Funktion. Auch Funktionen kann man in Python übergeben und
        # speichern. Der Kern ruft sie auf, ohne zu wissen, wer dahinter steckt.
        self.melden = melden
        self.model = model
        self.denken = denken
        self.client = client or erstelle_client()
        self.logger = logger or CallLogger(config.LOG_PFAD)
        self.tokens_rein = 0
        self.tokens_raus = 0
        # Letzte Messung der API: (Tokens, Zeichen des Verlaufs). Siehe kontext.belegt.
        self.gemessen = (0, 0)

    def chat_mit_tools(self, nachrichten, tools, funktionen, freigeben):
        """Die Agent-Schleife. Das Modell wählt, der Code steuert.

        Phase 1: Das Modell MUSS in jeder Runde ein Tool wählen. Der Code prüft den
                 Aufruf und führt ihn aus. Will das Modell aufhören, wählt es
                 das Tool "abschliessen".
        Phase 2: Tools sind verboten, das Modell formuliert nur noch die Antwort.

        nachrichten: der ganze Verlauf; wird hier um alle neuen Nachrichten ergänzt
        tools:       Beschreibung der Tools für das Modell (JSON Schema)
        funktionen:  Tool-Name -> Python-Funktion
        freigeben:   wird vor jedem Tool mit (name, args) aufgerufen und wirft einen
                     Fehler, wenn das Tool nicht laufen darf
        Gibt die endgültige Antwort als Text zurück.
        """
        eingabe = nachrichten[-1]["content"]
        schemas = {t["function"]["name"]: t["function"]["parameters"] for t in tools}
        protokoll = []         # was wirklich passiert ist: ["uhrzeit: ok", ...]
        gelungen = set()       # geglückte Aufrufe, gegen Wiederholungen
        erfolge = Counter()    # Tool-Name -> wie oft geglückt
        fehler_in_folge = 0
        grund = "grenze"       # gilt, wenn die Schleife ohne break zu Ende läuft

        for runde in range(1, config.MAX_TOOL_RUNDEN + 1):
            # Wird es eng, verlieren alte Tool-Ergebnisse ihren Inhalt. Danach darf
            # das Modell dieselbe Datei auch noch einmal lesen.
            if kontext.kuerzen(self, nachrichten):
                gelungen.clear()
            _, tool_calls = self._anfrage(
                nachrichten, [*tools, ABSCHLIESSEN], "required", self.denken, eingabe, runde)

            # Steht "abschliessen" neben echten Tools, laufen erst die Tools. Das
            # Modell soll ihre Ergebnisse sehen, bevor es sich für fertig erklärt.
            echte = [tc for tc in tool_calls if tc["name"] != "abschliessen"]
            if not echte:
                grund = self._grund_lesen(tool_calls)
                break

            # Die API verlangt zu jeder tool_call_id genau ein Ergebnis. Darum
            # steht überall zuerst "Abgebrochen" und wird nach und nach ersetzt.
            # Bei Strg+C mittendrin ist der Verlauf so trotzdem vollständig, und
            # das Modell weiß, was schon passiert ist.
            ergebnisse = [
                {"role": "tool", "tool_call_id": tc["id"], "content": "Abgebrochen"}
                for tc in echte
            ]
            nachrichten.append(self._assistant_nachricht(echte))
            nachrichten.extend(ergebnisse)

            abgelehnt = False
            for tc, ergebnis in zip(echte, ergebnisse):
                aufruf = self._schluessel(tc)
                self.melden("tool_gewaehlt", id=tc["id"], name=tc["name"], argumente=tc["arguments"])
                try:
                    if aufruf in gelungen:
                        raise ValueError("Genau dieser Aufruf ist schon gelungen. "
                                         "Nutze das Ergebnis oder wähle abschliessen.")
                    # Das Tool bleibt trotzdem in der Auswahl. Verschwindet es,
                    # hält das Modell sein Ergebnis für ungültig und sucht Ersatz.
                    if erfolge[tc["name"]] >= config.MAX_ERFOLGE.get(tc["name"], config.MAX_TOOL_RUNDEN):
                        raise ValueError(f"{tc['name']} hat schon genug Ergebnisse geliefert, sie gelten. "
                                         "Nutze sie oder wähle abschliessen.")
                    ergebnis["content"] = self._tool_ausfuehren(tc, schemas, funktionen, freigeben)
                except Exception as fehler:
                    # Fehler beenden das Programm nicht. Das Modell bekommt sie als
                    # Text und kann sich korrigieren.
                    ergebnis["content"] = f"Fehler: {type(fehler).__name__}: {fehler}"
                    protokoll.append(f"{tc['name']}: {type(fehler).__name__}")
                    fehler_in_folge += 1
                    # Auch ein gescheiterter Befehl kann Dateien verändert haben.
                    if isinstance(fehler, BefehlFehlgeschlagen):
                        gelungen.clear()
                    self.melden("tool_fehler", id=tc["id"], name=tc["name"],
                                typ=type(fehler).__name__, text=ergebnis["content"])
                    if isinstance(fehler, Abgelehnt):
                        abgelehnt = True
                        break
                else:  # läuft nur, wenn es keinen Fehler gab
                    protokoll.append(f"{tc['name']}: ok")
                    # Nach einer Änderung darf alles erneut gelesen werden, nur
                    # die Änderung selbst nicht wiederholt.
                    if RECHTE.get(tc["name"]) == FRAGEN:
                        gelungen.clear()
                    gelungen.add(aufruf)
                    erfolge[tc["name"]] += 1
                    fehler_in_folge = 0
                    self.melden("tool_ende", id=tc["id"], name=tc["name"], text=ergebnis["content"])

            # Ein Nein des Benutzers beendet die Arbeit sofort, das Modell
            # bekommt keine Gelegenheit, es auf anderem Weg zu versuchen.
            if abgelehnt:
                grund = "abgelehnt"
                break
            if fehler_in_folge >= config.MAX_FEHLER_IN_FOLGE:
                break

        self.melden("abschluss", grund=grund)
        # Der Auftrag für Phase 2 geht nur mit dieser einen Anfrage raus und
        # landet nicht im Verlauf.
        auftrag = {"role": "system", "content": f"{ANTWORT_AUFTRAG} {GRUENDE[grund]}"}
        antwort, _ = self._anfrage(
            [*nachrichten, auftrag], tools, "none", False, eingabe, runde + 1)
        if not antwort.strip():
            antwort = "Das Modell hat keine Antwort geliefert."
            self.melden("text", text=antwort, erster=True)
        nachrichten.append({"role": "assistant", "content": antwort})
        self.melden("fertig", text=antwort, protokoll=protokoll)
        return antwort

    def _anfrage(self, nachrichten, tools, wahl, denken, eingabe, runde):
        """Eine Anfrage an die API. wahl: "required" = Tool Pflicht, "none" = nur Text."""
        # Kopien, weil sich der Verlauf danach weiter verändert. Das Ereignis soll
        # zeigen, was das Modell in genau dieser Runde zu sehen bekam.
        self.melden("anfrage", modell=self.model, runde=runde, wahl=wahl, denken=denken,
                    nachrichten=[dict(n) for n in nachrichten],
                    tools=[t["function"]["name"] for t in tools],
                    belegt=kontext.belegt(self, nachrichten), budget=config.KONTEXT_BUDGET)
        start = time.time()
        completion = self.client.chat.completions.create(
            model=self.model,
            messages=nachrichten,
            tools=tools,
            tool_choice=wahl,
            temperature=config.TEMPERATUR,
            seed=config.SEED,
            extra_body=self._extra_body(denken),
            stream=True,
            stream_options={"include_usage": True},
        )
        antwort, reasoning, usage, tool_calls = self._stream_ausgeben(completion, text_zeigen=wahl == "none")
        self._tokens_zaehlen(usage)
        if usage:
            self.gemessen = (usage.prompt_tokens, kontext.zeichen(nachrichten))
        self._tokens_melden(usage, time.time() - start)
        self._loggen(eingabe, reasoning, antwort, usage, start, tool_calls, runde)
        return antwort, tool_calls

    def frage(self, text, system=None, denken=None):
        """Stellt eine einzelne Frage ohne Verlauf, Tools und Streaming.

        denken: überschreibt die Einstellung des Modells für diese eine Frage.
        """
        nachrichten = []
        if system:
            nachrichten.append({"role": "system", "content": system})
        nachrichten.append({"role": "user", "content": text})

        start = time.time()
        antwort = self.client.chat.completions.create(
            model=self.model,
            messages=nachrichten,
            temperature=config.TEMPERATUR,
            seed=config.SEED,
            extra_body=self._extra_body(self.denken if denken is None else denken),
        )
        msg = antwort.choices[0].message
        self._tokens_zaehlen(antwort.usage)
        self._loggen(text, getattr(msg, "reasoning_content", None), msg.content, antwort.usage, start)
        return msg.content

    # ---------- Tools ausführen ----------

    def _tool_ausfuehren(self, tc, schemas, funktionen, freigeben):
        """Prüft einen Tool-Aufruf, holt die Freigabe und führt ihn aus."""
        name = tc["name"]
        if name not in funktionen or name not in schemas:
            raise ValueError(f"Unbekanntes Tool. Verfügbar: {', '.join(funktionen)}")
        args = argumente_pruefen(self._argumente_lesen(tc["arguments"]), schemas[name])
        self.melden("freigabe", id=tc["id"], name=name, args=args, recht=RECHTE.get(name))
        freigeben(name, args)
        self.melden("tool_start", id=tc["id"], name=name, args=args)
        # **args verteilt das dict auf die Parameter: {"a": 1} wird zu a=1.
        ergebnis = str(funktionen[name](**args))
        if len(ergebnis) > config.MAX_AUSGABE_ZEICHEN:
            ergebnis = ergebnis[:config.MAX_AUSGABE_ZEICHEN] + "\n[gekürzt]"
        return ergebnis

    def _schluessel(self, tc):
        """Gleiche Aufrufe bekommen den gleichen Schlüssel, auch bei anderer Schreibweise."""
        try:
            args = json.dumps(self._argumente_lesen(tc["arguments"]), sort_keys=True)
        except ValueError:
            args = tc["arguments"]
        return tc["name"], args

    def _grund_lesen(self, tool_calls):
        """Holt den Grund aus "abschliessen". Ist er unbrauchbar, gilt "erledigt"."""
        try:
            args = self._argumente_lesen(tool_calls[0]["arguments"])
            return argumente_pruefen(args, ABSCHLIESSEN["function"]["parameters"])["grund"]
        except (IndexError, ValueError):
            return "erledigt"

    @staticmethod
    def _argumente_lesen(text):
        """Macht aus dem JSON-Text des Modells ein dict mit den Argumenten."""
        args = json.loads(text or "{}")
        if not isinstance(args, dict):
            raise ValueError("Die Argumente müssen ein JSON-Objekt sein.")
        return args

    def _assistant_nachricht(self, tool_calls):
        """Baut die Nachricht, mit der das Modell seine Tools angefordert hat."""
        aufrufe = []
        for tc in tool_calls:
            # Kaputtes JSON würde manche Server bei jeder weiteren Anfrage
            # scheitern lassen. Im Verlauf steht dann ein leeres Objekt.
            try:
                self._argumente_lesen(tc["arguments"])
                argumente = tc["arguments"] or "{}"
            except ValueError:
                argumente = "{}"
            aufrufe.append({
                "id": tc["id"],
                "type": "function",
                "function": {"name": tc["name"], "arguments": argumente},
            })
        return {"role": "assistant", "content": "", "tool_calls": aufrufe}

    # ---------- Hilfsmethoden für den API-Call ----------

    def _extra_body(self, denken):
        # NVIDIA-spezifisch: schaltet das Denken des Modells an oder aus.
        return {"chat_template_kwargs": {"enable_thinking": denken}}

    def _stream_ausgeben(self, completion, text_zeigen):
        """Meldet die Antwort live und setzt die Stücke (Chunks) wieder zusammen."""
        antwort = ""
        reasoning_gesamt = ""
        usage = None
        tool_calls = {}
        for chunk in completion:
            # Der letzte Chunk hat keine choices, sondern nur den Token-Verbrauch.
            if not chunk.choices:
                usage = chunk.usage
                continue
            delta = chunk.choices[0].delta

            # NVIDIA-spezifisch: Gedanken kommen in einem eigenen Feld.
            reasoning = getattr(delta, "reasoning_content", None)
            if reasoning:
                self.melden("denken", text=reasoning, erster=not reasoning_gesamt)
                reasoning_gesamt += reasoning

            if delta.content:
                if text_zeigen:
                    self.melden("text", text=delta.content, erster=not antwort)
                antwort += delta.content

            # Auch Tool-Aufrufe kommen in Stücken. tc.index sagt, zu welchem
            # Aufruf das Stück gehört. setdefault legt den Eintrag beim ersten
            # Stück an und gibt ihn danach nur noch zurück.
            for tc in delta.tool_calls or []:
                eintrag = tool_calls.setdefault(tc.index, {"id": "", "name": "", "arguments": ""})
                if tc.id:
                    eintrag["id"] = tc.id
                if tc.function and tc.function.name:
                    eintrag["name"] += tc.function.name
                if tc.function and tc.function.arguments:
                    eintrag["arguments"] += tc.function.arguments

        return antwort, reasoning_gesamt, usage, list(tool_calls.values())

    def _tokens_zaehlen(self, usage):
        if usage:
            self.tokens_rein += usage.prompt_tokens
            self.tokens_raus += usage.completion_tokens

    def _tokens_melden(self, usage, dauer):
        """Meldet das Ende einer Anfrage. Ohne usage bleiben die Zahlen None."""
        details = usage.completion_tokens_details if usage else None
        self.melden("anfrage_ende", dauer_s=round(dauer, 2),
                    tokens_rein=usage.prompt_tokens if usage else None,
                    tokens_raus=usage.completion_tokens if usage else None,
                    tokens_denken=(details.reasoning_tokens if details else 0) or 0)

    def _loggen(self, eingabe, reasoning, antwort, usage, start, tool_calls=None, runde=1):
        self.logger.log({
            "model": self.model,
            "runde": runde,
            "input": eingabe,
            "reasoning": reasoning,
            "output": antwort,
            "tool_calls": tool_calls,
            "dauer_s": round(time.time() - start, 2),
            "tokens": usage.model_dump() if usage else None,
        })
