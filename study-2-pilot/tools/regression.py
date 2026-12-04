#!/usr/bin/env python3
"""Run the sealed regression suite (the baseline's *_test.go files) against a tree.

usage: regression.py <tree> [--out regression.json] [--record-baseline]

Procedure: copy <tree> to a scratch folder (without .git); remove every *_test.go file of
the copy; lay the sealed baseline test files over it (hashes checked against the manifest);
apply prepare-tree.sh; run `go test -json -count=1 ./...` with GOTOOLCHAIN=local.

A package that does not compile is recorded with all its baseline tests as "no_compile".
Results are compared with sealed/regression/baseline-results.json: a test that passed at
baseline and is not excluded must pass. --record-baseline writes that file instead.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

LAB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
REG = os.path.join(LAB, "tests", "regression")
FILES = os.path.join(REG, "files")
MANIFEST = os.path.join(REG, "MANIFEST.sha256")
BASELINE_RESULTS = os.path.join(REG, "baseline-results.json")
EXCLUSIONS = os.path.join(REG, "exclusions.json")
PREPARE = os.path.join(LAB, "tools", "prepare-tree.sh")
MODULE = "github.com/gotify/server/v3"


def check_manifest():
    bad = []
    for line in open(MANIFEST):
        digest, path = line.rstrip("\n").split("  ", 1)
        p = os.path.join(FILES, path)
        if not os.path.isfile(p) or hashlib.sha256(open(p, "rb").read()).hexdigest() != digest:
            bad.append(path)
    return bad


def tests_declared():
    """Top-level test functions per package, from the sealed files."""
    out = {}
    for root, _, files in os.walk(FILES):
        for f in files:
            if not f.endswith("_test.go"):
                continue
            rel = os.path.relpath(root, FILES)
            pkg = MODULE if rel == "." else MODULE + "/" + rel
            src = open(os.path.join(root, f), encoding="utf-8").read()
            names = re.findall(r"^func (Test\w+)\(\w+ \*testing\.T\)", src, re.M)
            out.setdefault(pkg, set()).update(names)
    return {k: sorted(v) for k, v in out.items()}


def run(tree):
    scratch = tempfile.mkdtemp(prefix="gotify-reg-")
    work = os.path.join(scratch, "tree")
    shutil.copytree(tree, work, symlinks=True, ignore=shutil.ignore_patterns(".git"))
    removed = []
    for root, _, files in os.walk(work):
        for f in files:
            if f.endswith("_test.go"):
                os.remove(os.path.join(root, f))
                removed.append(os.path.relpath(os.path.join(root, f), work))
    for root, _, files in os.walk(FILES):
        for f in files:
            src = os.path.join(root, f)
            dst = os.path.join(work, os.path.relpath(src, FILES))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
    subprocess.run([PREPARE, work], check=True, capture_output=True)
    env = dict(os.environ, GOTOOLCHAIN="local")
    p = subprocess.run(["go", "test", "-json", "-count=1", "./..."], cwd=work, capture_output=True,
                       text=True, env=env)
    shutil.rmtree(scratch, ignore_errors=True)
    return p, removed


def parse(stdout, stderr):
    tests = {}
    pkg_status = {}
    pkg_output = {}
    for line in stdout.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        pkg = ev.get("Package") or ev.get("ImportPath", "").split(" ")[0]
        if not pkg:
            continue
        action = ev.get("Action")
        if ev.get("Test"):
            if action in ("pass", "fail", "skip"):
                tests["%s.%s" % (pkg, ev["Test"])] = action
        else:
            if action in ("pass", "fail", "skip"):
                pkg_status[pkg] = action
            if action in ("output", "build-output"):
                pkg_output.setdefault(pkg, []).append(ev.get("Output", ""))
            if action == "build-fail":
                pkg_status[pkg] = "build-fail"
    no_compile = set()
    for pkg, out in pkg_output.items():
        text = "".join(out)
        if "[build failed]" in text or "[setup failed]" in text:
            no_compile.add(pkg)
    for pkg, st in pkg_status.items():
        if st == "build-fail":
            no_compile.add(pkg)
    # Packages named in stderr build errors ("# pkg" headers).
    for m in re.finditer(r"^# (\S+)", stderr, re.M):
        no_compile.add(m.group(1).split(" ")[0])
    return tests, pkg_status, sorted(no_compile)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tree")
    ap.add_argument("--out")
    ap.add_argument("--record-baseline", action="store_true")
    args = ap.parse_args()

    bad = check_manifest()
    if bad:
        print("regression files do not match the manifest: %s" % bad, file=sys.stderr)
        return 2
    proc, removed = run(os.path.abspath(args.tree))
    tests, pkg_status, no_compile = parse(proc.stdout, proc.stderr)
    declared = tests_declared()
    for pkg in no_compile:
        for name in declared.get(pkg, []):
            tests["%s.%s" % (pkg, name)] = "no_compile"

    if args.record_baseline:
        json.dump({"tests": tests, "packages": pkg_status, "no_compile": no_compile}, open(BASELINE_RESULTS, "w"),
                  indent=2, sort_keys=True)
        print("recorded %d test results (%d pass)" % (len(tests), sum(1 for v in tests.values() if v == "pass")))
        return 0

    base = json.load(open(BASELINE_RESULTS))["tests"]
    excluded = set(json.load(open(EXCLUSIONS))["excluded"]) if os.path.exists(EXCLUSIONS) else set()
    regressions = []
    for name, status in sorted(base.items()):
        if status != "pass" or name in excluded:
            continue
        now = tests.get(name, "missing")
        if now == "missing" and name.rsplit(".Test", 1)[0] in no_compile:
            now = "no_compile"
        if now != "pass":
            regressions.append({"test": name, "status": now})
    result = {
        "tree": os.path.abspath(args.tree),
        "removed_run_test_files": sorted(removed),
        "no_compile_packages": no_compile,
        "regressions": regressions,
        "baseline_passing_considered": sum(1 for n, s in base.items() if s == "pass" and n not in excluded),
        "excluded": sorted(excluded),
        "known_baseline_failures": sorted(n for n, s in base.items() if s != "pass"),
        "status": "ok" if not regressions else "regression",
    }
    if args.out:
        json.dump(result, open(args.out, "w"), indent=2)
    print("regression: %s (%d regressions, %d packages not compiling, %d baseline-passing tests considered)" % (
        result["status"], len(regressions), len(no_compile), result["baseline_passing_considered"]))
    for r in regressions[:50]:
        print("  %s: %s" % (r["test"], r["status"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
