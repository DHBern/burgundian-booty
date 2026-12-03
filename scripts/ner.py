"""Tag persons, organisations, places and dates in the reading of every photograph with a language model.

The tag set and the record format are those of the St. Gallen and Thun Missives (entities/<reader>.jsonl).

    python scripts/ner.py OUT.jsonl MODEL [--keys a,b] [-j 6]     # claude-*: Claude Code CLI; else GPUStack (OpenAI API)

One line per photograph, the last one wins: {"key", "auto", "model", "prompt", "input_digest", "lost", "entities":
[{"type": per|org|place|date, "el", "start", "end", "text", "n": normalised form, "r": role of a person, "when": date}]}.
Resumable: a photograph is tagged again only when its reading or the prompt has changed (input_digest).
A mention whose wording is not found in the reading at or near its line is dropped and counted in "lost".
"""
import argparse, hashlib, json, os, re, subprocess, tempfile, threading, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
a = argparse.ArgumentParser(); a.add_argument("out"); a.add_argument("model"); a.add_argument("--keys"); a.add_argument("-j", type=int, default=6); a = a.parse_args()
P = (ROOT / "prompts/ner_v1.md").read_text(encoding="utf-8")


def text_of(t):   # the text as build_site.py shows it: offsets must fit it
    return "\n".join(l.rstrip() for l in (t or "").splitlines() if l.strip())


R = {x["key"]: text_of(x["text"]) for x in map(json.loads, (ROOT / "readings/claude-opus-5-5.jsonl").read_text(encoding="utf-8").splitlines())}
out = Path(a.out); dig = lambda t: hashlib.sha1((P + "\0" + t).encode()).hexdigest()[:12]
EL = {"per": "persName", "org": "orgName", "place": "placeName", "date": "date"}
done = {x["key"]: x["input_digest"] for x in map(json.loads, out.read_text(encoding="utf-8").splitlines())} if out.exists() else {}; lock = threading.Lock()


def ask(msg):
    if a.model.startswith("claude-"):
        r = subprocess.run(["claude", "-p", "--model", a.model, "--effort", "low", "--tools", "", "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence",
                            "--system-prompt", "Du bist Historikerin und zeichnest Namen aus.", "--output-format", "json"], input=msg, capture_output=True, text=True, timeout=300, cwd=tempfile.gettempdir())
        j = json.loads(r.stdout)
        if j.get("is_error"):
            raise RuntimeError(str(j.get("result"))[:200])
        return j["result"], j.get("total_cost_usd", 0)
    body = {"model": a.model, "max_tokens": 16000, "temperature": 0, "messages": [{"role": "user", "content": msg}]}
    body.update({"reasoning_effort": "low"} if "gpt-oss" in a.model else {"chat_template_kwargs": {"enable_thinking": False}})
    q = urllib.request.Request(os.environ["GPUSTACK_BASE_URL"] + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["GPUSTACK_API_KEY"]})
    return json.load(urllib.request.urlopen(q, timeout=400))["choices"][0]["message"]["content"], 0


def place(text, raw):
    starts = [0]
    for l in text.split("\n"):
        starts.append(starts[-1] + len(l) + 1)
    ents, lost, used = [], 0, []
    for e in raw:
        if not isinstance(e, dict) or e.get("k") not in EL or not str(e.get("t") or "").strip():
            continue
        t = str(e["t"]).strip()
        rx = re.compile(r"\s+".join(map(re.escape, t.replace("\n", " ").split())))
        ln = max(0, min(int(re.sub(r"\D", "", str(e.get("l"))) or 1) - 1, len(starts) - 2))
        cand = [m.span() for m in rx.finditer(text) if not any(s == m.start() and k == e["k"] for s, _, k in used)]
        cand = [c for c in cand if starts[max(0, ln - 2)] <= c[0] < starts[min(len(starts) - 1, ln + 3)]]
        if not cand:
            lost += 1; continue
        s, f = min(cand, key=lambda c: abs(c[0] - starts[ln]) if c[0] >= starts[ln] else 1000 + starts[ln] - c[0])
        used.append((s, f, e["k"]))
        n, r = str(e.get("n") or "").strip(), str(e.get("r") or "").strip()
        x = {"type": e["k"], "el": EL[e["k"]], "start": s, "end": f, "text": text[s:f]}
        if e["k"] == "date":
            if re.fullmatch(r"1[45]\d\d(-\d\d-\d\d)?", n):
                x["when"] = n
        else:
            x["n"] = n
            if r and e["k"] == "per":
                x["r"] = r
        ents.append(x)
    return sorted(ents, key=lambda e: (e["start"], -e["end"])), lost


fails = [0]   # photographs failed in a row: after eight the run stops (usage limit, no network) and the job tries again later


def one(k):
    if fails[0] >= 8:
        return
    t = R[k]
    if not t:
        rec = {"key": k, "auto": True, "input_digest": dig(t), "lost": 0, "entities": []}; cost = 0
    else:
        msg = P + "\n\nLesung:\n" + "\n".join(f"{i + 1}: {l}" for i, l in enumerate(t.split("\n")))
        for n in range(3):
            try:
                x, cost = ask(msg); raw = json.loads(x[x.index("["):x.rindex("]") + 1]); break
            except Exception as e:
                print(k, "retry", type(e).__name__, str(e)[:120], flush=True); raw = None
        if raw is None or fails[0] >= 8:
            fails[0] += 1; return
        fails[0] = 0
        ents, lost = place(t, raw); rec = {"key": k, "auto": True, "model": a.model, "prompt": "ner_v1", "input_digest": dig(t), "lost": lost, "entities": ents}
    with lock:
        with out.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(k, len(rec["entities"]), "lost", rec["lost"], round(cost, 3), flush=True)


want = a.keys.split(",") if a.keys else sorted(R)
with ThreadPoolExecutor(a.j) as ex:
    list(ex.map(one, [k for k in want if done.get(k) != dig(R[k])]))
last = {x["key"]: x["input_digest"] for x in map(json.loads, out.read_text(encoding="utf-8").splitlines())}
left = [k for k in want if last.get(k) != dig(R[k])]
print("left", len(left), left[:5])
raise SystemExit(1 if left else 0)
