"""Links from our files to the editions -> data/crossrefs.json (documents), registers/links.json (persons, places)

    python scripts/crossrefs.py REPOS      # REPOS: folder with the checkouts named below

EA    Amtliche Sammlung der ältern Eidgenössischen Abschiede, read anew   (ea_print_pages)
SSRQ  printed volumes of the Sammlung Schweizerischer Rechtsquellen       (ssrq_print_pages)
QW    Quellenwerk zur Entstehung der Schweizerischen Eidgenossenschaft    (qw_print_pages): III/3 is the chronicle of
      Petermann Etterlin, who was at Jougne, Grandson and Murten; III/1 the White Book of Sarnen. Places through the concordance
      of qw_print: QW_LINKS
KF    Urkunden und Akten des Klosters Königsfelden                        (normalised in vernetzte-vormoderne/data/norm/kf)
SG    Missiven of St Gall                                                 (sg-missiven-data)

Documents: chosen and described by hand in data/crossrefs_hand.json after reading both sides; this script checks that the piece
exists, and takes title, date and the quoted passage from it. "direkt": the piece deals with the matter of our document,
"umfeld": with the same campaign or the same question, "möglich": the connection is a guess.
Persons: by hand in registers/links_hand.json, checked for existence.
Places: by rule, the same spot (2 km) and a name that begins alike.
Run register.py and build_site.py afterwards.
"""
import collections, html, json, math, re, sys, unicodedata
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "scripts"))
from register_keys import person_key  # noqa: E402
REPOS = Path(sys.argv[1]); QW_LINKS = Path(sys.argv[2]) if len(sys.argv) > 2 else None
EA, SSRQ, QW, KF, SG = "https://thodel.github.io/ea_print_pages/", "https://thodel.github.io/ssrq_print_pages/", "https://thodel.github.io/qw_print_pages/", "https://koenigsfelden.sources-online.org/detail.html?ref=", "https://dhbern.github.io/sg-missiven-data/"
js = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
txt = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s.replace("<br>", " ")))).strip()


def cut(t, start=None, n=330):
    if start:
        i = t.find(start)
        if i < 0:
            sys.exit(f"passage not found: {start!r}")
        t = ("… " if i else "") + t[i:]
    if len(t) > n:
        e = max(t.rfind(x, 120, n) for x in (". ", "; "))
        t = t[:e + 1] if e > 0 else t[:t.rfind(" ", 0, n)]
        t += " …"
    return re.sub(r"(?<=[.!?]) \d{1,3}$", "", re.sub(r"\s+([.,;:)])", r"\1", t))


