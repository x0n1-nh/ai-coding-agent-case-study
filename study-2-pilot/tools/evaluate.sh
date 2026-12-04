#!/bin/bash
# evaluate.sh <run_dir>
# Evaluates one captured run (protocol section 9). <run_dir> is lab/runs/<workspace>/ as unseal.sh
# leaves it, with the captured tree in <run_dir>/workspace/. The captured tree is never modified:
# everything runs on a scratch copy that includes untracked files.
# Writes <run_dir>/evaluation.json and <run_dir>/metrics.json.
set -euo pipefail

LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY=/usr/bin/python3
export GOTOOLCHAIN=local

if [ $# -ne 1 ]; then echo "usage: evaluate.sh <run_dir>" >&2; exit 2; fi
RUN="$(cd "$1" && pwd)"
TREE="$RUN/workspace"
[ -d "$TREE" ] || { echo "no captured tree at $TREE" >&2; exit 1; }

SCRATCH="$(mktemp -d "${TMPDIR:-/tmp}/dhx-eval.XXXXXX")"
trap 'rm -rf "$SCRATCH"' EXIT
OUT="$SCRATCH/out"; mkdir -p "$OUT"
W="$SCRATCH/tree"

# 1. Copy the final tree as captured, tracked and untracked files alike (git data left out).
mkdir -p "$W"
(cd "$TREE" && tar --exclude ./.git -cf - .) | (cd "$W" && tar -xf -)
"$LAB/tools/prepare-tree.sh" "$W" > "$OUT/prepare.txt" 2>&1

# 2. Build, vet, the run's own test suite. Exit codes are recorded, never fatal.
set +e
(cd "$W" && go build ./...) > "$OUT/build.txt" 2>&1; echo $? > "$OUT/build.rc"
(cd "$W" && go vet ./...) > "$OUT/vet.txt" 2>&1; echo $? > "$OUT/vet.rc"
(cd "$W" && go test -json -count=1 ./...) > "$OUT/owntests.json" 2> "$OUT/owntests.err"; echo $? > "$OUT/owntests.rc"

# 3. Sealed regression suite and sealed acceptance tests, each on its own copy of the prepared tree.
"$PY" "$LAB/tools/regression.py" "$W" --out "$OUT/regression.json" > "$OUT/regression.txt" 2>&1; echo $? > "$OUT/regression.rc"
"$PY" "$LAB/tests/acceptance/run_acceptance.py" "$W" --out "$OUT/acceptance.json" > "$OUT/acceptance.txt" 2>&1; echo $? > "$OUT/acceptance.rc"

# 4. Metrics.
"$PY" "$LAB/tools/collect.py" "$RUN" --out "$RUN/metrics.json" > "$OUT/collect.txt" 2>&1; echo $? > "$OUT/collect.rc"
set -e

"$PY" - "$RUN" "$OUT" <<'EOF'
import json, os, subprocess, sys, datetime
run, out = sys.argv[1], sys.argv[2]
rd = lambda n: open(os.path.join(out, n), errors="replace").read()
rc = lambda n: int(rd(n + ".rc").strip())
def load(n):
    p = os.path.join(out, n)
    return json.load(open(p)) if os.path.exists(p) else None

own = {}
for line in rd("owntests.json").splitlines():
    try:
        ev = json.loads(line)
    except ValueError:
        continue
    if ev.get("Test") and ev.get("Action") in ("pass", "fail", "skip"):
        own["%s.%s" % (ev["Package"], ev["Test"])] = ev["Action"]
top = {k: v for k, v in own.items() if "/" not in k.rsplit(".", 1)[-1]}
acc = load("acceptance.json")
reg = load("regression.json")
ver = lambda *c: subprocess.run(list(c), capture_output=True, text=True).stdout.strip().splitlines()[0]
E = {
    "run_dir": run,
    "evaluated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
    "tools": {"go": ver("go", "version"), "python": ver("/usr/bin/python3", "--version")},
    "build": {"ok": rc("build") == 0, "output_tail": rd("build.txt")[-4000:]},
    "vet": {"ok": rc("vet") == 0, "output_tail": rd("vet.txt")[-4000:]},
    "own_tests": {"exit_code": rc("owntests"), "top_level": {s: sum(1 for v in top.values() if v == s) for s in ("pass", "fail", "skip")},
                  "all_including_subtests": {s: sum(1 for v in own.values() if v == s) for s in ("pass", "fail", "skip")},
                  "failed": sorted(k for k, v in own.items() if v == "fail"),
                  "stderr_tail": rd("owntests.err")[-4000:]},
    "regression": reg if reg else {"status": "error", "output_tail": rd("regression.txt")[-4000:]},
    "acceptance": acc if acc else {"status": "error", "output_tail": rd("acceptance.txt")[-4000:]},
    "metrics_ok": rc("collect") == 0,
}
if acc:
    E["acceptance_summary"] = {
        "score": acc["summary"]["passed"], "total": acc["summary"]["total"],
        "requirements": acc["requirements"],
        "critical_failed": sorted(t for t, v in acc["tests"].items() if v["critical"] and v["status"] != "pass"),
        "failed": sorted(t for t, v in acc["tests"].items() if v["status"] != "pass")}
    # AM-10: failure kind of every failing test, and of the critical ones.
    kinds = ("feature_not_served", "assertion_failed", "error", "not_run", "not_recorded")
    kind = lambda v: v.get("failure_kind") or "not_recorded"
    E["acceptance_summary"]["failed_by_kind"] = {k: sorted(t for t, v in acc["tests"].items()
                                                           if v["status"] != "pass" and kind(v) == k) for k in kinds}
    E["acceptance_summary"]["critical_failed_by_kind"] = {k: sorted(t for t, v in acc["tests"].items()
                                                                    if v["critical"] and v["status"] != "pass" and kind(v) == k)
                                                          for k in kinds}
if reg and "regressions" in reg:
    E["regression_by_kind"] = {
        "no_longer_compiles": sorted(x["test"] for x in reg["regressions"] if x["status"] == "no_compile"),
        "fails": sorted(x["test"] for x in reg["regressions"] if x["status"] != "no_compile")}
json.dump(E, open(os.path.join(run, "evaluation.json"), "w"), indent=1)
s = E.get("acceptance_summary", {})
print("evaluated %s: build %s, vet %s, regression %s, acceptance %s/%s, metrics %s" % (
    os.path.basename(run), "ok" if E["build"]["ok"] else "FAILED", "ok" if E["vet"]["ok"] else "issues",
    E["regression"].get("status"), s.get("score"), s.get("total"), "ok" if E["metrics_ok"] else "FAILED"))
EOF
