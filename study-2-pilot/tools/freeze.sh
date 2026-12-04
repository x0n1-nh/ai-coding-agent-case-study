#!/bin/bash
# freeze.sh: run by the owner after bin/check-probe.sh (protocol section 13.3), in Terminal.
# Adds the probe output to protocol/PROBE-RESULT.md, starts protocol/DEVIATIONS.md, commits with the
# message "protocol: frozen before execution", writes the hash, the commit time and a SHA-256 manifest
# of the sealed files to protocol/FREEZE.md, and copies that file to the operator folder.
# It refuses when the probe check did not end with TREATMENT OPERATIONAL or did not count exactly
# one compaction. It does nothing else.
set -euo pipefail

LAB=/Users/operator/Projects/dhx-lab
OPERATOR=/Users/operator/Projects/dhx-operator
PROBE_OUT="$LAB/protocol/probe-check-output.txt"

[ -f "$PROBE_OUT" ] || { echo "run bin/check-probe.sh first: $PROBE_OUT is missing" >&2; exit 1; }
[ -d "$OPERATOR" ] || { echo "missing: $OPERATOR" >&2; exit 1; }
[ "$(tail -n 1 "$PROBE_OUT")" = "TREATMENT OPERATIONAL" ] || { echo "the probe check did not end with TREATMENT OPERATIONAL: not frozen" >&2; exit 1; }
/usr/bin/grep -q "^PASS *compaction counted once" "$PROBE_OUT" || { echo "the collector did not count exactly one compaction: not frozen" >&2; exit 1; }
[ ! -e "$LAB/protocol/FREEZE.md" ] || { echo "already frozen: $LAB/protocol/FREEZE.md exists" >&2; exit 1; }

cd "$LAB"
{
  echo "# Probe result"
  echo
  echo "Output of \`bin/check-probe.sh\`, added by \`bin/freeze.sh\` on $(date '+%Y-%m-%d %H:%M %Z')."
  echo
  echo '```'
  cat "$PROBE_OUT"
  echo '```'
  echo
  echo "Note (AM-12): the probe ends at line 523 of its transcript \`<session-13>.jsonl\`, the last record written after the \`/compact\` output of 2026-12-03 19:09:06 UTC. From line 524 (\`/model\` at 19:18:58 UTC) the same session holds later conversation, the AM-11 lab work, which is not part of the probe. The output above covers lines 1 to 523 only: the main session was served by \`claude-sonnet-5-5\` only, and \`elapsed_s\` is 916.747. \`freeze.sh\` does not re-run \`check-probe.sh\`; it reads the saved output, \`protocol/probe-check-output.txt\`."
} > protocol/PROBE-RESULT.md
printf '# Deviations after the freeze\n\nEach line: time, deviation, reason. Nothing is corrected silently; the decision rule is not touched.\n\n' > protocol/DEVIATIONS.md
git add -A
git commit -q -m "protocol: frozen before execution"
HASH="$(git rev-parse HEAD)"
WHEN="$(git log -1 --format=%cI)"
{
  echo "# Freeze"
  echo
  echo "- commit: \`$HASH\` (protocol: frozen before execution)"
  echo "- commit time: $WHEN"
  echo
  echo "## SHA-256 of the sealed files"
  echo
  echo '```'
  find sealed -type f ! -path '*/__pycache__/*' ! -name '*.pyc' -print0 | sort -z | xargs -0 shasum -a 256
  echo '```'
} > protocol/FREEZE.md
cp protocol/FREEZE.md "$OPERATOR/FREEZE.md"
echo "frozen at $HASH ($WHEN); protocol/FREEZE.md written and copied to $OPERATOR/FREEZE.md"
echo "Next: sudo $LAB/bin/seal.sh"
