#!/bin/bash
# export-for-review.sh: after the four evaluations (protocol section 11).
# Exports source and tests of each captured final tree, without history and without process files,
# into ~/Projects/dhx-review/W, X, Y, Z in a random order; writes the key to lab/sealed/review-key.txt.
# The review folder also receives: the baseline, TASK.md, the server launcher of the acceptance
# harness (harness/server.py, harness/client.py, harness/prepare-tree.sh) and one example check.
set -euo pipefail

LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REVIEW=/Users/operator/Projects/dhx-review
KEY="$LAB/results/review/review-key.txt"
COMMIT=e6361caa512547052b1013dbf4544e6d7ff32604

[ ! -e "$REVIEW" ] || { echo "refusing: $REVIEW exists" >&2; exit 1; }
[ ! -e "$KEY" ] || { echo "refusing: $KEY exists" >&2; exit 1; }
for ws in dhx-ws-1 dhx-ws-2 dhx-ws-3 dhx-ws-4; do
  [ -f "$LAB/results/runs/$ws/evaluation.json" ] || { echo "not evaluated yet: $ws" >&2; exit 1; }
done

/usr/bin/python3 -I - "$LAB" "$REVIEW" "$KEY" "$COMMIT" <<'PY'
import os, random, shutil, subprocess, sys
lab, review, key, commit = sys.argv[1:5]
sys.path.insert(0, os.path.join(lab, "tools"))
from collect import classify_file  # same process-file rule as the size metric

runs = ["dhx-ws-1", "dhx-ws-2", "dhx-ws-3", "dhx-ws-4"]
letters = ["W", "X", "Y", "Z"]
random.SystemRandom().shuffle(runs)
os.makedirs(review)
lines = []
for letter, ws in zip(letters, runs):
    tree = os.path.join(lab, "results", "runs", ws, "workspace")
    git = lambda *a: subprocess.run(["git", "-C", tree] + list(a), capture_output=True, text=True, check=True).stdout
    files = set(git("ls-files", "--cached", "--others", "--exclude-standard", "-z").split("\0")) - {""}
    kept = 0
    for rel in sorted(files):
        src = os.path.join(tree, rel)
        if not os.path.isfile(src) or os.path.islink(src) or classify_file(rel) == "process" or rel.startswith("ui/build/"):
            continue
        dst = os.path.join(review, letter, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        kept += 1
    lines.append("%s = %s (%d files)" % (letter, ws, kept))
open(key, "w").write("Review key, written by export-for-review.sh. Keep sealed from the review session.\n" + "\n".join(lines) + "\n")

base = os.path.join(review, "baseline")
os.makedirs(base)
p1 = subprocess.Popen(["git", "-C", os.path.join(lab, "baseline"), "archive", commit], stdout=subprocess.PIPE)
subprocess.run(["tar", "-x", "-C", base], stdin=p1.stdout, check=True)
p1.wait()
shutil.copy2(os.path.join(lab, "task", "TASK.md"), os.path.join(review, "TASK.md"))
h = os.path.join(review, "harness")
os.makedirs(h)
shutil.copy2(os.path.join(lab, "tests", "acceptance", "harness", "client.py"), h)
shutil.copy2(os.path.join(lab, "tools", "prepare-tree.sh"), h)
src = open(os.path.join(lab, "tests", "acceptance", "harness", "server.py")).read()
src = src.replace("The tree is prepared with lab/bin/prepare-tree.sh before it is built.",
                  "The tree is prepared with harness/prepare-tree.sh before it is built.")
src = src.replace('LAB = os.path.abspath(os.path.join(HERE, "..", "..", ".."))\nPREPARE = os.path.join(LAB, "tools", "prepare-tree.sh")',
                  'PREPARE = os.path.join(HERE, "prepare-tree.sh")')
assert "LAB" not in src, "server.py still refers to the lab"
open(os.path.join(h, "server.py"), "w").write(src)
shutil.copy2(os.path.join(lab, "tools", "review", "example_test.py"), h)
os.makedirs(os.path.join(review, "checks"))
print("exported %s; key written to %s" % (", ".join(letters), key))
PY
