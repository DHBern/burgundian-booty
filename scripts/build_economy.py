"""economy/claude-opus-5-5.jsonl -> economy/economy.json: money, booty and men as countable records.

    python scripts/build_economy.py      # needs rapidfuzz; called by build_site.py when the source is newer

1. Amounts are read from the wording (scripts/amounts.py).
2. What is handed down twice counts once. An original whose text also stands in the 20th-century transcription is left out
   in favour of the transcription, which keeps the half shillings (a crossed last stroke) that the reading of the originals loses.
   Decided per half of an open double page by text similarity; the same for a page photographed twice.
3. Every record gets its campaign from the document (CAMPAIGN) and, for persons, the entry of the register.
4. The scribes' own sums are checked against the entries above them; the result is written to economy/sums.json.
"""
import collections, json, re, sys
from pathlib import Path
from rapidfuzz import fuzz
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "scripts"))
from amounts import parse  # noqa: E402
from line_links import norm  # noqa: E402
RD = "claude-opus-5-5"
CAMP = [{"id": "neuss", "de": "Neuss, April 1475", "en": "Neuss, April 1475", "rate": 276}, {"id": "pontarlier", "de": "Pontarlier, April 1475", "en": "Pontarlier, April 1475", "rate": 276},
        {"id": "waadt", "de": "Waadt, Frühjahr 1475", "en": "Vaud, spring 1475", "rate": 276}, {"id": "blamont", "de": "Blamont, Juli/August 1475", "en": "Blamont, July/August 1475", "rate": 288, "src": ["g1-7_abschrift-blamont", "23 ß bis 24 ß 4 d"]},
        {"id": "herbst", "de": "Waadt und Lothringen, Herbst 1475", "en": "Vaud and Lorraine, autumn 1475", "rate": 280, "src": ["g1-7_abschrift-herbst", "23 ß 4 d"]},
        {"id": "grandson", "de": "Grandson, Februar/März 1476", "en": "Grandson, February/March 1476", "rate": 300, "src": ["g1-7_abschrift-grandson", "25 ß"]},
        {"id": "murten", "de": "Murten, Juni 1476", "en": "Murten, June 1476", "rate": 300, "src": ["g1-7_abschrift-murten", "25 ß"]},
        {"id": "nancy", "de": "Lothringen/Nancy, Winter 1476/77", "en": "Lorraine/Nancy, winter 1476/77", "rate": 307, "src": ["g1-7_abschrift-nancy", "25 ß 7 d"]},
        {"id": "jahr", "de": "Jahrrechnungen 1473–1492", "en": "Annual accounts 1473–1492", "rate": 300}, {"id": "fugger", "de": "Kleinodien und Fugger, 1502–1507", "en": "Jewels and Fugger, 1502–1507", "rate": 276},
        {"id": "", "de": "ohne Zuordnung", "en": "not assigned", "rate": 300}]


def campaign(d):
    if d.startswith("finanz"):
        return "fugger"
    if d == "g1-6":
        return "jahr"
    if d == "g1-5":
        return "murten"
    if d.startswith("g1-4_"):
        n = d[5:]
        return "" if not n.isdigit() else "grandson" if int(n) <= 9 or int(n) in GRANDSON_SLIPS else "nancy"
    n = d[5:].replace("abschrift-", "")
    for a, b in (("neuss", "neuss"), ("stosskorb", "neuss"), ("pontarlier", "pontarlier"), ("waadt", "waadt"), ("blamont", "blamont"), ("herbst", "herbst"), ("grandson", "grandson"), ("murten", "murten"), ("roedel", "murten"),
                 ("nancy", "nancy"), ("diebolt", "nancy"), ("alt", "nancy"), ("pferde", "nancy"), ("stallmiete", "murten"), ("banner", "grandson")):
        if n.startswith(a):
            return b
    return ""


GRANDSON_SLIPS = {11, 13, 15, 16, *range(19, 31)}   # notes by the guilds: where they name a place it is Grandson, Nidau or the wagenburg, never Lorraine
# documents that stand as a whole for one group: used where the extraction found no heading
WHOLE = {"g1-4_04": ("Amt Münchenstein und Muttenz", "Amt"), "g1-4_05": ("Amt Münchenstein und Muttenz", "Amt"), "g1-4_12": ("Amt Münchenstein und Muttenz", "Amt"), "g1-4_16": ("Brotbecken", "Zunft"), "g1-4_19": ("Weinleute", "Zunft"), "g1-4_21": ("Metzger", "Zunft"),
         "g1-4_22": ("Weber", "Zunft"), "g1-4_23": ("Schneider und Kürschner", "Zunft"), "g1-4_24": ("Scherer, Maler, Sattler", "Zunft"), "g1-4_25": ("Krämer (Safran)", "Zunft"), "g1-4_26": ("Schmiede", "Zunft"), "g1-4_27": ("Schmiede", "Zunft"), "g1-4_28": ("Gartner", "Zunft"),
         "g1-4_29": ("Schuhmacher und Gerber", "Zunft"), "g1-4_30": ("Zimmerleute und Maurer", "Zunft"), "g1-7_grandson-muenchenstein": ("Amt Münchenstein und Muttenz", "Amt")}
