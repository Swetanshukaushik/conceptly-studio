#!/bin/bash
# Re-render and publish a list of live reels one at a time; safe to re-run (jobs already published in the log are skipped).
#   scripts/republish_batch.sh <jobs.txt> <log.jsonl> [design_dir]
# A design file named <job prefix>.json in design_dir, if present, gives that reel new scenes.
cd "$(dirname "$0")/.."
jobs="$1"; log="$2"; designs="${3:-}"
touch "$log"
while read -r j; do
  [ -z "$j" ] && continue
  if grep -q "\"job\": \"$j\".*\"result\": \"published\"" "$log"; then continue; fi
  extra=(); [ -n "$designs" ] && [ -f "$designs/$j.json" ] && extra=(--design "$designs/$j.json")
  venv/bin/python scripts/publish_revisual.py "$j" "${extra[@]}" --apply 2>/dev/null | venv/bin/python -c "
import sys,json,re;t=sys.stdin.read();m=re.search(r'\{.*\}',t,re.S)
d=json.loads(m.group(0)) if m else {'job':'$j','result':'crashed'}
print(json.dumps({k:d.get(k) for k in ('job','title','result','published','lint_hard')}))" >> "$log"
done < "$jobs"
echo '{"result": "DONE"}' >> "$log"
