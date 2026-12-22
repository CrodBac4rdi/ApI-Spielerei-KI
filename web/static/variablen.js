// Zeigt neben dem Code, was in den Variablen stand. Die Werte zeichnet der Server auf.
import { $, el } from "./helfer.js";

const fertige = new Map();  // abgeschlossene Läufe ändern sich nicht mehr

export async function werteHolen(lauf, ref) {
  const schluessel = `${lauf.nr} ${ref}`;
  if (fertige.has(schluessel)) return fertige.get(schluessel);
  const abgeschlossen = Boolean(lauf.ende);  // vor der Anfrage prüfen, nicht danach
  const antwort = await fetch(`/api/variablen?lauf=${lauf.nr}&ref=${encodeURIComponent(ref)}`);
  if (!antwort.ok) throw new Error(await antwort.text());
  const daten = await antwort.json();
  if (abgeschlossen) fertige.set(schluessel, daten);
  return daten;
}

// Der letzte Wert, den es bis zum gewählten Schritt gab.
const bisher = (w, grenze) => w.verlauf.filter((v) => v.schritt < grenze).at(-1);
let anzeige = null;  // die gerade gezeigten Werte, für das Drüberfahren

export function werteZeigen({ daten, nr, von, grenze, passt, name, waehlen }) {
  const auswahl = $("#aufrufe"), a = daten.aufrufe[nr];
  $("#aufruf").hidden = false;
  auswahl.hidden = daten.aufrufe.length < 2;
  auswahl.replaceChildren(...daten.aufrufe.map((_, i) => el("option", { value: String(i) }, `Aufruf ${i + 1} von ${daten.aufrufe.length}`)));
  auswahl.onchange = () => waehlen(Number(auswahl.value));
  for (const e of document.querySelectorAll("#code .hat, #code .nie, #code .knall")) e.classList.remove("hat", "nie", "knall");
  $("#wertblase").hidden = true;
  $("#variablen").hidden = !a;
  anzeige = null;
  if (!a) {
    $("#aufruf-text").textContent = daten.gesperrt ? "Hier stehen Geheimnisse in Variablen, darum wird nichts aufgezeichnet."
      : daten.aufrufe.length ? "Bis zu diesem Schritt noch nicht aufgerufen." : "Bei dieser Nachricht nicht aufgerufen.";
    auswahl.value = "";
    return;
  }
  auswahl.value = String(nr);
  $("#aufruf-text").textContent = (passt ? "Fahr über eine Variable, um ihren Wert zu sehen." : `Werte von einem anderen Zeitpunkt (${name(a.start)}).`)
    + (a.gekuerzt ? " Sehr viele Durchläufe, darum fehlen Zwischenwerte." : "");

  anzeige = new Map();  // Variable -> { v: neuester Wert, w: wo er herkommt, frueher: Schritt -> Wert }
  for (const w of a.werte) {
    const v = bisher(w, grenze);
    if (!v) continue;
    const da = anzeige.get(w.name) ?? { frueher: new Map() };
    // Bei gleichem Schritt gewinnt der spätere Eintrag.
    if (!da.v || da.v.schritt <= v.schritt) { da.v = v; da.w = w; }
    for (const x of w.verlauf) if (x.schritt < grenze) da.frueher.set(x.schritt, x);
    anzeige.set(w.name, da);
    if (w.name === "Fehler" && v.schritt >= von) $(`#code [data-zeile="${w.zeile}"]`)?.classList.add("knall");
  }
  for (const v of document.querySelectorAll("#code .v")) v.classList.toggle("hat", anzeige.has(v.dataset.name));

  // Zeilen, die nie liefen, treten zurück. So sieht man den genommenen Weg.
  if (a.ende !== null && a.ende < grenze) {
    const erste = Math.min(...Object.keys(a.laeufe).map(Number));
    for (const z of document.querySelectorAll("#code .zeile")) {
      const n = Number(z.dataset.zeile);
      if (n >= erste && !a.laeufe[n] && /^\s*\d+\s+(if|elif|for|while|return|raise|continue|break|\w+(\.\w+|\[.*?\])*\s*(=|\+=|\())/.test(z.textContent)) z.classList.add("nie");
    }
  }
  // Aufgeklappte Einträge bleiben beim Weiterschalten offen.
  const offen = new Set([...document.querySelectorAll("#variablen details[open]")].map((d) => d.dataset.name));
  const alle = [...anzeige], gruppe = (titel, liste) => (liste.length ? [el("h3", {}, titel), ...liste.map(([n, e]) => eintrag(n, e, von, name, offen.has(n)))] : []);
  $("#variablen").replaceChildren(
    ...gruppe("In dieser Funktion", alle.filter(([, e]) => !e.w.aussen)),
    ...gruppe("Von außerhalb benutzt", alle.filter(([, e]) => e.w.aussen)));
}

function eintrag(n, { v, w, frueher }, von, name, offen) {
  // Nur echte Änderungen zeigen, nicht denselben Wert mehrfach.
  const davor = [...frueher.values()].filter((x) => x.schritt < v.schritt).sort((x, y) => x.schritt - y.schritt)
    .filter((x, i, l) => i === l.length - 1 ? x.text !== v.text : x.text !== l[i + 1].text);
  const neu = !w.aussen && v.schritt >= von;
  return el("details", { "data-name": n, open: offen, className: n === "Fehler" ? "fehler" : "" },
    el("summary", {}, el("b", {}, n === "return" ? "Rückgabe" : n), el("span", {}, typName(v.typ)), el("code", {}, v.kurz)),
    el("p", {}, w.aussen ? "Steht fest im Projekt und gehört nicht zu dieser Funktion." : neu ? `In diesem Schritt gesetzt, Zeile ${w.zeile}.` : `Unverändert seit ${name(v.schritt)}, Zeile ${w.zeile}.`),
    el("pre", {}, v.text),
    ...(davor.length ? [el("p", {}, "Vorher:"), ...davor.map((x) => el("details", { className: "davor" }, el("summary", {}, `${name(x.schritt)}: `, el("code", {}, x.kurz)), el("pre", {}, x.text)))] : []));
}

// ---------- Drüberfahren und Klicken im Code ----------
export function hoverVerbinden() {
  const code = $("#code"), blase = $("#wertblase");
  code.addEventListener("mouseover", (e) => {
    const v = e.target.closest(".hat");
    if (!v || !anzeige) { blase.hidden = true; return; }
    const { v: wert } = anzeige.get(v.dataset.name);
    blase.replaceChildren(el("b", {}, v.dataset.name), ` ${typName(wert.typ)}`,
      el("pre", {}, wert.text.length > 900 ? `${wert.text.slice(0, 900)}\n… Klick für alles` : wert.text));
    blase.hidden = false;
    // Unter die Variable, oder darüber, wenn unten kein Platz ist.
    const r = v.getBoundingClientRect(), h = blase.offsetHeight;
    blase.style.left = `${Math.max(8, Math.min(r.left, innerWidth - blase.offsetWidth - 8))}px`;
    blase.style.top = `${r.bottom + h + 8 < innerHeight ? r.bottom + 6 : Math.max(8, r.top - h - 6)}px`;
  });
  code.addEventListener("mouseleave", () => { blase.hidden = true; });
  for (const wer of [code, $("#visualisierung")]) wer.addEventListener("scroll", () => { blase.hidden = true; });
  code.addEventListener("click", (e) => {
    const v = e.target.closest(".hat");
    if (!v || String(getSelection())) return;  // wer Text markiert, will nicht springen
    const d = [...document.querySelectorAll("#variablen > details")].find((x) => x.dataset.name === v.dataset.name);
    blase.hidden = true;
    d.open = true;
    d.scrollIntoView({ block: "center" });
    d.querySelector("summary").focus({ preventScroll: true });
  });
}

const TYPEN = { str: "Text", int: "Ganzzahl", float: "Kommazahl", bool: "ja/nein", list: "Liste", tuple: "Tupel", set: "Menge", NoneType: "nichts", method: "Funktion", function: "Funktion" };
const typName = (t) => TYPEN[t] ?? t;
