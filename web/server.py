"""Der Webserver: liefert die Seite aus und verbindet sie mit der Sitzung.

Der Agent darf Befehle ausführen. Darum darf ihn nur diese eine Seite steuern:
- Der Server ist nur auf diesem Rechner erreichbar (127.0.0.1).
- Jeder Start erzeugt einen neuen Schlüssel. Ohne ihn gibt es keine Antwort.
- Host und Origin werden geprüft, damit keine fremde Website, die du gerade
  offen hast, heimlich Anfragen an den Agenten schickt.
Begründung: docs/entscheidungen/0001-weboberflaeche.md. Kapitel 10.
"""
import asyncio
import json
import secrets
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from web import ablauf
from web.sitzung import Beschaeftigt, Sitzung

STATIC = Path(__file__).resolve().parent / "static"
COOKIE = "agent_schluessel"
# Der Browser führt nur Skripte aus, die von diesem Server kommen. Selbst wenn
# das Modell HTML in eine Antwort schreibt, kann daraus kein Programm werden.
KOPFZEILEN = {
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}


# Beschreibt, was der Browser schicken darf. FastAPI prüft das und lehnt anderes ab.
class Nachricht(BaseModel):
    text: str = Field(min_length=1, max_length=50_000)


class Klick(BaseModel):
    frage: int
    erlaubt: bool


class Schalter(BaseModel):
    an: bool


def erstelle_app(port, schluessel, sitzung=None):
    """Baut den Server. Tests können eine eigene Sitzung hineingeben."""
    sitzung = sitzung or Sitzung()
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    # Eine Middleware läuft vor jeder Anfrage. @app... ist ein Decorator: Er meldet
    # die Funktion darunter bei FastAPI an.
    @app.middleware("http")
    async def pruefen(anfrage: Request, weiter):
        antwort = _abweisen(anfrage) or await weiter(anfrage)
        antwort.headers.update(KOPFZEILEN)
        return antwort

    def _abweisen(anfrage):
        if anfrage.headers.get("host") not in hosts:
            return PlainTextResponse("Unbekannter Host.", 403)
        origin = anfrage.headers.get("origin")
        if origin and origin not in {f"http://{h}" for h in hosts}:
            return PlainTextResponse("Fremde Herkunft.", 403)
        # Beim ersten Aufruf steht der Schlüssel im Link. Er wandert in ein Cookie
        # und verschwindet damit aus der Adresszeile.
        im_link = anfrage.query_params.get("schluessel", "")
        if anfrage.url.path == "/" and _gleich(im_link, schluessel):
            antwort = RedirectResponse("/", 303)
            antwort.set_cookie(COOKIE, schluessel, httponly=True, samesite="strict")
            return antwort
        if not _gleich(anfrage.cookies.get(COOKIE, ""), schluessel):
            return PlainTextResponse("Kein Zugriff. Öffne den Link, der beim Start im Terminal steht.", 403)
        return None

    @app.get("/")
    def seite():
        return FileResponse(STATIC / "index.html")

    @app.get("/api/ablauf")
    def ablauf_lesen():
        return ablauf.laden()

    @app.get("/api/variablen")
    def variablen(lauf: int, ref: str):
        """Aufgezeichnete Werte einer Funktion. ref ist nur ein Name zum Nachschlagen, kein Pfad."""
        return sitzung.aufzeichnung.lesen(lauf, ref)

    @app.get("/api/ereignisse")
    async def ereignisse(anfrage: Request):
        """Hält die Verbindung offen und schickt jedes neue Ereignis sofort.

        Das Format heißt Server-Sent Events (SSE): pro Ereignis eine Zeile "data: ...",
        danach eine Leerzeile. Reißt die Verbindung ab, verbindet sich der Browser
        selbst neu und nennt in Last-Event-ID das letzte Ereignis, das er kennt.
        """
        letzte = anfrage.headers.get("last-event-id", "")
        start = int(letzte) + 1 if letzte.isdecimal() else 0

        async def strom():
            naechste = start
            # Sofort etwas schicken, damit der Browser die Verbindung als offen meldet.
            yield f"event: stand\ndata: {json.dumps({'denken': sitzung.denken})}\n\n"
            while True:
                for e in sitzung.ereignisse_ab(naechste):
                    naechste = e["nr"] + 1
                    yield f"id: {e['nr']}\ndata: {json.dumps(e, ensure_ascii=False)}\n\n"
                # await gibt die Kontrolle ab, solange wir warten. Der Server kann
                # in dieser Zeit andere Anfragen beantworten.
                await asyncio.sleep(0.05)

        return StreamingResponse(strom(), media_type="text/event-stream")

    @app.post("/api/nachricht", status_code=202)
    def nachricht(daten: Nachricht):
        if not daten.text.strip():
            raise HTTPException(422, "Die Nachricht ist leer.")
        try:
            sitzung.starten(daten.text.strip())
        except Beschaeftigt:
            raise HTTPException(409, "Der Agent arbeitet noch.") from None

    @app.post("/api/stopp", status_code=202)
    def stopp():
        sitzung.stoppen()

    @app.post("/api/freigabe", status_code=202)
    def freigabe(klick: Klick):
        sitzung.antworten(klick.frage, klick.erlaubt)

    @app.post("/api/denken", status_code=202)
    def denken(schalter: Schalter):
        sitzung.denken = schalter.an

    @app.post("/api/neu", status_code=202)
    def neu():
        try:
            sitzung.neu()
        except Beschaeftigt:
            raise HTTPException(409, "Der Agent arbeitet noch.") from None

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app


def _gleich(a, b):
    # compare_digest braucht immer gleich lang. So verrät die Antwortzeit nicht,
    # wie viele Zeichen schon stimmen.
    return secrets.compare_digest(a.encode(), b.encode())
