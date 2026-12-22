"""Verbindung zum Sprachmodell: API-Calls, Streaming und die Agent-Schleife.

Alles, was nur bei NVIDIA so funktioniert, bleibt in dieser Datei.
"""
import json
import os
import time

from dotenv import load_dotenv
from openai import OpenAI

import config
from logger import CallLogger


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

    def __init__(self, model, denken=True, client=None, logger=None):
        # client und logger lassen sich von außen vorgeben. So können Tests ein
        # nachgebautes Modell einsetzen und brauchen keine echte API.
        self.model = model
        self.denken = denken
        self.client = client or erstelle_client()
        self.logger = logger or CallLogger(config.LOG_PFAD)
        self.tokens_rein = 0
        self.tokens_raus = 0

    def chat_mit_tools(self, nachrichten, tools, funktionen, freigeben):
        """Die Agent-Schleife: fragen, Tools ausführen, Ergebnisse zurückgeben, wiederholen.

        nachrichten: der ganze Verlauf; wird hier um alle neuen Nachrichten ergänzt
        tools:       Beschreibung der Tools für das Modell (JSON Schema)
        funktionen:  Tool-Name -> Python-Funktion
        freigeben:   wird vor jedem Tool mit (name, args) aufgerufen und wirft einen
                     Fehler, wenn das Tool nicht laufen darf
        Gibt die endgültige Antwort als Text zurück.
        """
        eingabe = nachrichten[-1]["content"]

        for runde in range(1, config.MAX_TOOL_RUNDEN + 1):
            print(f"\n[{self.model} arbeitet ...]")
            start = time.time()
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=nachrichten,
                tools=tools,
                extra_body=self._extra_body(),
                stream=True,
                stream_options={"include_usage": True},
            )
            antwort, reasoning, usage, tool_calls = self._stream_ausgeben(completion)
            self._tokens_zaehlen(usage)
            self._tokens_ausgeben(usage)
            self._loggen(eingabe, reasoning, antwort, usage, start, tool_calls, runde)

            # Kein Tool-Wunsch mehr: Das ist die endgültige Antwort.
            if not tool_calls:
                nachrichten.append({"role": "assistant", "content": antwort})
                return antwort

            # Die API verlangt zu jeder tool_call_id genau ein Ergebnis. Darum
            # steht überall zuerst "Abgebrochen" und wird nach und nach ersetzt.
            # Bei Strg+C mittendrin ist der Verlauf so trotzdem vollständig, und
            # das Modell weiß, was schon passiert ist.
            ergebnisse = [
                {"role": "tool", "tool_call_id": tc["id"], "content": "Abgebrochen"}
                for tc in tool_calls
            ]
            nachrichten.append(self._assistant_nachricht(antwort, tool_calls))
            nachrichten.extend(ergebnisse)
            for tc, ergebnis in zip(tool_calls, ergebnisse):
                ergebnis["content"] = self._tool_ausfuehren(tc, funktionen, freigeben)

        hinweis = f"Abgebrochen: Grenze von {config.MAX_TOOL_RUNDEN} Tool-Runden erreicht."
        print(f"\n{hinweis}")
        nachrichten.append({"role": "assistant", "content": hinweis})
        return hinweis

    def frage(self, text, system=None):
        """Stellt eine einzelne Frage ohne Verlauf, Tools und Streaming."""
        nachrichten = []
        if system:
            nachrichten.append({"role": "system", "content": system})
        nachrichten.append({"role": "user", "content": text})

        start = time.time()
        antwort = self.client.chat.completions.create(
            model=self.model,
            messages=nachrichten,
            extra_body=self._extra_body(),
        )
        msg = antwort.choices[0].message
        self._tokens_zaehlen(antwort.usage)
        self._loggen(text, getattr(msg, "reasoning_content", None), msg.content, antwort.usage, start)
        return msg.content

    # ---------- Tools ausführen ----------

    def _tool_ausfuehren(self, tc, funktionen, freigeben):
        """Führt einen Tool-Aufruf aus und gibt immer einen Text zurück.

        Fehler beenden das Programm nicht, sondern gehen als Text ans Modell.
        Es kann sich dann selbst korrigieren.
        """
        print(f"\n[Tool] {tc['name']}({tc['arguments'][:200]!r})")
        try:
            if tc["name"] not in funktionen:
                raise ValueError(f"Unbekanntes Tool. Verfügbar: {', '.join(funktionen)}")
            args = self._argumente_lesen(tc["arguments"])
            freigeben(tc["name"], args)
            # **args verteilt das dict auf die Parameter: {"a": 1} wird zu a=1.
            ergebnis = str(funktionen[tc["name"]](**args))
        except Exception as fehler:
            ergebnis = f"Fehler: {type(fehler).__name__}: {fehler}"
            print(f"[{ergebnis}]")

        if len(ergebnis) > config.MAX_AUSGABE_ZEICHEN:
            ergebnis = ergebnis[:config.MAX_AUSGABE_ZEICHEN] + "\n[gekürzt]"
        return ergebnis

    @staticmethod
    def _argumente_lesen(text):
        """Macht aus dem JSON-Text des Modells ein dict mit den Argumenten."""
        args = json.loads(text or "{}")
        if not isinstance(args, dict):
            raise ValueError("Die Argumente müssen ein JSON-Objekt sein.")
        return args

    def _assistant_nachricht(self, antwort, tool_calls):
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
        return {"role": "assistant", "content": antwort, "tool_calls": aufrufe}

    # ---------- Hilfsmethoden für den API-Call ----------

    def _extra_body(self):
        # NVIDIA-spezifisch: schaltet das Denken des Modells an oder aus.
        return {"chat_template_kwargs": {"enable_thinking": self.denken}}

    def _stream_ausgeben(self, completion):
        """Zeigt die Antwort live an und setzt die Stücke (Chunks) wieder zusammen."""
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
                if not reasoning_gesamt:
                    print("\n[Denken]")
                reasoning_gesamt += reasoning
                print(reasoning, end="", flush=True)

            if delta.content:
                if not antwort:
                    print("\n\nKI: ", end="")
                antwort += delta.content
                print(delta.content, end="", flush=True)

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

    def _tokens_ausgeben(self, usage):
        if usage:
            details = usage.completion_tokens_details
            denken = (details.reasoning_tokens if details else 0) or 0
            print(f"\n[Tokens: rein {usage.prompt_tokens} | raus {usage.completion_tokens}"
                  f" | davon Denken {denken}]")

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
