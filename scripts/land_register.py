"""Find the men of our lists in the Historical Land Register of Basel -> registers/hgb.json

    python scripts/land_register.py CACHE      # CACHE: folder for the four files of the site, fetched when missing

Source: Basler Liegenschaften 1400-1700 Interaktiv (github.com/DHBern/basler-liegenschaften-interaktiv), which holds the
persons and the text of 75,000 index cards. Its person numbers may change with every build, the numbers of dossier and card do
not; so the dossier, the card (without the date of the export at its end), the year and the text are kept. The site opens them at
#dossier=...&card=...

A man is linked when (1) forename and surname agree after folding (register_keys.person_key), (2) a card of 1460-1495 names him
and (3) the trade on his cards belongs to the guild, or is the trade, under which our lists have him. The name alone is not
enough: it also finds 13 % of the Confederates. Trade and guild: zuenfte.tsv of the site.
Grade «wahrscheinlich»; «möglich» when the nearest card lies before 1464 or after 1488, or by hand. By hand in
registers/person_names.json, "hgb": "drop" (name: reason), "possible" (name: reason), "not" (name: dossiers of somebody else).
Run it again after economy/economy.json has changed, then register.py and build_site.py.
"""
import collections, json, random, re, sys, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "scripts"))
from register_keys import person_key  # noqa: E402
SITE = "https://dhbern.github.io/basler-liegenschaften-interaktiv/"
FILES = {"actors.json": "prepare_data/actors.json", "documents.json": "prepare_data/documents.json", "geo.json": "prepare_data/geometries.geojson", "zuenfte.tsv": "prepare_data/zuenfte.tsv"}
A0, A1, NEAR, MAXC = 1460, 1495, (1464, 1488), 6
cache = Path(sys.argv[1])
for f, u in FILES.items():
    if not (cache / f).exists():
        cache.mkdir(parents=True, exist_ok=True); urllib.request.urlretrieve(SITE + u, cache / f)
js = lambda f: json.loads((cache / f).read_text(encoding="utf-8"))
ACT, DOC = js("actors.json"), js("documents.json"); ADR = {f["properties"]["id"]: f["properties"].get("adrs") or "" for f in js("geo.json")["features"]}
HAND = json.loads((ROOT / "registers/person_names.json").read_text(encoding="utf-8")).get("hgb", {})
hand = {k: {person_key(n): v for n, v in HAND.get(k, {}).items()} for k in ("drop", "possible", "not")}
# guild of the site -> name of the guild in our lists
GUILD = {"Metzger": "Metzger", "Rebleuten": "Rebleute", "Schneider": "Schneider und Kürschner", "Schneidern": "Schneider und Kürschner", "Kürschner": "Schneider und Kürschner", "Kürschnern": "Schneider und Kürschner",
         "Schuhmacher": "Schuhmacher und Gerber", "Schuhmachern": "Schuhmacher und Gerber", "Gerber": "Schuhmacher und Gerber", "Gerbern": "Schuhmacher und Gerber", "Safran": "Krämer (Safran)", "Gartnern": "Gartner",
         "Spinnwettern": "Zimmerleute und Maurer", "Weinleuten": "Weinleute", "Brotbecken": "Brotbecken", "Schmieden": "Schmiede", "Webern": "Weber", "Weber": "Weber", "Himmel": "Scherer, Maler, Sattler",
         "Goldener Stern": "Scherer, Maler, Sattler", "Goldenen Stern": "Scherer, Maler, Sattler", "Goldstern": "Scherer, Maler, Sattler", "Hausgenossen": "Hausgenossen (zum Bären)", "Schlüssel": "Kaufleute (zum Schlüssel)",
         "Fischer": "Fischer und Schiffleute", "Fischern": "Fischer und Schiffleute", "Schiffleuten": "Fischer und Schiffleute"}
trade = collections.defaultdict(set)
for l in (cache / "zuenfte.tsv").read_text(encoding="utf-8").split("\n")[1:]:
    c = l.split("\t")
    if len(c) > 5 and c[5].strip() in GUILD:
        for v in c[4].split(";"):
            trade[v.strip().lower()].add(GUILD[c[5].strip()])
guilds = lambda words: {g for w in words for g in trade.get(w.lower(), ())}


def cards(a):
    out = set()
    for m in [a.get("doc") or {}, *(a.get("src") or {}).values()]:
        for v in m.values():
            out.update(v if isinstance(v, list) else [v])
    return sorted(d for d in out if isinstance(DOC.get(d, {}).get("y"), int))


