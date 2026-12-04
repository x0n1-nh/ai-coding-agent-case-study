#!/bin/bash
# level1.sh [workdir]
# Added for the public repository; not used during the experiment.
#
# Re-evaluates the five published implementations (REPRODUCE.md, level 1). For each of
# A1, B1, B2, A2 and reference, in <workdir>/<name>/:
#   1. workspace/  = the baseline commit (git archive of study-2-pilot/baseline) + implementations/<name>.patch
#   2. tools/evaluate.sh <workdir>/<name>   build, vet, own tests, regression suite, acceptance tests
#      (its last step, the metrics collector, finds no session transcripts, which are not published,
#      and writes a metrics.json that marks them unavailable; nothing here depends on it)
#   3. the 13 review checks of results/review/checks/, each on a copy of the tree -> checks.json
# Then tools/level1_compare.py compares everything with the published results and exits 0 only if
# every compared value is equal.
# Requires study-2-pilot/baseline/ and tests/regression/files/ (tools/fetch-baseline.sh).
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
S2="$(dirname "$HERE")"
COMMIT=e6361caa512547052b1013dbf4544e6d7ff32604
PY=/usr/bin/python3
WORK="${1:-$(mktemp -d "${TMPDIR:-/tmp}/level1.XXXXXX")}"
mkdir -p "$WORK"
WORK="$(cd "$WORK" && pwd)"

[ -d "$S2/baseline/.git" ] || { echo "no baseline: run tools/fetch-baseline.sh first" >&2; exit 1; }
[ -d "$S2/tests/regression/files" ] || { echo "no regression files: run tools/fetch-baseline.sh first" >&2; exit 1; }

for name in A1 B1 B2 A2 reference; do
  RUN="$WORK/$name"
  [ ! -e "$RUN" ] || { echo "refusing: $RUN exists" >&2; exit 1; }
  mkdir -p "$RUN/workspace"
  git -C "$S2/baseline" archive "$COMMIT" | tar -x -C "$RUN/workspace"
  (cd "$RUN/workspace" && git apply "$S2/implementations/$name.patch")
  echo "== $name: patch applied"
  "$S2/tools/evaluate.sh" "$RUN"
  cp -R "$RUN/workspace" "$RUN/checktree"
  {
    echo "{"
    first=1
    for c in "$S2"/results/review/checks/*_test.py; do
      id="$(basename "$c" _test.py)"
      set +e
      TREE="$RUN/checktree" GOTOOLCHAIN=local "$PY" "$c" > "$RUN/check-$id.log" 2>&1
      rc=$?
      set -e
      case $rc in 0) r=pass;; 1) r=fail;; *) r=error;; esac
      [ $first -eq 1 ] || echo ","
      first=0
      printf '  "%s": "%s"' "$id" "$r"
    done
    echo ""
    echo "}"
  } > "$RUN/checks.json"
  echo "== $name: review checks done"
done

"$PY" "$HERE/level1_compare.py" "$WORK"
