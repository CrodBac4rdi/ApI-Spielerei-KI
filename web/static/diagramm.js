// Der Linienplan: zeichnet den Ablauf, folgt dem Agenten live und spielt Läufe ab.
import { $, dauer, el } from "./helfer.js";
import { hoverVerbinden, werteHolen, werteZeigen } from "./variablen.js";

const NS = "http://www.w3.org/2000/svg";
const MINDESTENS_MS = 420;   // so lange bleibt ein Schritt mindestens sichtbar
const ABSPIEL_MS = 1500;
const ruhig = matchMedia("(prefers-reduced-motion: reduce)");

let plan;
const stationen = new Map();  // id -> { daten, g, zusatz }
const gleise = new Map();     // "von>nach" -> { daten, schlitz }
const laeufe = [];            // ein Lauf = eine Nachricht mit allen Schritten
let lauf = -1, schritt = -1;
let live = true, takt = null, folgeTakt = null;
let gewaehlt = "eingabe", fest = false, quelle = null;
let aufrufNr = null;           // von dir gewählter Aufruf, null = der zum Schritt passende

const svg = (name, attribute, ...kinder) => {
  const e = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attribute)) e.setAttribute(k, v);
  e.append(...kinder);
  return e;
};

// ---------- Zeichnen ----------
// Macht aus den Ecken eines Wegs weiche Kurven. In ablauf.json stehen nur gerade
// Stücke (M, H, V, L), die lassen sich leichter von Hand schreiben.
function rund(d, radius = 20) {
  let x = 0, y = 0;
  const p = [...d.matchAll(/([MHVL])([\d.]+)(?: ([\d.]+))?/g)].map(([, art, a, b]) => {
    if (art === "H") x = +a; else if (art === "V") y = +a; else { x = +a; y = +b; }
    return [x, y];
  });
  const zu = ([ax, ay], [bx, by]) => {  // Punkt auf dem Weg von a nach b, höchstens bis zur Mitte
    const l = Math.hypot(bx - ax, by - ay), t = Math.min(radius, l / 2) / l;
    return `${ax + (bx - ax) * t} ${ay + (by - ay) * t}`;
  };
  return p.map((q, i) => (i === 0 ? `M${q[0]} ${q[1]}` : i === p.length - 1 ? `L${q[0]} ${q[1]}`
    : `L${zu(q, p[i - 1])} Q${q[0]} ${q[1]} ${zu(q, p[i + 1])}`)).join(" ");
}

export async function starten() {
  const antwort = await fetch("/api/ablauf");
  if (!antwort.ok) throw new Error(await antwort.text());
  plan = await antwort.json();
  const bild = $("#plan");

  // Das Gleisbett ist jedes Stück Gleis genau einmal. Darüber liegen die Wege, die
  // sich Stücke teilen dürfen: Sie sind unsichtbar, bis dort etwas fährt.
  for (const g of plan.gleisbett) bild.append(svg("path", { class: `gleis linie-${g.linie}`, d: rund(g.d) }));
  for (const g of plan.gleise) {
    const schlitz = svg("path", { class: "weg", d: rund(g.d) });
    bild.append(schlitz);
    gleise.set(`${g.von}>${g.nach}`, { daten: g, schlitz });
  }
  for (const s of plan.stationen) bild.append(stationZeichnen(s));
  bild.append(svg("circle", { id: "zug", r: 9, visibility: "hidden" }));

  toolsZeigen();
  dateienZeigen();
  bedienungVerbinden();
  hoverVerbinden();
  zeichnen();
}

function stationZeichnen(s) {
  const zusatz = svg("text", { class: "zusatz", x: s.x, y: s.label === "oben" ? s.y - 26 : s.y + 58 });
  const name = svg("text", { x: s.x, y: s.label === "oben" ? s.y - 44 : s.y + 40 }, s.name);
  const g = svg("g", { class: "halt", tabindex: 0, role: "button", "aria-label": `${s.name}: ${s.kurz}` },
    svg("circle", { class: "ring", cx: s.x, cy: s.y, r: 22 }),
    svg("circle", { class: "punkt", cx: s.x, cy: s.y, r: 14 }), name, zusatz);
  if (s.signal) {
    g.append(svg("g", { class: "signal" },
      svg("path", { d: `M${s.x + 42} ${s.y - 12} V${s.y - 40}`, class: "mast" }),
      svg("rect", { x: s.x + 31, y: s.y - 78, width: 22, height: 40, rx: 11, class: "kasten" }),
      svg("circle", { class: "lampe oben", cx: s.x + 42, cy: s.y - 68, r: 6 }),
      svg("circle", { class: "lampe unten", cx: s.x + 42, cy: s.y - 49, r: 6 }),
      svg("text", { x: s.x + 62, y: s.y - 52 })));
    g.querySelector(".signal text").style.textAnchor = "start";
  }
  const waehlen = () => { gewaehlt = s.id; fest = true; quelle = null; zeichnen(); };
  g.addEventListener("click", waehlen);
  g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); waehlen(); } });
  for (const an of ["mouseenter", "focus"]) g.addEventListener(an, () => hinweis(g, s.kurz));
  for (const aus of ["mouseleave", "blur"]) g.addEventListener(aus, () => { $("#hinweis").hidden = true; });
  stationen.set(s.id, { daten: s, g, zusatz });
  return g;
}

