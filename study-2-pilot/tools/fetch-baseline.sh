#!/bin/bash
# fetch-baseline.sh [git-url]
# Added for the public repository; not used during the experiment.
#
# 1. Clones gotify/server and checks out the pinned baseline commit into study-2-pilot/baseline/.
#    The other tools expect the baseline there (run_acceptance.py builds it for the upgrade tests,
#    make-workspace.sh clones it).
# 2. Copies the baseline's own test files listed in tests/regression/FILES.txt into
#    tests/regression/files/ (the regression suite used by regression.py) and checks every file
#    against tests/regression/MANIFEST.sha256.
# Refuses to overwrite an existing baseline/ or tests/regression/files/.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
S2="$(dirname "$HERE")"
COMMIT=e6361caa512547052b1013dbf4544e6d7ff32604
URL="${1:-https://github.com/gotify/server.git}"
DEST="$S2/baseline"
REG="$S2/tests/regression"

[ ! -e "$DEST" ] || { echo "refusing: $DEST exists" >&2; exit 1; }
[ ! -e "$REG/files" ] || { echo "refusing: $REG/files exists" >&2; exit 1; }

git clone -q "$URL" "$DEST"
git -C "$DEST" checkout -q --detach "$COMMIT"
[ "$(git -C "$DEST" rev-parse HEAD)" = "$COMMIT" ] || { echo "baseline is not at $COMMIT" >&2; exit 1; }
echo "baseline: $DEST at $COMMIT"

mkdir -p "$REG/files"
n=0
while IFS= read -r rel; do
  [ -n "$rel" ] || continue
  mkdir -p "$REG/files/$(dirname "$rel")"
  cp "$DEST/$rel" "$REG/files/$rel"
  n=$((n + 1))
done < "$REG/FILES.txt"
(cd "$REG/files" && shasum -a 256 -c --quiet "$REG/MANIFEST.sha256")
echo "regression suite: $n files in $REG/files, all equal to MANIFEST.sha256"
