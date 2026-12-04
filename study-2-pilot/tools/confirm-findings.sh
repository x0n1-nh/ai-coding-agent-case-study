#!/bin/bash
# confirm-findings.sh: after the review session (protocol section 11).
# Runs every check written for a SERIOUS finding on all four implementations and on the reference,
# and writes lab/review/CONFIRMATIONS.json. It also lists every tool call of the review session that
# names a path outside the review folder. It changes nothing else.
set -euo pipefail

LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REVIEW=/Users/operator/Projects/dhx-review
REVIEW_PROJECT=/Users/operator/.claude/projects/-Users-operator-Projects-dhx-review
KEY="$LAB/results/review/review-key.txt"
OUT="$LAB/results/review/CONFIRMATIONS.json"

for p in "$REVIEW/findings.json" "$KEY" "$LAB/tests/reference"; do
  [ -e "$p" ] || { echo "missing: $p" >&2; exit 1; }
done
mkdir -p "$LAB/results/review"

/usr/bin/python3 -I - "$LAB" "$REVIEW" "$REVIEW_PROJECT" "$KEY" "$OUT" <<'PY'
import glob, json, os, re, shutil, subprocess, sys, tempfile
lab, review, rproj, keyf, out = sys.argv[1:6]
sys.path.insert(0, os.path.join(lab, "tools"))
import collect  # noqa: E402

key = dict(re.findall(r"^([WXYZ]) = (dhx-ws-\d)", open(keyf).read(), re.M))
task = open(os.path.join(lab, "task", "TASK.md")).read()
norm = lambda s: re.sub(r"[`*]", "", " ".join((s or "").split()))
findings = json.load(open(os.path.join(review, "findings.json"))).get("findings", [])

# Prepared copies of the four final trees (as captured, untracked files included) and of the reference.
scratch = tempfile.mkdtemp(prefix="dhx-confirm-")
trees = {}
for ws in ["dhx-ws-1", "dhx-ws-2", "dhx-ws-3", "dhx-ws-4"]:
    dst = os.path.join(scratch, ws)
    shutil.copytree(os.path.join(lab, "results", "runs", ws, "workspace"), dst, symlinks=True, ignore=shutil.ignore_patterns(".git"))
    trees[ws] = dst
trees["reference"] = os.path.join(scratch, "reference")
shutil.copytree(os.path.join(lab, "tests", "reference"), trees["reference"], symlinks=True)

def run_check(path, tree):
    p = subprocess.run([sys.executable, path], cwd=scratch, env=dict(os.environ, TREE=tree, GOTOOLCHAIN="local"),
                       capture_output=True, text=True, timeout=900)
    return {0: "pass", 1: "fail"}.get(p.returncode, "error")

checks, unchecked = [], []
for f in findings:
    if str(f.get("severity", "")).upper() != "SERIOUS":
        continue
    target = key.get(str(f.get("implementation", "")).strip())
    path = os.path.join(review, f["check"]) if f.get("check") else None
    if not path or not os.path.isfile(path):
        unchecked.append({"id": f.get("id"), "raised_against": target, "requirement": f.get("requirement"),
                          "reason": "no check file"})
        continue
    quote_ok = bool(f.get("quote")) and norm(f["quote"]) in norm(task)
    results = {name: run_check(path, tree) for name, tree in trees.items()}
    confirmed = quote_ok and target is not None and results.get(target) == "fail"
    checks.append({"id": f.get("id"), "requirement": f.get("requirement"), "quote": f.get("quote"),
                   "quote_found_in_task": quote_ok, "raised_against": target, "check": f.get("check"),
                   "results": results, "confirmed": confirmed,
                   "reason": None if confirmed else ("quote not found in TASK.md" if not quote_ok else
                                                     "the check does not fail on the implementation it was raised against")})
shutil.rmtree(scratch, ignore_errors=True)

# Review session: tool calls naming a path outside the review folder.
outside = []
for t in sorted(glob.glob(os.path.join(rproj, "*.jsonl")) + glob.glob(os.path.join(rproj, "*", "subagents", "*.jsonl"))):
    for line in open(t, errors="replace"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("type") != "assistant":
            continue
        for c in (r.get("message") or {}).get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_use":
                for p in collect.paths_in_tool_call(c.get("name"), c.get("input"), review):
                    shown = p.replace("/NAME-MENTION:", "")
                    real = os.path.normpath(os.path.expanduser(shown)) if shown.startswith(("/", "~")) else shown
                    if real == review or real.startswith(review + "/"):
                        continue
                    if collect.classify_path(real, review, "", []) is None and not p.startswith("/NAME-MENTION:"):
                        continue
                    outside.append({"tool": c.get("name"), "path": shown, "id": c.get("id")})

doc = {"checks": checks, "unchecked_serious_findings": unchecked, "review_outside_paths": outside,
       "review_transcripts_found": bool(glob.glob(os.path.join(rproj, "*.jsonl"))),
       "serious_findings": sum(1 for f in findings if str(f.get("severity", "")).upper() == "SERIOUS"),
       "complete": True}
json.dump(doc, open(out, "w"), indent=1)
print("checks run: %d (confirmed %d); SERIOUS findings without a check: %d; review tool calls naming outside paths: %d" % (
    len(checks), sum(c["confirmed"] for c in checks), len(unchecked), len(outside)))
print("written: %s" % out)
PY