function hinweis(g, text) {
  const h = $("#hinweis"), pult = $("#pult").getBoundingClientRect();
  const punkt = g.querySelector(".punkt").getBoundingClientRect();
  h.textContent = text;
  h.hidden = false;
  const x = punkt.x + punkt.width / 2 - pult.x - h.offsetWidth / 2;
  h.style.left = `${Math.max(8, Math.min(x, pult.width - h.offsetWidth - 8))}px`;
  const oben = punkt.y - pult.y - h.offsetHeight - 14;
  h.style.top = `${oben > 4 ? oben : punkt.bottom - pult.y + 14}px`;
}

// ---------- Ereignisse in Schritte übersetzen ----------
export function ereignis(e) {
  if (!plan) return;
  if (e.art === "neu") {
    laeufe.length = 0; lauf = schritt = -1; live = true; fest = false; gewaehlt = "eingabe";
    anhalten(); laeufeZeigen(); zeichnen();
    return;
  }
  if (e.art === "eingabe") {
    laeufe.push({ nr: e.nr, text: e.text, schritte: [], ende: null, grund: null });
    if (live) { lauf = laeufe.length - 1; schritt = -1; fest = false; }
    laeufeZeigen();
  }
  const l = laeufe.at(-1);
  if (!l) return;
  const letzter = l.schritte.at(-1);
  if (e.art === "ende") l.ende = e.zeit;
  else if (e.art === "abschluss") l.grund = e.grund;
  else if (e.art === "anfrage_ende" && letzter) letzter.anfrageEnde = e;
  else if (["kompakt_ende", "kompakt_fehler"].includes(e.art) && letzter) letzter.kompakt = e;
  else if (e.art === "frage" && letzter) letzter.frage = e;
  else if (e.art === "frage_beantwortet" && letzter) letzter.erlaubt = e.erlaubt;
  else if (e.art === "tool_fehler" && e.typ === "Abgelehnt" && letzter) letzter.abgelehnt = e.text;
  else {
    let id = plan.ereignisse[e.art];
    if (e.art === "anfrage" && e.wahl === "none") id = "antwort";
    if (!id) return;
    const davor = l.schritte.findLast((s) => s.e.art === "anfrage");
    l.schritte.push({ id, e, bisher: e.art === "anfrage" ? davor?.e.nachrichten.length ?? 0 : 0 });
  }
  if (live) folgen();
  else if (lauf === laeufe.length - 1) schritteZeigen();
}

// Der Code ist viel schneller als das Auge. Darum rückt die Anzeige höchstens alle
// MINDESTENS_MS weiter und holt den Agenten ein, während das Modell arbeitet.
function folgen() {
  if (folgeTakt) { zeichnen(); return; }
  const l = laeufe[lauf];
  if (!l || schritt >= l.schritte.length - 1) { zeichnen(); return; }
  // Nach dem Neuladen kommen fertige Läufe auf einmal an, die spielen wir nicht nach.
  const alt = Date.now() / 1000 - l.schritte.at(-1).e.zeit > 3;
  schritt = alt ? l.schritte.length - 1 : schritt + 1;
  zeichnen(!alt);
  folgeTakt = setTimeout(() => { folgeTakt = null; if (live) folgen(); }, alt ? 0 : MINDESTENS_MS);
}

function dauerVon(l, i) {
  const naechste = l.schritte[i + 1]?.e.zeit ?? l.ende;
  return naechste ? (naechste - l.schritte[i].e.zeit) * 1000 : null;
}

