#!/bin/bash
# Money, booty and men in every photograph's reading (scripts/economy.py), as a job of its own, like ops/ner_job.sh:
# resumable, locked, ends with a pull request that waits for review. Started by launchd every 30 minutes
# (ops/ch.unibe.dh.burgundian-booty-economy.plist) until nothing is left, then it removes itself from launchd.
# By hand after new readings: bash ops/economy_job.sh
# Uses the Claude Code CLI (claude-sonnet-5-5, Max plan, no API key). Log: ~/Library/Logs/burgundian-booty-economy.log
set -uo pipefail
export PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$HOME/.local/bin
MODEL=claude-sonnet-5-5; LABEL=ch.unibe.dh.burgundian-booty-economy; BR=data/economy
REPO=$HOME/Repos/burgundian-booty; W=$HOME/Repos/burgundian-booty-economy; LOCK=$HOME/.burgundian-booty-economy.lock
F=economy/claude-opus-5-5.jsonl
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
cd "$W" && mkdir -p economy
step "tag with $MODEL: $( [ -f $F ] && wc -l < $F || echo 0) photographs done before"
caffeinate -i uv run -q -p 3.12 python scripts/economy.py $F $MODEL -j 6
if [ $? -ne 0 ]; then step "not finished, later again"; exit 0; fi

step "last record per photograph, sorted"
uv run -q -p 3.12 python - "$F" <<'PY'
import json, sys
p = sys.argv[1]; r = {}
for l in open(p, encoding="utf-8"):
    x = json.loads(l); r[x["key"]] = x
open(p, "w", encoding="utf-8").write("".join(json.dumps(r[k], ensure_ascii=False) + "\n" for k in sorted(r)))
print(len(r), "photographs", {f: sum(len(x[f]) for x in r.values()) for f in ("geld", "beute", "leute")})
PY
git add $F
if git diff --cached --quiet; then step "nothing changed"; finish; exit 0; fi
git commit -q -m "economy: money, booty and men extracted by $MODEL

Run by ops/economy_job.sh; unchecked.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
git push -q -u origin $BR || { step "push failed, later again"; exit 0; }
[ -n "$(gh pr list -R DHBern/burgundian-booty --head $BR --state open --json number --jq '.[].number')" ] || \
gh pr create -R DHBern/burgundian-booty --base main --head $BR --title "Money, booty and men in all readings (economy job)" --body "Account entries, pieces of booty and men in the Claude Opus 5.5 reading of every photograph, extracted by $MODEL (prompts/economy_v1.md, scripts/economy.py). Unchecked. Written by ops/economy_job.sh; not merged by the job.

🤖 Generated with [Claude Code](https://claude.com/claude-code)"
step "done"; finish
