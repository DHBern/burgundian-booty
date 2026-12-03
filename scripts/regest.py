"""Draft a heading and a summary per document from the machine reading, through the Claude Code CLI.

    python scripts/regest.py [-j 5]      # resumable; regests/drafts.jsonl, last line per document wins
"""
import json, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; MODEL, READER = "claude-opus-5-5", "claude-opus-5-5"
OUT = ROOT / "regests/drafts.jsonl"
D = json.loads((ROOT / "data/documents.json").read_text()); H = {h["id"]: h for h in D["holdings"]}
R = {x["key"]: x["text"] for x in map(json.loads, (ROOT / f"readings/{READER}.jsonl").read_text().splitlines())}
done = {json.loads(l)["id"] for l in OUT.read_text().splitlines()} if OUT.exists() else set()
P = """Du erschliesst Akten des Staatsarchivs Basel-Stadt zu den Burgunderkriegen. Unten steht die unkorrigierte maschinelle Lesung eines Dokuments.
Verfasse daraus ein Regest in heutigem Deutsch (Schweizer Rechtschreibung, ss statt ß):
- "heading": eine Überschrift von höchstens 14 Wörtern, die den Inhalt nennt, nicht die Gattung wiederholt.
- "regest": 2 bis 6 Sätze, sachlich, Präsens. Sag, wer handelt, worum es geht, welche Orte, Summen und auffälligen Gegenstände vorkommen. Nenne zwei bis vier bezeichnende Einzelheiten. Bei Listen: was aufgelistet wird und ungefähr wie viele Einträge, nur wenn du sie zählen kannst.
- "date_text": die Datierung im Wortlaut der Lesung, sonst "".
Nur was im Text steht. Namen in der Schreibung der Lesung. Nichts deuten, was die Lesung nicht trägt; bei einer offenbar verlesenen Stelle lass sie weg. Kein Hinweis auf die maschinelle Lesung.
Antworte nur mit einem JSON-Objekt mit den drei Feldern."""


def one(d):
    text = "\n\n".join(f"[Aufnahme {i + 1}]\n{R.get(k, '')}" for i, k in enumerate(d["pages"]))[:60000]
    msg = f"{P}\n\nBestand: {H[d['holding']]['shelf']}, {H[d['holding']]['title']}\nTitel: {d['title']}\nDatum laut Archiv oder Zusammenhang: {d['date'] or '–'}\n\nLesung:\n{text}"
    for _ in range(3):
        try:
            r = subprocess.run(["claude", "-p", "--model", MODEL, "--effort", "low", "--tools", "", "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence",
                                "--system-prompt", "Du bist Archivarin und Historikerin.", "--output-format", "json"], input=msg, capture_output=True, text=True, timeout=240, cwd=tempfile.gettempdir())
            j = json.loads(r.stdout); t = j["result"]; x = json.loads(t[t.index("{"):t.rindex("}") + 1])
            assert x["regest"] and not j.get("is_error")
            break
        except Exception as e:
            x = None; print(d["id"], type(e).__name__, flush=True)
    if x:
        with OUT.open("a") as f:
            f.write(json.dumps({"id": d["id"], "heading": x["heading"], "regest": x["regest"], "date_text": x.get("date_text", ""), "model": "Claude Opus 5.5", "reader": READER}, ensure_ascii=False) + "\n")
        print(d["id"], x["heading"], flush=True)


with ThreadPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 5) as ex:
    list(ex.map(one, [d for d in D["documents"] if d["id"] not in done and d["kind"] != "umschlag"]))