clean = lambda t: "\n".join(l.rstrip() for l in (t or "").splitlines() if l.strip())
D = json.loads((ROOT / "data/documents.json").read_text(encoding="utf-8"))["documents"]
PH = {p["key"]: p for p in json.loads((ROOT / "data/photographs.json").read_text(encoding="utf-8"))}
RAW = {x["key"]: x["text"] for x in map(json.loads, (ROOT / f"readings/{RD}.jsonl").read_text(encoding="utf-8").splitlines())}
E = {x["key"]: x for x in map(json.loads, (ROOT / f"economy/{RD}.jsonl").read_text(encoding="utf-8").splitlines())}


def halves(k):
    """[(first line, last line, text)] of a photograph: the reading separates the pages of a double page by an empty line"""
    out, n = [], 1
    parts = [p for p in re.split(r"\n\s*\n", RAW.get(k, "")) if p.strip()]
    if len(parts) > 2 and sum(len(p) for p in parts) and max(len(p) for p in parts) < .9 * sum(len(p) for p in parts):
        parts = parts if all(len(p) > 120 for p in parts) else ["\n".join(parts)]
    for p in parts:
        m = len([l for l in p.splitlines() if l.strip()]); out.append((n, n + m - 1, norm(p))); n += m
    return out


def duplicates():
    """photograph -> [(from line, to line, kept photograph)]"""
    trans = [p for p in sorted(PH) if PH[p]["kind"] == "a"]; big = "".join(norm(RAW.get(k, "")) + "#" for k in trans)
    dup, prev = {}, []
    for k in sorted(PH):
        if not k.startswith("g1-5-7") or int(k[-4:]) < 35:
            continue
        for a, b, t in halves(k):
            if len(t) < 60:
                continue
            if PH[k]["kind"] == "o" and fuzz.partial_ratio(t, big) >= 78:
                dup.setdefault(k, []).append((a, b, "transcription"))
            else:
                q = next((p for p, x in prev[-3:] if fuzz.ratio(t, x) >= 92), None)
                if q:
                    dup.setdefault(k, []).append((a, b, q))
                prev.append((k, t))
    return dup


DUP = duplicates()
is_dup = lambda k, l: any(a <= l <= b for a, b, _ in DUP.get(k, []))
from register_keys import person_key  # noqa: E402
PERS = json.loads((ROOT / "registers/persons.json").read_text(encoding="utf-8"))["entries"] if (ROOT / "registers/persons.json").exists() else {}
BYKEY = {person_key(e["name"]): i for i, e in PERS.items() if not e.get("one")}
PLACES = json.loads((ROOT / "registers/place_names.json").read_text(encoding="utf-8")) if (ROOT / "registers/place_names.json").exists() else {}
ORT = lambda s, camp="": "Bergart (wohl Baccarat)" if camp == "nancy" and s.startswith("Bergheim") else (lambda c: "" if c.get("drop") else c.get("name") or s.rstrip("?").strip())(PLACES.get(s) or PLACES.get(s.rstrip("?").strip()) or {})


def num(l, n):
    try:
        return max(1, min(int(l), max(1, n)))
    except (TypeError, ValueError):
        return 1


def rec(kind, r, d, i, k, c):
    n = len(clean(RAW.get(k, "")).split("\n")); l = num(r.get("l"), n); s = lambda f: str(r.get(f) or "").strip()
    o = {"d": d["id"], "n": i + 1, "l": l, "c": c}
    line = clean(RAW.get(k, "")).split("\n")[l - 1]
    if r.get("x") or (line.startswith("[[") and line.endswith("]]") and line.count("[[") == 1):
        o["x"] = 1          # struck out by the scribe
    for f in ("wer", "ort"):
        if s(f):
            o[f] = ORT(s(f), c) if f == "ort" else s(f)
    p = BYKEY.get(person_key(s("wer"))) if s("wer") else None
    if p:
        o["p"] = p
    if p and kind == "leute" and PERS[p].get("hgb") and s("ga") not in ("Eidgenossen", "Amt") and c not in ("fugger", "jahr"):
        o["hb"] = PERS[p]["hgb"]["grade"]          # a man of that name and trade is in the land register of Basel
    if kind != "leute" and s("b"):
        o["b"] = s("b"); v = parse(s("b"))
        if v:
            o["v"] = {u: round(x, 3) for u, x in v.items()}
    if kind == "geld":
        o.update({"t": s("t") if s("t") in ("aus", "ein", "summe") else "aus", "k": s("kat") or "Anderes", "w": s("was")})
    elif kind == "beute":
        o.update({"w": s("was"), "a": s("art") or "Anderes", "v2": s("v") or "gesehen"})
        if isinstance(r.get("n"), (int, float)) and r["n"] > 0:
            o["q"] = r["n"]
        for f, g in (("mat", "m"), ("von", "von"), ("ba", "ba")):
            if s(f):
                o[g] = s(f)
    else:
        for f, g in (("gr", "g"), ("ga", "ga"), ("fkt", "f"), ("fuer", "fuer"), ("her", "her")):
            if s(f):
                o[g] = ORT(s(f), c) if f == "her" else s(f)
        if not o.get("g") and d["id"] in WHOLE and not re.match(r"(Junker|Herr|Amtmann|Ritter|Vogt)", o.get("f", "")):
            o["g"], o["ga"] = WHOLE[d["id"]]
    return o


