/* Basler Akten zur Burgunderbeute — readings viewer. No build step, no framework.
   Derived from the Thun Missives viewer (DHBern/thun-missiven-data). The unit is the
   document (data/documents.json), each with its photographs, the machine readings and,
   where one exists, a heading and summary drafted by a language model. */
(() => {
  "use strict";
  const app = document.getElementById("app");
  const state = { index: null, readers: null, docs: new Map(), filter: "", osd: null };
  const store = {
    get(k, d) { try { const v = localStorage.getItem("sbb:" + k); return v === null ? d : JSON.parse(v); } catch { return d; } },
    set(k, v) { try { localStorage.setItem("sbb:" + k, JSON.stringify(v)); } catch { /* private mode */ } },
  };
  state.reader = store.get("reader", "");
  state.mode = store.get("mode", "plain");

  const urlLang = new URLSearchParams(location.search).get("lang");
  let LANG = ["de", "en"].includes(urlLang) ? urlLang
    : store.get("lang", (navigator.language || "de").toLowerCase().startsWith("de") ? "de" : "en");
  const T = (en, de) => (LANG === "de" ? de : en);
  const P = (n, en1, enN, de1, deN) => (n === 1 ? T(en1, de1) : T(enN, deN));
  const loc = (r, k) => r[k + "_" + LANG] || r[k] || "";   // data holds k plus k_de and/or k_en
  const num = (n) => Number(n).toLocaleString(LANG === "de" ? "de-CH" : "en-GB");
  function applyLang() {
    document.documentElement.lang = LANG;
    document.title = T("Basel and the Burgundian Booty", "Basel und die Burgunderbeute");
    const nav = { docs: T("Documents", "Dokumente"), search: T("Search", "Suche"), loot: T("Workbench", "Werkbank"), places: T("Map", "Karte"), names: T("Names", "Namen"), readers: T("Readers", "Leser"), about: T("About", "Über") };
    document.querySelectorAll("[data-nav]").forEach((a) => { a.textContent = nav[a.dataset.nav]; });
    document.querySelector(".brand").innerHTML = `${T("Basel and the Burgundian Booty", "Basel und die Burgunderbeute")} <span>· ${T("readings", "Lesungen")}</span>`;
    document.querySelectorAll("[data-lang]").forEach((b) => {
      b.classList.toggle("on", b.dataset.lang === LANG);
      b.setAttribute("aria-pressed", String(b.dataset.lang === LANG));
    });
  }
  function setLang(l) {
    LANG = l; store.set("lang", l);
    const u = new URL(location.href); u.searchParams.set("lang", l); history.replaceState(null, "", u);
    applyLang(); destroyOsd(); route();
  }
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const pct = (x) => (x == null ? "–" : (x * 100).toFixed(1).replace(".", LANG === "de" ? "," : ".") + " %");
  const json = (p) => fetch(p).then((r) => { if (!r.ok) throw new Error(p + ": " + r.status); return r.json(); });
  const readerLabel = (id) => { const r = (state.readers || []).find((x) => x.id === id); return r ? loc(r, "label") : (id || ""); };
  const docHref = (id, n = 1) => `#/doc/${encodeURIComponent(id)}/${n}`;
  const holdingOf = (d) => state.index.holdings.find((h) => h.id === d.holding);
  const titleOf = (d) => loc(d, "title");
  const KIND = { original: ["original", "Original"], abschrift: ["20th-century transcription", "Abschrift 20. Jh."], umschlag: ["cover and insert", "Umschlag und Einlage"] };
  const kindLabel = (k) => (KIND[k] ? T(...KIND[k]) : k);
  const CREDIT = () => T("Staatsarchiv Basel-Stadt · photographs from the reading room", "Staatsarchiv Basel-Stadt · Aufnahmen aus dem Lesesaal");

  async function boot() {
    [state.index, state.readers] = await Promise.all([json("data/index.json"), json("data/readers.json")]);
    state.pos = new Map(state.index.docs.map((l, i) => [l.id, i]));
    if (!state.readers.some((r) => r.id === state.reader)) state.reader = state.readers.length ? state.readers[0].id : "";
    window.addEventListener("hashchange", route);
    document.querySelectorAll("[data-lang]").forEach((b) => b.addEventListener("click", () => setLang(b.dataset.lang)));
    document.addEventListener("keydown", pageKeys);
    applyLang(); route();
  }
  function setNav(which) { document.querySelectorAll("[data-nav]").forEach((a) => a.classList.toggle("on", a.dataset.nav === which)); }
  function route() {
    const [path, qs] = location.hash.replace(/^#\/?/, "").split("?");
    const parts = path.split("/").map(decodeURIComponent);
    const view = parts[0] === "doc" ? "doc/" + parts[1] : path;
    if (state.lastView !== undefined && state.lastView !== view) window.scrollTo(0, 0);
    state.lastView = view;
    destroyMap(); hideTip();
    if (parts[0] !== "doc") { destroyOsd(); cur = null; }
    if (parts[0] === "search") return showSearch(new URLSearchParams(qs || ""));
    if (parts[0] === "doc" && parts[1]) return showDoc(parts[1], +(parts[2] || 1), parts[3]);
    if (parts[0] === "loot" && window.LOOT) return window.LOOT.show(parts[1] || "", new URLSearchParams(qs || ""));
    if (parts[0] === "places") return showRegister("place", new URLSearchParams(qs || ""));
    if (parts[0] === "names") return showRegister(new URLSearchParams(qs || "").get("k") === "org" ? "org" : "person", new URLSearchParams(qs || ""));
    if (parts[0] === "entry" && parts[1]) return showEntry(parts[1]);
    if (parts[0] === "readers") return showReaders();
    if (parts[0] === "links") return showLinks();
    if (parts[0] === "about") return showAbout();
    return showList();
  }

  /* ---------- documents ---------- */
  const draftMark = () => `<span class="badge auto" title="${T("Drafted by a language model from an uncorrected machine reading", "Von einem Sprachmodell aus einer unkorrigierten maschinellen Lesung entworfen")}">${T("machine draft", "Maschinenentwurf")}</span>`;
  function docRow(d, extra = "", href = docHref(d.id)) {
    return `<div class="row lrow">
      <span class="th"><img src="thumbs/${esc(d.thumb)}.jpg" alt="" loading="lazy" width="54" height="72"></span>
      <span class="num">${esc(loc(d, "date"))}</span>
      <span class="body"><a class="who" href="${href}">${esc(titleOf(d))}</a>
        <span class="small muted">${esc(kindLabel(d.kind))} · ${num(d.n)} ${P(d.n, "photograph", "photographs", "Aufnahme", "Aufnahmen")}</span>
        ${d.h ? `<span class="reg" lang="de">${esc(d.h)}</span>` : ""}${extra}</span>
    </div>`;
  }
  function showList() {
    setNav("docs");
    const docs = state.index.docs, hs = state.index.holdings;
    app.innerHTML = `
      <section class="intro">
        <h1>${T("Basel and the Burgundian booty", "Basel und die Burgunderbeute")}</h1>
        <p>${T(`Files of the Staatsarchiv Basel-Stadt on the Burgundian Wars and what Basel took from them: accounts and pay rolls of the campaigns of 1475 to 1477, the inquiries into booty carried off at Grandson and in Lorraine, and the sale of jewels to the Fugger from 1504. ${num(docs.length)} documents on ${num(state.index.pages)} photographs, read by machines.`,
          `Akten des Staatsarchivs Basel-Stadt zu den Burgunderkriegen und zu dem, was Basel aus ihnen mitnahm: Rechnungen und Rödel der Züge von 1475 bis 1477, die Verhöre über unterschlagene Beute von Grandson und aus Lothringen und der Verkauf der Kleinodien an die Fugger ab 1504. ${num(docs.length)} Dokumente auf ${num(state.index.pages)} Aufnahmen, von Maschinen gelesen.`)}</p>
        <p class="small muted">${T("This is no edition: the readings are uncorrected. Headings and summaries were drafted by a language model and checked by nobody.",
          "Das ist keine Edition: Die Lesungen sind unkorrigiert. Überschriften und Regesten hat ein Sprachmodell entworfen, niemand hat sie geprüft.")}</p>
      </section>
      <div class="filters">
        <input id="q" type="search" placeholder="${T("Filter documents…", "Dokumente filtern…")}" value="${esc(state.filter)}" aria-label="${T("Filter documents", "Dokumente filtern")}">
        <span id="count" class="muted small"></span>
        <a class="small" href="#/search">${T("Search the text →", "Im Text suchen →")}</a>
        <a class="small" href="#/links">${T("Links to the editions →", "Querbezüge zu Abschieden und Rechtsquellen →")}</a>
      </div><div id="list"></div>`;
    const q = document.getElementById("q");
    const draw = () => {
      state.filter = q.value;
      const words = q.value.toLowerCase().split(/\s+/).filter(Boolean);
      const rows = docs.filter((d) => { const hay = [d.id, d.title, d.title_en, d.date, d.h, d.r, kindLabel(d.kind)].join(" ").toLowerCase(); return words.every((w) => hay.includes(w)); });
      document.getElementById("count").textContent = `${num(rows.length)} ${P(rows.length, "document", "documents", "Dokument", "Dokumente")}`;
      document.getElementById("list").innerHTML = hs.map((h) => {
        const ls = rows.filter((d) => d.holding === h.id);
        return ls.length ? `<h2 class="shelf">${esc(h.shelf)} <span class="muted small">${esc(loc(h, "title"))}</span></h2><p class="small muted hnote">${esc(loc(h, "note"))}</p><div class="list">${ls.map((d) => docRow(d)).join("")}</div>` : "";
      }).join("") || `<p class="empty">${T("No document matches.", "Kein Dokument passt.")}</p>`;
    };
    q.addEventListener("input", draw); draw();
  }

  /* ---------- search ---------- */
  const texts = new Map();
  function searchTexts(r) { if (!texts.has(r)) texts.set(r, json(`data/search/${encodeURIComponent(r)}.json`)); return texts.get(r); }

  /* Normalise for matching, keeping for every output character the position it
     came from (for highlighting). Tolerant: the old spelling's variants count as
     one: u/v/w, i/y/j, ſ/s, doubled letters, ů = uo = u, ä = ae = a, and a word
     broken at the line end. */
  function normText(str, tol) {
    let out = "", map = [], last = " ";
    for (let i = 0; i < str.length; i++) {
      const c = str[i];
      if (tol && (c === "-" || c === "¬" || c === "=") && /^[ \t]*\n/.test(str.slice(i + 1, i + 4))) {
        while (i + 1 < str.length && str[i + 1] !== "\n") i++;
        i++; // the line break: the word continues on the next line
        continue;
      }
      let d = c.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace("ß", "ss").replace("ſ", "s");
      if (tol) d = d.replace(/[vw]/g, "u").replace(/[yj]/g, "i");
      for (let ch of d) {
        if (!/[a-z0-9]/.test(ch)) ch = " ";
        if (ch === " " && last === " ") continue;
        if (tol && ch !== " " && ch === last) continue;
        if (tol && ((ch === "e" && /[aou]/.test(last)) || (ch === "o" && last === "u"))) continue;
        out += ch; map.push(i); last = ch;
      }
    }
    return { s: out, map };
  }

  function parseQuery(q, tol) {
    const terms = [];
    q.replace(/"([^"]+)"|(\S+)/g, (_, ph, w) => { const t = normText(ph || w, tol).s.trim(); if (t) terms.push(t); });
    return terms;
  }

  function snippet(text, terms, tol) {
    const { s: t, map } = normText(text, tol);
    const spans = [];
    for (const x of terms) { let i = t.indexOf(x); while (i >= 0 && spans.length < 40) { spans.push([map[i], map[i + x.length - 1] + 1]); i = t.indexOf(x, i + x.length); } }
    spans.sort((a, b) => a[0] - b[0]);
    if (!spans.length) return "";
    const a = Math.max(0, spans[0][0] - 70), b = Math.min(text.length, spans[0][1] + 110);
    let out = "", at = a;
    for (const [x, y] of spans) { if (x < at || y > b) continue; out += esc(text.slice(at, x)) + `<mark>${esc(text.slice(x, y))}</mark>`; at = y; }
    out += esc(text.slice(at, b));
    return (a > 0 ? "…" : "") + out.replace(/\[\[|\]\]/g, "").replace(/\n/g, " / ") + (b < text.length ? "…" : "") + (spans.length > 1 ? ` <span class="muted">(${spans.length}×)</span>` : "");
  }

  let searchTimer = null;
  async function showSearch(params) {
    setNav("search");
    const ui = { q: params.get("q") || "", r: params.get("r") || state.readers[0].id, tol: params.get("t") !== "0", h: params.get("h") || "", k: params.get("k") || "" };
    app.innerHTML = `<h1>${T("Search the readings", "Suche in den Lesungen")}</h1>
      <div class="sbar">
        <input id="sq" type="search" value="${esc(ui.q)}" placeholder="${T('Words, or "a phrase"', 'Wörter oder "eine Wendung"')}" aria-label="${T("Search", "Suche")}">
        <select id="sr" aria-label="${T("Reading", "Lesung")}">${state.readers.map((r) => `<option value="${esc(r.id)}" ${r.id === ui.r ? "selected" : ""}>${esc(loc(r, "label"))}</option>`).join("")}</select>
        <select id="sh" aria-label="${T("Shelfmark", "Signatur")}"><option value="">${T("all shelfmarks", "alle Signaturen")}</option>${state.index.holdings.map((h) => `<option value="${esc(h.id)}" ${h.id === ui.h ? "selected" : ""}>${esc(h.shelf)}</option>`).join("")}</select>
        <select id="sk" aria-label="${T("Kind", "Art")}"><option value="">${T("originals and transcriptions", "Originale und Abschriften")}</option>${["original", "abschrift"].map((k) => `<option value="${k}" ${k === ui.k ? "selected" : ""}>${esc(T(k === "original" ? "originals only" : "transcriptions only", k === "original" ? "nur Originale" : "nur Abschriften"))}</option>`).join("")}</select>
        <label class="small"><input id="st" type="checkbox" ${ui.tol ? "checked" : ""}> ${T("allow spelling variants", "Schreibvarianten zulassen")}</label>
      </div>
      <p class="small muted" id="scount"></p><div id="sres" class="list"></div>`;
    const $ = (i) => document.getElementById(i);
    let shown = 50, token = 0;
    const run = async () => {
      ui.q = $("sq").value.trim(); ui.r = $("sr").value; ui.h = $("sh").value; ui.k = $("sk").value; ui.tol = $("st").checked;
      const p = new URLSearchParams(); if (ui.q) p.set("q", ui.q); p.set("r", ui.r); if (ui.h) p.set("h", ui.h); if (ui.k) p.set("k", ui.k); if (!ui.tol) p.set("t", "0");
      history.replaceState(null, "", location.pathname + location.search + "#/search?" + p);
      const me = ++token, terms = parseQuery(ui.q, ui.tol);
      if (!terms.length) { $("scount").textContent = ui.q ? T("No searchable word.", "Kein suchbares Wort.") : T("Try: guldin ring, Fugger, stein, sant Gallen", "Zum Beispiel: guldin ring, Fugger, stein, sant Gallen"); $("sres").innerHTML = ""; return; }
      const tx = await searchTexts(ui.r);
      if (me !== token || !$("sres")) return;
      const hits = [];
      let pages = 0;
      for (const d of state.index.docs) {
        if ((ui.h && d.holding !== ui.h) || (ui.k && d.kind !== ui.k)) continue;
        const pg = (tx[d.id] || []).map((t, i) => [i, t]).filter(([, t]) => { if (!t) return false; const n = normText(t, ui.tol).s; return terms.every((x) => n.includes(x)); });
        if (pg.length) { hits.push([d, pg]); pages += pg.length; }
      }
      $("scount").textContent = `${num(hits.length)} ${P(hits.length, "document", "documents", "Dokument", "Dokumente")}, ${num(pages)} ${P(pages, "photograph", "photographs", "Aufnahme", "Aufnahmen")}`;
      $("sres").innerHTML = hits.slice(0, shown).map(([d, pg]) => docRow(d, pg.slice(0, 12).map(([i, t]) =>
        `<a class="hit" href="${docHref(d.id, i + 1)}/${encodeURIComponent(ui.r)}"><span class="muted small">${T("Photo", "Aufnahme")} ${i + 1}</span> ${snippet(t, terms, ui.tol)}</a>`).join("") + (pg.length > 12 ? `<span class="small muted">+ ${pg.length - 12}</span>` : ""), `${docHref(d.id, pg[0][0] + 1)}/${encodeURIComponent(ui.r)}`)).join("") || `<p class="empty">${T("Nothing found.", "Nichts gefunden.")}</p>`;
    };
    $("sq").addEventListener("input", () => { clearTimeout(searchTimer); searchTimer = setTimeout(run, 200); });
    ["sr", "sh", "sk", "st"].forEach((i) => $(i).addEventListener("change", run));
    if (!ui.q) $("sq").focus();
    await run();
  }

  /* ---------- document ---------- */
  function getDoc(id) { if (!state.pos.has(id)) return null; if (!state.docs.has(id)) state.docs.set(id, json(`data/docs/${encodeURIComponent(id)}.json`)); return state.docs.get(id); }
  let cur = null;
  function pageKeys(ev) {
    if (!cur || ev.target.closest("input, select, textarea, #osd") || ev.altKey || ev.ctrlKey || ev.metaKey) return;
    const to = ev.key === "ArrowLeft" ? cur.prev : ev.key === "ArrowRight" ? cur.next : null;
    if (to) { location.hash = to; ev.preventDefault(); }
  }
  function refLinks(page) {
    const out = [];
    if (page.abschrift && page.abschrift.length) out.push(`${T("20th-century transcription of this page", "Abschrift des 20. Jahrhunderts zu dieser Seite")}: ${page.abschrift.map((a) => `<a href="${docHref(a.doc, a.n)}">${T("section", "Abschnitt")} ${esc(a.s)}</a>`).join(", ")}`);
    if (page.original && page.original.length) out.push(`${T("Original", "Original")}: ${page.original.map((a) => `<a href="${docHref(a.doc, a.n)}">${T("section", "Abschnitt")} ${esc(a.s)}</a>`).join(", ")}`);
    return out.length ? `<p class="small reflinks">${out.join("<br>")}</p>` : "";
  }
  async function showDoc(id, pageNo, readerId) {
    setNav("docs"); cur = null;
    let d = null;
    try { d = await getDoc(id); } catch { d = null; }
    if (!d) { destroyOsd(); app.innerHTML = `<p>${T("No document", "Kein Dokument")} ${esc(id)}. <a href="#/">${T("All documents", "Alle Dokumente")}</a></p>`; return; }
    const pages = d.pages;
    pageNo = Math.min(Math.max(pageNo || 1, 1), pages.length);
    const page = pages[pageNo - 1];
    if (readerId && state.readers.some((r) => r.id === readerId)) { state.reader = readerId; store.set("reader", readerId); }
    let reader = state.reader;
    if (!page.readings[reader]) { const first = state.readers.find((x) => page.readings[x.id]); if (first) reader = first.id; }
    const pos = state.pos.get(id), prevD = state.index.docs[pos - 1], nextD = state.index.docs[pos + 1];
    const prev = pageNo > 1 ? docHref(id, pageNo - 1) : prevD ? docHref(prevD.id, prevD.n) : null;
    const next = pageNo < pages.length ? docHref(id, pageNo + 1) : nextD ? docHref(nextD.id, 1) : null;
    cur = { prev, next };
    state.view = { page, reader };
    const showImg = store.get("image", true), h = holdingOf(d);
    const html = `
      <div class="letter ${showImg ? "" : "noimgpane"}">
        <section class="pane textpane">
          <div class="lnav">
            ${prevD ? `<a href="${docHref(prevD.id)}" title="${esc(titleOf(prevD))}">← ${T("previous", "voriges")}</a>` : "<span></span>"}
            <a href="#/">${T("All documents", "Alle Dokumente")}</a>
            ${nextD ? `<a href="${docHref(nextD.id)}" title="${esc(titleOf(nextD))}">${T("next", "nächstes")} →</a>` : "<span></span>"}
          </div>
          <div class="muted small">${esc(h.shelf)} · ${esc(kindLabel(d.kind))}${loc(d, "date") ? " · " + esc(loc(d, "date")) : ""}</div>
          <h1>${esc(titleOf(d))}</h1>
          ${loc(d, "note") ? `<p class="small">${esc(loc(d, "note"))}${d.link ? ` <a href="${esc(d.link)}" target="_blank" rel="noopener">${esc(d.link_label || d.link)} ↗</a>` : ""}</p>` : ""}
          ${draftBlock(d.draft)}
          <div id="drefs"></div>
          <div id="dnames" class="dnames"></div>
          <div class="pages"><span class="lbl">${T("Photo", "Aufnahme")}</span>${pages.map((p, i) => `<a class="pg ${i + 1 === pageNo ? "on" : ""}" href="${docHref(id, i + 1)}" ${i + 1 === pageNo ? 'aria-current="page"' : ""}${p.label ? ` title="${esc(p.label)}"` : ""}>${i + 1}</a>`).join("")}
            <button type="button" class="linkish imgtoggle" id="imgtoggle" aria-pressed="${showImg}">${showImg ? T("Hide image", "Bild ausblenden") : T("Show image", "Bild zeigen")}</button></div>
          ${refLinks(page)}
          <div class="readers" role="tablist" aria-label="${T("Readings", "Lesungen")}">${readerButtons(page, reader)}</div>
          ${modeSelect(page, reader)}
          <div id="reading">${readingHtml(page, reader)}</div>
        </section>
        ${showImg ? `<section class="pane imgpane">
          <div id="osd" role="img" aria-label="${T("Photograph of", "Aufnahme von")} ${esc(titleOf(d))}, ${pageNo}"></div>
          <div class="imgbar"><span><b>${T("Photo", "Aufnahme")} ${pageNo}</b> <span class="muted">· ${esc(page.file)}</span></span><a href="images/${esc(page.key)}.jpg" target="_blank" rel="noopener">${T("Full image", "Ganzes Bild")} ↗</a></div>
          <p class="imgcredit small muted">${CREDIT()}</p>
        </section>` : ""}
      </div>
      <footer class="foot">${T("Staatsarchiv Basel-Stadt · machine readings, uncorrected · DH Bern", "Staatsarchiv Basel-Stadt · maschinelle Lesungen, unkorrigiert · DH Bern")}</footer>`;
    const keep = showImg && state.osd && app.querySelector("#osd") && app.dataset.tk === page.key;
    if (keep) app.querySelector(".textpane").outerHTML = new DOMParser().parseFromString(html, "text/html").querySelector(".textpane").outerHTML;
    else { destroyOsd(); app.innerHTML = html; if (showImg) { app.dataset.tk = page.key; openImage(page); } }
    app.querySelectorAll(".rd").forEach((b) => b.addEventListener("click", () => { if (!b.disabled) location.hash = `${docHref(id, pageNo)}/${encodeURIComponent(b.dataset.reader)}`; }));
    document.getElementById("imgtoggle").addEventListener("click", () => { store.set("image", !showImg); destroyOsd(); route(); });
    const m = document.getElementById("t-mode");
    m && m.addEventListener("change", () => { state.mode = m.value; store.set("mode", m.value); route(); });
    const det = app.querySelector("details.regest");
    det && det.addEventListener("toggle", () => store.set("regest", det.open));
    const rd = document.getElementById("reading");
    rd.addEventListener("mouseover", entTip);
    rd.addEventListener("click", entTip);
    fillRefs(id);
    if (state.reg) fillNames(id); else loadReg().then(() => fillNames(id)).catch(() => {});
    rd.addEventListener("mouseover", onLineHover);
    rd.addEventListener("mouseleave", () => { if (!pinned) clearRows(); });
    rd.addEventListener("click", onLineClick);
    clearRows();
  }
  /* ---------- links to the editions ---------- */
  const loadRefs = () => (state.refsP ||= json("data/crossrefs.json").catch(() => []));
  const SRC = { EA: ["Federal Diets (Abschiede)", "Eidgenössische Abschiede"], SSRQ: ["Swiss law sources", "Rechtsquellen"], QW: ["Quellenwerk", "Quellenwerk"], KF: ["Königsfelden", "Königsfelden"], SG: ["Letters of St Gall", "St. Galler Missiven"] };
  const srcName = (s) => T(...SRC[s]);
  const REFG = { direkt: ["same matter", "dieselbe Sache"], umfeld: ["context", "Umfeld"], "möglich": ["possible", "möglich"] };
  const refDate = (s) => (/^\d{4}-\d\d-\d\d$/.test(s) ? s.split("-").reverse().map((x) => +x).join(". ").replace(/\. (\d{4})$/, ".$1") : s);
  const refItem = (r, docs) => `<li class="xref"><p class="small"><span class="grade g-${r.grade === "direkt" ? "sicher" : r.grade}">${T(...REFG[r.grade])}</span> <a href="${esc(r.url)}" target="_blank" rel="noopener"><b>${esc(r.label)}</b> ↗</a> <span class="muted">${[r.where, refDate(r.when)].filter(Boolean).map(esc).join(" · ")}</span></p>
    <p>${esc(isDeL() ? r.de : r.en)}</p>${r.title ? `<p class="small muted" lang="de">${esc(r.title)}</p>` : ""}${r.q ? `<p class="hgbt small" lang="de">«${esc(r.q)}»</p>` : ""}
    ${docs ? `<p class="small">${T("Here", "Hier")}: ${r.docs.map((i) => state.index.docs[state.pos.get(i)]).map((d) => `<a href="${docHref(d.id)}">${esc(titleOf(d))}</a>`).join(" · ")}</p>` : ""}</li>`;
  const isDeL = () => LANG === "de";
  async function fillRefs(id) {
    const all = await loadRefs(), el = document.getElementById("drefs"), o = { direkt: 0, umfeld: 1, "möglich": 2 };
    const rs = all.filter((r) => r.docs.includes(id)).sort((a, b) => o[a.grade] - o[b.grade]);
    if (!el || !rs.length) return;
    el.innerHTML = `<details class="regest" ${store.get("refs", false) ? "open" : ""}><summary>${T("In the editions", "In den Editionen")} (${rs.length})</summary><ul class="hgbc">${rs.map((r) => refItem(r)).join("")}</ul>
      <p class="small"><a href="#/links">${T("All links to the editions", "Alle Querbezüge")}</a></p></details>`;
    el.firstChild.addEventListener("toggle", (e) => store.set("refs", e.target.open));
  }
  async function showLinks() {
    setNav("");
    app.innerHTML = `<p class="loading">…</p>`;
    const [all, reg] = await Promise.all([loadRefs(), loadReg()]);
    if (location.hash !== "#/links") return;
    const es = Object.values(reg).filter((e) => e.l), ps = es.filter((e) => e.k === "person").sort((a, b) => (a.s || a.n).localeCompare(b.s || b.n, "de")), n = (s) => es.filter((e) => e.k === "place" && e.l.links.some((l) => l[0] === s)).length;
    app.innerHTML = `<section class="intro"><h1>${T("Links to the editions", "Querbezüge")}</h1>
      <p>${T(`Where the editions speak of what is in these files: ${num(all.length)} passages, ${num(ps.length)} persons and ${num(es.length - ps.length)} places.`, `Wo die Editionen von dem sprechen, was in diesen Akten steht: ${num(all.length)} Stellen, ${num(ps.length)} Personen und ${num(es.length - ps.length)} Orte.`)}</p>
      <p class="small muted">${T("Passages and persons were found by machine and chosen after comparing both sides by Claude Opus 5.5; no historian has checked them. Places are matched by position and name. The records of Königsfelden do not mention these wars and are linked only for places and one person.", "Stellen und Personen hat Claude Opus 5.5 gesucht und nach dem Vergleich beider Seiten ausgewählt; von Fachleuten geprüft sind sie nicht. Orte sind nach Lage und Namen zugeordnet. Die Königsfelder Akten erwähnen diese Kriege nicht und sind nur über Orte und eine Person verknüpft.")}</p></section>
      ${["EA", "QW", "SSRQ", "SG"].map((s) => [s, all.filter((r) => r.src === s)]).filter((x) => x[1].length).map(([s, rs]) => `<h2>${srcName(s)} <span class="muted small">${rs.length}</span></h2><ul class="hgbc">${rs.map((r) => refItem(r, true)).join("")}</ul>`).join("")}
      <h2>${T("Persons", "Personen")} <span class="muted small">${ps.length}</span></h2><ul class="hgbc">${ps.map((e) => `<li><a href="${entryHref(e.id)}"><b>${esc(e.n)}</b></a> <span class="grade g-${esc(e.l.grade)}">${hbGrade(e.l.grade)}</span> ${entryLinks(e)}</li>`).join("")}</ul>
      <h2>${T("Places", "Orte")}</h2><p>${["EA", "SSRQ", "QW", "KF"].map((s) => `${srcName(s)}: ${num(n(s))}`).join(" · ")}. ${T("The links are in the entries of the", "Die Verweise stehen in den Einträgen der")} <a href="#/places">${T("places", "Orte")}</a>.</p>`;
  }
  const entryLinks = (e) => `<span class="small">${e.l.why ? `<span class="muted" lang="de">${esc(e.l.why)}</span> · ` : ""}${e.l.links.map(([s, l, u]) => `<a href="${esc(u)}" target="_blank" rel="noopener">${srcName(s)}${e.k === "place" ? "" : ": " + esc(l)} ↗</a>`).join(" · ")}</span>`;
  function draftBlock(d) {
    if (!d) return "";
    return `<details class="regest draft" ${store.get("regest", true) ? "open" : ""}>
      <summary>${T("Summary — machine draft", "Regest – Maschinenentwurf")}</summary>
      ${d.heading ? `<div class="meta"><span class="parties" lang="de">${esc(d.heading)}</span></div>` : ""}
      <p lang="de">${esc(d.regest)}</p>
      ${d.date_text ? `<p class="small muted">${T("Date in the text", "Datierung im Text")}: <q lang="und">${esc(d.date_text)}</q></p>` : ""}
      <p class="small muted">${T(`Drafted by ${esc(d.model)} from the uncorrected reading ${esc(readerLabel(d.reader))}, not checked by anyone; in German.`,
        `Entworfen von ${esc(d.model)} aus der unkorrigierten Lesung ${esc(readerLabel(d.reader))}, von niemandem geprüft.`)}</p>
    </details>`;
  }


  /* ---------- register (registers/*.json, scripts/register.py): generated, unchecked ---------- */
  const KINDS = { place: ["place", "Ort", "places", "Orte"], person: ["person", "Person", "persons", "Personen"], org: ["organisation", "Organisation", "organisations", "Organisationen"] };
  const kindName = (k, n = 1) => { const x = KINDS[k] || [k, k, k, k]; return n === 1 ? T(x[0], x[1]) : T(x[2], x[3]); };
  const entryHref = (id) => `#/entry/${encodeURIComponent(id)}`;
  function loadReg() {
    if (!state.regP) state.regP = json("data/registers.json").then((r) => {
      state.reg = r;
      state.regDocs = new Map();
      for (const [id, e] of Object.entries(r)) { e.id = id; for (const [d] of e.p) { if (!state.regDocs.has(d)) state.regDocs.set(d, new Map()); const m = state.regDocs.get(d); m.set(id, (m.get(id) || 0) + 1); } }
      return r;
    });
    return state.regP;
  }
  const nDocs = (e) => new Set(e.p.map((x) => x[0])).size;
  const isFirst = (e) => e.one;   // a forename only: kept per document
  const autoBadge = () => `<span class="badge auto" title="${esc(T("Generated from the automatic tagging; unchecked", "Aus der automatischen Auszeichnung erzeugt; ungeprüft"))}">${T("automatic", "automatisch")}</span>`;
  let map = null;
  function destroyMap() { if (map) { map.remove(); map = null; } }
  function drawMap(el, entries, zoomTo, opt = {}) {
    if (!window.L || !el) return;
    destroyMap();
    map = L.map(el, { scrollWheelZoom: false, attributionControl: true });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { attribution: "© OpenStreetMap", maxZoom: 17 }).addTo(map);
    const b = [];
    for (const e of entries.slice().sort((x, y) => y.m - x.m)) {
      const c = L.circleMarker(e.g, { radius: zoomTo ? 9 : opt.r ? opt.r(e) : 4 + 2.2 * Math.sqrt(nDocs(e)), weight: 1.5, fillOpacity: .45, className: "lf-place" + (opt.cls ? " " + opt.cls(e) : "") }).addTo(map);
      c.bindTooltip(opt.tip ? opt.tip(e) : `<b>${esc(e.n)}</b> · ${num(e.m)} ${P(e.m, "mention", "mentions", "Nennung", "Nennungen")}`);
      if (!zoomTo) c.on("click", () => { location.hash = opt.href ? opt.href(e) : entryHref(e.id); });
      b.push(e.g);
    }
    if (zoomTo) map.setView(entries[0].g, 9); else map.fitBounds(L.latLngBounds(b.filter((g) => g[0] > 45.8 && g[0] < 49.8 && g[1] > 5 && g[1] < 11.5)), { padding: [20, 20] });
  }
  /* the Historical Land Register of Basel: the site has no address for a single house, so the number of the dossier is there to copy */
  const HGB_URL = "https://dhbern.github.io/basler-liegenschaften-interaktiv/";
  const hbGrade = (g) => (g === "möglich" ? T("possible", "möglich") : T("likely", "wahrscheinlich"));
  function hgbBox(x) {
    const yrs = x.years[0] === x.years[1] ? x.years[0] : `${x.years[0]}–${x.years[1]}`;
    return `<section class="hgb"><h2>${T("In the land register of Basel", "Im Historischen Grundbuch Basel")} <span class="grade g-${esc(x.grade)}">${hbGrade(x.grade)}</span></h2>
      <p>${num(x.n)} ${P(x.n, "card", "cards", "Karte", "Karten")} ${yrs} ${T("name a man of this name as", "nennen einen Mann dieses Namens als")} <span lang="de">${esc(x.trade.join(", "))}</span>. ${T("That fits the trade or guild in our files", "Das passt zu Beruf oder Zunft in unseren Akten")} (<span lang="de">${esc(x.guild.join("; "))}</span>).${x.note ? ` ${T("Only possible", "Nur möglich")}: <span lang="de">${esc(x.note)}</span>.` : ""}</p>
      <ul class="hgbc">${x.cards.map((c) => `<li><p class="small"><b>${c.y}</b> · ${esc(c.address)} · <code>${esc(c.dossier)}</code> <button type="button" class="linkish" data-copy="${esc(c.dossier)}">${T("copy number", "Nummer kopieren")}</button></p><p class="hgbt" lang="de">${esc(c.text)}</p></li>`).join("")}</ul>
      ${x.n > x.cards.length ? `<p class="small muted">${T(`The ${x.cards.length} cards nearest to 1476, one per house first.`, `Gezeigt sind ${x.cards.length} Karten, zuerst eine pro Haus, dann die nächsten an 1476.`)}</p>` : ""}
      <p class="small muted">${T("Matched by rule from name, time and trade; whether it is the same man has not been checked one by one. A card may name him as owner, neighbour or creditor. The text of the cards was read by machine. Search the number at", "Nach Name, Zeit und Beruf automatisch zugeordnet; ob es derselbe Mann ist, ist nicht einzeln geprüft. Eine Karte kann ihn als Besitzer, Nachbarn oder Gläubiger nennen. Der Kartentext ist maschinell gelesen. Die Nummer lässt sich suchen in")} <a href="${HGB_URL}" target="_blank" rel="noopener">Basler Liegenschaften 1400–1700 ↗</a> (Prada Ziegler 2026).</p></section>`;
  }
  function regRow(e) {
    const roles = (e.r || []).slice(0, 3).map(([r]) => r).join(", ");
    const forms = e.f.slice(0, 5).map(([f]) => f).join(", ");
    return `<div class="row rrow2"><span class="body"><a class="who" href="${entryHref(e.id)}">${esc(e.n)}</a>${e.c ? ` <span class="badge">HLS ${esc(e.c[0].grade)}</span>` : ""}${e.hb ? ` <span class="badge auto">${T("Land register", "Grundbuch")} ${hbGrade(e.hb)}</span>` : ""}
      ${roles ? `<span class="small muted" lang="de">${esc(roles)}</span>` : ""}<span class="reg small" lang="und">${esc(forms)}</span></span>
      <span class="num small">${num(e.m)} ${P(e.m, "mention", "mentions", "Nennung", "Nennungen")}<br>${num(nDocs(e))} ${P(nDocs(e), "document", "documents", "Dokument", "Dokumente")}</span></div>`;
  }
  async function showRegister(kind, params) {
    setNav(kind === "place" ? "places" : "names");
    app.innerHTML = `<p class="loading">…</p>`;
    const r = await loadReg();
    if (!location.hash.startsWith(kind === "place" ? "#/places" : "#/names")) return;
    const all = Object.values(r).filter((e) => e.k === kind);
    const geo = all.filter((e) => e.g);
    const intro = {
      place: T(`${num(all.length)} places named in the readings, ${num(geo.length)} of them on the map. A circle grows with the number of documents that name the place.`, `${num(all.length)} Orte, die in den Lesungen vorkommen, ${num(geo.length)} davon auf der Karte. Ein Kreis wächst mit der Zahl der Dokumente, die den Ort nennen.`),
      person: T(`${num(all.length)} names of persons. An entry stands for one name, not certainly for one person: two men called Hans Scherer share it. Forenames without a surname are kept apart by document.`, `${num(all.length)} Personennamen. Ein Eintrag steht für einen Namen, nicht sicher für eine Person: Zwei Männer namens Hans Scherer teilen ihn sich. Blosse Vornamen sind nach Dokument getrennt.`),
      org: T(`${num(all.length)} guilds, monasteries, communities and other bodies.`, `${num(all.length)} Zünfte, Klöster, Gemeinden und andere Körperschaften.`) }[kind];
    app.innerHTML = `<section class="intro"><h1>${kind === "place" ? T("Places", "Orte") : T("Names", "Namen")} ${autoBadge()}</h1>
      ${kind !== "place" ? `<p class="seg"><button type="button" data-k="person" class="${kind === "person" ? "on" : ""}">${kindName("person", 2)}</button><button type="button" data-k="org" class="${kind === "org" ? "on" : ""}">${kindName("org", 2)}</button></p>` : ""}
      <p>${intro}</p><p class="small muted">${T("Tagged by Claude Sonnet 5.5 in the Claude Opus reading and joined by rule; nobody has checked the entries. The transcription and the original it copies both count.", "Von Claude Sonnet 5.5 in der Lesung von Claude Opus ausgezeichnet und nach Regeln zusammengeführt; niemand hat die Einträge geprüft. Abschrift und Original zählen beide.")}</p></section>
      ${kind === "place" ? `<div id="maplayers" class="sbar"></div><div class="bigmap" id="map"></div><p class="small muted" id="mapnote"></p>` : ""}
      <div class="filters"><input id="rq" type="search" value="${esc(params.get("q") || "")}" placeholder="${T("Filter by name, spelling, occupation…", "Nach Name, Schreibung, Beruf filtern…")}" aria-label="${T("Filter", "Filtern")}">
        <select id="rs" aria-label="${T("Order", "Reihenfolge")}"><option value="m">${T("most mentions first", "häufigste zuerst")}</option><option value="a">${T("alphabetical", "alphabetisch")}</option></select>${kind === "person" ? `<label class="small"><input type="checkbox" id="rh" ${params.get("hgb") ? "checked" : ""}> ${T("only with the land register", "nur mit Grundbuch")}</label> ` : ""}<span id="rc" class="small muted"></span></div>
      <div class="list" id="rl"></div><p><button type="button" class="linkish" id="rm" hidden>${T("Show more", "Mehr anzeigen")}</button></p>`;
    const $ = (i) => document.getElementById(i);
    let shown = 150;
    const sortName = (e) => (e.s || e.n).toLocaleLowerCase("de");
    const draw = () => {
      const terms = parseQuery($("rq").value, true);
      const hay = (e) => e.h || (e.h = normText([e.n, ...e.f.map((x) => x[0]), ...(e.r || []).map((x) => x[0])].join(" \n "), true).s);
      const rows = all.filter((e) => (!$("rh")?.checked || e.hb) && terms.every((t) => hay(e).includes(t))).sort($("rs").value === "a" ? (a, b) => sortName(a).localeCompare(sortName(b), "de") : (a, b) => b.m - a.m || sortName(a).localeCompare(sortName(b), "de"));
      $("rc").textContent = `${num(rows.length)} ${kindName(kind, rows.length)}`;
      $("rl").innerHTML = rows.slice(0, shown).map(regRow).join("") || `<p class="empty">${T("Nothing found.", "Nichts gefunden.")}</p>`;
      $("rm").hidden = rows.length <= shown;
    };
    $("rq").addEventListener("input", () => { shown = 150; draw(); }); $("rs").addEventListener("change", draw); $("rh")?.addEventListener("change", () => { shown = 150; draw(); });
    $("rm").addEventListener("click", () => { shown += 300; draw(); });
    app.querySelectorAll("[data-k]").forEach((b) => b.addEventListener("click", () => { location.hash = b.dataset.k === "org" ? "#/names?k=org" : "#/names"; }));
    draw();
    if (kind === "place") { if (window.LOOT && state.index.economy) window.LOOT.map($("map"), geo); else drawMap($("map"), geo); }
  }
  async function showEntry(id) {
    app.innerHTML = `<p class="loading">…</p>`;
    const r = await loadReg(), e = r[id];
    if (!e) { app.innerHTML = `<p>${T("No entry", "Kein Eintrag")} ${esc(id)}. <a href="#/names">${T("Names", "Namen")}</a></p>`; return; }
    setNav(e.k === "place" ? "places" : "names");
    const [tx, hgb] = await Promise.all([searchTexts("claude-opus-5-5").catch(() => ({})), e.hb ? json("data/hgb.json").catch(() => ({})) : {}]);
    if (location.hash !== entryHref(id)) return;
    const byDoc = new Map();
    for (const [d, n, s] of e.p) { if (!byDoc.has(d)) byDoc.set(d, []); byDoc.get(d).push([n, s]); }
    const line = (d, n, s) => { const t = (tx[d] || [])[n - 1] || ""; const a = t.lastIndexOf("\n", s - 1) + 1, b = t.indexOf("\n", s); return t.slice(a, b < 0 ? t.length : b).replace(/\[\[|\]\]/g, ""); };
    const links = [...(e.c || []).map((c) => `<a href="https://hls-dhs-dss.ch/de/articles/${esc(c.hls)}/" target="_blank" rel="noopener">HLS: ${esc(c.label)} ↗</a> <span class="small muted">${esc(c.dates)} · ${esc(c.grade)}${c.note ? " · " + esc(c.note) : ""}</span>`),
      ...(e.w ? [`<a href="https://www.wikidata.org/wiki/${esc(e.w)}" target="_blank" rel="noopener">Wikidata ↗</a>`] : [])];
    app.innerHTML = `<article class="entry">
      <p class="small"><a href="${e.k === "place" ? "#/places" : e.k === "org" ? "#/names?k=org" : "#/names"}">← ${kindName(e.k, 2)}</a></p>
      <h1>${esc(e.n)} ${autoBadge()}</h1>
      <p class="muted small">${kindName(e.k)} · ${num(e.m)} ${P(e.m, "mention", "mentions", "Nennung", "Nennungen")} ${T("in", "in")} ${num(byDoc.size)} ${P(byDoc.size, "document", "documents", "Dokument", "Dokumenten")}</p>
      ${e.o ? `<p class="small">${esc(T("In the readings also taken as", "In der Auszeichnung auch als"))}: ${esc(e.o.join(", "))}</p>` : ""}
      ${(e.r || []).length ? `<p><b>${T("Named as", "Genannt als")}:</b> <span lang="de">${e.r.map(([x, n]) => `${esc(x)}${n > 1 ? ` (${n})` : ""}`).join(", ")}</span></p>` : ""}
      <p><b>${T("Spellings", "Schreibungen")}:</b> <span lang="und">${e.f.map(([f, n]) => `${esc(f)}${n > 1 ? ` <span class="muted small">${n}</span>` : ""}`).join(", ")}</span></p>
      ${links.length ? `<p class="links2">${links.join("<br>")}</p>` : ""}
      ${e.l ? `<p><b>${T("In the editions", "In den Editionen")}:</b> ${e.l.grade ? `<span class="grade g-${esc(e.l.grade)}">${hbGrade(e.l.grade)}</span> ` : ""}${entryLinks(e)}</p>` : ""}
      ${e.k === "person" && e.one ? `<p class="small muted">${T("Only a forename or byname: the entry holds the mentions of one document.", "Nur ein Vor- oder Beiname: Der Eintrag fasst die Nennungen eines einzigen Dokuments.")}</p>` : ""}
      ${e.g ? `<div class="emap" id="map"></div>` : ""}
      <h2>${T("Mentions", "Nennungen")}</h2><div class="list">${state.index.docs.filter((d) => byDoc.has(d.id)).map((d) => docRow(d, byDoc.get(d.id).sort((a, b) => a[0] - b[0] || a[1] - b[1]).slice(0, 40).map(([n, s]) =>
        `<a class="hit" href="${docHref(d.id, n)}/claude-opus-5-5"><span class="muted small">${T("Photo", "Aufnahme")} ${n}</span> ${esc(line(d.id, n, s))}</a>`).join("") + (byDoc.get(d.id).length > 40 ? `<span class="small muted">+ ${byDoc.get(d.id).length - 40}</span>` : ""))).join("")}</div>${hgb[id] ? hgbBox(hgb[id]) : ""}</article>`;
    app.querySelectorAll("[data-copy]").forEach((b) => b.addEventListener("click", () => navigator.clipboard.writeText(b.dataset.copy).then(() => { b.textContent = T("copied", "kopiert"); }).catch(() => { getSelection().selectAllChildren(b.previousElementSibling); })));
    if (e.g) drawMap(document.getElementById("map"), [e], true);
  }
  /* the names of a document, most mentioned first */
  function fillNames(id) {
    const el = document.getElementById("dnames");
    if (!el || !state.regDocs) return;
    const m = [...(state.regDocs.get(id) || new Map()).entries()].map(([x, n]) => [state.reg[x], n]).sort((a, b) => b[1] - a[1]);
    const part = (k) => { const xs = m.filter(([e]) => e.k === k); return xs.length ? `<div class="kw"><span class="kwlab">${kindName(k, 2)}:</span>${xs.slice(0, 10).map(([e, n]) => `<a href="${entryHref(e.id)}">${esc(e.n)}${n > 1 ? ` <span class="n">${n}</span>` : ""}</a>`).join("")}${xs.length > 10 ? `<span class="muted small kwlab">+ ${num(xs.length - 10)}</span>` : ""}</div>` : ""; };
    el.innerHTML = ["person", "place", "org"].map(part).join("");
  }

  /* ---------- names in the reading ---------- */
  function legend() { return `<div class="legend"><span class="per"><i></i>${kindName("person")}</span><span class="org"><i></i>${kindName("org")}</span><span class="place"><i></i>${kindName("place")}</span><span class="date"><i></i>${T("date", "Datum")}</span></div>`; }
  function entHtml(text, ents) {
    const list = [...ents].sort((a, b) => a.start - b.start || b.end - a.end);
    const render = (a, b, xs) => {
      let out = "", at = a;
      for (let i = 0; i < xs.length; i++) {
        const e = xs[i];
        if (e.start < at || e.end > b) continue;
        const inner = xs.slice(i + 1).filter((x) => x.start >= e.start && x.end <= e.end);
        out += esc(text.slice(at, e.start));
        const at2 = `class="ent ${esc(e.type)}" data-reg="${esc(e.reg || "")}" data-when="${esc(e.when || "")}" data-r="${esc(e.r || "")}"`;
        out += `<span ${at2}>${render(e.start, e.end, inner).split("\n").join(`</span>\n<span ${at2}>`)}</span>`;
        at = e.end;
      }
      return out + esc(text.slice(at, b));
    };
    return render(0, text.length, list);
  }
  let tipEl = null;
  function hideTip() { if (tipEl) { tipEl.remove(); tipEl = null; } }
  document.addEventListener("click", (ev) => { if (tipEl && !tipEl.contains(ev.target) && !ev.target.closest(".ent")) hideTip(); });
  document.addEventListener("keydown", (ev) => { if (ev.key === "Escape") hideTip(); });
  function entTip(ev) {
    const el = ev.target.closest(".ent");
    if (!el) return;
    const k = ["per", "place", "org", "date"].find((c) => el.classList.contains(c)), e = state.reg && state.reg[el.dataset.reg];
    hideTip();
    tipEl = document.createElement("div"); tipEl.className = "tip";
    tipEl.innerHTML = `<span class="small muted">${k === "date" ? T("date", "Datum") : kindName(k === "per" ? "person" : k)}${T(" · automatic", " · automatisch")}</span><br>${e ? `<a href="${entryHref(e.id)}">${esc(e.n)}</a>` : esc(el.dataset.when || "")}${el.dataset.r ? `<br><span class="small" lang="de">${esc(el.dataset.r)}</span>` : ""}`;
    document.body.appendChild(tipEl);
    const r = el.getBoundingClientRect();
    tipEl.style.left = Math.max(8, Math.min(window.innerWidth - tipEl.offsetWidth - 8, r.left)) + "px";
    tipEl.style.top = (r.bottom + 6 + tipEl.offsetHeight > window.innerHeight ? r.top - tipEl.offsetHeight - 6 : r.bottom + 6) + "px";
  }

  /* [[struck words]] of the reading */
  const marks = (h) => h.replace(/\[\[([^\]]*)\]\]/g, '<s class="struck">$1</s>');

  function readerButtons(page, current) {
    return state.readers.map((r) => {
      const rd = page.readings[r.id];
      const lines = rd && rd.text ? rd.text.split("\n").length : 0;
      const badge = rd ? `<span class="cer">${rd.text ? `${lines} ${P(lines, "line", "lines", "Zeile", "Zeilen")}` : T("empty", "leer")}</span>` : "";
      return `<button class="rd ${r.id === current ? "on" : ""}" role="tab" aria-selected="${r.id === current}" data-reader="${esc(r.id)}" ${rd ? "" : `disabled title="${T("not read on this page", "auf dieser Seite nicht gelesen")}"`}>
        <span>${esc(loc(r, "label"))}<span class="k">${esc(loc(r, "kind"))}</span></span>${badge}</button>`;
    }).join("");
  }

  /* the ways a reading can be shown on this page: the text, the entities (if a
     tagging exists), or a comparison with each other reading of the page */
  function modes(page, reader) {
    const out = [["plain", T("Text only", "Nur Text")]];
    if (page.ents && reader === "claude-opus-5-5") out.push(["ents", T("Names", "Namen")]);
        for (const r of state.readers) if (r.id !== reader && page.readings[r.id] && page.readings[r.id].text) out.push(["cmp:" + r.id, T(`Compare with ${loc(r, "label")}`, `Vergleichen mit ${loc(r, "label")}`)]);
    return out;
  }
  function modeFor(page, reader) {
    const ms = modes(page, reader);
    return ms.some(([id]) => id === state.mode) ? state.mode : "plain";
  }
  function modeSelect(page, reader) {
    const ms = modes(page, reader);
    if (ms.length < 2) return "";
    const cur = modeFor(page, reader);
    return `<div class="viewmode"><label for="t-mode">${T("View", "Ansicht")}</label>
      <select id="t-mode">${ms.map(([id, label]) => `<option value="${esc(id)}" ${id === cur ? "selected" : ""}>${esc(label)}</option>`).join("")}</select></div>`;
  }

  function disagreement(page, a, b) {
    const d = page.dis || {};
    return d[`${a}|${b}`] ?? d[`${b}|${a}`];
  }

  function readingHtml(page, readerId) {
    const r = state.readers.find((x) => x.id === readerId);
    if (!r) return `<p class="empty">${T("No reading of this page yet.", "Von dieser Seite gibt es noch keine Lesung.")}</p>`;
    const head = `${r.about ? `<p class="about-reader">${esc(loc(r, "about"))}</p>` : ""}${r.caveat ? `<p class="caveat">${esc(loc(r, "caveat"))}</p>` : ""}`;
    const rd = page.readings[readerId];
    if (!rd) return head + `<p class="empty">${T("Not read on this page.", "Auf dieser Seite nicht gelesen.")}</p>`;
    if (!rd.text) return head + `<p class="empty">${T("Empty reading: the machine found no text on this page.", "Leere Lesung: Die Maschine hat auf dieser Seite keinen Text gefunden.")}</p>`;
    const trunc = rd.truncated ? `<p class="caveat">${T("This reading hit the model's length limit and stops early.", "Diese Lesung hat die Längengrenze des Modells erreicht und bricht vorzeitig ab.")}</p>` : "";
    const mode = modeFor(page, readerId);
    let body, note = "";
    if (mode.startsWith("cmp:")) {
      const other = mode.slice(4);
      const x = disagreement(page, readerId, other);
      note = `<p class="cmp-note small">${T(`<ins>green</ins>: words this reading has and ${esc(readerLabel(other))} has not; <del>red</del>: words of ${esc(readerLabel(other))} missing here.`,
        `<ins>grün</ins>: Wörter, die diese Lesung hat und ${esc(readerLabel(other))} nicht; <del>rot</del>: Wörter von ${esc(readerLabel(other))}, die hier fehlen.`)}
        ${x != null ? T(` The two disagree on ${pct(x)} of the characters of this page — disagreement, not quality: neither is a reference.`,
          ` Die beiden weichen auf dieser Seite in ${pct(x)} der Zeichen voneinander ab – Abweichung, nicht Qualität: Keine der beiden ist eine Referenz.`) : ""}</p>`;
      body = diffHtml(page.readings[other].text, rd.text);
    } else if (mode === "ents") body = marks(entHtml(rd.text, page.ents));
    else body = marks(esc(rd.text));
    return head + trunc + note + (mode === "ents" ? legend() : "") + lineNote(rd.ln, page) +
      `<div class="text ${mode === "ents" ? "ents" : ""}">${numberLines(body)}</div>`;
  }

  function numberLines(body) {
    return body.split("\n").map((l, i) => `<span class="line" data-i="${i}"><span class="ln">${i + 1}</span>${l}</span>`).join("");
  }

  /* ---------- lines on the image ----------
     Adapted from the St. Gallen viewer. build_site.py gives a page with
     kraken lines `rows` (each line's outline: x, y, x, y, … in
     ten-thousandths of the image width, the unit of OpenSeadragon's overlays)
     and every reading `ln`: per line the rows it is linked to (empty where no
     link was good enough). Pointing at a line shows its row on the image,
     pointing at the image shows the line; a click (a tap) on a line also brings
     the image to it, a click on the image brings the text to the line. */
  function lineNote(ln, page) {
    if (!ln || !page.rows) return "";
    const lines = ln.length, linked = ln.filter((x) => x.length).length;
    return `<p class="line-note small muted">${T(`${linked} of ${lines} lines linked to the image: point at or tap a line, or the image.`,
      `${linked} von ${lines} Zeilen mit dem Bild verknüpft: auf eine Zeile oder ins Bild zeigen oder tippen.`)}</p>`;
  }
  function currentLn() {
    const v = state.view || {};
    if (!v.page || !v.page.rows) return null;
    const rd = v.page.readings[v.reader];
    return (rd && rd.ln) || null;
  }
  function rowBox(poly) {
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (let k = 0; k + 1 < poly.length; k += 2) {
      x0 = Math.min(x0, poly[k]); x1 = Math.max(x1, poly[k]);
      y0 = Math.min(y0, poly[k + 1]); y1 = Math.max(y1, poly[k + 1]);
    }
    return [x0, y0, x1, y1];
  }
  const imageOpen = () => !!(state.osd && state.osd.world.getItemCount() && window.OpenSeadragon);
  let hlEls = [], pinned = false, pinUntil = 0;
  function clearRows() {
    hlEls.forEach((el) => state.osd && state.osd.removeOverlay(el));
    hlEls = [];
    pinned = false;
    app.querySelectorAll("#reading .line.hl").forEach((el) => el.classList.remove("hl"));
  }
  function showRows(rows) {
    const v = state.view || {};
    if (!imageOpen() || !v.page || !v.page.rows) return;
    for (const j of rows) {
      const poly = v.page.rows[j];
      if (!poly) continue;
      const [x0, y0, x1, y1] = rowBox(poly);
      const w = x1 - x0, h = y1 - y0;
      if (w <= 0 || h <= 0) continue;
      const el = document.createElement("div");
      el.className = "row-hl";
      const pts = [];
      for (let k = 0; k + 1 < poly.length; k += 2) pts.push(`${poly[k] - x0},${poly[k + 1] - y0}`);
      el.innerHTML = `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true"><polygon points="${pts.join(" ")}"/></svg>`;
      state.osd.addOverlay({ element: el, location: new OpenSeadragon.Rect(x0 / 1e4, y0 / 1e4, w / 1e4, h / 1e4) });
      hlEls.push(el);
    }
  }
  function lineRows(line) {
    const ln = currentLn();
    return (line && ln && ln[+line.dataset.i]) || [];
  }
  /* after a click the line stays shown until another line is pointed at */
  function onLineHover(ev) {
    const line = ev.target.closest(".line[data-i]");
    if (line && line.classList.contains("hl")) return;
    // the page scrolling to the image after a click or a tap passes over other lines
    if (pinned && (!lineRows(line).length || performance.now() < pinUntil)) return;
    clearRows();
    const rows = lineRows(line);
    if (!rows.length) return;
    line.classList.add("hl");
    showRows(rows);
  }
  /* a click or a tap on a line: keep it shown and bring the image to it, gently
     (the line across most of the viewer, a few lines above and below) */
  function onLineClick(ev) {
    if (ev.target.closest(".ent, a, button")) return;
    const line = ev.target.closest(".line[data-i]");
    const rows = lineRows(line);
    if (!rows.length) return;
    clearRows();
    line.classList.add("hl");
    showRows(rows);
    pinned = true;
    pinUntil = performance.now() + 1500;
    if (!imageOpen()) return;
    const v = state.view, bs = rows.map((j) => rowBox(v.page.rows[j]));
    const x0 = Math.min(...bs.map((b) => b[0])), y0 = Math.min(...bs.map((b) => b[1]));
    const x1 = Math.max(...bs.map((b) => b[2])), y1 = Math.max(...bs.map((b) => b[3]));
    const w = Math.max(x1 - x0, 2500), h = y1 - y0, cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    const vw = w * 1.25, vh = Math.max(h * 5, vw * 0.25);
    state.osd.viewport.fitBoundsWithConstraints(new OpenSeadragon.Rect((cx - vw / 2) / 1e4, (cy - vh / 2) / 1e4, vw / 1e4, vh / 1e4));
    const img = document.getElementById("osd");
    if (img && stacked()) img.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }
  /* the image below the text (narrow screens): a click on the image does not
     scroll the text away from it, and a tap on a line brings the image up */
  function stacked() {
    const t = app.querySelector(".textpane"), i = app.querySelector(".imgpane");
    return !!(t && i && i.getBoundingClientRect().top >= t.getBoundingClientRect().bottom - 1);
  }
  function inPoly(x, y, p) {
    let inside = false;
    for (let a = 0, b = p.length - 2; a < p.length; b = a, a += 2) {
      if ((p[a + 1] > y) !== (p[b + 1] > y) && x < (p[b] - p[a]) * (y - p[a + 1]) / (p[b + 1] - p[a + 1]) + p[a]) inside = !inside;
    }
    return inside;
  }
  function rowAt(pt) {
    const v = state.view || {};
    if (!v.page || !v.page.rows) return -1;
    const x = pt.x * 1e4, y = pt.y * 1e4;
    let hit = -1, area = Infinity;
    v.page.rows.forEach((poly, j) => {
      const b = rowBox(poly);
      if (x < b[0] || x > b[2] || y < b[1] || y > b[3] || !inPoly(x, y, poly)) return;
      const a = (b[2] - b[0]) * (b[3] - b[1]);
      if (a < area) { hit = j; area = a; }
    });
    return hit;
  }
  function linesOfRow(j) {
    const ln = currentLn();
    if (!ln || j < 0) return [];
    return [...app.querySelectorAll("#reading .line[data-i]")].filter((el) => (ln[+el.dataset.i] || []).includes(j));
  }
  function hlRow(j) {
    clearRows();
    const els = linesOfRow(j);
    if (!els.length) return [];
    els.forEach((el) => el.classList.add("hl"));
    showRows([j]);
    return els;
  }
  function trackImage(osd) {
    let last = -2;
    const tracker = new OpenSeadragon.MouseTracker({
      element: osd.canvas,
      moveHandler: (e) => {
        if (state.osd !== osd) return;
        const j = rowAt(osd.viewport.pointFromPixel(e.position));
        if (j === last) return;
        last = j;
        if (pinned && (performance.now() < pinUntil || !linesOfRow(j).length)) return;
        hlRow(j);
      },
      leaveHandler: () => { last = -2; if (!pinned) clearRows(); },
    });
    osd.addHandler("canvas-click", (e) => {
      if (!e.quick || state.osd !== osd) return;
      const j = rowAt(osd.viewport.pointFromPixel(e.position));
      last = j;
      const els = hlRow(j);
      pinned = els.length > 0;
      if (els.length && !stacked()) els[0].scrollIntoView({ block: "center", behavior: "smooth" });
    });
    osd.addHandler("destroy", () => tracker.destroy());
  }

  /* word diff: tokens of the reading against tokens of another reading (LCS) */
  function diffHtml(ref, hyp) {
    const tok = (s) => s.split(/(\s+)/).filter((t) => t !== "");
    const a = tok(ref).filter((t) => !/^\s+$/.test(t));
    const bAll = tok(hyp);
    const b = bAll.filter((t) => !/^\s+$/.test(t));
    const n = a.length, m = b.length;
    if (n * m > 4e6) return esc(hyp);
    const dp = Array.from({ length: n + 1 }, () => new Uint16Array(m + 1));
    for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--)
      dp[i][j] = a[i] === b[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
    const seps = []; { let k = -1; for (const t of bAll) { if (/^\s+$/.test(t)) { seps[k] = (seps[k] || "") + t; } else { k++; } } }
    let i = 0, j = 0, out = "", pendingDel = [];
    const flushDel = () => { if (pendingDel.length) { out += `<del>${esc(pendingDel.join(" "))}</del> `; pendingDel = []; } };
    while (i < n || j < m) {
      if (i < n && j < m && a[i] === b[j]) { flushDel(); out += esc(b[j]) + (seps[j] ?? ""); i++; j++; }
      else if (j < m && (i >= n || dp[i][j + 1] >= dp[i + 1][j])) { flushDel(); out += `<ins>${esc(b[j])}</ins>` + (seps[j] ?? ""); j++; }
      else { pendingDel.push(a[i]); i++; }
    }
    flushDel();
    return out.replace(/ \n/g, "\n");
  }

  /* ---------- image (a plain JPEG beside the page) ---------- */
  function destroyOsd() { if (state.osd) { state.osd.destroy(); state.osd = null; } delete app.dataset.tk; }
  function openImage(page) {
    const el = document.getElementById("osd");
    if (!window.OpenSeadragon) { el.innerHTML = `<img src="images/${esc(page.key)}.jpg" alt="" style="width:100%">`; return; }
    state.osd = OpenSeadragon({
      id: "osd", prefixUrl: "https://cdnjs.cloudflare.com/ajax/libs/openseadragon/4.1.0/images/",
      tileSources: { type: "image", url: `images/${encodeURIComponent(page.key)}.jpg` },
      showNavigator: true, navigatorPosition: "BOTTOM_RIGHT", showRotationControl: true,
      gestureSettingsMouse: { clickToZoom: false }, maxZoomPixelRatio: 3,
    });
    state.osd.addHandler("open-failed", () => { const e = document.getElementById("osd"); if (e) e.insertAdjacentHTML("afterbegin", `<p class="noimg">${T("The image could not be loaded.", "Das Bild konnte nicht geladen werden.")}</p>`); });
    trackImage(state.osd);
  }

  /* ---------- readers ---------- */
  function showReaders() {
    setNav("readers");
    const t = state.index.test;
    const cell = (x) => `<td class="n">${x == null ? "–" : pct(x)}</td>`;
    app.innerHTML = `<h1>${T("Who reads here", "Wer hier liest")}</h1>
      <div class="scroll"><table class="scores"><thead><tr><th>${T("Reader", "Leser")}</th><th>${T("Photographs read", "Gelesene Aufnahmen")}</th><th>${T("About", "Beschreibung")}</th></tr></thead><tbody>
      ${state.readers.map((r) => `<tr><td><b>${esc(loc(r, "label"))}</b><br><span class="small muted">${esc(loc(r, "kind"))}</span></td><td class="n">${num(r.pages_read)}</td><td>${esc(loc(r, "about"))}${r.caveat ? `<br><span class="small muted">${esc(loc(r, "caveat"))}</span>` : ""}</td></tr>`).join("")}</tbody></table></div>
      <h2>${T("The test of 3 December 2026", "Der Test vom 3. Dezember 2026")}</h2>
      <div class="prose">${T(t.intro_en, t.intro)}</div>
      <div class="scroll"><table class="scores"><thead><tr><th>${T("Model", "Modell")}</th>${t.cols.map((c) => `<th>${esc(T(c.en, c.de))}</th>`).join("")}</tr></thead><tbody>
      ${t.rows.map((r) => `<tr><td><b>${esc(r.name)}</b>${r.note ? `<br><span class="small muted">${esc(loc(r, "note"))}</span>` : ""}</td>${r.v.map(cell).join("")}</tr>`).join("")}</tbody></table></div>
      <div class="prose">${T(t.outro_en, t.outro)}</div>`;
  }
  function showAbout() {
    setNav("about");
    app.innerHTML = `<div class="prose">${LANG === "de" ? state.index.about : state.index.about_en}</div>`;
  }

  /* what loot.js builds on */
  window.SBB = { app, state, store, T, P, esc, num, pct, loc, json, docHref, titleOf, entryHref, loadReg, setNav, parseQuery, normText, drawMap, destroyMap, hideTip, isDe: () => LANG === "de",
    tip(html, ev) { hideTip(); tipEl = document.createElement("div"); tipEl.className = "tip"; tipEl.style.pointerEvents = "none"; tipEl.innerHTML = html; document.body.appendChild(tipEl);
      tipEl.style.left = Math.max(8, Math.min(window.innerWidth - tipEl.offsetWidth - 8, ev.clientX + 12)) + "px"; tipEl.style.top = Math.max(8, Math.min(window.innerHeight - tipEl.offsetHeight - 8, ev.clientY + 14)) + "px"; } };

  /* start only when loot.js, the script after this one, has run */
  const start = () => boot().catch((err) => { app.innerHTML = `<p>${T("Could not load the data", "Die Daten konnten nicht geladen werden")}: ${esc(err.message)}</p>`; });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
