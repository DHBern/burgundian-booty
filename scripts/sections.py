"""Link the originals of Politisches G 1.7 to the sections of the 20th-century transcription.

The transcription numbers its sections (16., 17., ...); the archive wrote the same numbers in pencil on the originals.
ORIG below holds those pencil numbers, read by eye from the photographs. The script finds the sections in the machine
reading of the transcription, checks every link by text similarity and writes
  data/sections.json             original <-> transcription, per photograph
  readings/abschrift.jsonl       the transcription's text under the original it transcribes
"""
import json, re, sys
from pathlib import Path
from rapidfuzz import fuzz
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from line_links import norm
K = lambda n: f"g1-5-7_IMG_{n:04d}"
R = {x["key"]: x["text"] for x in map(json.loads, (ROOT / "readings/claude-opus-5-5.jsonl").read_text().splitlines())}
BOOKS = {"Grandson": range(89, 137), "Blamont": range(218, 266), "Waadt": range(178, 217)}
pair = lambda a, n, s: {a + i: [s + 2 * i, s + 2 * i + 1] for i in range(n)}
ORIG = {"Grandson": {37: [54], 38: [55, 56], 40: [52], 41: [53], 42: [50], 43: [51], 44: [49], 45: [47, 48], 46: [46], 47: [41], 48: [42, 43], 49: [16], 50: [17],
                     51: [18, 19], 52: [20, 21], 53: [22, 23], 54: [22, 23], **pair(55, 8, 24), 63: [45], 64: [44], 65: [1], 66: [2, 3], **pair(67, 4, 4), 71: [12], 72: [13], 73: [14], 74: [15]},
        "Blamont": {**pair(76, 6, 44), 82: [35], 83: [36], 84: [37, 38], 85: [39, 40], 86: [41]}, "Waadt": {87: [35], 88: [36]}}
HEAD = re.compile(r"\W*(?:(?:III|I{1,2})\s*[.,]\s*)?(\d{1,2})\s*\.?\s*\W*")


def sections(pages, top):
    """number -> (text, photographs); a header must go up, by at most a few, from the last one"""
    out, cur = {}, None
    for n in pages:
        for line in R[K(n)].split("\n"):
            m = HEAD.fullmatch(line.strip())
            if m and int(m[1]) <= top and (cur is None or cur < int(m[1]) <= cur + 4):
                cur = int(m[1]); out[cur] = ([], [n]); continue
            if cur is not None:
                out[cur][0].append(line)
                if n not in out[cur][1]:
                    out[cur][1].append(n)
    return {k: ("\n".join(t).strip(), p) for k, (t, p) in out.items()}


links = {"abschrift": {}, "original": {}}; rd = []; low = []
for book, orig in ORIG.items():
    S = sections(BOOKS[book], 80)
    for n, nums in orig.items():
        got = [s for s in nums if s in S and S[s][0]]
        text = "\n".join(S[s][0] for s in got)
        sim = fuzz.partial_ratio(norm(text), norm(R[K(n)])) if text else 0
        print(f"{book:9}{n:4} {nums} found {got} similarity {sim:.0f}  {len(norm(R[K(n)]))}/{len(norm(text))}")
        ok = [s for s in got if fuzz.partial_ratio(norm(S[s][0]), norm(R[K(n)])) >= 60]
        if ok != nums:
            low.append((n, nums, ok))
        if not ok:
            continue
        links["abschrift"][K(n)] = [[str(s), K(S[s][1][0])] for s in ok]
        for s in ok:
            for p in S[s][1]:
                links["original"].setdefault(K(p), []).append([str(s), K(n)])
        rd.append({"key": K(n), "text": "\n".join(S[s][0] for s in ok), "sections": [str(s) for s in ok]})
(ROOT / "data/sections.json").write_text(json.dumps(links, ensure_ascii=False, indent=0))
(ROOT / "readings/abschrift.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sorted(rd, key=lambda r: r["key"])))
print(len(rd), "originals linked; incomplete:", low)
