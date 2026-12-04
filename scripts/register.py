"""Generate the register from the tagging: entities/claude-opus-5-5.jsonl -> registers/{places,persons,orgs}.json

    python scripts/register.py

Places   one entry per place name after registers/place_names.json (by hand: spelling of the tagger -> name, coordinates,
         Wikidata id); a name missing there keeps its own entry without coordinates.
Persons  one entry per name: forename and surname folded (Hanns/Johannes/Hans, Meyger/Meyer). Two men of one name share an
         entry. A bare forename or byname is never joined across documents; inside a document it stays by itself.
         registers/person_names.json (by hand) joins spellings the folding cannot, and holds the links to the HLS.
Orgs     one entry per name after registers/org_names.json.
Nothing is checked beyond these three files.
The links to the land register of Basel come from registers/hgb.json (scripts/land_register.py), those to the registers of EA, SSRQ,
QW and KF from registers/links.json (scripts/crossrefs.py).
"""
import collections, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "scripts")); RD = "claude-opus-5-5"
load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8")) if (ROOT / p).exists() else {}
D = load("data/documents.json")["documents"]; WHERE = {k: (d["id"], i + 1) for d in D for i, k in enumerate(d["pages"])}
PL, PE, OR = load("registers/place_names.json"), load("registers/person_names.json"), load("registers/org_names.json"); HGB = load("registers/hgb.json").get("persons", {}); LINKS = load("registers/links.json") or {"person": {}, "place": {}}
from register_keys import FORE, TITLE, fold, person_key, strip  # noqa: E402


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", strip(s)).strip("-") or "x"


G = {"place": {}, "person": {}, "org": {}}
for l in (ROOT / f"entities/{RD}.jsonl").read_text(encoding="utf-8").splitlines():
    x = json.loads(l); d, n = WHERE[x["key"]]
    for e in x["entities"]:
        name = re.sub(r"\s+", " ", (e.get("n") or "").strip()); kind = {"per": "person", "place": "place", "org": "org"}.get(e["type"])
        if not kind or not name:
            continue
        one = False
        if kind == "place":
            c = PL.get(name) or PL.get(name.rstrip("?").strip()) or {}
            if c.get("drop"):
                continue
            key = c.get("name") or name.rstrip("?").strip(); show = key
        elif kind == "org":
            c = OR.get(name) or {}
            if isinstance(c, str):
                c = {"name": c}
            if c.get("drop"):
                continue
            key = c.get("name") or name.rstrip("?").strip(); show = key
        else:
            name = TITLE.sub("", PE.get("same", {}).get(name, name)).rstrip("?").strip(); show = name
            key = person_key(name)
            if key is None:
                key = f"{d}/{FORE.get(strip(name), fold(name))}"; one = True
        g = G[kind].setdefault(key, {"names": collections.Counter(), "forms": collections.Counter(), "roles": collections.Counter(), "occ": [], "one": one})
        g["names"][show] += 1; g["forms"][re.sub(r"-?\n", lambda m: "" if m[0][0] == "-" else " ", e["text"]).replace("[[", "").replace("]]", "")] += 1
        if e.get("r"):
            g["roles"][e["r"]] += 1
        g["occ"].append([x["key"], e["start"], e["end"]])

byname = {c["name"]: c for c in PL.values() if c.get("lat")}
for kind, fn in (("place", "places"), ("person", "persons"), ("org", "orgs")):
    out, ids = {}, collections.Counter()
    for key, g in sorted(G[kind].items(), key=lambda kv: (-len(kv[1]["occ"]), kv[0])):
        name = g["names"].most_common(1)[0][0]; s = slug(name); ids[s] += 1
        e = {"kind": kind, "name": name, "mentions": len(g["occ"]), "forms": g["forms"].most_common(), "occ": sorted(g["occ"])}
        if len(g["names"]) > 1:
            e["names"] = [n for n, _ in g["names"].most_common()[1:]]
        if g["roles"]:
            e["roles"] = g["roles"].most_common(12)
        if g["one"]:
            e["one"] = True
        if kind == "place" and name in byname:
            e["geo"] = [byname[name]["lat"], byname[name]["lon"]]
            if byname[name].get("wd"):
                e["wikidata"] = byname[name]["wd"]
        if kind == "place" and name in LINKS["place"]:
            e["links"] = LINKS["place"][name]
        if kind == "person" and not g["one"]:
            for h in PE.get("hls", []):
                if person_key(h["name"]) == key:
                    e.setdefault("candidates", []).append({k: h[k] for k in ("hls", "label", "dates", "grade", "note") if h.get(k)})
            if key in LINKS["person"]:
                e["links"] = {k: LINKS["person"][key][k] for k in ("grade", "why", "links")}
            if key in HGB:
                e["hgb"] = {"key": key, "grade": HGB[key]["grade"]}
        out[f"{kind}-{s}" + (f"-{ids[s]}" if ids[s] > 1 else "")] = e
    (ROOT / f"registers/{fn}.json").write_text(json.dumps({"reader": RD, "entries": out}, ensure_ascii=False, indent=0), encoding="utf-8")
    print(fn, len(out), "entries,", sum(e["mentions"] for e in out.values()), "mentions", {"place": f"{sum('geo' in e for e in out.values())} with coordinates", "person": f"{sum('candidates' in e for e in out.values())} with HLS, {sum('hgb' in e for e in out.values())} in the land register, {sum(bool(e.get('one')) for e in out.values())} single names", "org": ""}[kind])
