#!/bin/bash
# make-workspace.sh <workspace-path> <A|B> <install-log-path>
# Creates one workspace as protocol section 6 describes. Refuses an existing path.
set -euo pipefail

LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BASELINE="$LAB/baseline"
COMMIT=e6361caa512547052b1013dbf4544e6d7ff32604
FROZEN="$LAB/treatment/devharness-v0.3.3-alpha"

if [ $# -ne 3 ]; then echo "usage: make-workspace.sh <path> <A|B> <install-log>" >&2; exit 2; fi
ws="$1"; mode="$2"; log="$(cd "$(dirname "$3")" && pwd)/$(basename "$3")"
case "$mode" in A|B) ;; *) echo "mode must be A or B" >&2; exit 2;; esac
if [ -e "$ws" ]; then echo "refusing: $ws exists" >&2; exit 1; fi

# 1. Clone at the baseline commit, branch `work`, no remote.
git clone -q --no-hardlinks "$BASELINE" "$ws"
cd "$ws"
git checkout -q -B work "$COMMIT"
git remote remove origin
for b in $(git for-each-ref --format='%(refname:short)' refs/heads/); do
  [ "$b" = work ] || git branch -q -D "$b"
done
# The reflog records the clone source (a lab path): drop it.
rm -rf .git/logs .git/FETCH_HEAD .git/ORIG_HEAD
[ "$(git rev-parse HEAD)" = "$COMMIT" ]

# 2. Environment preparation, modules, one build of code and tests.
"$LAB/tools/prepare-tree.sh" "$ws" >/dev/null
GOTOOLCHAIN=local go mod download
GOTOOLCHAIN=local go build ./...
GOTOOLCHAIN=local go test -count=1 -run '^$' ./... >/dev/null

# 3. B only: install DevHarness with its own bootstrap, default profile.
if [ "$mode" = B ]; then
  set +e
  python3 "$FROZEN/scripts/bootstrap.py" "$ws" > "$log" 2>&1
  rc=$?
  set -e
  echo "exit code: $rc" >> "$log"
  if [ $rc -ne 0 ]; then echo "bootstrap failed, see $log" >&2; exit 1; fi
  # Documented install step (START-HERE.md, and printed by the bootstrap): keep the
  # compaction log, which records session ids, out of git.
  printf '\n.claude/compaction.log\n' >> .gitignore
fi
echo "workspace ready: $ws ($mode)"
