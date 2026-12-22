"""Startet die Weboberfläche und öffnet sie im Browser. Start: python web_start.py"""
import secrets
import threading
import webbrowser

import uvicorn

import config
from web.server import erstelle_app


def main():
    schluessel = secrets.token_urlsafe(32)
    link = f"http://127.0.0.1:{config.WEB_PORT}/?schluessel={schluessel}"
    print(f"Dein Agent läuft hier, falls sich kein Browser öffnet:\n{link}\n\nBeenden mit Strg+C.")
    # Der Browser soll erst kommen, wenn der Server bereit ist. run() kehrt aber
    # nicht zurück, solange er läuft. Darum öffnet ein Timer die Seite nebenher.
    threading.Timer(1.0, webbrowser.open, [link]).start()
    # access_log=False: Sonst stünde der Schlüssel aus dem Link im Protokoll.
    uvicorn.run(erstelle_app(config.WEB_PORT, schluessel), host="127.0.0.1", port=config.WEB_PORT,
                log_level="warning", access_log=False, timeout_graceful_shutdown=1)


if __name__ == "__main__":
    main()
