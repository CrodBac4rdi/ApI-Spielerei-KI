// Kleine Helfer für alle Teile der Seite.

export const $ = (auswahl) => document.querySelector(auswahl);

// Baut ein Element. Text wird immer als Text eingesetzt, nie als HTML. Was Modell,
// Dateien oder Befehle liefern, kann die Seite dadurch nicht verändern.
export function el(name, eigenschaften = {}, ...kinder) {
  const e = document.createElement(name);
  for (const [k, v] of Object.entries(eigenschaften)) {
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k in e) e[k] = v;
    else e.setAttribute(k, v);
  }
  e.append(...kinder.filter((k) => k !== null && k !== undefined));
  return e;
}

export async function schicken(pfad, daten = {}) {
  const antwort = await fetch(pfad, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(daten),
  });
  if (!antwort.ok) {
    const text = await antwort.text();
    let detail = text;
    try { detail = JSON.parse(text).detail; } catch { /* kein JSON, dann der Text selbst */ }
    throw new Error(typeof detail === "string" ? detail : "Das hat der Server nicht angenommen.");
  }
}

export function dauer(ms) {
  if (ms < 1) return "unter 1 ms";
  if (ms < 1000) return `${Math.round(ms)} ms`;
  return `${(ms / 1000).toLocaleString("de-DE", { maximumFractionDigits: 1 })} s`;
}
