#!/bin/bash
# Names (persons, organisations, places, dates) in every photograph's reading, as a job of its own.
# After the St. Gallen and Thun Missives jobs: resumable, locked, ends with a pull request that waits for review.
# Started by launchd every 30 minutes (ops/ch.unibe.dh.burgundian-booty-ner.plist) until nothing is left, then it
# removes itself from launchd. By hand after new readings: bash ops/ner_job.sh
# Uses the Claude Code CLI (claude-sonnet-5-5, Max plan, no API key). Log: ~/Library/Logs/burgundian-booty-ner.log
set -uo pipefail
export PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$HOME/.local/bin
MODEL=claude-sonnet-5-5; LABEL=ch.unibe.dh.burgundian-booty-ner; BR=data/entities
REPO=$HOME/Repos/burgundian-booty; W=$HOME/Repos/burgundian-booty-ner; LOCK=$HOME/.burgundian-booty-ner.lock
F=entities/claude-opus-5-5.jsonl
step() { echo "=== $(date '+%F %H:%M') $*"; }
if ! mkdir "$LOCK" 2>/dev/null; then
  kill -0 "$(cat "$LOCK/pid" 2>/dev/null)" 2>/dev/null && { step "already running"; exit 0; }
fi
echo $$ > "$LOCK/pid"; trap 'rm -f "$LOCK/pid"; rmdir "$LOCK"' EXIT
finish() { launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true; }

git -C "$REPO" fetch -q origin || { step "no network, later again"; exit 0; }
if [ ! -d "$W" ]; then
  git -C "$REPO" worktree add -q -B $BR "$W" origin/main || exit 1
else
  git -C "$W" merge -q --no-edit origin/main || { step "STOP: merge with main failed in $W"; finish; exit 1; }
fi
cd "$W" && mkdir -p entities
step "tag with $MODEL: $( [ -f $F ] && wc -l < $F || echo 0) photographs done before"
caffeinate -i uv run -q -p 3.12 python scripts/ner.py $F $MODEL -j 6
if [ $? -ne 0 ]; then step "not finished, later again"; exit 0; fi

step "last record per photograph, sorted; build check"
uv run -q -p 3.12 python - "$F" <<'PY'
import json, sys
p = sys.argv[1]; r = {}
for l in open(p, encoding="utf-8"):
    x = json.loads(l); r[x["key"]] = x
open(p, "w", encoding="utf-8").write("".join(json.dumps(r[k], ensure_ascii=False) + "\n" for k in sorted(r)))
n = {}
for x in r.values():
    for e in x["entities"]: n[e["type"]] = n.get(e["type"], 0) + 1
print(len(r), "photographs", n, "lost", sum(x["lost"] for x in r.values()))
PY
uv run -q -p 3.12 --with rapidfuzz==3.10.1 python scripts/build_site.py | head -1 || { step "STOP: build failed"; finish; exit 1; }
git add $F
if git diff --cached --quiet; then step "nothing changed"; finish; exit 0; fi
git commit -q -m "entities: persons, organisations, places and dates tagged by $MODEL

Run by ops/ner_job.sh; unchecked.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
git push -q -u origin $BR || { step "push failed, later again"; exit 0; }
[ -n "$(gh pr list -R DHBern/burgundian-booty --head $BR --state open --json number --jq '.[].number')" ] || \
gh pr create -R DHBern/burgundian-booty --base main --head $BR --title "Names in all readings (ner job)" --body "Persons, organisations, places and dates in the Claude Opus 5.5 reading of every photograph, tagged by $MODEL (prompts/ner_v1.md, scripts/ner.py). Same tag set and record format as the St. Gallen and Thun Missives. Unchecked. Written by ops/ner_job.sh; not merged by the job.

🤖 Generated with [Claude Code](https://claude.com/claude-code)"
step "done"; finish