idx = collections.defaultdict(list)
for i, a in ACT.items():
    if a["c"] == "per":
        ds = cards(a)
        if any(A0 <= DOC[d]["y"] <= A1 for d in ds):
            for k in {person_key(n) for n in [a["n"], *a.get("variants", [])] if n} - {None}:
                idx[k].append((i, ds, guilds(a.get("occ", []))))
PERS = json.loads((ROOT / "registers/persons.json").read_text(encoding="utf-8"))["entries"]
men = {}
for r in json.loads((ROOT / "economy/economy.json").read_text(encoding="utf-8"))["leute"]:
    if r.get("x") or not r.get("wer") or r["c"] in ("fugger", "jahr"):
        continue
    name = PERS[r["p"]]["name"] if r.get("p") else r["wer"]; k = person_key(name)
    if k:
        m = men.setdefault(k, {"name": name, "g": set(), "f": set()})
        m["g"] |= {r["g"]} & set(GUILD.values()) if r.get("g") else set()
        m["f"] |= set(r.get("f", "").lower().replace(",", " ").split())
out, both, why = {}, [], collections.Counter()
for k, m in sorted(men.items(), key=lambda kv: kv[1]["name"]):
    c = idx.get(k, []); g = m["g"] | guilds(m["f"])
    if g and any(x[2] for x in c):
        both.append((g, [x[2] for x in c if x[2]]))
    fit = [x for x in c if x[2] & g]
    if not fit:
        continue
    if k in hand["drop"]:
        why["dropped by hand"] += 1; continue
    no = set(hand["not"].get(k, ()))
    ds = sorted({d for _, d_, _ in fit for d in d_ if DOC[d]["dossier"] not in no and 1440 <= DOC[d]["y"] <= 1520}, key=lambda d: (abs(DOC[d]["y"] - 1476), DOC[d]["dossier"], d))
    y = DOC[ds[0]]["y"]; note = hand["possible"].get(k, "")
    if not note and not NEAR[0] <= y <= NEAR[1]:
        ys = {DOC[d]["y"] for d in ds}; a, b = max((x for x in ys if x < 1476), default=0), min((x for x in ys if x > 1476), default=0)
        note = f"keine Karte zwischen {a} und {b}" if a and b else f"erste Karte von {b}" if b else f"letzte Karte von {a}"
    occ = collections.Counter(o.lower() for i, d_, _ in fit if {DOC[d]["dossier"] for d in d_} - no for o in set(ACT[i].get("occ", [])) if guilds([o]) & g)
    # one card per dossier first, then the rest by distance from 1476
    first, seen = [], set()
    for d in ds:
        if DOC[d]["dossier"] not in seen:
            seen.add(DOC[d]["dossier"]); first.append(d)
    pick = (first + [d for d in ds if d not in first])[:MAXC]
    other = len(c) - len(fit)
    out[k] = {"name": m["name"], "grade": "möglich" if note else "wahrscheinlich", **({"note": note} if note else {}), "trade": [o for o, _ in occ.most_common()], "guild": sorted(g & {z for x in fit for z in x[2]}),
              "years": [min(DOC[d]["y"] for d in ds), max(DOC[d]["y"] for d in ds)], "n": len(ds), **({"other": other} if other else {}),
              "cards": [{"id": re.sub(r"_\d{8}$", "", d), "dossier": DOC[d]["dossier"], "address": ADR.get(DOC[d]["dossier"], ""), "y": DOC[d]["y"], "text": " ".join(DOC[d]["txt"].split()), "img": DOC[d]["img"][0]} for d in sorted(pick, key=lambda d: (DOC[d]["y"], d))]}
(ROOT / "registers/hgb.json").write_text(json.dumps({"source": SITE, "persons": out}, ensure_ascii=False, indent=1), encoding="utf-8")
hit = sum(any(g & x for x in c) for g, c in both); random.seed(1); gs = [g for g, _ in both]; ch = 0
for _ in range(500):
    random.shuffle(gs); ch += sum(any(g & x for x in c) for g, (_, c) in zip(gs, both)) / 500
print(f"{len(men)} names, {sum(k in idx for k in men)} with a card {A0}-{A1}; trade known on both sides {len(both)}, agrees {hit}, by chance {ch:.0f}")
print(len(out), "linked", dict(collections.Counter(x["grade"] for x in out.values())), dict(why), "| text characters", sum(len(c["text"]) for x in out.values() for c in x["cards"]))
