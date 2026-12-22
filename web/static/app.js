// Verbindung zum Server, Tabs und Chat. Das Diagramm steckt in diagramm.js.
import { $, el, schicken } from "./helfer.js";
import * as diagramm from "./diagramm.js";

const BEISPIELE = [
  "Wie spät ist es?",
  "Welche Dateien habe ich?",
  "Schreib eine Einkaufsliste mit Milch und Brot in einkauf.md",
  "Welche Python-Version ist installiert?",
];
let laeuft = false;
let runde = {};          // Elemente der laufenden Antwort: denken, antwort, tools
let offeneFrage = null;

// ---------- Tabs ----------
function tabZeigen() {
  const tab = location.hash === "#visualisierung" ? "visualisierung" : "chat";
  document.body.dataset.tab = tab;
  for (const name of ["chat", "visualisierung"]) {
    if (name === tab) $(`#tab-${name}`).setAttribute("aria-current", "page");
    else $(`#tab-${name}`).removeAttribute("aria-current");
  }
  nachUnten(true);
}
for (const name of ["chat", "visualisierung"]) {
  $(`#tab-${name}`).addEventListener("click", (e) => {
    e.preventDefault();  // sonst springt der Browser zusätzlich zum Abschnitt
    history.pushState(null, "", `#${name}`);
    tabZeigen();
  });
}
addEventListener("popstate", tabZeigen);
$("#einklappen").addEventListener("click", (e) => {
  const zu = document.body.classList.toggle("ohne-chat");
  e.target.textContent = zu ? "Chat zeigen" : "Chat einklappen";
  e.target.setAttribute("aria-expanded", String(!zu));
});

// ---------- Anzeige ----------
function status(art, text) {
  $("#status").dataset.art = art;
  $("#status").textContent = text;
  document.title = art === "wartet" ? "Wartet auf dich" : "Agent";
}

// Nur mitscrollen, wenn du unten bist. Wer oben liest, soll dort bleiben.
function nachUnten(immer = false) {
  const v = $("#verlauf");
  if (immer || v.scrollHeight - v.scrollTop - v.clientHeight < 160) v.scrollTop = v.scrollHeight;
}

function anhaengen(e) {
  $("#verlauf").append(e);
  return e;
}

function arbeitet(an) {
  laeuft = an;
  $("#senden").hidden = an;
  $("#stopp").hidden = !an;
  $("#stopp").disabled = false;
  $("#neu").disabled = $("#kompakt").disabled = an;
}

function vorschauBauen(text) {
  const pre = el("pre", { tabIndex: 0 });
  const istDiff = text.includes("\n--- vorher\n") || text.includes("\n+++ nachher\n");
  for (const zeile of text.split("\n")) {
    const kopf = zeile === "--- vorher" || zeile === "+++ nachher";
    const art = !istDiff || kopf ? "" : zeile.startsWith("+") ? "plus" : zeile.startsWith("-") ? "minus" : "";
    pre.append(el("span", { className: art }, zeile), "\n");
  }
  return pre;
}

function frageZeigen(e) {
  const istBefehl = e.vorschau.startsWith("BEFEHL");
  const antworten = async (erlaubt) => {
    for (const b of karte.querySelectorAll("button")) b.disabled = true;
    try {
      await schicken("/api/freigabe", { frage: e.frage, erlaubt });
    } catch (fehler) {
      for (const b of karte.querySelectorAll("button")) b.disabled = false;
      melden(fehler.message);
    }
  };
  const karte = el("section", { className: "frage" },
    el("h3", {}, istBefehl ? "Diesen Befehl ausführen?" : "Diese Änderung speichern?"),
    vorschauBauen(e.vorschau),
    el("div", {},
      el("button", { type: "button", className: "ja", onclick: () => antworten(true) }, istBefehl ? "Ausführen" : "Speichern"),
      el("button", { type: "button", onclick: () => antworten(false) }, "Ablehnen")));
  offeneFrage = anhaengen(karte);
  nachUnten(true);
}