// Mehrere Tools in einer Runde: Der Weg führt über das Modell hinweg zum Prüfen.
function weg(von, nach) {
  const direkt = gleise.get(`${von}>${nach}`);
  if (direkt) return [direkt];
  if (von === "verlauf" && nach === "pruefung") return [gleise.get("verlauf>modell"), gleise.get("modell>pruefung")];
  return [];
}

// ---------- Anzeigen ----------
function zeichnen(bewegt = false) {
  const l = laeufe[lauf], s = l?.schritte[schritt];
  if (s && !fest) { if (gewaehlt !== s.id) quelle = null; gewaehlt = s.id; }
  const strecke = s && schritt > 0 ? weg(l.schritte[schritt - 1].id, s.id) : [];
  for (const g of gleise.values()) g.schlitz.classList.toggle("an", strecke.includes(g));

  const wartet = Boolean(s?.frage && s.erlaubt === undefined && !l.ende && schritt === l.schritte.length - 1);
  for (const [id, st] of stationen) {
    st.g.classList.toggle("da", s?.id === id && !wartet);
    st.g.classList.toggle("rot", s?.id === id && wartet);
    st.g.classList.toggle("gewaehlt", gewaehlt === id);
    st.g.setAttribute("aria-pressed", String(gewaehlt === id));
    st.zusatz.textContent = s?.id === id ? zusatzText(s) : "";
  }
  const signal = $(".signal");
  const nein = s?.id === "freigabe" && (wartet || s.erlaubt === false);
  signal.classList.toggle("rot", nein);
  signal.classList.toggle("frei", s?.id === "freigabe" && !nein && (s.e.recht === "frei" || s.erlaubt === true));
  signal.querySelector("text").textContent = wartet ? "wartet auf dich" : s?.erlaubt === false && nein ? "abgelehnt" : "";

  if (bewegt && strecke.length) fahren(strecke);
  schritteZeigen();
  stationZeigen(s?.id === gewaehlt ? s : null);
  $("#live").setAttribute("aria-pressed", String(live && !fest));
  $("#zurueck").disabled = !l || schritt <= 0;
  $("#weiter").disabled = !l || schritt >= l.schritte.length - 1;
  $("#abspielen").disabled = !l?.ende;
  $("#abspielen").textContent = takt ? "Anhalten" : "Abspielen";
}

function zusatzText(s) {
  if (s.id === "kontext") return s.e.art === "gekuerzt" ? "kürzt" : "fasst zusammen";
  if (s.id === "modell") return `Runde ${s.e.runde}`;
  if (s.id === "verlauf") return s.e.art === "tool_fehler" ? "Fehler" : "ok";
  return s.e.name ?? "";
}

let fahrt = 0;
function fahren(strecke) {
  const zug = $("#zug"), meine = ++fahrt;
  if (ruhig.matches) return;
  const laengen = strecke.map((g) => g.schlitz.getTotalLength());
  const gesamt = laengen.reduce((a, b) => a + b, 0), start = performance.now();
  zug.setAttribute("visibility", "visible");
  const bild = (jetzt) => {
    if (meine !== fahrt) return;
    const teil = Math.min(1, (jetzt - start) / 360);
    let rest = teil * gesamt, i = 0;
    while (i < laengen.length - 1 && rest > laengen[i]) rest -= laengen[i++];
    const p = strecke[i].schlitz.getPointAtLength(rest);
    zug.setAttribute("cx", p.x); zug.setAttribute("cy", p.y);
    if (teil < 1) requestAnimationFrame(bild);
    else zug.setAttribute("visibility", "hidden");
  };
  requestAnimationFrame(bild);
}

function schritteZeigen() {
  const l = laeufe[lauf], liste = $("#schritte");
  liste.replaceChildren(...(l?.schritte ?? []).map((s, i) => {
    const ms = dauerVon(l, i);
    const zeit = s.id === "fertig" ? "" : ms === null ? (s.frage && s.erlaubt === undefined ? "wartet …" : "läuft …") : dauer(ms);
    const b = el("button", { type: "button", onclick: () => springen(i) }, stationen.get(s.id).daten.name, el("small", {}, zeit || " "));
    if (i === schritt) b.setAttribute("aria-current", "step");
    return el("li", {}, b);
  }));
  const da = liste.querySelector("[aria-current]");
  if (da) liste.scrollLeft = da.offsetLeft - liste.offsetLeft - liste.clientWidth / 2;
}

function laeufeZeigen() {
  const auswahl = $("#laeufe");
  auswahl.replaceChildren(...laeufe.map((l, i) => el("option", { value: String(i) }, l.text.length > 40 ? `${l.text.slice(0, 40)}…` : l.text)));
  auswahl.disabled = !laeufe.length;
  if (lauf >= 0) auswahl.value = String(lauf);
}

