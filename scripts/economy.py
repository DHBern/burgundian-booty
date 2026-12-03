"""Money, booty and men in every photograph's reading, as records (prompts/economy_v1.md).

    python scripts/economy.py OUT.jsonl MODEL [--keys a,b] [-j 6]      # Claude Code CLI; resumable like scripts/ner.py

One line per photograph, the last one wins: {"key", "model", "prompt", "input_digest", "geld": [...], "beute": [...], "leute": [...]}.
Amounts stay in the wording of the reading; scripts/build_economy.py reads the Roman numerals.
"""
import argparse, hashlib, json, subprocess, tempfile, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
a = argparse.ArgumentParser(); a.add_argument("out"); a.add_argument("model"); a.add_argument("--keys"); a.add_argument("-j", type=int, default=6); a.add_argument("--effort", default="low"); a = a.parse_args()
P = (ROOT / "prompts/economy_v1.md").read_text(encoding="utf-8")
clean = lambda t: "\n".join(l.rstrip() for l in (t or "").splitlines() if l.strip())
R = {x["key"]: clean(x["text"]) for x in map(json.loads, (ROOT / "readings/claude-opus-5-5.jsonl").read_text(encoding="utf-8").splitlines())}
DOC = json.loads((ROOT / "data/documents.json").read_text(encoding="utf-8"))
CTX = {}
for d in DOC["documents"]:
    for i, k in enumerate(d["pages"]):
        CTX[k] = (d["title"], d["date"], "\n\n".join(R.get(x, "") for x in d["pages"][max(0, i - 1):i]) or "(erste Aufnahme)")


def msg(k):
    t, dt, prev = CTX[k]
    return f"{P}\n\nDokument: {t} ({dt})\n\nVorige Aufnahme, nur Zusammenhang:\n{prev}\n\nDiese Aufnahme:\n" + "\n".join(f"{i + 1}: {l}" for i, l in enumerate(R[k].split("\n")))


dig = lambda k: hashlib.sha1(msg(k).encode()).hexdigest()[:12]
out = Path(a.out); lock = threading.Lock(); fails = [0]
seen = lambda: {x["key"]: x["input_digest"] for x in map(json.loads, out.read_text(encoding="utf-8").splitlines())} if out.exists() else {}
done = seen()


def one(k):
    if fails[0] >= 8:
        return
    x = {"geld": [], "beute": [], "leute": []}; cost = 0
    if R[k]:
        for _ in range(3):
            x = None
            try:
                r = subprocess.run(["claude", "-p", "--model", a.model, "--effort", a.effort, "--tools", "", "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence",
                                    "--system-prompt", "Du bist Wirtschaftshistorikerin.", "--output-format", "json"], input=msg(k), capture_output=True, text=True, timeout=400, cwd=tempfile.gettempdir())
                j = json.loads(r.stdout); cost += j.get("total_cost_usd", 0)
                if j.get("is_error"):
                    raise RuntimeError(str(j.get("result"))[:150])
                t = j["result"]; y = json.loads(t[t.index("{"):t.rindex("}") + 1])
                x = {f: [e for e in y.get(f) or [] if isinstance(e, dict)] for f in ("geld", "beute", "leute")}; break
            except Exception as e:
                print(k, "retry", type(e).__name__, str(e)[:120], flush=True)
        if x is None:
            fails[0] += 1; return
    fails[0] = 0
    with lock:
        with out.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"key": k, "model": a.model, "prompt": "economy_v1", "input_digest": dig(k), **x}, ensure_ascii=False) + "\n")
        print(k, *(len(x[f]) for f in x), round(cost, 3), flush=True)


want = a.keys.split(",") if a.keys else sorted(R)
with ThreadPoolExecutor(a.j) as ex:
    list(ex.map(one, [k for k in want if done.get(k) != dig(k)]))
last = seen(); left = [k for k in want if last.get(k) != dig(k)]
print("left", len(left), left[:5])
raise SystemExit(1 if left else 0)
