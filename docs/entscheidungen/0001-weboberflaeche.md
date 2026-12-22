# 0001: Weboberfläche mit Schreib- und Shell-Rechten

Status: angenommen, 22.12.2026

**Kontext:** Der Agent bekommt eine Website mit Chat und Diagramm. Unsere Regel sagt: Ohne Terminal sind Schreiben und Shell aus, weil niemand bestätigen kann. Im Browser sitzt aber jemand, der bestätigen kann. Dafür entsteht ein neues Risiko: Jede Website, die gerade offen ist, kann Anfragen an `127.0.0.1` schicken.

**Entscheidung:**
- Schreiben und Shell sind im Browser erlaubt, mit derselben Prüfung wie im Terminal (`freigeben`). Nur die Rückfrage sieht anders aus. Ein Klick gilt genau für die Frage, unter der er steht.
- Der Server ist nur über `127.0.0.1` erreichbar. Zugriff gibt es nur mit einem Schlüssel, der bei jedem Start neu entsteht. `Host` und `Origin` werden geprüft.
- Texte vom Modell setzt die Seite nie als HTML ein. Eine Content-Security-Policy verbietet fremde Skripte.
- FastAPI mit uvicorn als neue Abhängigkeiten. Die Seite selbst kommt ohne Framework und ohne Build-Schritt aus.

**Alternativen:**
- *Im Browser nur lesen:* sicherer, aber dann fehlt der wichtigste Teil des Agenten.
- *Webserver aus der Standardbibliothek:* kein neues Paket, aber Streaming, Prüfung der Eingaben und Tests müssten wir selbst bauen.
- *WebSocket statt Server-Sent Events:* kann beide Richtungen, wir brauchen den Strom aber nur zum Browser.

**Folgen:** Terminal und Website benutzen denselben Kern, ein neues Tool erscheint in beiden. Andere Programme auf diesem PC mit deinen Rechten hält der Schlüssel nicht sicher ab. Es gibt nur eine Unterhaltung, und sie ist nach einem Neustart weg.
