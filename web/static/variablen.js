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
const kurz = (text, n) => (text.length > n ? `${text.slice(0, n)}…` : text);

export function werteZeigen({ daten, nr, von, grenze, passt, name, waehlen }) {
  const leiste = $("#aufruf"), auswahl = $("#aufrufe"), a = daten.aufrufe[nr];
  leiste.hidden = false;
  auswahl.hidden = daten.aufrufe.length < 2;
  auswahl.replaceChildren(...daten.aufrufe.map((_, i) => el("option", { value: String(i) }, `Aufruf ${i + 1} von ${daten.aufrufe.length}`)));
  auswahl.onchange = () => waehlen(Number(auswahl.value));
  for (const w of document.querySelectorAll("#code .wert")) w.remove();
  for (const z of document.querySelectorAll("#code .nie")) z.classList.remove("nie");
  $("#variablen").hidden = !a;
  if (!a) {
    $("#aufruf-text").textContent = daten.gesperrt ? "Hier stehen Geheimnisse in Variablen, darum wird nichts aufgezeichnet."
      : daten.aufrufe.length ? "Bis zu diesem Schritt noch nicht aufgerufen." : "Bei dieser Nachricht nicht aufgerufen.";
    auswahl.value = "";
    return;
  }
  auswahl.value = String(nr);
  $("#aufruf-text").textContent = (passt ? "Werte bei diesem Schritt. Blasse sind von vorher." : `Werte von einem anderen Zeitpunkt (${name(a.start)}).`)
    + (a.gekuerzt ? " Sehr viele Durchläufe, darum fehlen Zwischenwerte." : "");

  const letzte = new Map();  // Variable -> neuester Wert, für die Liste unten
  for (const w of a.werte) {
    const v = bisher(w, grenze);
    if (!v) continue;
    // Bei gleichem Schritt gewinnt der spätere Eintrag.
    if (!letzte.has(w.name) || letzte.get(w.name).v.schritt <= v.schritt) letzte.set(w.name, { v, w });
    let zeile = $(`#code [data-zeile="${w.zeile}"]`);
    // Python zählt einen Decorator zur Funktion. Parameter gehören aber zur def-Zeile.
    while (zeile && /^\s*\d+\s+@/.test(zeile.textContent)) zeile = zeile.nextElementSibling;
    // Blass heißt: Der Wert stammt aus einem früheren Schritt.
    const art = (w.name === "Fehler" ? " fehler" : "") + (v.schritt < von ? " alt" : "");
    zeile?.append(el("button", {
      type: "button", className: `wert${art}`, title: "Ganzen Wert zeigen",
      onclick: () => aufklappen(w.name),
    }, w.name === "return" ? `gibt zurück: ${kurz(v.kurz, 60)}` : `${w.name} = ${kurz(v.kurz, 60)}`));
  }
  // Zeilen, die nie liefen, treten zurück. So sieht man den genommenen Weg.
  if (a.ende !== null && a.ende < grenze) {
    const zeilen = Object.keys(a.laeufe).map(Number), erste = Math.min(...zeilen);
    for (const z of document.querySelectorAll("#code .zeile")) {
      const n = Number(z.dataset.zeile);
      if (n >= erste && !a.laeufe[n] && /^\s*\d+\s+(if|elif|for|while|return|raise|continue|break|\w+(\.\w+|\[.*?\])*\s*(=|\+=|\())/.test(z.textContent)) z.classList.add("nie");
    }
  }
  $("#variablen").replaceChildren(el("h3", {}, "Variablen"), ...[...letzte].map(([n, { v, w }]) => {
    const frueher = w.verlauf.filter((x) => x.schritt < v.schritt);
    return el("details", { "data-name": n },
      el("summary", {}, el("b", {}, n === "return" ? "Rückgabe" : n), el("span", {}, typName(v.typ)), el("code", {}, v.kurz)),
      el("pre", {}, v.text),
      ...(frueher.length ? [el("p", {}, `Vorher in Zeile ${w.zeile}:`), ...frueher.map((x) => el("p", {}, `${name(x.schritt)}: `, el("code", {}, x.kurz)))] : []));
  }));
}

function aufklappen(variable) {
  const d = [...document.querySelectorAll("#variablen details")].find((x) => x.dataset.name === variable);
  d.open = true;
  d.scrollIntoView({ block: "nearest" });
  d.querySelector("summary").focus({ preventScroll: true });
}

const TYPEN = { str: "Text", int: "Ganzzahl", float: "Kommazahl", bool: "ja/nein", list: "Liste", tuple: "Tupel", set: "Menge", NoneType: "nichts", method: "Funktion", function: "Funktion" };
const typName = (t) => TYPEN[t] ?? t;