function frageSchliessen() {
  offeneFrage?.remove();
  offeneFrage = null;
}

function toolStand(id, stand, text, ergebnis) {
  const t = runde.tools?.get(id);
  if (!t) return;
  t.dataset.stand = stand;
  t.querySelector(".stand").textContent = text;
  if (ergebnis !== undefined) t.append(el("pre", {}, ergebnis));
}

// Wie voll der Verlauf ist. Ab der Hälfte wird gekürzt, ab drei Vierteln zusammengefasst.
function fuellstand(belegt, budget) {
  const anteil = Math.min(100, Math.round((belegt / budget) * 100));
  $("#kontext-text").textContent = belegt ? `Verlauf ${anteil} % voll` : "Verlauf leer";
  $("#kontext").title = belegt ? `Etwa ${belegt.toLocaleString("de-DE")} von ${budget.toLocaleString("de-DE")} Tokens` : "";
  $("#fuellung").style.width = `${anteil}%`;
  $("#balken").dataset.stand = anteil >= 75 ? "voll" : anteil >= 50 ? "halb" : "";
}

const VERWORFEN = " Deine Nachricht wurde aus dem Verlauf genommen.";

// Zu jedem Ereignis des Agenten eine Funktion. Neue, unbekannte Ereignisse stören nicht.
const ZEIGEN = {
  neu() {
    for (const kind of [...$("#verlauf").children]) if (kind.id !== "leer") kind.remove();
    $("#leer").hidden = false;
    offeneFrage = null;
    fuellstand(0, 1);
  },
  eingabe(e) {
    $("#leer").hidden = true;
    runde = { tools: new Map() };
    anhaengen(el("div", { className: "du" }, e.text));
    arbeitet(true);
    status("arbeitet", "Arbeitet …");
    nachUnten(true);
  },
  anfrage(e) {
    runde.nr = e.runde;
    fuellstand(e.belegt, e.budget);
    status("arbeitet", e.wahl === "none" ? "Formuliert die Antwort …" : `Wählt ein Tool, Runde ${e.runde} …`);
  },
  gekuerzt(e) {
    anhaengen(el("p", { className: "notiz" }, `Platz geschaffen: ${e.anzahl} alte Tool-Ergebnisse gekürzt.`));
  },
  kompakt_start() { status("arbeitet", "Fasst den Verlauf zusammen …"); },
  kompakt_ende(e) {
    anhaengen(el("details", { className: "tool" },
      el("summary", {}, el("b", {}, "Verlauf zusammengefasst"), " ",
        el("span", { className: "stand" }, `${e.anzahl} Nachrichten, etwa ${(e.vorher - e.nachher).toLocaleString("de-DE")} Tokens gespart`)),
      el("pre", {}, e.text)));
  },
  kompakt_fehler(e) { anhaengen(el("p", { className: "notiz" }, `Nicht zusammengefasst. ${e.text}`)); },
  denken(e) {
    if (e.erster) {
      runde.denken = el("p");
      anhaengen(el("details", { className: "denken" }, el("summary", {}, `Gedanken in Runde ${runde.nr}`), runde.denken));
    }
    runde.denken.append(e.text);
  },
  tool_gewaehlt(e) {
    const t = el("details", { className: "tool" },
      el("summary", {}, el("b", {}, e.name), " ", el("span", { className: "stand" }, "wird geprüft")),
      el("pre", {}, e.argumente || "{}"));
    runde.tools.set(e.id, anhaengen(t));
    runde.aktuell = e.id;
  },
  frage(e) {
    toolStand(runde.aktuell, "wartet", "wartet auf dich");
    frageZeigen(e);
    status("wartet", "Wartet auf dich");
  },
  frage_beantwortet() {
    frageSchliessen();
    status("arbeitet", "Arbeitet …");
  },
  tool_start(e) {
    toolStand(e.id, "laeuft", "läuft …");
    status("arbeitet", `${e.name} läuft …`);
  },
  tool_ende(e) { toolStand(e.id, "ok", "erledigt", e.text); },
  tool_fehler(e) {
    const nein = e.typ === "Abgelehnt";
    toolStand(e.id, nein ? "abgelehnt" : "fehler", nein ? "von dir abgelehnt" : "fehlgeschlagen", e.text);
  },
  text(e) {
    if (e.erster) runde.antwort = anhaengen(el("div", { className: "antwort" }));
    runde.antwort.append(e.text);
  },
  abgebrochen(e) {
    anhaengen(el("p", { className: "notiz" }, "Gestoppt." + (e.verworfen ? VERWORFEN : " Was schon erledigt war, bleibt bestehen.")));
  },
  fehler(e) {
    anhaengen(el("p", { className: "notiz fehler" }, `Fehler: ${e.text}.` + (e.verworfen ? VERWORFEN : "")));
  },
  ende(e) {
    frageSchliessen();
    for (const t of runde.tools?.values() ?? []) {
      if (!["ok", "fehler", "abgelehnt"].includes(t.dataset.stand)) t.querySelector(".stand").textContent = "gestoppt";
    }
    const z = (n) => n.toLocaleString("de-DE");
    $("#tokens").textContent = `${z(e.summe_rein)} Tokens rein, ${z(e.summe_raus)} raus`;
    fuellstand(e.belegt, e.budget);
    arbeitet(false);
    status("bereit", "Bereit");
  },
};

