/* Liquid Loot: a workbench on money, booty and men (data/economy.json, scripts/build_economy.py).
   Every record points to the line it was taken from. Amounts: Basel pounds in pence (1 lib = 20 ß = 240 d). */
(() => {
  "use strict";
  const { app, state, store, T, P, esc, num, json, docHref, titleOf, entryHref, loadReg, setNav, parseQuery, normText, drawMap, hideTip, tip, isDe } = window.SBB;
  let D = null;
  const $ = (i) => document.getElementById(i);
  const load = () => (D ? Promise.resolve(D) : json("data/economy.json").then((x) => {
    D = x; D.camp = new Map(x.campaigns.map((c) => [c.id, c])); D.docs = new Map(state.index.docs.map((d) => [d.id, d])); return D;
  }));
  const campName = (id) => { const c = D.camp.get(id || ""); return c ? T(c.en, c.de) : id; };

  /* ---------- amounts ---------- */
  const opt = { rate: store.get("loot-rate", 0), plap: store.get("loot-plap", 29) };   // rate 0: the rate of each campaign's sources; else pence per gulden
  const rateOf = (r) => opt.rate || (D.camp.get(r.c || "") || {}).rate || 300;
  function pence(r) {           // null when nothing in the amount can be converted
    const v = r.v; if (!v) return null;
    let x = 0, ok = false;
    if (v.d != null) { x += v.d; ok = true; }
    if (v.gulden != null) { x += v.gulden * rateOf(r); ok = true; }
    if (v.plappart != null && opt.plap) { x += (v.plappart * rateOf(r)) / opt.plap; ok = true; }
    return ok ? x : null;
  }
  const lib = (d) => {
    const neg = d < 0 ? "−" : ""; d = Math.abs(d);
    if (d >= 24000) return `${neg}${num(Math.round(d / 240))} lib`;
    let x = Math.round(d * 2) / 2; const l = Math.floor(x / 240); x -= l * 240; const s = Math.floor(x / 12); x -= s * 12;
    return neg + ([l ? `${num(l)} lib` : "", s ? `${s} ß` : "", x ? `${String(x).replace(".5", "½").replace(/^0½/, "½")} d` : ""].filter(Boolean).join(" ") || "0");
  };
  const gul = (d, r = opt.rate || 300) => `${num(Math.round(d / r))} fl`;

  /* ---------- the three collections ---------- */
  const nm = (r) => (r.p && state.reg && state.reg[r.p] ? state.reg[r.p].n : r.wer || "");   // the register's name joins the spellings
  const campFacet = { id: "c", label: () => T("Campaign", "Feldzug"), get: (r) => campName(r.c), order: () => D.campaigns.map((c) => campName(c.id)) };
  const docFacet = { id: "d", label: () => T("Document", "Dokument"), get: (r) => titleOf(D.docs.get(r.d)) };
  const ortFacet = { id: "o", label: () => T("Place", "Ort"), get: (r) => r.ort || "" };
  const price = (r) => (r.ba === "stück" && r.q ? (pence(r) == null ? null : pence(r) * r.q) : pence(r));
  const FLOW = { aus: ["spent", "ausgegeben"], ein: ["received", "eingenommen"] };
  const C = {
    geld: {
      label: () => T("Money", "Geld"), one: () => T("entry", "Posten"), many: () => T("entries", "Posten"),
      rows: () => D.geld.filter((r) => r.t !== "summe" && !r.x),
      intro: () => T("Every entry of the accounts. Filter, group and add up what was spent and received.", "Jeder Posten der Rechnungen. Filtern, gruppieren und zusammenzählen, was ausgegeben und eingenommen wurde."),
      value: pence,
      facets: [{ id: "t", label: () => T("Direction", "Richtung"), get: (r) => T(...FLOW[r.t]) }, campFacet, { id: "k", label: () => T("Purpose", "Zweck"), get: (r) => r.k }, { id: "w", label: () => T("Paid to / received from", "Empfänger oder Zahler"), get: nm }, ortFacet, docFacet],
      groups: ["k", "c", "w", "o", "t", "d"], def: "k", text: (r) => [r.w, r.wer, nm(r), r.k, r.b, r.ort],
      cols: [["w", () => T("For what", "Wofür"), (r) => `${esc(r.w)}${r.k ? `<br><span class="small muted">${esc(r.k)}</span>` : ""}`], ["wer", () => T("Who", "Wer"), who], ["c", () => T("Campaign", "Feldzug"), (r) => esc(campName(r.c)) + (r.ort ? `<br><span class="small muted">${esc(r.ort)}</span>` : "")],
        ["b", () => T("In the source", "In der Quelle"), (r) => `<span lang="und">${esc(r.b || "")}</span><br><span class="small muted">${T(...FLOW[r.t])}</span>`], ["v", () => T("Value", "Wert"), (r) => val(pence(r)), "n"]],
    },
    beute: {
      label: () => T("Booty", "Beute"), one: () => T("record", "Eintrag"), many: () => T("records", "Einträge"),
      rows: () => D.beute.filter((r) => !r.x),
      intro: () => T("Every piece or lot the witnesses speak of: taken, bought, sold, pawned, handed in, or only seen with others. The same piece can be named by several witnesses. Sums count prices paid, not estimates or rumours.", "Jedes Stück oder Los, von dem die Zeugen sprechen: erobert, gekauft, verkauft, versetzt, abgeliefert oder nur bei anderen gesehen. Dasselbe Stück können mehrere Zeugen nennen. Summen zählen bezahlte Preise, keine Schätzungen und Gerüchte."),
      value: (r) => (r.ba === "wert" ? null : price(r)),   // estimates and rumours are shown, never added up
      facets: [{ id: "a", label: () => T("Kind of object", "Objektart"), get: (r) => r.a }, { id: "m", label: () => T("Material", "Material"), get: (r) => r.m || "" }, { id: "v", label: () => T("What happened", "Vorgang"), get: (r) => r.v2, order: () => VORGANG }, campFacet,
        { id: "w", label: () => T("Who has it", "Wer"), get: nm }, { id: "g", label: () => T("Guild or group", "Zunft oder Gruppe"), get: (r) => r.g || "" }, ortFacet, docFacet],
      groups: ["a", "m", "v", "w", "g", "o", "c", "d"], def: "a", text: (r) => [r.w, r.wer, nm(r), r.von, r.a, r.m, r.b, r.ort],
      cols: [["w", () => T("Object", "Gegenstand"), (r) => `${r.q && r.q > 1 ? `${num(r.q)} × ` : ""}${esc(r.w)}<br><span class="small muted">${esc([r.a, r.m].filter(Boolean).join(" · "))}</span>`], ["v2", () => T("What happened", "Vorgang"), (r) => `${esc(r.v2)}${r.von ? `<br><span class="small muted">${["verkauft", "versetzt", "abgeliefert"].includes(r.v2) ? T("to", "an") : T("from", "von")} ${esc(r.von)}</span>` : ""}`],
        ["wer", () => T("Who", "Wer"), (r) => who(r) + (r.g ? `<br><span class="small muted">${esc(r.g)}</span>` : "")], ["c", () => T("Campaign", "Feldzug"), (r) => esc(campName(r.c)) + (r.ort ? `<br><span class="small muted">${esc(r.ort)}</span>` : "")],
        ["b", () => T("In the source", "In der Quelle"), (r) => `<span lang="und">${esc(r.b || "")}</span>${r.ba && r.b ? `<br><span class="small muted">${{ preis: T("price", "Preis"), "stück": T("per piece", "je Stück"), wert: T("estimate", "geschätzt") }[r.ba] || ""}</span>` : ""}`], ["v", () => T("Value", "Wert"), (r) => val(price(r)), "n"]],
    },
    leute: {
      label: () => T("Men", "Leute"), one: () => T("naming", "Nennung"), many: () => T("namings", "Nennungen"),
      rows: () => D.leute.filter((r) => !r.x),
      intro: () => T("Everyone listed as a participant, hired man, witness or carter, with the guild or district he stands under. Who appears on several lists counts once per campaign and group when you count persons.", "Alle, die als Teilnehmer, Söldner, Verhörte oder Fuhrleute geführt werden, mit der Zunft oder dem Amt, unter dem sie stehen. Wer auf mehreren Listen steht, zählt bei «Personen» pro Feldzug und Gruppe einmal."),
      value: null, person: (r) => (r.p || r.wer) + "|" + r.c + "|" + (r.g || ""),
      facets: [campFacet, { id: "ga", label: () => T("Kind of group", "Art der Gruppe"), get: (r) => r.ga || "" }, { id: "g", label: () => T("Guild or group", "Zunft oder Gruppe"), get: (r) => r.g || "" }, { id: "f", label: () => T("Trade or role", "Beruf oder Funktion"), get: (r) => r.f || "" }, { id: "h", label: () => T("Origin", "Herkunft"), get: (r) => r.her || "" }, { id: "s", label: () => T("Hired for another", "Söldner für andere"), get: (r) => (r.fuer ? T("yes", "ja") : T("no", "nein")) }, { id: "hb", label: () => T("In the land register", "Im Grundbuch"), get: (r) => (r.hb ? (r.hb === "möglich" ? T("possible", "möglich") : T("likely", "wahrscheinlich")) : T("no", "nein")) }, docFacet],
      groups: ["g", "c", "h", "f", "ga", "s", "hb", "d"], def: "g", text: (r) => [r.wer, nm(r), r.g, r.f, r.her, r.fuer],
      cols: [["wer", () => T("Name", "Name"), who], ["g", () => T("Guild or group", "Zunft oder Gruppe"), (r) => esc(r.g || "")], ["f", () => T("Trade or role", "Beruf oder Funktion"), (r) => esc(r.f || "") + (r.fuer ? `<br><span class="small muted">${T("for", "für")} ${esc(r.fuer)}</span>` : "")], ["her", () => T("Origin", "Herkunft"), (r) => esc(r.her || "")], ["c", () => T("Campaign", "Feldzug"), (r) => esc(campName(r.c))]],
    },
  };
  const LATE = new Set(["jahr", "fugger"]);   // not war money: the annual accounts repeat it, the Fugger paid a generation later
  const VORGANG = ["erobert", "gekauft", "verkauft", "versetzt", "geschenkt", "abgeliefert", "besessen", "gesehen", "verloren"];
  function who(r) { return r.wer ? (r.p ? `<a href="${entryHref(r.p)}">${esc(r.wer)}</a>` : esc(r.wer)) : `<span class="muted">–</span>`; }
  const val = (d) => (d == null ? `<span class="muted">–</span>` : esc(lib(d)));
  const srcHref = (r) => `${docHref(r.d, r.n)}/claude-opus-5-5`;

  /* ---------- shell ---------- */
  const TABS = [["", () => T("Overview", "Überblick")], ["geld", () => C.geld.label()], ["beute", () => C.beute.label()], ["leute", () => C.leute.label()]];
  const head = (tab) => `<nav class="tabs" aria-label="${T("Workbench", "Werkbank")}">${TABS.map(([id, l]) => `<a href="#/loot${id ? "/" + id : ""}" class="${id === tab ? "on" : ""}">${l()}</a>`).join("")}</nav>`;
  async function show(tab, params) {
    setNav("loot");
    if (!D) app.innerHTML = `<p class="loading">…</p>`;
    try { await Promise.all([load(), loadReg()]); } catch (e) { app.innerHTML = `<p>${T("Could not load the data", "Die Daten konnten nicht geladen werden")}</p>`; return; }
    if (!location.hash.startsWith("#/loot" + (tab ? "/" + tab : ""))) return;
    return C[tab] ? explorer(tab, params) : overview();
  }

  /* horizontal bars: one series, one colour; value as text; the whole row is the button */
  function bars(rows, { fmt, href, click, max, cls = "" }) {
    const top = max || Math.max(1, ...rows.map((r) => Math.abs(r.v)));
    return `<div class="hb ${cls}">${rows.map((r, i) => `<${href ? `a href="${esc(href(r))}"` : `button type="button" data-i="${i}"`} class="hbr${r.on ? " on" : ""}" ${r.tip ? `data-tip="${esc(r.tip)}"` : ""}>
      <span class="hbl">${esc(r.label)}</span><span class="hbb"><i style="width:${Math.max(r.v ? .6 : 0, (Math.abs(r.v) / top) * 100)}%"></i></span><span class="hbv">${fmt(r.v, r)}</span></${href ? "a" : "button"}>`).join("")}</div>`;
  }
  function bindTips(root) {
    root.addEventListener("mousemove", (ev) => { const x = ev.target.closest("[data-tip]"); x ? tip(x.dataset.tip.split("\n").map(esc).join("<br>"), ev) : hideTip(); });
    root.addEventListener("mouseleave", hideTip);
  }

  /* ---------- explorer ---------- */
  function explorer(tab, params) {
    const c = C[tab], all = c.rows();
    const f = new Map(c.facets.map((x) => [x.id, new Set(params.getAll("f." + x.id))]));
    const ui = { q: params.get("q") || "", g: params.get("g") || c.def, m: params.get("m") || (c.value ? (tab === "geld" ? "sum" : "n") : "p"), jahr: params.get("jahr") === "1", gv: params.get("gv") === "1", shown: 100, sort: params.get("s") || "", open: new Set(), ff: {} };
    const sel = new Set();
    app.innerHTML = `<h1>${T("Liquid Loot", "Liquid Loot")}</h1>${head(tab)}
      <p class="prose small">${c.intro()}</p>
      <div class="sbar"><input id="lq" type="search" value="${esc(ui.q)}" placeholder="${tab === "geld" ? T("Search: wine, Grieb, powder…", "Suchen: Wein, Grieb, Pulver…") : tab === "beute" ? T("Search: ring, silk, horse…", "Suchen: Ring, Seide, Pferd…") : T("Search: name, trade, place…", "Suchen: Name, Beruf, Ort…")}" aria-label="${T("Search", "Suchen")}">
        ${c.value ? `<label class="small">${T("1 gulden =", "1 Gulden =")} <select id="lr"><option value="0">${T("rate in the sources", "Kurs der Quellen")}</option>${[20, 23, 23.333, 24, 25, 25.583, 30].map((s) => `<option value="${Math.round(s * 12)}" ${opt.rate === Math.round(s * 12) ? "selected" : ""}>${lib(Math.round(s * 12)).replace("1 lib ", "1 lib ")}</option>`).join("")}</select></label>` : ""}
        ${c.value ? `<label class="small"><input type="checkbox" id="lj" ${ui.jahr ? "checked" : ""}> ${tab === "geld" ? T("include annual accounts and Fugger money", "Jahrrechnungen und Fugger-Geld mitzählen") : T("include the jewels sold to the Fugger", "Kleinodien der Fugger mitzählen")}</label>` : ""}
        ${tab === "geld" ? `<label class="small"><input type="checkbox" id="lv" ${ui.gv ? "checked" : ""}> ${T("include transfers between officers", "Geldverkehr unter Amtsleuten mitzählen")}</label>` : ""}</div>
      <button type="button" class="ftoggle" id="ft">${T("Filters", "Filter")}</button>
      <div class="search"><aside class="facets" id="lf"></aside><section>
        <div id="ltiles" class="tiles"></div>
        <div class="grp"><label>${T("Group by", "Gruppieren nach")} <select id="lg">${c.groups.map((g) => `<option value="${g}" ${g === ui.g ? "selected" : ""}>${esc(c.facets.find((x) => x.id === g).label())}</option>`).join("")}</select></label>
          <label>${T("Measure", "Zählen")} <select id="lm">${(c.value ? [["sum", T("sum of values", "Summe der Werte")], ["n", T("number of records", "Anzahl Einträge")]] : [["p", T("persons", "Personen")], ["n", T("namings", "Nennungen")]]).map(([v, l]) => `<option value="${v}" ${v === ui.m ? "selected" : ""}>${l}</option>`).join("")}</select></label>
          <button type="button" class="linkish" id="lcg">${T("Groups as CSV", "Gruppen als CSV")}</button></div>
        <div id="lbars"></div>
        <div class="grp"><h2 id="lh"></h2><span id="lsel" class="small"></span><button type="button" class="linkish" id="lc">${T("Records as CSV", "Einträge als CSV")}</button></div>
        <div class="scroll"><table class="scores loott"><thead id="lth"></thead><tbody id="ltb"></tbody></table></div>
        <p><button type="button" class="linkish" id="lmore" hidden>${T("Show more", "Mehr anzeigen")}</button></p></section></div>`;
    const bar = $("lbars"); bindTips(bar);
    let rows = [], groups = [];
    const base = () => all.filter((r) => (ui.jahr || !LATE.has(r.c) || f.get("c").has(campName(r.c)) || tab === "leute") && (ui.gv || tab !== "geld" || r.k !== "Geldverkehr" || f.get("k").has("Geldverkehr")));
    const hay = (r) => r._h || (r._h = normText(c.text(r).filter(Boolean).join(" \n "), true).s);
    const pass = (r, skip) => c.facets.every((x) => x.id === skip || !f.get(x.id).size || f.get(x.id).has(x.get(r)));
    const measure = (rs) => (ui.m === "sum" ? rs.reduce((a, r) => a + (c.value(r) || 0), 0) : ui.m === "p" ? new Set(rs.map(c.person)).size : rs.length);
    const empty = () => T("not stated", "nicht genannt");
    function url() {
      const p = new URLSearchParams();
      if (ui.q) p.set("q", ui.q); if (ui.g !== c.def) p.set("g", ui.g); p.set("m", ui.m); if (ui.jahr) p.set("jahr", 1); if (ui.gv) p.set("gv", 1); if (ui.sort) p.set("s", ui.sort);
      for (const [k, s] of f) for (const v of s) p.append("f." + k, v);
      history.replaceState(null, "", `${location.pathname}${location.search}#/loot/${tab}?${p}`);
    }
    function draw() {
      url(); hideTip();
      const terms = parseQuery(ui.q, true), hits = base().filter((r) => terms.every((t) => hay(r).includes(t)));
      rows = hits.filter((r) => pass(r));
      /* facets: the counts each value would have with the other filters */
      $("lf").innerHTML = c.facets.map((x) => {
        const n = new Map(); for (const r of hits) if (pass(r, x.id)) { const v = x.get(r); n.set(v, (n.get(v) || 0) + 1); }
        for (const v of f.get(x.id)) if (!n.has(v)) n.set(v, 0);
        const ord = x.order && x.order(), w = (ui.ff[x.id] || "").toLowerCase();
        let vs = [...n.entries()].sort((a, b) => (ord ? ord.indexOf(a[0]) - ord.indexOf(b[0]) : b[1] - a[1] || a[0].localeCompare(b[0], "de")));
        const total = vs.length; if (w) vs = vs.filter(([v]) => v.toLowerCase().includes(w));
        const open = ui.open.has(x.id) || f.get(x.id).size || c.facets.indexOf(x) < 3;
        return `<details class="facet" data-f="${x.id}" ${open ? "open" : ""}><summary>${esc(x.label())}${f.get(x.id).size ? ` <span class="badge auto">${f.get(x.id).size}</span>` : ""}</summary>
          ${total > 14 ? `<input class="ffilter" type="search" data-ff="${x.id}" value="${esc(ui.ff[x.id] || "")}" placeholder="${T("filter", "filtern")}" aria-label="${T("Filter", "Filtern")} ${esc(x.label())}">` : ""}
          <ul>${vs.slice(0, 14).map(([v, k]) => `<li><label class="${k ? "" : "zero"}"><input type="checkbox" data-v="${esc(v)}" ${f.get(x.id).has(v) ? "checked" : ""}><span class="fl">${esc(v || empty())}</span><span class="fc">${num(k)}</span></label></li>`).join("")}</ul>${vs.length > 14 ? `<span class="small muted">+ ${num(vs.length - 14)}</span>` : ""}</details>`;
      }).join("") + `<p><button type="button" class="linkish" id="lreset">${T("Clear all filters", "Alle Filter löschen")}</button></p>`;
      /* headline figures */
      const tile = (l, v, s) => `<div class="tile"><span class="small muted">${l}</span><b>${v}</b>${s ? `<span class="small muted">${s}</span>` : ""}</div>`;
      const no = c.value ? rows.filter((r) => r.b && pence(r) == null).length : 0;
      if (tab === "geld") {
        const s = (t) => rows.filter((r) => r.t === t).reduce((a, r) => a + (pence(r) || 0), 0), a = s("aus"), e = s("ein");
        $("ltiles").innerHTML = tile(T("Entries", "Posten"), num(rows.length), no ? T(`${num(no)} in other coins, not added`, `${num(no)} in anderen Münzen, nicht mitgezählt`) : "") + tile(T("Spent", "Ausgegeben"), lib(a), "≈ " + gul(a)) + tile(T("Received", "Eingenommen"), lib(e), "≈ " + gul(e));
      } else if (tab === "beute") {
        const pr = rows.filter((r) => price(r) != null && r.ba !== "wert"), s = pr.reduce((a, r) => a + price(r), 0);
        $("ltiles").innerHTML = tile(T("Records", "Einträge"), num(rows.length)) + tile(T("With a price", "Mit Preis"), num(pr.length), rows.length ? `${Math.round((100 * pr.length) / rows.length)} %` : "") + tile(T("Sum of the prices", "Summe der Preise"), lib(s), "≈ " + gul(s)) + tile(T("Median price", "Mittlerer Preis (Median)"), pr.length ? lib(pr.map(price).sort((x, y) => x - y)[Math.floor(pr.length / 2)]) : "–");
      } else $("ltiles").innerHTML = tile(T("Persons", "Personen"), num(new Set(rows.map(c.person)).size), T("by name, campaign and group", "nach Name, Feldzug und Gruppe")) + tile(T("Namings", "Nennungen"), num(rows.length)) + tile(T("Hired for another", "Söldner für andere"), num(rows.filter((r) => r.fuer).length)) + tile(T("Groups", "Gruppen"), num(new Set(rows.map((r) => r.g).filter(Boolean)).size));
      /* groups */
      const gx = c.facets.find((x) => x.id === ui.g), m = new Map();
      for (const r of rows) { const v = gx.get(r); if (!m.has(v)) m.set(v, []); m.get(v).push(r); }
      const ord = gx.order && gx.order();
      groups = [...m.entries()].map(([v, rs]) => ({ key: v, label: v || empty(), v: measure(rs), n: rs.length, sum: c.value ? rs.reduce((a, r) => a + (c.value(r) || 0), 0) : 0, on: f.get(ui.g).has(v) }))
        .sort((a, b) => (ord ? ord.indexOf(a.key) - ord.indexOf(b.key) : (a.key === "") - (b.key === "") || b.v - a.v));
      const total = groups.reduce((a, g) => a + g.v, 0) || 1, lim = ui.allg ? groups.length : 20;
      bar.innerHTML = groups.length ? bars(groups.slice(0, lim).map((g) => ({ ...g, tip: `${g.label}\n${num(g.n)} ${P(g.n, c.one(), c.many(), c.one(), c.many())}${c.value ? `\n${lib(g.sum)} ≈ ${gul(g.sum)}` : ""}\n${((100 * g.v) / total).toFixed(1).replace(".", isDe() ? "," : ".")} %` })), { fmt: (v) => (ui.m === "sum" ? lib(v) : num(v)) })
        + (groups.length > lim ? `<p><button type="button" class="linkish" id="lallg">${T(`All ${num(groups.length)} groups`, `Alle ${num(groups.length)} Gruppen`)}</button></p>` : "") : `<p class="empty">${T("Nothing matches.", "Nichts passt.")}</p>`;
      /* table */
      const [sk, sd] = (ui.sort || "").split("."); let tr = rows.slice();
      if (sk) { const g = sk === "v" ? (r) => c.value(r) ?? -1 : sk === "c" ? (r) => D.campaigns.findIndex((x) => x.id === (r.c || "")) : (r) => String(r[sk] || "~").toLowerCase(); tr.sort((a, b) => { const x = g(a), y = g(b); return (typeof x === "number" ? x - y : x.localeCompare(y, "de")) * (sd === "d" ? -1 : 1); }); }
      $("lh").textContent = `${num(rows.length)} ${P(rows.length, c.one(), c.many(), c.one(), c.many())}`;
      $("lth").innerHTML = `<tr>${c.value ? "<th></th>" : ""}${c.cols.map(([k, l, , cl]) => `<th class="${cl || ""}"><button type="button" data-s="${k}">${l()}${sk === k ? (sd === "d" ? " ↓" : " ↑") : ""}</button></th>`).join("")}<th>${T("Source", "Quelle")}</th></tr>`;
      $("ltb").innerHTML = tr.slice(0, ui.shown).map((r) => `<tr>${c.value ? `<td><input type="checkbox" data-r="${all.indexOf(r)}" ${sel.has(r) ? "checked" : ""} aria-label="${T("add up", "zusammenzählen")}"></td>` : ""}${c.cols.map(([, , h, cl]) => `<td class="${cl || ""}">${h(r)}</td>`).join("")}<td class="small"><a href="${srcHref(r)}" title="${esc(titleOf(D.docs.get(r.d)))}">${T("photo", "Aufnahme")} ${r.n}, ${T("line", "Zeile")} ${r.l}</a></td></tr>`).join("");
      $("lmore").hidden = tr.length <= ui.shown;
      selection();
    }
    function selection() { const s = [...sel].reduce((a, r) => a + (c.value(r) || 0), 0); $("lsel").innerHTML = sel.size ? `<b>${T("Selection", "Auswahl")}: ${num(sel.size)} · ${lib(s)} ≈ ${gul(s)}</b> <button type="button" class="linkish" id="lclr">${T("clear", "aufheben")}</button>` : ""; }
    const csv = (name, hd, rs) => { const q = (x) => `"${String(x ?? "").replace(/"/g, '""')}"`; const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob(["﻿" + [hd, ...rs].map((r) => r.map(q).join(";")).join("\n")], { type: "text/csv;charset=utf-8" })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); };
    let t = null;
    $("lq").addEventListener("input", () => { clearTimeout(t); t = setTimeout(() => { ui.q = $("lq").value.trim(); ui.shown = 100; draw(); }, 180); });
    if ($("lr")) $("lr").addEventListener("change", () => { opt.rate = +$("lr").value; store.set("loot-rate", opt.rate); draw(); });
    if ($("lj")) $("lj").addEventListener("change", () => { ui.jahr = $("lj").checked; draw(); });
    if ($("lv")) $("lv").addEventListener("change", () => { ui.gv = $("lv").checked; draw(); });
    $("lg").addEventListener("change", () => { ui.g = $("lg").value; ui.allg = false; draw(); });
    $("lm").addEventListener("change", () => { ui.m = $("lm").value; draw(); });
    $("ft").addEventListener("click", () => $("lf").classList.toggle("shown"));
    $("lf").addEventListener("change", (ev) => { const b = ev.target.closest("[data-v]"); if (!b) return; const s = f.get(b.closest("[data-f]").dataset.f); b.checked ? s.add(b.dataset.v) : s.delete(b.dataset.v); ui.shown = 100; draw(); });
    $("lf").addEventListener("input", (ev) => { const i = ev.target.closest("[data-ff]"); if (!i) return; const k = i.dataset.ff, at = i.selectionStart; ui.ff[k] = i.value; draw(); const n = $("lf").querySelector(`[data-ff="${k}"]`); if (n) { n.focus(); n.setSelectionRange(at, at); } });
    $("lf").addEventListener("toggle", (ev) => { const d = ev.target.closest("[data-f]"); if (d) d.open ? ui.open.add(d.dataset.f) : ui.open.delete(d.dataset.f); }, true);
    $("lf").addEventListener("click", (ev) => { if (ev.target.id === "lreset") { f.forEach((s) => s.clear()); ui.q = ""; $("lq").value = ""; draw(); } });
    bar.addEventListener("click", (ev) => {
      if (ev.target.id === "lallg") { ui.allg = true; return draw(); }
      const b = ev.target.closest("[data-i]"); if (!b) return;
      const g = groups[+b.dataset.i], s = f.get(ui.g); s.has(g.key) ? s.delete(g.key) : s.add(g.key); draw();
    });
    $("lth").addEventListener("click", (ev) => { const b = ev.target.closest("[data-s]"); if (!b) return; const k = b.dataset.s; ui.sort = ui.sort === k + ".d" ? k + ".a" : ui.sort === k + ".a" ? "" : k + (k === "v" ? ".d" : ".a"); draw(); });
    $("ltb").addEventListener("change", (ev) => { const b = ev.target.closest("[data-r]"); if (!b) return; const r = all[+b.dataset.r]; b.checked ? sel.add(r) : sel.delete(r); selection(); });
    $("lsel").addEventListener("click", (ev) => { if (ev.target.id === "lclr") { sel.clear(); draw(); } });
    $("lmore").addEventListener("click", () => { ui.shown += 300; draw(); });
    $("lcg").addEventListener("click", () => csv(`${tab}-gruppen.csv`, [c.facets.find((x) => x.id === ui.g).label(), T("records", "Einträge"), ...(c.value ? [T("pence", "Pfennige"), "lib"] : [T("value", "Wert")])], groups.map((g) => [g.label, g.n, ...(c.value ? [Math.round(g.sum), (g.sum / 240).toFixed(2)] : [g.v])])));
    $("lc").addEventListener("click", () => {
      const keys = tab === "geld" ? ["t", "k", "w", "wer", "ort", "b"] : tab === "beute" ? ["w", "q", "a", "m", "v2", "wer", "von", "g", "ort", "b", "ba"] : ["wer", "g", "ga", "f", "fuer", "her"];
      const names = { t: "richtung", k: "zweck", w: tab === "geld" ? "wofuer" : "gegenstand", wer: "wer", ort: "ort", b: "betrag_quelle", q: "stueck", a: "objektart", m: "material", v2: "vorgang", von: "von_an", g: "gruppe", ba: "preisart", ga: "gruppenart", f: "funktion", fuer: "soeldner_fuer", her: "herkunft" };
      csv(`${tab}.csv`, ["feldzug", ...keys.map((k) => names[k]), ...(c.value ? ["pfennige"] : []), "dokument", "aufnahme", "zeile", "link"], rows.map((r) => [campName(r.c), ...keys.map((k) => r[k]), ...(c.value ? [c.value(r) == null ? "" : Math.round(c.value(r) * 2) / 2] : []), titleOf(D.docs.get(r.d)), r.n, r.l, location.origin + location.pathname + srcHref(r)]));
    });
    draw();
  }

  /* ---------- overview ---------- */
  const q = (o) => Object.entries(o).map(([k, v]) => [].concat(v).map((x) => `${encodeURIComponent(k)}=${encodeURIComponent(x)}`).join("&")).join("&");
  const sumBy = (rs, key, v) => { const m = new Map(); for (const r of rs) m.set(key(r), (m.get(key(r)) || 0) + v(r)); return [...m.entries()].sort((a, b) => b[1] - a[1]); };
  /* two columns of nodes and the bands between them */
  function sankey(links, left, right, fmt, linkHref) {
    const W = 900, H = Math.max(360, Math.max(left.length, right.length) * 30), nw = 10, gap = 8, x0 = 290, x1 = W - 240;
    const tot = links.reduce((a, l) => a + l.v, 0); if (!tot) return "";
    const lay = (ids, side) => { const k = (H - gap * (ids.length - 1)) / tot; let y = 0; return new Map(ids.map((id) => { const v = links.filter((l) => l[side] === id).reduce((a, l) => a + l.v, 0), o = { y, h: Math.max(1, v * k), v, at: 0, k }; y += o.h + gap; return [id, o]; })); };
    const A = lay(left, "a"), B = lay(right, "b");
    const out = links.filter((l) => l.v > 0).sort((p, r) => left.indexOf(p.a) - left.indexOf(r.a) || right.indexOf(p.b) - right.indexOf(r.b)).map((l) => {
      const a = A.get(l.a), b = B.get(l.b), h1 = l.v * a.k, h2 = l.v * b.k, y1 = a.y + a.at, y2 = b.y + b.at, m = (x0 + nw + x1) / 2; a.at += h1; b.at += h2;
      return `<a href="${esc(linkHref(l))}"><path class="sk-l" data-tip="${esc(`${l.a} → ${l.b}\n${fmt(l.v)}`)}" d="M${x0 + nw},${y1}C${m},${y1} ${m},${y2} ${x1},${y2}L${x1},${y2 + h2}C${m},${y2 + h2} ${m},${y1 + h1} ${x0 + nw},${y1 + h1}Z"/></a>`;
    }).join("");
    const lab = (M, x, anchor, dx) => { let last = -20; return [...M.entries()].map(([id, o]) => { const y = Math.max(o.y + o.h / 2, last + 15); last = y; return `<rect class="sk-n" x="${x}" y="${o.y}" width="${nw}" height="${o.h}" rx="2"/><text x="${x + dx}" y="${y}" dy=".35em" text-anchor="${anchor}">${esc(id)} <tspan class="sk-v">${esc(fmt(o.v))}</tspan></text>`; }).join(""); };
    return `<div class="scroll"><svg class="sankey" viewBox="0 -8 ${W} ${H + 24}" role="img" aria-label="${T("Flow from campaigns to purposes", "Fluss von den Feldzügen zu den Zwecken")}">${out}${lab(A, x0, "end", -8)}${lab(B, x1, "start", nw + 8)}</svg></div>`;
  }
  function overview() {
    const g = C.geld.rows(), war = g.filter((r) => !["jahr", "fugger", ""].includes(r.c) && r.k !== "Geldverkehr"), aus = war.filter((r) => r.t === "aus"), ein = war.filter((r) => r.t === "ein");
    const S = (rs) => rs.reduce((a, r) => a + (pence(r) || 0), 0);
    const be = C.beute.rows().filter((r) => !LATE.has(r.c)), le = C.leute.rows();
    /* 1 costs */
    const camps = D.campaigns.filter((c) => aus.some((r) => r.c === c.id)), cn = camps.map((c) => campName(c.id));
    const kats = sumBy(aus, (r) => r.k, (r) => pence(r) || 0), top = kats.slice(0, 11).map((x) => x[0]), rest = T("everything else", "alles Übrige");
    const lk = new Map(); for (const r of aus) { const a = campName(r.c), b = top.includes(r.k) ? r.k : rest, k = a + "\u0000" + b; lk.set(k, (lk.get(k) || 0) + (pence(r) || 0)); }
    const links = [...lk.entries()].map(([k, v]) => ({ a: k.split("\u0000")[0], b: k.split("\u0000")[1], v }));
    const right = [...top, ...(links.some((l) => l.b === rest) ? [rest] : [])];
    /* 2 liquidity: of the pieces whose fate is told, how many turned into money */
    const MON = new Set(["verkauft", "gekauft", "versetzt"]), known = be.filter((r) => !["gesehen", "besessen", "verloren"].includes(r.v2));
    const arts = sumBy(known, (r) => r.a, () => 1).filter((x) => x[1] >= 8).map(([a, n]) => { const rs = known.filter((r) => r.a === a), m = rs.filter((r) => MON.has(r.v2)).length, pr = rs.filter((r) => r.ba !== "wert" && price(r) != null).map(price).sort((x, y) => x - y); return { label: a, v: (100 * m) / n, n, m, med: pr.length >= 5 ? pr[Math.floor(pr.length / 2)] : null }; }).sort((a, b) => b.v - a.v);
    const arts2 = sumBy(be, (r) => r.a, () => 1).map(([a]) => a), cell = (a, v) => be.filter((r) => r.a === a && r.v2 === v).length, mx = Math.max(1, ...arts2.flatMap((a) => VORGANG.map((v) => cell(a, v))));
    /* 3 rate, 4 jewels */
    const rated = D.campaigns.filter((c) => c.src), fg = g.filter((r) => r.c === "fugger");
    const pay = fg.filter((r) => r.d === "finanz-t1_02" && r.t === "ein"), abl = fg.filter((r) => r.d === "finanz-t1_02" && r.k === "Ablösung von Schulden" && r.t === "aus");
    const cred = sumBy(abl, (r) => nm(r) || T("not stated", "nicht genannt"), (r) => pence(r) || 0);
    /* 5 annual accounts */
    const guilds = sumBy([...new Map(le.filter((r) => r.ga === "Zunft" || r.ga === "Kleinbasel").map((r) => [C.leute.person(r), r])).values()], (r) => r.g, () => 1);
    const chk = D.check, tile = (l, v, s, h) => `<a class="tile" href="${h}"><span class="small muted">${l}</span><b>${v}</b><span class="small muted">${s}</span></a>`;
    const kq = (k) => "#/loot/geld?m=sum&" + q({ "f.t": T(...FLOW.aus), "f.k": k });
    app.innerHTML = `<h1>Liquid Loot</h1>${head("")}
      <div class="prose"><p>${T("What did the war cost Basel, what did it bring in, and how did silver plate, silk and horses turn into money? The workbench takes the files apart into single entries you can search, group and add up. Each one leads back to its line in the source.",
        "Was kostete Basel der Krieg, was brachte er ein, und wie wurden aus Silberplatten, Seide und Pferden Geld? Die Werkbank zerlegt die Akten in einzelne Einträge, die sich suchen, gruppieren und zusammenzählen lassen. Jeder führt zu seiner Zeile in der Quelle zurück.")}</p></div>
      <div class="tiles">${tile(T("Spent on campaigns", "Ausgaben für die Feldzüge"), lib(S(aus)), `${num(aus.length)} ${T("entries", "Posten")} · ≈ ${gul(S(aus))}`, "#/loot/geld?m=sum&" + q({ "f.t": T(...FLOW.aus), "f.c": cn }))}
        ${tile(T("Received on campaigns", "Einnahmen auf den Feldzügen"), lib(S(ein)), `${num(ein.length)} ${T("entries", "Posten")}`, "#/loot/geld?m=sum&" + q({ "f.t": T(...FLOW.ein), "f.c": cn }))}
        ${tile(T("Booty", "Beute"), num(be.length), T("records of pieces and lots", "Einträge zu Stücken und Losen"), "#/loot/beute")}
        ${tile(T("Men", "Leute"), num(new Set(le.map(C.leute.person)).size), T("by name, campaign and group", "nach Name, Feldzug und Gruppe"), "#/loot/leute")}</div>

      <h2>${T("1. What the war cost", "1. Was der Krieg kostete")}</h2>
      <p class="small muted prose">${T("From the campaign to the purpose. Only what the surviving accounts list; transfers between officers are left out. Click a band for its entries.", "Vom Feldzug zum Zweck. Nur was die erhaltenen Rechnungen aufführen; Übergaben unter Amtsleuten sind weggelassen. Ein Klick auf ein Band öffnet seine Posten.")}</p>
      <div id="sk">${sankey(links, cn, right, lib, (l) => "#/loot/geld?m=sum&" + q({ "f.t": T(...FLOW.aus), "f.c": l.a, ...(l.b === rest ? {} : { "f.k": l.b }) }))}</div>

      <h2>${T("2. How liquid the booty was", "2. Wie flüssig die Beute war")}</h2>
      <p class="small muted prose">${T("Of the pieces whose fate the witnesses tell: the share that was bought, sold or pawned, by kind of object. The rest was kept, given away or handed in. Beside it the median price where at least five are known.", "Von den Stücken, deren Schicksal die Zeugen erzählen: der Anteil, der gekauft, verkauft oder versetzt wurde, nach Objektart. Der Rest wurde behalten, verschenkt oder abgeliefert. Daneben der mittlere Preis (Median), wo mindestens fünf bekannt sind.")}</p>
      <div id="liq">${bars(arts.map((a) => ({ ...a, tip: `${a.label}\n${T(`${a.m} of ${a.n} turned into money`, `${a.m} von ${a.n} zu Geld gemacht`)}${a.med != null ? `\n${T("median price", "mittlerer Preis")} ${lib(a.med)}` : ""}` })), { fmt: (v, r) => `${Math.round(v)} % <span class="muted small">${r.med != null ? lib(r.med) : ""}</span>`, href: (r) => "#/loot/beute?m=n&g=v&" + q({ "f.a": r.label }), max: 100, cls: "wide" })}</div>
      <details class="small"><summary>${T("All kinds of object by what happened to them", "Alle Objektarten nach Vorgang")}</summary><div class="scroll"><table class="scores heatt"><thead><tr><th></th>${VORGANG.map((v) => `<th>${esc(v)}</th>`).join("")}</tr></thead><tbody>${arts2.map((a) => `<tr><th>${esc(a)}</th>${VORGANG.map((v) => { const n = cell(a, v); return `<td style="--h:${n ? 8 + Math.round((62 * n) / mx) : 0}%">${n ? `<a href="#/loot/beute?m=n&${q({ "f.a": a, "f.v": v })}">${num(n)}</a>` : ""}</td>`; }).join("")}</tr>`).join("")}</tbody></table></div></details>

      <h2>${T("3. What a gulden cost", "3. Was ein Gulden kostete")}</h2>
      <p class="small muted prose">${T("The accounts name the rate at which gulden were exchanged for Basel small money. It climbs from 23 ß in the summer of 1475 to 25 ß 7 d in the winter of 1476/77: a man paid in small money got less and less gold for it.", "Die Rechnungen nennen den Kurs, zu dem Gulden in Basler Münze gewechselt wurden. Er klettert von 23 ß im Sommer 1475 auf 25 ß 7 d im Winter 1476/77: Wer in Münze bezahlt wurde, bekam dafür weniger Gold.")}</p>
      <div class="scroll"><table class="scores"><thead><tr><th>${T("Campaign", "Feldzug")}</th><th>${T("1 gulden in the sources", "1 Gulden in den Quellen")}</th><th>${T("rate used here", "hier verwendet")}</th></tr></thead><tbody>${rated.map((c) => `<tr><td>${esc(campName(c.id))}</td><td><a href="${docHref(c.src[0])}">${esc(T(c.src[1].replace(" bis ", " to "), c.src[1]))}</a></td><td class="n">${lib(c.rate)}</td></tr>`).join("")}</tbody></table></div>

      <h2>${T("4. Jewels into debt relief", "4. Aus Kleinodien wird Schuldentilgung")}</h2>
      <p class="small muted prose">${T(`In 1502 the city debated how to sell its jewels. From 1504 the Fugger paid 40,200 gulden for them in instalments. The register of the «secret matter» shows where the money went: Basel bought back the interest it owed. Below, the creditors with the largest sums (${num(abl.length)} redemptions).`, `1502 beriet die Stadt, wie sie ihre Kleinodien verkaufen solle. Ab 1504 zahlten die Fugger dafür in Raten 40'200 Gulden. Das Register der «heimlichen Sache» zeigt, wohin das Geld ging: Basel löste Zinsen ab, die es schuldete. Unten die Gläubiger mit den grössten Summen (${num(abl.length)} Ablösungen).`)} <a href="${docHref("finanz-t1_02")}">${T("To the register", "Zum Register")}</a></p>
      <div id="crd">${bars(cred.slice(0, 15).map(([l, v]) => ({ label: l, v, tip: `${l}\n${lib(v)} ≈ ${gul(v, 276)}` })), { fmt: (v) => gul(v, opt.rate || 276), href: (r) => "#/loot/geld?m=sum&" + q({ "f.c": campName("fugger"), "f.w": r.label === T("not stated", "nicht genannt") ? "" : r.label }), cls: "wide" })}</div>

      <h2>${T("5. Who marched", "5. Wer mitzog")}</h2>
      <p class="small muted prose">${T("Men listed under a Basel guild or one of the three societies of Kleinbasel, all campaigns together. The lists do not survive for every campaign, so the figures show the lists, not the army.", "Männer, die unter einer Basler Zunft oder einer der drei Gesellschaften Kleinbasels geführt werden, alle Feldzüge zusammen. Nicht für jeden Feldzug sind Listen erhalten; die Zahlen zeigen darum die Listen, nicht das Heer.")}</p>
      <div id="gld">${bars(guilds.map(([l, v]) => ({ label: l, v })), { fmt: (v) => num(v), href: (r) => "#/loot/leute?m=p&g=c&" + q({ "f.g": r.label }), cls: "wide" })}</div>

      <h2>${T("How far the figures carry", "Wie weit die Zahlen tragen")}</h2>
      <ul class="prose">
        <li>${T("The entries were taken from the uncorrected reading by a language model. Nobody has checked them one by one.", "Ein Sprachmodell hat die Einträge aus der unkorrigierten Lesung gezogen. Niemand hat sie einzeln geprüft.")}</li>
        ${chk ? `<li>${T(`The scribes added up themselves. Of ${num(chk.n)} sums in the accounts, the entries found here reach ${num(chk.p1)} to within 1 % and ${num(chk.p5)} to within 5 %.`, `Die Schreiber haben selbst gerechnet. Von ${num(chk.n)} Summen in den Rechnungen treffen die hier gefundenen Posten ${num(chk.p1)} auf 1 % genau und ${num(chk.p5)} auf 5 % genau.`)}</li>` : ""}
        <li>${T("The Fugger register closes with 39,623 gulden received and 39,670 spent. The entries here give 39,624 and, with pounds at 23 ß to the gulden, 39,726.", "Das Fugger-Register schliesst mit 39'623 Gulden Einnahmen und 39'670 Ausgaben. Die Posten hier ergeben 39'624 und, das Pfund zu 23 ß auf den Gulden gerechnet, 39'726.")}</li>
        <li>${T("Where original and transcription give the same text, only the transcription counts. Crossed-out entries do not count.", "Wo Original und Abschrift denselben Text geben, zählt nur die Abschrift. Gestrichenes zählt nicht.")}</li>
        <li>${T("Gulden are converted at the rate of each campaign's sources, 29 plappart to the gulden as in Grieb's account. Where no rate is known (Neuss, Pontarlier, spring 1475) 23 ß are assumed. Blancken, rappen, krützer and Haller pounds stay unconverted and out of the sums.", "Gulden sind zum Kurs der Quellen des jeweiligen Feldzugs umgerechnet, 29 Plappart auf den Gulden wie in der Rechnung Griebs. Wo kein Kurs bekannt ist (Neuss, Pontarlier, Frühjahr 1475), sind 23 ß angenommen. Blancken, Rappen, Krützer und Haller-Pfund bleiben unverrechnet und fehlen in den Summen.")}</li>
        <li>${T("The witnesses often name the same piece. The number of records is not the number of pieces.", "Die Zeugen nennen oft dasselbe Stück. Die Zahl der Einträge ist nicht die Zahl der Stücke.")}</li>
      </ul>`;
    ["sk", "liq", "crd"].forEach((i) => $(i) && bindTips($(i)));
  }

  /* ---------- map: mentions, money, booty, origin ---------- */
  const LAYERS = { m: () => T("Mentions", "Nennungen"), geld: () => T("Money spent", "Ausgaben"), beute: () => T("Booty", "Beute"), her: () => T("Origin of the men", "Herkunft der Leute") };
  async function mapPage(el, geo) {
    await load().catch(() => null);
    if (!el.isConnected) return;
    if (!D) return drawMap(el, geo);
    const p = new URLSearchParams(location.hash.split("?")[1] || ""), ui = { l: p.get("l") || "m", c: p.get("c") || "" };
    $("maplayers").innerHTML = `<span class="seg" role="group" aria-label="${T("Layer", "Ebene")}">${Object.entries(LAYERS).map(([k, l]) => `<button type="button" data-l="${k}">${l()}</button>`).join("")}</span>
      <select id="mc" aria-label="${T("Campaign", "Feldzug")}"><option value="">${T("all campaigns", "alle Feldzüge")}</option>${D.campaigns.filter((c) => c.id).map((c) => `<option value="${c.id}" ${c.id === ui.c ? "selected" : ""}>${esc(campName(c.id))}</option>`).join("")}</select>`;
    const docsOf = (c) => new Set([...D.geld, ...D.beute, ...D.leute].filter((r) => r.c === c).map((r) => r.d));
    const draw = () => {
      history.replaceState(null, "", `${location.pathname}${location.search}#/places?l=${ui.l}${ui.c ? "&c=" + ui.c : ""}`);
      $("maplayers").querySelectorAll("[data-l]").forEach((b) => { b.classList.toggle("on", b.dataset.l === ui.l); b.setAttribute("aria-pressed", b.dataset.l === ui.l); });
      const by = new Map(), add = (n, r, v) => { if (!n) return; const o = by.get(n) || { v: 0, n: 0, w: new Map() }; o.v += v; o.n++; const w = ui.l === "geld" ? r.k : ui.l === "beute" ? r.a : r.g || ""; if (w) o.w.set(w, (o.w.get(w) || 0) + (ui.l === "geld" ? v : 1)); by.set(n, o); };
      let note = "", fmt = (o) => num(o.v), what = "", href;
      if (ui.l === "m") { const ds = ui.c ? docsOf(ui.c) : null; for (const e of geo) { const n = ds ? e.p.filter((x) => ds.has(x[0])).length : e.m; if (n) by.set(e.n, { v: n, n, w: new Map() }); } note = T("Circles: how often the readings name the place. Click one for its passages.", "Kreise: wie oft die Lesungen den Ort nennen. Ein Klick öffnet die Stellen."); what = T("mentions", "Nennungen"); href = (e) => entryHref(e.id); }
      else {
        const ok = (r) => !r.x && (ui.c ? r.c === ui.c : !LATE.has(r.c));
        if (ui.l === "geld") { for (const r of D.geld) if (ok(r) && r.t === "aus" && r.k !== "Geldverkehr") { const v = pence(r); if (v != null) add(r.ort, r, v); } fmt = (o) => lib(o.v); note = T("Circles: what the accounts spent at the place. Only entries that name a place count.", "Kreise: was die Rechnungen am Ort ausgaben. Nur Posten, die einen Ort nennen, zählen."); href = (e) => "#/loot/geld?m=sum&" + q({ "f.o": e.n, ...(ui.c ? { "f.c": campName(ui.c) } : {}) }); }
        if (ui.l === "beute") { for (const r of D.beute) if (ok(r)) add(r.ort, r, 1); note = T("Circles: pieces of booty taken, bought or sold at the place.", "Kreise: Beutestücke, die am Ort genommen, gekauft oder verkauft wurden."); what = T("records", "Einträge"); href = (e) => "#/loot/beute?m=n&" + q({ "f.o": e.n, ...(ui.c ? { "f.c": campName(ui.c) } : {}) }); }
        if (ui.l === "her") { const seen = new Set(); for (const r of D.leute) if (ok(r) && r.her && !seen.has(C.leute.person(r))) { seen.add(C.leute.person(r)); add(r.her, r, 1); } note = T("Circles: men who are named after the place.", "Kreise: Männer, die nach dem Ort genannt sind."); what = T("men", "Leute"); href = (e) => "#/loot/leute?m=p&" + q({ "f.h": e.n, ...(ui.c ? { "f.c": campName(ui.c) } : {}) }); }
      }
      const es = geo.filter((e) => by.has(e.n)), mx = Math.max(1, ...es.map((e) => by.get(e.n).v)), off = [...by.entries()].filter(([n]) => !geo.some((e) => e.n === n));
      $("mapnote").textContent = `${note} ${num(es.length)} ${P(es.length, "place", "places", "Ort", "Orte")}${off.length ? T(`, ${num(off.length)} more without coordinates`, `, ${num(off.length)} weitere ohne Koordinaten`) : ""}.`;
      if (!es.length) { window.SBB.destroyMap(); el.innerHTML = `<p class="empty" style="padding:16px">${T("No place on the map for this choice.", "Für diese Auswahl liegt kein Ort auf der Karte.")}</p>`; return; }
      el.innerHTML = "";
      drawMap(el, es, false, { r: (e) => 4 + 26 * Math.sqrt(by.get(e.n).v / mx), href, cls: () => (ui.l === "m" ? "" : "ly"),
        tip: (e) => { const o = by.get(e.n), w = [...o.w.entries()].sort((a, b) => b[1] - a[1]).slice(0, 4); return `<b>${esc(e.n)}</b> · ${fmt(o)} ${what}${w.length ? "<br>" + w.map(([k, v]) => `${esc(k)}: ${ui.l === "geld" ? lib(v) : num(v)}`).join("<br>") : ""}`; } });
    };
    $("maplayers").addEventListener("click", (ev) => { const b = ev.target.closest("[data-l]"); if (b) { ui.l = b.dataset.l; draw(); } });
    $("mc").addEventListener("change", () => { ui.c = $("mc").value; draw(); });
    draw();
  }
  window.LOOT = { show, map: mapPage };
})();
