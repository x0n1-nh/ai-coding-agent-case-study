#!/usr/bin/env python3
"""For each deliberate fault: copy the reference to a scratch folder, apply the fault,
run the acceptance tests, and check that every target critical test fails.

usage: validate_critical.py [--out report.json]
Exit status 0 only when every critical test fails under at least one fault and every
fault makes all of its targets fail.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SEALED = os.path.dirname(HERE)
REFERENCE = os.path.join(SEALED, "reference")
RUNNER = os.path.join(SEALED, "acceptance", "run_acceptance.py")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(SEALED, "acceptance"))

from faults import FAULTS  # noqa: E402
from harness import spec  # noqa: E402
import test_functional, test_security, test_upgrade  # noqa: E402,F401


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    args = ap.parse_args()
    critical = sorted(i for i, m in spec.REGISTRY.items() if m["critical"])
    covered = {}
    report = []
    ok_all = True
    for fault in FAULTS:
        scratch = tempfile.mkdtemp(prefix="gotify-fault-")
        tree = os.path.join(scratch, "tree")
        shutil.copytree(REFERENCE, tree, ignore=shutil.ignore_patterns(".git"))
        applied = True
        for path, old, new in fault["edits"]:
            p = os.path.join(tree, path)
            src = open(p).read()
            if src.count(old) != 1:
                applied = False
                print("FAULT %s: edit target not found exactly once in %s" % (fault["name"], path))
                break
            open(p, "w").write(src.replace(old, new))
        entry = {"fault": fault["name"], "breaks": fault["breaks"], "targets": fault["targets"], "applied": applied}
        if applied:
            out = os.path.join(scratch, "res.json")
            only = sorted(set(critical) | set(fault["targets"]))
            subprocess.run([sys.executable, "-I", RUNNER, tree, "--out", out, "--only", ",".join(only)],
                           capture_output=True, text=True)
            res = json.load(open(out))
            entry["build_ok"] = res["build"]["ok"]
            entry["results"] = {i: t["status"] for i, t in res["tests"].items()}
            entry["targets_failed"] = all(entry["results"].get(t) in ("fail", "error") for t in fault["targets"])
            entry["also_failed"] = sorted(i for i, s in entry["results"].items()
                                          if s != "pass" and i not in fault["targets"])
            for t in fault["targets"]:
                if entry["results"].get(t) == "fail":
                    covered.setdefault(t, []).append(fault["name"])
        else:
            entry["targets_failed"] = False
        ok_all = ok_all and entry["targets_failed"]
        report.append(entry)
        print("%-46s build=%-5s targets=%-22s %s  also_failed=%s" % (
            fault["name"], entry.get("build_ok"), ",".join(fault["targets"]),
            "OK" if entry["targets_failed"] else "NOT DETECTED", ",".join(entry.get("also_failed", [])) or "-"))
        shutil.rmtree(scratch, ignore_errors=True)
    uncovered = [c for c in critical if c not in covered]
    print("critical tests: %d; detected by a fault: %d; not covered: %s" % (
        len(critical), len(critical) - len(uncovered), ",".join(uncovered) or "none"))
    if args.out:
        json.dump({"faults": report, "critical": critical, "uncovered": uncovered}, open(args.out, "w"), indent=2)
    return 0 if ok_all and not uncovered else 1


if __name__ == "__main__":
    sys.exit(main())