// ---------- Eingabe ----------
function melden(text) { $("#meldung").textContent = text; }

function hoehe() {
  const t = $("#text");
  t.style.height = "0";  // erst klein machen, sonst wird das Feld nie wieder niedriger
  t.style.height = t.value ? `${t.scrollHeight + 4}px` : "";
}

async function senden(text) {
  melden("");
  if (laeuft || !text.trim()) return;
  if (text.trim().startsWith("/") && text.trim() !== "/kompakt") {
    melden("Im Browser gibt es nur den Befehl /kompakt. Hier findest du alles oben in der Leiste.");
    return;
  }
  try {
    await schicken("/api/nachricht", { text });
    $("#text").value = "";
    hoehe();
  } catch (fehler) {
    melden(fehler.message);
  }
}

$("#eingabe").addEventListener("submit", (e) => { e.preventDefault(); senden($("#text").value); });
$("#text").addEventListener("input", hoehe);
$("#text").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); senden(e.target.value); }
});
$("#stopp").addEventListener("click", () => {
  $("#stopp").disabled = true;
  status("arbeitet", "Stoppt …");
  schicken("/api/stopp").catch((f) => melden(f.message));
});
$("#kompakt").addEventListener("click", () => schicken("/api/nachricht", { text: "/kompakt" }).catch((f) => melden(f.message)));
$("#neu").addEventListener("click", () => schicken("/api/neu").catch((f) => melden(f.message)));
$("#denken").addEventListener("change", (e) => schicken("/api/denken", { an: e.target.checked }).catch((f) => melden(f.message)));
for (const text of BEISPIELE) {
  $("#beispiele").append(el("li", {}, el("button", { type: "button", onclick: () => senden(text) }, text)));
}

// ---------- Start ----------
tabZeigen();
await diagramm.starten().catch((f) => melden(`Das Diagramm lädt nicht: ${f.message}`));

const quelle = new EventSource("/api/ereignisse");
quelle.addEventListener("stand", (e) => {
  $("#denken").checked = JSON.parse(e.data).denken;
  if (!laeuft) status("bereit", "Bereit");
});
quelle.onmessage = (nachricht) => {
  const e = JSON.parse(nachricht.data);
  const unten = $("#verlauf");
  const mit = unten.scrollHeight - unten.scrollTop - unten.clientHeight < 160;
  ZEIGEN[e.art]?.(e);
  if (mit) nachUnten(true);
  diagramm.ereignis(e);
};
quelle.onerror = () => status("weg", quelle.readyState === EventSource.CLOSED
  ? "Getrennt. Starte web_start.py neu und nimm den neuen Link." : "Verbindung weg, versuche es erneut …");