NEW = lambda s: s.replace("October", "Oktober").replace("December", "Dezember").replace("Lucern", "Luzern").replace("Constanz", "Konstanz")   # the spelling of 1863, for place and date only
DOCS = {x["id"] for x in js(ROOT / "data/documents.json")["documents"]}
EAD = {d[0]: d for d in js(REPOS / "ea_print_pages/s/documents.json")}; SGI = {x["id"]: x for x in js(REPOS / "sg-missiven-data/site/data/index.json")}
out = []
for x in js(ROOT / "data/crossrefs_hand.json"):
    if bad := set(x["docs"]) - DOCS:
        sys.exit(f"unknown document {bad}")
    to = x["to"]; o = {k: x[k] for k in ("docs", "grade", "de", "en")}
    if to.startswith("EA_"):
        vol, n = to.split("-", 1); d = EAD[to]; rel = f"v/{vol}/d/{n}.html"; h = (REPOS / "ea_print_pages" / rel).read_text(encoding="utf-8")
        items = {txt(a).rstrip("."): txt(b) for a, b in re.findall(r'<div class="item[^"]*"[^>]*>(?:<b class=sig>(.*?)</b>)?(.*?)</div>', h, re.S)}
        meta = txt(re.search(r'<p class="meta">(.*?)</p>', h, re.S)[1]).split(" · "); h1 = txt(re.search(r"<h1>.*?</span>(.*?)</h1>", h, re.S)[1])
        where = h1 if re.match(r"1\d\d\d", meta[0]) else meta[0]
        vl = vol.replace("_", " ", 1).replace("_", "/")
        o.update({"src": "EA", "label": f"{vl} Nr. {d[3]}{' ' + x['item'] if x.get('item') else ''}" if d[2] == "edition" else f"{vl} Beilage {d[3]}", "when": NEW(re.sub(r" \(.*", "", d[5])), "where": NEW(where), "url": EA + rel})
        if x.get("item"):
            if x["item"] not in items:
                sys.exit(f"{to}: no item {x['item']}")
            o["q"] = cut(items[x["item"]], x.get("from"))
        else:
            o["title"] = h1
    elif to.startswith("QW_"):
        vol, n = to.split("/"); h = next(d[n] for f in sorted((REPOS / f"qw_print_pages/v/{vol}/s").glob("*.json")) if n in (d := js(f)))
        t = txt(re.sub(r"(?s)<aside.*", "", re.sub(r"(?s)<sup.*?</sup>|<br>", " ", h.replace("ſ", "s")))); t = re.sub(r"\[S\. \d+\] ?", "", re.sub(r"- (?=[a-zß])", "", t)).split(" Textkritischer Apparat")[0]
        o.update({"src": "QW", "label": f"QW {vol[3:].replace('_', '/')} Nr. {n.replace('doc-', '')}", "title": {"QW_III_3": "Petermann Etterlin, Kronica (1507)", "QW_III_1": "Das Weisse Buch von Sarnen"}[vol], "when": "", "where": "",
                  "url": f"{QW}v/{vol}/s.html#{n}", **({"q": cut(t, x["from"], 420)} if x.get("from") else {})})
    elif to.startswith("SG_"):
        s = SGI["stasg_missiv_" + to[3:].zfill(5)]
        o.update({"src": "SG", "label": f"StadtASG Missive {to[3:]}", "when": s["date"], "where": "", "q": s["regest"], "url": f"{SG}#/letter/{s['id']}"})
    else:
        vol, n = to.split("/", 1) if not to.startswith("BE_II_11/") else ("BE_II_11", to.split("/")[1]); rel = f"v/{vol}/d/{n}.html"
        h = (REPOS / "ssrq_print_pages" / rel).read_text(encoding="utf-8").split("<main", 1)[1]
        h1 = re.search(r'<h1>(.*?)</h1>', h, re.S)[1]; meta = txt(re.search(r'<p class="meta">(.*?)</p>', h, re.S)[1]).split(" · ")
        t = re.sub(r"\s\d{1,2}\s(?=\S)", " ", txt(h)); t = re.sub(r" ?- (?=[a-zäöüß])", "", re.sub(r"\^\d+|\^[a-z](-(?= ))?|S\. \d+ Seite Viewer ↗", "", t))
        ti = txt(re.sub(r'<span class="no">.*?</span>', "", h1))
        o.update({"src": "SSRQ", "label": f"SSRQ {re.sub('_', ' ', vol, count=1).replace('_', '/')} Nr. {n}", "title": ti, "when": meta[0], "where": "", "url": SSRQ + rel})
        if x.get("from"):
            o["q"] = cut(re.sub(r"\s+", " ", t), x["from"], 260)
    if o.get("q") and o["src"] != "SG":
        w = [v for v in re.sub(r"[…]", " ", o["q"]).split() if v][:6]      # browsers scroll to the passage
        if o["src"] == "EA":
            from urllib.parse import quote
            o["url"] += "#:~:text=" + quote(" ".join(w), safe="")
    out.append(o)
