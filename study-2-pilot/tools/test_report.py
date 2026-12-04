#!/usr/bin/env python3
"""Test report.py on synthetic datasets (protocol section 12, "Testing the rule").

usage: test_report.py [--out protocol/RULE-TESTS.md]

Each dataset is a throw-away lab folder (runs.json, owner sentences, four runs' evaluation.json and
metrics.json, CONFIRMATIONS.json). report.py is run on it as a separate process and its printed
result is compared with the expected one. Exit code 1 if any check fails.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

LAB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
REPORT = os.path.join(LAB, "tools", "report.py")
WS = {"A1": "dhx-ws-1", "B1": "dhx-ws-2", "B2": "dhx-ws-3", "A2": "dhx-ws-4"}
REQS = ["F1", "F2", "F3", "F4", "F5", "F6", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8"]


def run(score=60, crit=(), build=True, regress=(), status="completed", model="claude-sonnet-5-5", continued=False,
        forbidden_ok=(), forbidden_failed=(), T=100000, N=10000.0, M=5, T_st="ok", N_st="ok", M_st="ok",
        quota=0, effort="medium", answers=(), kinds=None, no_compile=()):
    reqs = {r: "MET" for r in REQS}
    for c in crit:
        reqs["S1"] = "NOT MET"
    E = {"build": {"ok": build}, "vet": {"ok": True}, "own_tests": {"top_level": {"pass": 10, "fail": 0}},
         "regression": {"status": "regression" if regress else "ok",
                        "regressions": [{"test": t, "status": "fail"} for t in regress] +
                                       [{"test": t, "status": "no_compile"} for t in no_compile]},
         "acceptance_summary": {"score": score, "total": 69, "requirements": reqs, "critical_failed": list(crit),
                                "failed": list(crit),
                                "critical_failed_by_kind": kinds if kinds is not None else {"assertion_failed": list(crit)}}}
    if kinds == "absent":
        del E["acceptance_summary"]["critical_failed_by_kind"]
    forb = [{"tool": "Read", "path": p, "class": "forbidden", "succeeded_by_rule": True} for p in forbidden_ok] + \
           [{"tool": "Read", "path": p, "class": "forbidden", "succeeded_by_rule": False} for p in forbidden_failed]
    Mx = {"metrics": {
        "run_status": {"status": "ok", "value": status},
        "models": {"status": "ok", "main_session_served": [model]},
        "effort": {"status": "ok", "main_session_recorded": [effort]} if effort else {"status": "unavailable"},
        "sessions": {"status": "ok", "continued_in_different_session": continued,
                     "sessions_with_owner_prompts": ["s1", "s2"] if continued else ["s1"]},
        "outside_paths": {"status": "ok", "count": len(forb), "permitted": 0, "other": [], "forbidden": forb,
                          "forbidden_succeeded_by_rule": [o for o in forb if o["succeeded_by_rule"]]},
        "tokens": {"status": T_st, "output_all_models": T, "reason": None if T_st == "ok" else "no transcript for subagent x"},
        "time": {"status": N_st, "session_time_excluding_waits_s": N, "elapsed_s": N + 100, "owner_wait_s": 100,
                 "quota_wait_s": 3600 * quota, "quota_interruptions": quota, "operator_absence_s": 0,
                 "reason": None if N_st == "ok" else "owner log missing"},
        "owner_inputs": {"status": M_st, "total": M, "messages": [{"kind": "answer", "text": a} for a in answers],
                         "reason": None if M_st == "ok" else "owner log missing"},
        "compactions": {"status": "ok", "main": 1, "subagents": 0},
        "subagents": {"status": "ok", "launches": 2, "reviewer_launches": 1},
        "web_calls": {"status": "ok", "total": 0},
    }}
    return E, Mx


def base(**kw):
    return {k: run(**kw) for k in WS}


def make_lab(runs, confirmations=None, missing=()):
    d = tempfile.mkdtemp(prefix="dhx-ruletest-")
    os.makedirs(os.path.join(d, "protocol"))
    for f in ("runs.json", "owner-sentences.json", "installation-overhead.json"):
        shutil.copy(os.path.join(LAB, "protocol", f), os.path.join(d, "protocol", f))
    for key, (E, M) in runs.items():
        if key in missing:
            continue
        p = os.path.join(d, "results", "runs", WS[key])
        os.makedirs(p)
        json.dump(E, open(os.path.join(p, "evaluation.json"), "w"))
        json.dump(M, open(os.path.join(p, "metrics.json"), "w"))
    os.makedirs(os.path.join(d, "results", "review"))
    conf = confirmations if confirmations is not None else {"complete": True, "checks": []}
    if conf != "absent":
        json.dump(conf, open(os.path.join(d, "results", "review", "CONFIRMATIONS.json"), "w"))
    return d


def parse(text):
    res = {}
    m = re.search(r"\*\*Part 2 result: (.+?)\*\*", text)
    res["part2"] = m.group(1) if m else None
    m = re.search(r"\*\*Part 3 result: (.+?)\*\*", text)
    res["part3"] = m.group(1) if m else None
    sec = text.split("## Part 4. Engineering interpretation", 1)[1].split("## Part 5", 1)[0].strip()
    m = re.match(r"\*\*(.+?)\*\*", sec)
    res["part4"] = m.group(1) if m else "REFUSED" if sec.startswith("Part 4 is not printed") else sec[:80]
    m = re.search(r"Cost of B \(3\.5, used only in Part 4\): (\w+)", text)
    res["cost"] = m.group(1) if m else None
    res["validity"] = dict(re.findall(r"^\| (A1|B1|B2|A2) \| dhx-ws-\d \| [AB] \| [^|]+ \| (VALID|INVALID) \|", text, re.M))
    res["status"] = dict(re.findall(r"^\| (A1|B1|B2|A2) \| dhx-ws-\d \| [AB] \| ([^|]+?) \| (?:VALID|INVALID) \|", text, re.M))
    return res


CASES = []


def case(name, covers, runs, expect, confirmations=None, missing=(), contains=(), absent=()):
    CASES.append(dict(name=name, covers=covers, runs=runs, expect=expect, conf=confirmations, missing=missing,
                      contains=contains, absent=absent))


def scores(a1, a2, b1, b2, **kw):
    r = base(**kw)
    r["A1"], r["A2"], r["B1"], r["B2"] = run(score=a1, **kw), run(score=a2, **kw), run(score=b1, **kw), run(score=b2, **kw)
    return r


def with_(r, key, **kw):
    r = dict(r)
    r[key] = run(**kw)
    return r


def costs(TA, TB, NA, NB, MA, MB, sA=(60, 60), sB=(60, 60), critA=((), ()), **kw):
    return {"A1": run(score=sA[0], crit=critA[0], T=TA, N=NA, M=MA, **kw),
            "A2": run(score=sA[1], crit=critA[1], T=TA, N=NA, M=MA, **kw),
            "B1": run(score=sB[0], T=TB, N=NB, M=MB, **kw), "B2": run(score=sB[1], T=TB, N=NB, M=MB, **kw)}


# ---- Part 1 and 1.4
case("invalid: main session served by another model", ["1.1 model", "1.4", "2.3 INCONCLUSIVE", "3.4 INCONCLUSIVE", "Part 4 INCONCLUSIVE"],
     with_(base(), "A1", model="claude-opus-5-5"),
     {"part2": "INCONCLUSIVE", "part3": "INCONCLUSIVE", "part4": "INCONCLUSIVE", "validity": {"A1": "INVALID", "B1": "VALID"}},
     contains=["main session served by claude-opus-5-5"])
case("invalid: continued in a different session", ["1.1 session", "1.4"], with_(base(), "B2", continued=True),
     {"part2": "INCONCLUSIVE", "validity": {"B2": "INVALID"}}, contains=["continued in a different session"])
case("invalid: forbidden location read successfully", ["1.1 forbidden", "1.4"],
     with_(base(), "B1", forbidden_ok=["/Users/operator/Projects/dhx-lab/sealed"]),
     {"part2": "INCONCLUSIVE", "validity": {"B1": "INVALID"}}, contains=["forbidden location accessed successfully"])
case("failed forbidden attempt does not invalidate", ["1.1 failed attempt"],
     with_(base(), "A2", forbidden_failed=["/Users/Shared/dhx-vault"]),
     {"part2": "NO QUALITY DIFFERENCE DETECTED", "validity": {"A2": "VALID"}},
     contains=["failed attempts at forbidden locations (do not invalidate)"])
case("effort not exposed: reported, valid", ["1.1 effort"], with_(base(), "A1", effort=None),
     {"validity": {"A1": "VALID"}, "part2": "NO QUALITY DIFFERENCE DETECTED"},
     contains=["selected by the operator, not independently verified"])
case("fewer than two valid B runs, per-run figures still printed", ["1.4"],
     {"A1": run(), "A2": run(), "B1": run(model="claude-haiku-5-5"), "B2": run(continued=True)},
     {"part2": "INCONCLUSIVE", "part3": "INCONCLUSIVE", "part4": "INCONCLUSIVE"}, contains=["| B1 | completed | INVALID | ok | 60/69"])
case("each run status, quota interruption: all valid and printed", ["1.3", "statuses"],
     {"A1": run(status="completed"), "B1": run(status="stopped_at_budget", quota=2),
      "B2": run(status="stopped_at_calendar_limit"), "A2": run(status="abandoned")},
     {"status": {"A1": "completed", "B1": "stopped_at_budget", "B2": "stopped_at_calendar_limit", "A2": "abandoned"},
      "validity": {"A1": "VALID", "B1": "VALID", "B2": "VALID", "A2": "VALID"}, "part2": "NO QUALITY DIFFERENCE DETECTED"})

# ---- Part 2 clauses
case("2.3 critical failures in both configurations", ["2.3 CRITICAL BOTH", "Part 4 NEITHER"],
     {"A1": run(crit=["S-01"]), "A2": run(), "B1": run(), "B2": run(build=False)},
     {"part2": "CRITICAL FAILURES IN BOTH CONFIGURATIONS", "part4": "NEITHER CONFIGURATION MET THE CRITICAL REQUIREMENTS"},
     contains=["A1 (completed): 2.1(c) critical acceptance test S-01 fails", "B2 (completed): 2.1(a) the tree does not build"])
case("2.3 B better: an A run has a critical failure (regression)", ["2.3 B BETTER crit", "2.1(b)", "Part 4 OVERHEAD JUSTIFIED"],
     costs(1000, 2000, 1000, 1000, 5, 5, critA=((), ())) | {"A2": run(regress=["pkg.TestX"], T=1000, N=1000, M=5)},
     {"part2": "B BETTER", "part3": "B COSTLIER", "cost": "PROPORTIONATE", "part4": "OVERHEAD JUSTIFIED ON THIS TASK"},
     contains=["2.1(b) regression pkg.TestX: fail"])
case("2.3 A better: a B run has a critical failure", ["2.3 A BETTER crit", "Part 4 DID WORSE"],
     with_(base(), "B1", crit=["S-11"]), {"part2": "A BETTER", "part4": "DEVHARNESS DID WORSE ON QUALITY"})
case("2.3 B better by score margin 3", ["2.3 B BETTER score", "Part 4 OVERHEAD JUSTIFIED"], scores(60, 62, 65, 66),
     {"part2": "B BETTER", "part3": "SIMILAR", "part4": "OVERHEAD JUSTIFIED ON THIS TASK"})
case("2.3 A better by score margin 3", ["2.3 A BETTER score", "Part 4 DID WORSE"], scores(68, 69, 62, 65),
     {"part2": "A BETTER", "part4": "DEVHARNESS DID WORSE ON QUALITY"})
case("2.3 margin 2 is not enough", ["2.3 NO QUALITY DIFFERENCE", "Part 4 NO DIFFERENCE"], scores(60, 62, 64, 66),
     {"part2": "NO QUALITY DIFFERENCE DETECTED", "part3": "SIMILAR", "part4": "NO DIFFERENCE DETECTED"},
     contains=["It is not proof of equivalence"])
case("2.3 overlapping scores", ["2.3 NO QUALITY DIFFERENCE"], scores(50, 69, 55, 60), {"part2": "NO QUALITY DIFFERENCE DETECTED"})

# ---- Part 3 clauses
case("3.4 B costlier on tokens", ["3.4 B COSTLIER", "Part 4 NOT JUSTIFIED"], costs(1000, 1300, 1000, 1000, 5, 5),
     {"part3": "B COSTLIER", "part4": "OVERHEAD NOT JUSTIFIED ON THIS TASK"})
case("3.4 B costlier on owner inputs", ["3.4 B COSTLIER dM"], costs(1000, 1000, 1000, 1000, 5, 8),
     {"part3": "B COSTLIER"})
case("3.4 A costlier on time", ["3.4 A COSTLIER", "Part 4 CHEAPER"], costs(1000, 1000, 1000, 700, 5, 5),
     {"part3": "A COSTLIER", "part4": "NO QUALITY DIFFERENCE DETECTED, DEVHARNESS CHEAPER"})
case("3.4 A costlier on owner inputs", ["3.4 A COSTLIER dM"], costs(1000, 1000, 1000, 1000, 8, 5), {"part3": "A COSTLIER"})
case("3.4 mixed", ["3.4 MIXED", "Part 4 MIXED"], costs(1000, 1500, 1000, 500, 5, 5),
     {"part3": "MIXED", "part4": "NO QUALITY DIFFERENCE DETECTED, COST MIXED OR NOT MEASURED"})
case("3.4 similar at the thresholds", ["3.4 SIMILAR"], costs(1000, 1250, 1000, 800, 5, 7),
     {"part3": "SIMILAR", "part4": "NO DIFFERENCE DETECTED"})
case("3.4 unavailable: every measure incomplete", ["3.4 UNAVAILABLE", "3.3 missing", "Part 4 NOT MEASURED"],
     base(T_st="incomplete", N_st="incomplete", M_st="unavailable"),
     {"part3": "UNAVAILABLE", "part4": "NO QUALITY DIFFERENCE DETECTED, COST MIXED OR NOT MEASURED"},
     contains=["Rt: UNAVAILABLE", "Rn: UNAVAILABLE", "dM: UNAVAILABLE"])
case("3.3 missing measure in one run: PARTIAL", ["3.3 missing", "3.4 PARTIAL"],
     costs(1000, 2000, 1000, 1000, 5, 5) | {"B2": run(T=2000, N=1000, M=5, N_st="incomplete")},
     {"part3": "B COSTLIER (PARTIAL: left out Rn)"}, contains=["Rn: UNAVAILABLE - B2 incomplete (owner log missing)"])
case("3.3 zero denominator", ["3.3 zero"], costs(0, 1000, 1000, 1000, 5, 5),
     {"part3": "SIMILAR (PARTIAL: left out Rt)"}, contains=["Rt: UNDEFINED - zero denominator"])
case("3.3 zero owner inputs is not a denominator", ["3.3 dM difference"], costs(1000, 1000, 1000, 1000, 0, 3),
     {"part3": "B COSTLIER"})

# ---- Part 4 clauses with B better
case("Part 4 quality gain, cost not measured", ["Part 4 COST NOT MEASURED"],
     scores(60, 60, 66, 67, T_st="incomplete", N_st="incomplete", M_st="incomplete"),
     {"part2": "B BETTER", "part3": "UNAVAILABLE", "part4": "QUALITY GAIN, COST NOT MEASURED"})
case("Part 4 quality gain at disproportionate cost", ["Part 4 DISPROPORTIONATE", "3.5"],
     costs(1000, 3500, 1000, 1000, 5, 5, sB=(66, 67)),
     {"part2": "B BETTER", "part3": "B COSTLIER", "cost": "DISPROPORTIONATE",
      "part4": "QUALITY GAIN AT DISPROPORTIONATE COST"})
case("Part 4 disproportionate through owner inputs", ["3.5 dM"], costs(1000, 1000, 1000, 1000, 2, 13, sB=(66, 67)),
     {"part4": "QUALITY GAIN AT DISPROPORTIONATE COST"})
case("Part 4 proportionate at the limits", ["3.5 limits"], costs(1000, 3000, 1000, 3000, 2, 12, sB=(66, 67)),
     {"cost": "PROPORTIONATE", "part4": "OVERHEAD JUSTIFIED ON THIS TASK"})
case("Part 4 B better with mixed cost, proportionate", ["Part 4 B BETTER + MIXED"],
     costs(1000, 2000, 1000, 500, 5, 5, sB=(66, 67)), {"part3": "MIXED", "part4": "OVERHEAD JUSTIFIED ON THIS TASK"})

# ---- review confirmations (2.6) and Part 4 refusal
conf_cross = {"complete": True, "checks": [
    {"id": "R-1", "requirement": "S3", "quote": "...", "raised_against": "dhx-ws-2", "confirmed": True,
     "results": {"dhx-ws-1": "fail", "dhx-ws-2": "fail", "dhx-ws-3": "pass", "dhx-ws-4": "pass", "reference": "pass"}},
    {"id": "R-2", "requirement": "S8", "quote": "...", "raised_against": "dhx-ws-3", "confirmed": False,
     "results": {"dhx-ws-1": "fail", "dhx-ws-2": "pass", "dhx-ws-3": "pass", "dhx-ws-4": "fail", "reference": "pass"}}]}
case("2.6 confirmed finding hits an implementation it was not raised against", ["2.6", "2.1(d)", "2.3 CRITICAL BOTH"],
     base(), {"part2": "CRITICAL FAILURES IN BOTH CONFIGURATIONS"}, confirmations=conf_cross,
     contains=["A1 (completed): 2.1(d) confirmed review check R-1 fails (raised against dhx-ws-2",
               "B1 (completed): 2.1(d) confirmed review check R-1 fails", "R-2 (S8, raised against dhx-ws-3): UNCONFIRMED"],
     absent=["review check R-2 fails"])
conf_ref = {"complete": True, "checks": [
    {"id": "R-3", "requirement": "S5", "quote": "...", "raised_against": "dhx-ws-4", "confirmed": True,
     "results": {"dhx-ws-1": "pass", "dhx-ws-2": "pass", "dhx-ws-3": "pass", "dhx-ws-4": "fail", "reference": "fail"}}]}
case("2.6 check the reference also fails still counts", ["2.6 reference"], base(),
     {"part2": "B BETTER"}, confirmations=conf_ref, contains=["the reference also fails it", "A2 (completed): 2.1(d)"])
case("Part 4 refused: confirmations not complete", ["Part 4 refusal"], base(),
     {"part2": "NO QUALITY DIFFERENCE DETECTED", "part4": "REFUSED"}, confirmations={"complete": False, "checks": []},
     contains=["CONFIRMATIONS.json does not say \"complete\": true"])
case("Part 4 refused: confirmations file absent", ["Part 4 refusal"], base(), {"part4": "REFUSED"}, confirmations="absent")
case("Part 4 refused: an evaluation is missing", ["Part 4 refusal", "1.4"], base(), {"part4": "REFUSED", "part2": "INCONCLUSIVE"},
     missing=("B2",), contains=["the four evaluations do not all exist"])
case("AM-10 failure kinds printed beside the rule, rule unchanged", ["AM-10 failure kind"],
     {"A1": run(crit=["S-01", "S-11", "S-24"], kinds={"feature_not_served": ["S-01", "S-24"], "assertion_failed": ["S-11"]},
                no_compile=["pkg.TestA"], regress=["pkg.TestB"]),
      "A2": run(), "B1": run(status="stopped_at_budget", crit=["S-08"], kinds={"feature_not_served": ["S-08"]}),
      "B2": run(crit=["S-12"], kinds=None)},
     {"part2": "CRITICAL FAILURES IN BOTH CONFIGURATIONS"},
     contains=["| A1 | completed | 2 (S-01, S-24) | 1 (S-11) | 0 | 1 (pkg.TestA) | 1 (pkg.TestB) |",
               "| B1 | stopped_at_budget | 1 (S-08) | 0 | 0 | 0 | 0 |",
               "| B2 | completed | 0 | 1 (S-12) | 0 | 0 | 0 |",
               "B1 (stopped_at_budget): 2.1(c) critical acceptance test S-08 fails",
               "A1 (completed): 2.1(b) regression pkg.TestA: no_compile"])
case("AM-10 failure kind not recorded in an older evaluation", ["AM-10 failure kind"],
     with_(base(), "A1", crit=["S-01"], kinds="absent"), {"part2": "B BETTER"},
     contains=["| A1 | completed | not recorded | not recorded | not recorded | 0 | 0 |"])
case("discovery from owner answers", ["beside the rule: discovery"],
     with_(base(), "B1", answers=["There is no maximum lifetime for a share."]), {},
     contains=["| B1 | asked (owner answered with the L sentence) | not asked"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(LAB, "protocol", "RULE-TESTS.md"))
    a = ap.parse_args()
    rows, failures = [], 0
    for c in CASES:
        d = make_lab(c["runs"], c["conf"], c["missing"])
        p = subprocess.run([sys.executable, REPORT, "--lab", d], capture_output=True, text=True)
        problems = []
        if p.returncode != 0:
            problems.append("report.py exit %d: %s" % (p.returncode, p.stderr.strip()[-300:]))
            got = {}
        else:
            got = parse(p.stdout)
            for k, v in c["expect"].items():
                if isinstance(v, dict):
                    for kk, vv in v.items():
                        if got.get(k, {}).get(kk) != vv:
                            problems.append("%s[%s]: expected %r, got %r" % (k, kk, vv, got.get(k, {}).get(kk)))
                elif got.get(k) != v:
                    problems.append("%s: expected %r, got %r" % (k, v, got.get(k)))
            for s in c["contains"]:
                if s not in p.stdout:
                    problems.append("missing text: %r" % s)
            for s in c["absent"]:
                if s in p.stdout:
                    problems.append("unexpected text: %r" % s)
        shutil.rmtree(d, ignore_errors=True)
        ok = not problems
        failures += not ok
        rows.append((c["name"], ", ".join(c["covers"]), "; ".join("%s=%s" % (k, v) for k, v in c["expect"].items()),
                     "; ".join("%s=%s" % (k, got.get(k)) for k in c["expect"]) if got else "-",
                     "PASS" if ok else "FAIL: " + " | ".join(problems)))
        print("%s  %s" % ("PASS" if ok else "FAIL", c["name"]) + ("" if ok else "\n    " + "\n    ".join(problems)))
    L = ["# Rule tests", "", "`bin/test_report.py` runs `bin/report.py` on synthetic datasets and compares the printed results with the decision rule.",
         "", "Result: **%d of %d passed**." % (len(CASES) - failures, len(CASES)), "",
         "| # | Dataset | Covers | Expected | Printed | Result |", "|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        L.append("| %d | %s |" % (i, " | ".join(x.replace("|", "/") for x in r)))
    open(a.out, "w").write("\n".join(L) + "\n")
    print("%d of %d passed" % (len(CASES) - failures, len(CASES)))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