function stationZeigen(s) {
  const st = stationen.get(gewaehlt).daten;
  const wege = plan.gleise.filter((g) => g.von === st.id);
  $("#station").replaceChildren(
    el("h2", {}, st.name), el("p", {}, st.text), s ? laufDaten(s) : "",
    el("h3", {}, "Was hier im Code passiert"),
    el("ol", {}, ...st.schritte.map((t) => el("li", {}, t.text, refs(t.code)))),
    wege.length ? el("h3", {}, "Von hier geht es weiter zu") : "",
    el("ul", {}, ...wege.map((g) => el("li", {}, el("b", {}, stationen.get(g.nach).daten.name), `: ${g.wann}`))));
  codeZeigen(quelle ?? st.schritte[0].code[0]);
  if (!quelle && s) passendenCodeSuchen(st);
}

const zahl = (n) => n.toLocaleString("de-DE");

// Was in genau diesem Lauf an dieser Station passiert ist.
function laufDaten(s) {
  const e = s.e, kasten = el("section", { className: "lauf" }, el("h3", {}, "In diesem Lauf"));
  if (e.art === "anfrage") {
    const neu = e.nachrichten.length - s.bisher;
    kasten.append(el("p", {}, s.bisher
      ? `Das Modell bekommt ${e.nachrichten.length} Nachrichten, ${neu} mehr als bei der Anfrage davor.`
      : `Das Modell bekommt ${e.nachrichten.length} Nachrichten.`));
    const a = s.anfrageEnde;
    if (a && a.tokens_rein !== null) {
      kasten.append(el("p", {}, `${a.tokens_rein.toLocaleString("de-DE")} Tokens rein, ${a.tokens_raus.toLocaleString("de-DE")} raus, davon ${a.tokens_denken.toLocaleString("de-DE")} fürs Denken.`));
    }
    if (e.budget) kasten.append(el("p", {}, `Das Budget für den Verlauf ist damit etwa zu ${Math.round((a?.tokens_rein ?? e.belegt) / e.budget * 100)} % belegt.`));
    e.nachrichten.forEach((n, i) => {
      const inhalt = n.tool_calls ? n.tool_calls.map((t) => `${t.function.name}(${t.function.arguments})`).join("\n") : n.content;
      kasten.append(el("details", { className: s.bisher && i >= s.bisher ? "nachricht neu" : "nachricht" },
        el("summary", {}, el("b", {}, n.role), ` ${inhalt.replace(/\s+/g, " ").slice(0, 60)}`), el("pre", {}, inhalt)));
    });
  } else if (e.art === "gekuerzt") {
    kasten.append(el("p", {}, `${e.anzahl} alte Tool-Ergebnisse gekürzt: etwa ${zahl(e.vorher)} Tokens vorher, ${zahl(e.nachher)} danach.`));
  } else if (e.art === "kompakt_start") {
    const k = s.kompakt;
    kasten.append(el("p", {}, `${e.grund === "automatisch" ? "Das Budget war fast voll, darum fasst" : "Auf deinen Wunsch fasst"} das Modell ${e.anzahl} alte Nachrichten zusammen.`));
    if (k?.art === "kompakt_ende") kasten.append(el("p", {}, `Etwa ${zahl(k.vorher)} Tokens vorher, ${zahl(k.nachher)} danach. Das bleibt übrig:`), el("pre", {}, k.text));
    else if (k) kasten.append(el("p", {}, k.text));
  } else if (e.art === "eingabe") kasten.append(el("pre", {}, e.text));
  else if (e.art === "tool_gewaehlt") kasten.append(el("p", {}, `Das Modell möchte ${e.name} mit diesen Angaben:`), el("pre", {}, e.argumente || "{}"));
  else if (e.art === "freigabe") {
    const ausgang = e.recht === "frei" ? "ist frei und läuft ohne Rückfrage." : s.erlaubt === true ? "hast du erlaubt."
      : s.erlaubt === false ? "hast du abgelehnt." : s.frage ? "braucht dein Ja. Die Knöpfe sind im Chat." : "braucht dein Ja.";
    kasten.append(el("p", {}, `${e.name} ${ausgang}`), s.frage ? el("pre", {}, s.frage.vorschau) : "");
  } else if (e.art === "tool_start") {
    const ref = plan.tools.find((t) => t.name === e.name)?.ref;
    kasten.append(el("p", {}, `Aufgerufen wird ${e.name}:`), ref ? refs([ref]) : "", el("pre", {}, JSON.stringify(e.args, null, 2)));
    if (ref && !quelle) quelle = ref;
  } else kasten.append(el("pre", {}, e.text ?? "Von dir gestoppt."));
  return kasten;
}