(ROOT / "data/crossrefs.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(out), "pieces,", sum(len(x["docs"]) for x in out), "links from", len({d for x in out for d in x["docs"]}), "documents", dict(collections.Counter(x["src"] for x in out)), dict(collections.Counter(x["grade"] for x in out)))

# persons
links = {"person": {}, "place": {}}; known = {r[3]: r[0] for r in js(REPOS / "ssrq_print_pages/r/index.json")}   # the numbers may change with a build: the label is checked too
kfp = {json.loads(l)["local_id"] for l in (REPOS / "vernetzte-vormoderne/data/norm/kf/persons.jsonl").read_text(encoding="utf-8").splitlines()}
for x in js(ROOT / "registers/links_hand.json")["persons"]:
    L = []
    for u in x.get("ea", []):
        f, _, a = u.partition("#"); h = (REPOS / "ea_print_pages" / f).read_text(encoding="utf-8")
        if a and f'id="{a}"' not in h:
            sys.exit(f"{x['name']}: {u} missing")
        L.append(["EA", "Gesandte" if "gesandte" in f else "Register" if "/persons/" in f else "Abschied", EA + u])
    for u in x.get("ssrq", []):
        u, _, lab = u.partition("|")
        if known.get(u) != lab:
            sys.exit(f"{x['name']}: {u} is now {known.get(u)!r}, not {lab!r}")
        L.append(["SSRQ", "Register", f"{SSRQ}r/eintrag.html#{u}"])
    for u in x.get("kf", []):
        if u not in kfp:
            sys.exit(f"{x['name']}: {u} missing")
        L.append(["KF", "Register", KF + u])
    links["person"][person_key(x["name"])] = {"name": x["name"], "grade": x["grade"], "why": x["why"], "links": L}

# places
fold = lambda s: re.sub(r"[^a-z]", "", "".join(c for c in unicodedata.normalize("NFKD", s.lower().replace("ß", "ss")) if not unicodedata.combining(c)).replace("c", "k").replace("th", "t").replace("y", "i"))
km = lambda a, b: math.hypot((a[0] - b[0]) * 111.2, (a[1] - b[1]) * 111.2 * math.cos(math.radians(a[0])))
pool = {"EA": [(p[1], (p[2], p[3]), p[4], EA + p[8]) for p in js(REPOS / "ea_print_pages/k/places.json") if p[2]],
        "SSRQ": [(p[1], (p[2], p[3]), p[4], f"{SSRQ}r/eintrag.html#{p[0]}") for p in js(REPOS / "ssrq_print_pages/k/places.json") if p[2] and p[0] in known],
        "KF": [(p["name"], (p["lat"], p["lon"]), p["docs"], KF + p["local_id"]) for p in map(json.loads, (REPOS / "vernetzte-vormoderne/data/norm/kf/places.jsonl").read_text(encoding="utf-8").splitlines()) if p.get("lat")]}
if QW_LINKS:
    pool["QW"] = [(v["name"], (v["lat"], v["lon"]), 1, f"{QW}g/index.html#{k}") for k, v in js(QW_LINKS).items() if v.get("lat") and v.get("name")]
elif (ROOT / "registers/links.json").exists():
    sys.exit("give the concordance of qw_print (links.json) as second argument, or the links to the QW are lost")
NO = re.compile(r"(?i)^(amt|vogtei|landvogtei|kloster|gemeine?|stift|bistum|bischof|bezirk|kt\.|kanton)\b|, ?(amt|vogtei|landvogtei|kloster|klöster|stift|bistum|herrschaft|grafschaft|canton|bischöfe|hochstift|priorat|schloß|schlacht)")
NOT = js(ROOT / "registers/links_hand.json")["places_not"]
OLD = {"konstanz": "konstanz", "neukatel": "neuenburg", "nekatel": "neuenburg", "biel": "biel"}
for e in js(ROOT / "registers/places.json")["entries"].values():
    if not e.get("geo") or re.search(r"nicht bestimmt|wohl", e["name"]):
        continue
    names = {fold(re.sub(r"\(.*?\)", "", e["name"]))} | {fold(x) for x in re.findall(r"\((.*?)\)", e["name"])}; names |= {OLD[n] for n in names if n in OLD}
    L = []
    for src, ps in pool.items():
        if [e["name"], src] in NOT or [e["name"], "*"] in NOT:
            continue
        c = [p for p in ps if km(p[1], e["geo"]) < 2 and not NO.search(p[0]) and any(len(n) > 2 and fold(re.split(r"[,(/]", p[0])[0])[:3] == n[:3] for n in names)]
        if c:
            b = max(c, key=lambda p: (fold(re.split(r"[,(/]", p[0])[0]) in names, p[2])); L.append([src, b[0], b[3]])
    if L:
        links["place"][e["name"]] = {"links": L}
(ROOT / "registers/links.json").write_text(json.dumps(links, ensure_ascii=False, indent=0), encoding="utf-8")
print(len(links["person"]), "persons,", len(links["place"]), "places", dict(collections.Counter(l[0] for x in links["place"].values() for l in x["links"])))
