#!/usr/bin/env python3
"""Compare a level-1 re-evaluation (tools/level1.sh) with the published results.

usage: level1_compare.py <workdir>

Added for the public repository; not used during the experiment.
For A1, B1, B2, A2 the reference values are results/runs/<workspace>/evaluation.json; for the reference
implementation, protocol/validation/pipeline-reference-evaluation.json (the evaluation of the reference
recorded before the freeze). Review checks are compared with results/review/CONFIRMATIONS.json.
Own-test counts are printed for information and not compared: they depend on the machine (the
baseline's own test.TestWithWd fails on the original machine, BASELINE.md).
Exit 0 if every compared value is equal, 1 otherwise.
"""
import json
import os
import sys

S2 = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
WS = {"A1": "dhx-ws-1", "B1": "dhx-ws-2", "B2": "dhx-ws-3", "A2": "dhx-ws-4", "reference": "reference"}


def view(E):
    acc = E.get("acceptance_summary") or {}
    reg = E.get("regression") or {}
    return {
        "build ok": (E.get("build") or {}).get("ok"),
        "vet ok": (E.get("vet") or {}).get("ok"),
        "regression status": reg.get("status"),
        "regressions": sorted(x.get("test") for x in reg.get("regressions", [])),
        "packages not compiling": reg.get("no_compile_packages"),
        "baseline-passing tests considered": reg.get("baseline_passing_considered"),
        "acceptance score": "%s/%s" % (acc.get("score"), acc.get("total")),
        "acceptance failed": acc.get("failed"),
        "requirements": acc.get("requirements"),
    }


def main():
    work = os.path.abspath(sys.argv[1])
    conf = json.load(open(os.path.join(S2, "results", "review", "CONFIRMATIONS.json")))
    expected_checks = {c["id"]: c["results"] for c in conf["checks"]}
    bad = 0
    table = []
    for name, ws in WS.items():
        pub_path = (os.path.join(S2, "protocol", "validation", "pipeline-reference-evaluation.json") if name == "reference"
                    else os.path.join(S2, "results", "runs", ws, "evaluation.json"))
        got_path = os.path.join(work, name, "evaluation.json")
        if not os.path.exists(got_path):
            print("%s: no evaluation.json in %s" % (name, os.path.join(work, name)))
            bad += 1
            continue
        pub, got = view(json.load(open(pub_path))), view(json.load(open(got_path)))
        for k in pub:
            same = pub[k] == got[k]
            bad += not same
            if not same:
                print("%s: %s differs: published %r, now %r" % (name, k, pub[k], got[k]))
        own = (json.load(open(got_path)).get("own_tests") or {}).get("top_level")
        checks = json.load(open(os.path.join(work, name, "checks.json")))
        diff = {i: (r[ws], checks.get(i)) for i, r in expected_checks.items() if r[ws] != checks.get(i)}
        bad += len(diff) + (set(checks) != set(expected_checks))
        for i, (e, g) in sorted(diff.items()):
            print("%s: check %s: published %s, now %s" % (name, i, e, g))
        fails = sorted(i for i, r in checks.items() if r == "fail")
        table.append((name, got["build ok"], got["regression status"], got["acceptance score"],
                      len(fails), ", ".join(fails), own))
    print("")
    print("| Implementation | Build | Regression | Acceptance | Review checks failing | Which | Own tests (info) |")
    print("|---|---|---|---|---|---|---|")
    for row in table:
        print("| %s | %s | %s | %s | %d | %s | %s |" % row)
    print("")
    print("RESULT: %s" % ("all compared values equal the published results" if not bad else "%d difference(s)" % bad))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