// ---------- Code ----------
// Zeigt von allein die erste Funktion der Station, die in diesem Schritt wirklich lief.
async function passendenCodeSuchen(st) {
  const l = laeufe[lauf], i = schritt;
  for (const ref of st.schritte.flatMap((t) => t.code)) {
    if (plan.code[ref].art !== "funktion") continue;
    const { aufrufe } = await werteHolen(l, ref);
    // Inzwischen kann ein anderer Schritt gewählt sein, dann gilt der.
    if (laeufe[lauf] !== l || schritt !== i || gewaehlt !== st.id || quelle) return;
    if (aufrufe.some((a) => imSchritt(a, ...grenzen(l, i)))) { codeZeigen(ref); return; }
  }
}

// Ein Schritt reicht von seinem Ereignis bis zu dem des nächsten Schritts.
function grenzen(l, i) { return [l.schritte[i].e.nr, l.schritte[i + 1]?.e.nr ?? Infinity]; }
const imSchritt = (a, von, bis) => a.start < bis && (a.ende === null || a.ende >= von);

function schrittName(l, nr) {
  const i = l.schritte.findLastIndex((s) => s.e.nr <= nr);
  return i < 0 ? "am Anfang" : `Schritt ${i + 1}, ${stationen.get(l.schritte[i].id).daten.name}`;
}

async function werteEinblenden(ref) {
  const l = laeufe[lauf], i = schritt, b = plan.code[ref];
  if (!l || !l.schritte[i] || b.art !== "funktion") return;
  const daten = await werteHolen(l, ref);
  if (laeufe[lauf] !== l || schritt !== i || $("#code").dataset.ref !== ref) return;
  const [von, bis] = grenzen(l, i);
  let nr = aufrufNr;
  if (nr === null || !daten.aufrufe[nr]) {
    nr = daten.aufrufe.findLastIndex((a) => imSchritt(a, von, bis));
    if (nr < 0) nr = daten.aufrufe.findLastIndex((a) => a.start < bis);
  }
  werteZeigen({
    daten, nr, von: aufrufNr === null ? von : 0, grenze: aufrufNr === null ? bis : Infinity, passt: nr >= 0 && imSchritt(daten.aufrufe[nr], von, bis),
    name: (n) => schrittName(l, n), waehlen: (n) => { aufrufNr = n; werteEinblenden(ref); },
  });
}

function refs(liste) {
  return el("div", { className: "refs" }, ...liste.map((ref) => refKnopf(ref)));
}

function refKnopf(ref, offen = false) {
  const b = plan.code[ref];
  return el("button", {
    type: "button", className: offen ? "ref offen" : "ref", title: b.doku, "data-ref": ref,
    onclick: () => { quelle = ref; fest = true; aufrufNr = null; $("#live").setAttribute("aria-pressed", "false"); codeZeigen(ref); $("#quelltext").scrollIntoView({ block: "nearest" }); },
  }, b.name.split(".").at(-1));
}

const WOERTER = "False|None|True|and|as|async|await|break|class|continue|def|del|elif|else|except|finally|for|from|global|if|import|in|is|lambda|not|or|pass|raise|return|try|while|with|yield";
const MUSTER = new RegExp(`("""[\\s\\S]*?"""|"(?:\\\\.|[^"\\\\\\n])*"|'(?:\\\\.|[^'\\\\\\n])*')|(#[^\\n]*)|\\b(${WOERTER})\\b`, "g");

