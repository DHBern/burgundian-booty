"""Line outlines for the viewer from the kraken run (blla segmentation, kraken-medieval-german-v2).

    python scripts/kraken_lines.py <run dir with one json per photograph>

Writes readings/lines.jsonl: {"key", "poly": [[x,y,x,y,...], ...], "text": [...]}; coordinates in ten-thousandths of the
image width. kraken cuts a written line into pieces; pieces on one baseline are joined (scripts/line_links.py). On an
open double page (data/double_pages.txt) the halves are treated apart, left before right.
"""
import json, sys
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import line_links

ROOT = Path(__file__).resolve().parents[1]


def gutter(lines, W):
    best = None
    for g in range(30, 71):
        x = W * g / 100
        cut = sum(1 for l in lines if l["bbox"][0] + 25 < x < l["bbox"][2] - 25)
        k = (cut, abs(g - 50))
        if best is None or k < best[0]:
            best = (k, x)
    return best[1]


def outline(group, spacing, W):
    up, lo = [], []
    for l in sorted(group, key=lambda l: l["bbox"][0]):
        for x, y in sorted(map(tuple, l["baseline"])):
            up.append((x, y - .72 * spacing)); lo.append((x, y + .28 * spacing))
    pts = up + lo[::-1]
    return [round(v / W * 1e4) for p in pts for v in p]


def page(lines, W, H):
    lines = [l for l in lines if l.get("baseline") and l["bbox"][2] - l["bbox"][0] > 20]
    if not lines:
        return [], []
    boxes = [[l["bbox"][0] / W, l["bbox"][1] / H, l["bbox"][2] / W, l["bbox"][3] / H] for l in lines]
    base = [[l["baseline"][0][0] / W, l["baseline"][0][1] / H, l["baseline"][-1][0] / W, l["baseline"][-1][1] / H] for l in lines]
    rows = line_links.rows(boxes, base, [[l["text"]] for l in lines], H / W)
    mids = sorted(sum(y for _, y in l["baseline"]) / len(l["baseline"]) for l in lines if l["bbox"][2] - l["bbox"][0] > .12 * W)
    gaps = sorted(b - a for a, b in zip(mids, mids[1:]) if b - a > .006 * W)
    sp = min(max(gaps[len(gaps) // 2] if gaps else .025 * W, .014 * W), .04 * W)
    return [outline([lines[k] for k in r["k"]], sp, W) for r in rows], [r["texts"][0] for r in rows]


def main():
    double = set((ROOT / "data/double_pages.txt").read_text().split())
    n = 0
    with (ROOT / "readings/lines.jsonl").open("w", encoding="utf-8") as out, \
         (ROOT / "readings/kraken-medieval-german-v2.jsonl").open("w", encoding="utf-8") as rd:
        for f in sorted(Path(sys.argv[1]).glob("*.json")):
            if f.name == "energy.json":
                continue
            j = json.loads(f.read_text())
            key, lines = j["source"]["key"], j.get("lines") or []
            with Image.open(ROOT / "images" / f"{key}.jpg") as im:
                w, h = im.size
            W = 3000 * w / max(w, h); H = 3000 * h / max(w, h)     # the readers' copy is 3000 px on the long side
            if key in double and lines:
                g = gutter(lines, W)
                parts = [[l for l in lines if sum(l["bbox"][::2]) / 2 < g], [l for l in lines if sum(l["bbox"][::2]) / 2 >= g]]
            else:
                parts = [lines]
            poly, text = [], []
            for p in parts:
                a, b = page(p, W, H); poly += a; text += b
            out.write(json.dumps({"key": key, "poly": poly, "text": text}, ensure_ascii=False) + "\n")
            rd.write(json.dumps({"key": key, "text": "\n".join(t for t in text if t.strip())}, ensure_ascii=False) + "\n")
            n += 1
    print(n, "photographs")


main()