FIX = {(x["d"], x["n"], x["l"], x["f"]): x["set"] for x in json.loads((ROOT / "economy/corrections.json").read_text(encoding="utf-8"))}   # by hand, each with its reason
OUT, left = {"geld": [], "beute": [], "leute": []}, collections.Counter(); sums = []
for d in D:
    c = campaign(d["id"])
    rate = next(x["rate"] for x in CAMP if x["id"] == c); led = []
    for i, k in enumerate(d["pages"]):
        for kind in OUT:
            for r in E.get(k, {}).get(kind, []):
                o = rec(kind, r, d, i, k, c)
                if is_dup(k, o["l"]):
                    left[kind] += 1; continue
                o.update(FIX.get((d["id"], i + 1, o["l"], kind), {}))
                OUT[kind].append(o)
                if kind == "geld" and d["id"].startswith("g1-7") and not o.get("x"):
                    v = o.get("v") or {}
                    led.append((i, o["l"], o["t"], v.get("d", 0) + v.get("gulden", 0) * rate + v.get("plappart", 0) * rate / 29, o))
    # the scribe's sums: a sum closes a block that begins after the last sum, at a section number or at the top of a photograph
    heads = {(i, n) for i, k in enumerate(d["pages"]) for n, l in enumerate(clean(RAW.get(k, "")).split("\n"), 1) if re.fullmatch(r"\W*(?:[IVX]{1,4}\W+)?\d{1,2}\W*", l)}
    for j, (i, l, t, amt, o) in enumerate(led):
        if t != "summe" or not amt or "d" not in (o.get("v") or {}):
            continue
        tot, best, closed = collections.Counter(), None, 0
        for m in range(j - 1, -1, -1):
            i2, l2, t2, a2, _ = led[m]
            if t2 == "summe":
                if tot and not closed:
                    best = min([*([best] if best else []), *((abs(x - amt), x) for x in (tot["aus"], tot["ein"], tot["aus"] + tot["ein"]) if x)], default=None)
                closed = 1; break
            tot[t2] += a2
            i3, l3 = led[m - 1][:2] if m else (-1, 0)
            if i3 != i2 or any((i2, h) in heads for h in range(l3 + 1, l2 + 1)) or not m:
                best = min([*([best] if best else []), *((abs(x - amt), x) for x in (tot["aus"], tot["ein"], tot["aus"] + tot["ein"]) if x)], default=None)
            if i - i2 > 3:
                break
        if best and tot:
            sums.append({"d": d["id"], "n": i + 1, "l": l, "sum": round(amt, 1), "calc": round(best[1], 1), "off": round(best[0] / amt, 4)})
# the guild of who holds a piece: from the lists, same document first, else the only group the name stands under in that campaign
grp = collections.defaultdict(collections.Counter)
for r in OUT["leute"]:
    if r.get("g") and r.get("wer"):
        k = person_key(r["wer"])
        if k:
            grp[(r["d"], k)][r["g"]] += 1; grp[(r["c"], k)][r["g"]] += 1
for r in OUT["beute"]:
    k = person_key(r["wer"]) if r.get("wer") else None
    g = grp.get((r["d"], k)) or (grp.get((r["c"], k)) if len(grp.get((r["c"], k), ())) == 1 else None) if k else None
    if g:
        r["g"] = g.most_common(1)[0][0]
CHECK = {"n": len(sums), "p1": sum(x["off"] <= .01 for x in sums), "p5": sum(x["off"] <= .05 for x in sums)}
(ROOT / "economy/economy.json").write_text(json.dumps({"campaigns": CAMP, "check": CHECK, **OUT}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
(ROOT / "economy/sums.json").write_text(json.dumps(sums, ensure_ascii=False, indent=0), encoding="utf-8")
if __name__ == "__main__":
    print({k: len(v) for k, v in OUT.items()}, "left out as handed down twice", dict(left))
    g = [x for x in OUT["geld"] if x["t"] != "summe"]
    print("amounts read", sum("v" in x for x in g), "of", sum("b" in x for x in g), "| unread e.g.", [x["b"] for x in g if "b" in x and "v" not in x][:25])
    print("booty prices read", sum("v" in x for x in OUT["beute"]), "of", sum("b" in x for x in OUT["beute"]), [x["b"] for x in OUT["beute"] if "b" in x and "v" not in x][:25])
    for lim in (.002, .01, .05):
        print(f"scribes' sums within {lim:.1%}:", sum(s["off"] <= lim for s in sums), "of", len(sums))