function codeZeigen(ref) {
  const b = plan.code[ref], pre = $("#code");
  // Beim Weiterschalten in derselben Funktion soll die Stelle nicht wegspringen.
  const gleich = pre.dataset.ref === ref, stelle = pre.scrollTop;
  pre.dataset.ref = ref;
  if (!gleich) aufrufNr = null;
  $("#aufruf").hidden = $("#variablen").hidden = true;
  $("#quelltext figcaption").replaceChildren(el("b", {}, b.name), el("span", {}, b.art === "prompt" ? b.datei : `${b.datei}, Zeile ${b.zeile}`));
  // Für jedes Zeichen merken, welche Farbe und welche Variable dazugehört. Danach
  // werden gleiche Nachbarn zu einem Stück zusammengefasst.
  const zeilen = b.code.split("\n");
  const farbe = zeilen.map((z) => Array(z.length).fill("")), name = zeilen.map((z) => Array(z.length).fill(""));
  if (b.art !== "prompt") {
    for (const t of b.code.matchAll(MUSTER)) {
      const vorher = b.code.slice(0, t.index).split("\n");
      let z = vorher.length - 1, s = vorher.at(-1).length;
      for (const zeichen of t[0]) {
        if (zeichen === "\n") { z++; s = 0; continue; }
        for (let i = 0; i < zeichen.length; i++) farbe[z][s++] = t[1] ? "s" : t[2] ? "k" : "w";
      }
    }
  }
  for (const [zeile, von, bis, n] of b.namen) name[zeile - b.zeile].fill(n, von, bis);
  const breite = String(b.zeile + zeilen.length).length;
  pre.style.whiteSpace = b.art === "prompt" ? "pre-wrap" : "pre";
  pre.replaceChildren(...zeilen.flatMap((text, z) => {
    const nr = b.zeile + z;
    const e = el("span", { className: "zeile", "data-zeile": nr }, el("span", { className: "nr" }, `${String(nr).padStart(breite)}  `));
    for (let i = 0; i < text.length;) {
      const f = farbe[z][i], n = name[z][i], ab = i;
      while (i < text.length && farbe[z][i] === f && name[z][i] === n) i++;
      const stueck = text.slice(ab, i);
      e.append(n ? el("span", { className: "v", "data-name": n }, stueck) : f ? el("span", { className: f }, stueck) : stueck);
    }
    return z ? ["\n", e] : [e];
  }));
  pre.scrollTop = gleich ? stelle : 0;
  werteEinblenden(ref).catch(() => { /* ohne Werte bleibt der Code lesbar */ });
  for (const k of document.querySelectorAll(".ref")) k.setAttribute("aria-pressed", String(k.dataset.ref === ref));
}

// ---------- Listen unten ----------
function toolsZeigen() {
  $("#tools tbody").replaceChildren(...plan.tools.map((t) => el("tr", {},
    el("td", {}, refKnopf(t.ref)), el("td", {}, t.text),
    el("td", { className: t.recht === "frei" ? "" : "fragt" }, t.recht === "frei" ? "frei" : t.recht === "fragen" ? "fragt dich" : "verboten"))));
}

function dateienZeigen() {
  const n = plan.ohne_station.length;
  $("#offen").textContent = n
    ? `${n} ${n === 1 ? "Funktion hat" : "Funktionen haben"} im Diagramm noch keine Erklärung, sie ${n === 1 ? "ist" : "sind"} rot gestrichelt.`
    : "Direkt aus dem Projekt gelesen. Jede Funktion ist im Diagramm erklärt.";
  $("#dateiliste").replaceChildren(...plan.dateien.map((d) => el("section", {}, el("h3", {}, d.name), el("p", {}, d.doku),
    el("div", { className: "refs" }, ...d.refs.map((r) => refKnopf(r, plan.ohne_station.includes(r)))))));
}

// ---------- Bedienung ----------
function anhalten() { clearInterval(takt); takt = null; }

function springen(i) {
  anhalten();
  live = false; fest = false; quelle = null; aufrufNr = null;
  const vor = i === schritt + 1;
  schritt = i;
  zeichnen(vor);
}

function bedienungVerbinden() {
  $("#zurueck").addEventListener("click", () => springen(schritt - 1));
  $("#weiter").addEventListener("click", () => springen(schritt + 1));
  $("#abspielen").addEventListener("click", () => {
    if (takt) { anhalten(); zeichnen(); return; }
    const l = laeufe[lauf];
    live = false; fest = false; quelle = null;
    if (schritt >= l.schritte.length - 1) schritt = -1;
    const vor = () => {
      quelle = null;
      schritt += 1;
      if (schritt >= l.schritte.length - 1) anhalten();
      zeichnen(true);
    };
    takt = setInterval(vor, ABSPIEL_MS);
    vor();
  });
  $("#laeufe").addEventListener("change", (e) => {
    lauf = Number(e.target.value);
    springen(0);
  });
  $("#live").addEventListener("click", () => {
    anhalten();
    live = true; fest = false; quelle = null;
    lauf = laeufe.length - 1;
    schritt = (laeufe[lauf]?.schritte.length ?? 0) - 1;
    laeufeZeigen();
    zeichnen();
  });
  laeufeZeigen();
}
