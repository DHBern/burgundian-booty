"""Build the viewer's data: data/documents.json + readings/ + regests/ -> site/data, site/images, site/thumbs.

    python scripts/build_site.py      # needs rapidfuzz

Nothing here is ground truth. Where a photograph has several readings the build measures how far two of them
disagree (Levenshtein edits / length of the longer one), never how good either is.
"""
from __future__ import annotations
import itertools, json, re, shutil, sys
from pathlib import Path
from rapidfuzz.distance import Levenshtein

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import line_links  # noqa: E402
OUT = ROOT / "site" / "data"
flat = lambda t: " ".join(t.split())
load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))


def jsonl(p):
    p = ROOT / p
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def dump(p, o):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def cut_loop(lines):
    """A model that ran into its length limit usually repeated itself: keep the text up to the fourth repetition of a line."""
    seen = {}
    for i, l in enumerate(lines):
        seen[l] = seen.get(l, 0) + 1
        if seen[l] == 4:
            return lines[:i]
    return lines


def main():
    D = load("data/documents.json")
    pages = {r["key"]: r for r in load("data/photographs.json")}
    readers = [r for r in load("readings/readers.json") if (ROOT / f"readings/{r['id']}.jsonl").exists()]
    R = {r["id"]: {x["key"]: x for x in jsonl(f"readings/{r['id']}.jsonl") if not x.get("error") and x["key"] in pages} for r in readers}
    readers = [r for r in readers if R[r["id"]]]
    ids = [r["id"] for r in readers]
    geo = {x["key"]: x for x in jsonl("readings/lines.jsonl")}
    drafts = {x["id"]: x for x in jsonl("regests/drafts.jsonl") if x.get("regest")}
    links = load("data/sections.json") if (ROOT / "data/sections.json").exists() else {}

    ents = {x["key"]: x["entities"] for x in jsonl("entities/claude-opus-5-5.jsonl")}
    reg, occ = {}, {}
    for f in ("places", "persons", "orgs"):
        if (ROOT / f"registers/{f}.json").exists():
            for i, e in load(f"registers/{f}.json")["entries"].items():
                reg[i] = e
                for k, s, t in e["occ"]:
                    occ[(k, s, t, e["kind"])] = i
    where = {k: (d["id"], i + 1) for d in D["documents"] for i, k in enumerate(d["pages"])}
    n_in = sum(len(d["pages"]) for d in D["documents"])
    missing = sorted(set(pages) - set(where)); unknown = sorted(set(where) - set(pages))
    if missing or unknown or n_in != len(where):
        sys.exit(f"documents.json: in no document {missing[:5]}; unknown {unknown[:5]}; {n_in} entries for {len(where)} photographs")

    if OUT.exists():
        shutil.rmtree(OUT)
    search = {r: {} for r in ids}; read = {r: 0 for r in ids}; linked = {r: [0, 0] for r in ids}
    index = []
    for d in D["documents"]:
        recs = []
        for k in d["pages"]:
            p = pages[k]
            rec = {"key": k, "file": p["file"], "readings": {}}
            for r in ids:
                x = R[r].get(k)
                if x is None:
                    continue
                lines = [l.rstrip() for l in (x.get("text") or "").splitlines() if l.strip()]
                t = "\n".join(cut_loop(lines) if x.get("truncated") else lines)
                rec["readings"][r] = {"text": t, **({"truncated": True} if x.get("truncated") else {})}
                read[r] += 1
            if ents.get(k) and "claude-opus-5-5" in rec["readings"]:
                rec["ents"] = [{**{a: e[a] for a in ("type", "start", "end", "r", "when") if a in e},
                                **({"reg": occ[q]} if (q := (k, e["start"], e["end"], {"per": "person"}.get(e["type"], e["type"]))) in occ else {})} for e in ents[k]]
                for e in ents[k]:
                    if rec["readings"]["claude-opus-5-5"]["text"][e["start"]:e["end"]] != e["text"]:
                        sys.exit(f"{k}: the tagging does not fit the reading; run ops/ner_job.sh")
            rec["dis"] = {}
            for a, b in itertools.combinations([r for r in ids if rec["readings"].get(r, {}).get("text")], 2):
                ta, tb = flat(rec["readings"][a]["text"]), flat(rec["readings"][b]["text"])
                rec["dis"][f"{a}|{b}"] = round(Levenshtein.distance(ta, tb) / max(len(ta), len(tb)), 4)
            if k in geo and geo[k]["poly"]:
                rec["rows"] = geo[k]["poly"]
                for r, e in rec["readings"].items():
                    if e["text"]:
                        e["ln"] = line_links.align(e["text"].split("\n"), [[t] for t in geo[k]["text"]])
                        linked[r][0] += sum(1 for x in e["ln"] if x); linked[r][1] += len(e["ln"])
            for name in ("abschrift", "original"):
                if k in links.get(name, {}):
                    rec[name] = [{"s": s, "doc": where[t][0], "n": where[t][1]} for s, t in links[name][k]]
            recs.append(rec)
        full = {x: d[x] for x in ("id", "holding", "kind", "title", "title_en", "date", "date_en", "note", "note_en", "link", "link_label") if d.get(x)}
        full["pages"] = recs
        row = {**{x: full[x] for x in ("id", "holding", "kind", "title", "title_en", "date", "date_en") if x in full}, "n": len(recs), "thumb": d.get("thumb") or d["pages"][0]}
        dr = drafts.get(d["id"])
        if dr:
            full["draft"] = {x: dr.get(x) for x in ("heading", "regest", "date_text", "model", "reader")}
            row["h"] = dr.get("heading") or ""; row["r"] = dr["regest"]
        dump(OUT / "docs" / f"{d['id']}.json", full)
        index.append(row)
        for r in ids:
            tx = [p["readings"].get(r, {}).get("text", "") for p in recs]
            if any(tx):
                search[r][d["id"]] = tx
    for r in readers:
        r["pages_read"] = read[r["id"]]
        dump(OUT / "search" / f"{r['id']}.json", search[r["id"]])
    if reg:
        out = {}
        for i, e in reg.items():
            x = {"k": e["kind"], "n": e["name"], "m": e["mentions"], "f": e["forms"][:40], "p": [[*where[k], s] for k, s, _ in e["occ"]]}
            for a, b in (("names", "o"), ("roles", "r"), ("geo", "g"), ("wikidata", "w"), ("candidates", "c"), ("links", "l"), ("one", "one")):
                if e.get(a):
                    x[b] = e[a]
            if e["kind"] == "person" and not e.get("one"):
                w = e["name"].split(); x["s"] = " ".join(w[1:] + w[:1]) if len(w) > 1 else e["name"]
            out[i] = x
            if e.get("hgb"):
                x["hb"] = e["hgb"]["grade"]
        dump(OUT / "registers.json", out)
        hgb = load("registers/hgb.json")["persons"] if (ROOT / "registers/hgb.json").exists() else {}
        dump(OUT / "hgb.json", {i: {**hgb[e["hgb"]["key"]], "cards": [{k: v for k, v in c.items() if k != "img"} for c in hgb[e["hgb"]["key"]]["cards"]]} for i, e in reg.items() if e.get("hgb")})
    if (ROOT / "data/crossrefs.json").exists():
        dump(OUT / "crossrefs.json", load("data/crossrefs.json"))
    dump(OUT / "readers.json", readers)
    eco = (ROOT / "economy/economy.json").exists()
    if eco:
        dump(OUT / "economy.json", load("economy/economy.json"))
    dump(OUT / "index.json", {"economy": eco, "pages": len(pages), "holdings": D["holdings"], "docs": index, "test": load("data/test.json"),
                             "about": (ROOT / "data/about_de.html").read_text(encoding="utf-8"), "about_en": (ROOT / "data/about_en.html").read_text(encoding="utf-8")})
    for name in ("images", "thumbs"):
        dst = ROOT / "site" / name
        dst.mkdir(exist_ok=True)
        for k in pages:
            s, t = ROOT / name / f"{k}.jpg", dst / f"{k}.jpg"
            if not s.exists():
                sys.exit(f"{s} missing")
            if not t.exists() or t.stat().st_size != s.stat().st_size:
                shutil.copyfile(s, t)
    print(f"{len(index)} documents, {len(pages)} photographs, {len(drafts)} with a draft")
    for r in ids:
        a, b = linked[r]
        print(f"  {r:<32} read {read[r]:>4}; lines linked to the image {a} of {b}")


main()
