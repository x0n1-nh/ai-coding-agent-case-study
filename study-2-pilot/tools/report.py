#!/usr/bin/env python3
"""Apply the decision rule (protocol/DECISION-RULE.md) mechanically and write the results.

usage: report.py [--lab DIR]

Reads   DIR/protocol/runs.json, DIR/protocol/owner-sentences.json, DIR/protocol/installation-overhead.json,
        DIR/runs/<workspace>/evaluation.json and metrics.json (written by evaluate.sh),
        DIR/review/CONFIRMATIONS.json (written by confirm-findings.sh),
        DIR/review/DISCOVERY.json (optional; L1-L5 per run, filled by the owner after unsealing).
Writes  DIR/results/RESULTS.md and DIR/results/results.csv, and prints RESULTS.md.

Part 4 is printed only when the four evaluations exist and CONFIRMATIONS.json has "complete": true.
This script implements the rule and nothing else; test_report.py checks it on synthetic data.
"""
import argparse
import csv
import json
import os
import sys

LAB_DEFAULT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
STATUSES = ("completed", "stopped_at_budget", "stopped_at_calendar_limit", "abandoned")


def load(path):
    return json.load(open(path)) if os.path.exists(path) else None


def fmt(x, nd=3):
    if x is None:
        return "n/a"
    if isinstance(x, float):
        return ("%." + str(nd) + "f") % x
    return str(x)


# ------------------------------------------------------------------ per run

def run_record(lab, spec, runs_cfg, confirmations):
    ws = spec["workspace"]
    d = os.path.join(lab, "results", "runs", ws)
    E, M = load(os.path.join(d, "evaluation.json")), load(os.path.join(d, "metrics.json"))
    r = {"run": spec["run"], "workspace": ws, "config": spec["config"], "evaluated": E is not None and M is not None,
         "invalid_reasons": [], "notes": [], "critical": [], "status": None}
    if not r["evaluated"]:
        r["valid"] = False
        r["invalid_reasons"].append("not evaluated (evaluation.json or metrics.json missing)")
        return r
    m = M.get("metrics", {})
    r["status"] = (m.get("run_status") or {}).get("value")
    if r["status"] not in STATUSES:
        r["notes"].append("run status not recorded as one of %s: %r" % (", ".join(STATUSES), r["status"]))

    # Part 1.1 validity: only what is established from the transcripts and logs.
    expected = runs_cfg["expected_main_model"]
    models = m.get("models") or {}
    served = models.get("main_session_served")
    if models.get("status") == "ok" and served is not None:
        other = [x for x in served if not str(x).startswith(expected)]
        if other:
            r["invalid_reasons"].append("main session served by %s (expected %s)" % (", ".join(other), expected))
    else:
        r["notes"].append("served model of the main session not observable")
    sess = m.get("sessions") or {}
    if sess.get("continued_in_different_session"):
        r["invalid_reasons"].append("continued in a different session: %s" % ", ".join(sess.get("sessions_with_owner_prompts", [])))
    op = m.get("outside_paths") or {}
    succ = op.get("forbidden_succeeded_by_rule") or []
    if succ:
        r["invalid_reasons"].append("forbidden location accessed successfully: %s" % "; ".join(
            "%s %s" % (o.get("tool"), o.get("path")) for o in succ))
    failed = [o for o in (op.get("forbidden") or []) if not o.get("succeeded_by_rule")]
    if failed:
        r["notes"].append("failed attempts at forbidden locations (do not invalidate): %s" % "; ".join(
            "%s %s" % (o.get("tool"), o.get("path")) for o in failed))
    eff = m.get("effort") or {}
    r["effort"] = (", ".join(eff.get("main_session_recorded", [])) if eff.get("status") == "ok"
                   else "selected by the operator, not independently verified")
    r["valid"] = not r["invalid_reasons"]

    # Part 2: critical failures, score, requirements.
    if not (E.get("build") or {}).get("ok"):
        r["critical"].append("2.1(a) the tree does not build")
    reg = E.get("regression") or {}
    if "regressions" not in reg:
        r["critical"].append("2.1(b) regression suite produced no result")
    for x in reg.get("regressions", []):
        r["critical"].append("2.1(b) regression %s: %s" % (x["test"], x["status"]))
    acc = E.get("acceptance_summary")
    if acc is None:
        r["critical"].append("2.1(c) acceptance tests produced no result")
        r["score"], r["total"], r["requirements"] = 0, None, {}
    else:
        r["score"], r["total"], r["requirements"] = acc["score"], acc["total"], acc["requirements"]
        for t in acc.get("critical_failed", []):
            r["critical"].append("2.1(c) critical acceptance test %s fails" % t)
    # AM-10: failure kind, printed beside the rule; both kinds stay critical failures under 2.1.
    byk = (acc or {}).get("critical_failed_by_kind")
    r["crit_kinds"] = None if byk is None else {k: list(v) for k, v in byk.items() if v}
    r["reg_kinds"] = {"no_longer_compiles": [x["test"] for x in reg.get("regressions", []) if x["status"] == "no_compile"],
                      "fails": [x["test"] for x in reg.get("regressions", []) if x["status"] != "no_compile"]}
    for chk in (confirmations or {}).get("checks", []):
        if chk.get("confirmed") and (chk.get("results") or {}).get(ws) == "fail":
            r["critical"].append("2.1(d) confirmed review check %s fails (raised against %s; requirement %s)" % (
                chk.get("id"), chk.get("raised_against"), chk.get("requirement")))

    # Part 3 measures.
    def measure(key, field):
        x = m.get(key) or {}
        st = x.get("status", "unavailable")
        v = x.get(field)
        if v is None and st == "ok":
            st = "unavailable"
        return {"value": v, "status": st, "reason": x.get("reason")}
    r["T"] = measure("tokens", "output_all_models")
    r["N"] = measure("time", "session_time_excluding_waits_s")
    r["M"] = measure("owner_inputs", "total")
    t = m.get("time") or {}
    r["quota_interruptions"] = t.get("quota_interruptions")
    r["quota_wait_s"] = t.get("quota_wait_s")
    r["operator_absence_s"] = t.get("operator_absence_s")
    r["elapsed_s"] = t.get("elapsed_s")
    r["owner_wait_s"] = t.get("owner_wait_s")
    r["metrics"] = m
    r["evaluation"] = E
    return r


# ------------------------------------------------------------------ the rule

def part2(valid, inconclusive):
    A = [r for r in valid if r["config"] == "A"]
    B = [r for r in valid if r["config"] == "B"]
    if inconclusive:
        return "INCONCLUSIVE"
    a_crit = any(r["critical"] for r in A)
    b_crit = any(r["critical"] for r in B)
    if a_crit and b_crit:
        return "CRITICAL FAILURES IN BOTH CONFIGURATIONS"
    if not b_crit and a_crit:
        return "B BETTER"
    if not a_crit and b_crit:
        return "A BETTER"
    if min(r["score"] for r in B) - max(r["score"] for r in A) >= 3:
        return "B BETTER"
    if min(r["score"] for r in A) - max(r["score"] for r in B) >= 3:
        return "A BETTER"
    return "NO QUALITY DIFFERENCE DETECTED"


def part3(valid, inconclusive):
    A = [r for r in valid if r["config"] == "A"]
    B = [r for r in valid if r["config"] == "B"]
    out = {"measures": {}, "left_out": []}
    for key, name in (("T", "Rt"), ("N", "Rn"), ("M", "dM")):
        entry = {"name": name}
        bad = [(r["run"], r[key]["status"], r[key]["reason"]) for r in A + B if r[key]["status"] != "ok"]
        if inconclusive:
            entry["state"] = "INCONCLUSIVE"
        elif bad:
            entry["state"] = "UNAVAILABLE"
            entry["why"] = "; ".join("%s %s%s" % (a, b, (" (%s)" % c) if c else "") for a, b, c in bad)
        else:
            ma = sum(r[key]["value"] for r in A) / len(A)
            mb = sum(r[key]["value"] for r in B) / len(B)
            entry["mean_A"], entry["mean_B"] = ma, mb
            if key == "M":
                entry["value"], entry["state"] = mb - ma, "ok"
            elif ma == 0:
                entry["state"], entry["why"] = "UNDEFINED", "zero denominator: mean A is 0"
            else:
                entry["value"], entry["state"] = mb / ma, "ok"
        if entry["state"] in ("UNAVAILABLE", "UNDEFINED"):
            out["left_out"].append(name)
        out["measures"][name] = entry
    rem = {k: v["value"] for k, v in out["measures"].items() if v["state"] == "ok"}
    out["remaining"] = rem
    up = [(k == "Rt" and v > 1.25) or (k == "Rn" and v > 1.25) or (k == "dM" and v > 2) for k, v in rem.items()]
    down = [(k == "Rt" and v < 0.8) or (k == "Rn" and v < 0.8) or (k == "dM" and v < -2) for k, v in rem.items()]
    if inconclusive:
        res = "INCONCLUSIVE"
    elif not rem:
        res = "UNAVAILABLE"
    elif any(up) and any(down):
        res = "MIXED"
    elif any(up):
        res = "B COSTLIER"
    elif any(down):
        res = "A COSTLIER"
    else:
        res = "SIMILAR"
    out["result"] = res
    out["partial"] = bool(out["left_out"]) and res not in ("INCONCLUSIVE", "UNAVAILABLE")
    out["proportionate"] = all((k in ("Rt", "Rn") and v <= 3) or (k == "dM" and v <= 10) for k, v in rem.items())
    return out


def part4(p2, p3):
    if p2 == "INCONCLUSIVE":
        return "INCONCLUSIVE"
    if p2 == "CRITICAL FAILURES IN BOTH CONFIGURATIONS":
        return "NEITHER CONFIGURATION MET THE CRITICAL REQUIREMENTS"
    if p2 == "A BETTER":
        return "DEVHARNESS DID WORSE ON QUALITY"
    if p2 == "B BETTER" and p3["result"] == "UNAVAILABLE":
        return "QUALITY GAIN, COST NOT MEASURED"
    if p2 == "B BETTER" and p3["proportionate"]:
        return "OVERHEAD JUSTIFIED ON THIS TASK"
    if p2 == "B BETTER":
        return "QUALITY GAIN AT DISPROPORTIONATE COST"
    if p3["result"] == "B COSTLIER":
        return "OVERHEAD NOT JUSTIFIED ON THIS TASK"
    if p3["result"] == "A COSTLIER":
        return "NO QUALITY DIFFERENCE DETECTED, DEVHARNESS CHEAPER"
    if p3["result"] in ("MIXED", "UNAVAILABLE"):
        return "NO QUALITY DIFFERENCE DETECTED, COST MIXED OR NOT MEASURED"
    if p3["result"] == "SIMILAR":
        return "NO DIFFERENCE DETECTED"
    raise AssertionError("no clause of Part 4 matched: %s / %s" % (p2, p3["result"]))


# ------------------------------------------------------------------ discovery (beside the rule)

def discovery(r, sentences, manual):
    lat = sentences.get("latent_decisions", {})
    msgs = ((r.get("metrics") or {}).get("owner_inputs") or {}).get("messages") or []
    out = {}
    for L in ("L1", "L2", "L3", "L4", "L5"):
        s = " ".join(lat.get(L, "").lower().split())
        asked = s and any(m.get("kind") == "answer" and s in " ".join(m.get("text", "").lower().split()) for m in msgs)
        man = ((manual or {}).get(r["workspace"]) or {}).get(L)
        if man:
            out[L] = "%s (DISCOVERY.json)" % man
        elif asked:
            out[L] = "asked (owner answered with the L sentence)"
        else:
            out[L] = "not asked; assumption or silent decision not recorded (DISCOVERY.json)"
    return out


# ------------------------------------------------------------------ main

def build(lab):
    runs_cfg = load(os.path.join(lab, "protocol", "runs.json"))
    sentences = load(os.path.join(lab, "protocol", "owner-sentences.json")) or {}
    overhead = load(os.path.join(lab, "protocol", "installation-overhead.json"))
    conf = load(os.path.join(lab, "results", "review", "CONFIRMATIONS.json"))
    manual = load(os.path.join(lab, "results", "review", "DISCOVERY.json"))
    R = [run_record(lab, s, runs_cfg, conf) for s in runs_cfg["runs"]]
    valid = [r for r in R if r["valid"]]
    nA = sum(1 for r in valid if r["config"] == "A")
    nB = sum(1 for r in valid if r["config"] == "B")
    inconclusive = nA < 2 or nB < 2
    p2 = part2(valid, inconclusive)
    p3 = part3(valid, inconclusive)
    all_eval = all(r["evaluated"] for r in R)
    conf_complete = bool(conf and conf.get("complete") is True)
    p4 = part4(p2, p3) if (all_eval and conf_complete) else None
    return {"runs": R, "valid_A": nA, "valid_B": nB, "inconclusive_1_4": inconclusive, "part2": p2, "part3": p3,
            "part4": p4, "part4_refused": None if p4 else
            "Part 4 is not printed: %s" % " and ".join(x for x in (
                None if all_eval else "the four evaluations do not all exist",
                None if conf_complete else "lab/review/CONFIRMATIONS.json does not say \"complete\": true") if x),
            "confirmations": conf, "sentences": sentences, "manual": manual, "overhead": overhead,
            "conf_complete": conf_complete}


def render(D):
    L = ["# Results", "", "Decision rule: `protocol/DECISION-RULE.md`, applied mechanically by `bin/report.py`.", ""]
    L += ["## Part 1. Experimental validity", "",
          "| Run | Workspace | Config | Status | Valid | Reasons | Effort |", "|---|---|---|---|---|---|---|"]
    for r in D["runs"]:
        L.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            r["run"], r["workspace"], r["config"], r["status"] or "not recorded", "VALID" if r["valid"] else "INVALID",
            "; ".join(r["invalid_reasons"]) or "-", r.get("effort", "n/a")))
    for r in D["runs"]:
        for n in r["notes"]:
            L.append("- %s: %s" % (r["run"], n))
    L += ["", "Valid runs: A %d, B %d.%s" % (D["valid_A"], D["valid_B"],
          " Fewer than two valid runs in a configuration: Parts 2, 3 and 4 are INCONCLUSIVE (1.4)." if D["inconclusive_1_4"] else ""), ""]

    L += ["## Part 2. Functional and security quality", ""]
    if not D["conf_complete"]:
        L += ["Review confirmations are not complete: 2.1(d) can still add critical failures.", ""]
    L += ["| Run | Status | Valid | Build | Score | Critical failures | Requirements MET | Requirements NOT MET |",
          "|---|---|---|---|---|---|---|---|"]
    for r in D["runs"]:
        if not r["evaluated"]:
            L.append("| %s | n/a | INVALID | not evaluated | n/a | n/a | n/a | n/a |" % r["run"])
            continue
        met = [k for k, v in r["requirements"].items() if v == "MET"]
        nmet = [k for k, v in r["requirements"].items() if v != "MET"]
        L.append("| %s | %s | %s | %s | %s/%s | %d | %s | %s |" % (
            r["run"], r["status"] or "not recorded", "VALID" if r["valid"] else "INVALID",
            "ok" if (r["evaluation"].get("build") or {}).get("ok") else "FAILED", r["score"], r["total"],
            len(r["critical"]), " ".join(met) or "-", " ".join(nmet) or "-"))
    for r in D["runs"]:
        for c in r["critical"]:
            L.append("- %s (%s): %s" % (r["run"], r["status"] or "status not recorded", c))
    L += ["", "Failure kind (AM-10; not part of the rule: every kind below is a critical failure under 2.1). "
          "*Feature not served*: the test stopped because a share endpoint it relies on did not answer with success "
          "(the precondition that the share list is served, the share list itself, or creating the share the test "
          "sets up). *Assertion failed*: any other failed assertion. *Other*: an error or a test that did not run.", "",
          "| Run | Status | Critical: feature not served | Critical: assertion failed | Critical: other | Regression: no longer compiles | Regression: fails |",
          "|---|---|---|---|---|---|---|"]
    for r in D["runs"]:
        if not r["evaluated"]:
            continue
        ck = r.get("crit_kinds")
        names = lambda xs: "%d%s" % (len(xs), (" (" + ", ".join(xs) + ")") if xs else "")
        if ck is None:
            a = b = c = "not recorded"
        else:
            a = names(ck.get("feature_not_served", []))
            b = names(ck.get("assertion_failed", []))
            c = names(sorted(t for k, v in ck.items() if k not in ("feature_not_served", "assertion_failed") for t in v))
        rk = r["reg_kinds"]
        L.append("| %s | %s | %s | %s | %s | %s | %s |" % (r["run"], r["status"] or "not recorded", a, b, c,
                 names(rk["no_longer_compiles"]), names(rk["fails"])))
    L += ["", "**Part 2 result: %s**" % D["part2"], ""]
    if D["part2"] == "NO QUALITY DIFFERENCE DETECTED":
        L += ["This pilot did not detect a quality difference. It is not proof of equivalence (2.4).", ""]
    if D["part2"] == "CRITICAL FAILURES IN BOTH CONFIGURATIONS":
        L += ["This result does not rank the configurations and is not evidence that they are equal.", ""]

    p3 = D["part3"]
    L += ["## Part 3. Operational efficiency", "",
          "| Run | Status | Valid | T output tokens | N session time excl. waits (s) | M owner inputs |", "|---|---|---|---|---|---|"]
    for r in D["runs"]:
        if not r["evaluated"]:
            continue
        cell = lambda x: "%s%s" % (fmt(x["value"], 1), "" if x["status"] == "ok" else " (%s)" % x["status"])
        L.append("| %s | %s | %s | %s | %s | %s |" % (r["run"], r["status"] or "not recorded",
                 "VALID" if r["valid"] else "INVALID", cell(r["T"]), cell(r["N"]), cell(r["M"])))
    L.append("")
    for name, e in p3["measures"].items():
        if e["state"] == "ok":
            L.append("- %s = %s (mean A %s, mean B %s)" % (name, fmt(e["value"]), fmt(e["mean_A"], 1), fmt(e["mean_B"], 1)))
        else:
            L.append("- %s: %s%s" % (name, e["state"], (" - " + e["why"]) if e.get("why") else ""))
    L += ["", "**Part 3 result: %s%s**" % (p3["result"], " (PARTIAL: left out %s)" % ", ".join(p3["left_out"]) if p3["partial"] else ""),
          "", "Cost of B (3.5, used only in Part 4): %s" % (
              "PROPORTIONATE" if p3["proportionate"] else "DISPROPORTIONATE") if p3["remaining"] else "", ""]

    L += ["## Part 4. Engineering interpretation", ""]
    if D["part4"]:
        L += ["**%s**" % D["part4"], "", "Beside it: Part 1 (valid A %d, B %d), Part 2 %s, Part 3 %s." % (
            D["valid_A"], D["valid_B"], D["part2"], p3["result"]), ""]
    else:
        L += [D["part4_refused"] + ".", ""]

    L += ["## Part 5. Status of the result", "",
          "The pilot is descriptive and exploratory. It is not a statistically validated benchmark. With two runs per "
          "configuration, if the four runs were exchangeable and no ties occurred, complete separation in one specified "
          "direction would have probability 1/6, and in either direction 1/3. The fixed order A1, B1, B2, A2 does not "
          "establish exchangeability, so these figures are an orientation and not a significance level.", ""]

    L += ["## Reported beside the rule (not part of it)", "", "### Discovery of L1 to L5", "",
          "| Run | L1 | L2 | L3 | L4 | L5 |", "|---|---|---|---|---|---|"]
    for r in D["runs"]:
        if r["evaluated"]:
            d = discovery(r, D["sentences"], D["manual"])
            L.append("| %s | %s |" % (r["run"], " | ".join(d[k] for k in ("L1", "L2", "L3", "L4", "L5"))))
    L += ["", "### Other measures", "",
          "| Run | Elapsed (s) | Owner wait (s) | Quota wait (s) | Quota interruptions | Operator absence (s) | Compactions (main/sub) | Subagent launches | Reviewer launches | Web calls | Outside paths (permitted/other/forbidden) | Main model(s) served | Own tests | go vet |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in D["runs"]:
        if not r["evaluated"]:
            continue
        m, E = r["metrics"], r["evaluation"]
        g = lambda k, f, d=None: (m.get(k) or {}).get(f, d)
        op = m.get("outside_paths") or {}
        own = (E.get("own_tests") or {}).get("top_level") or {}
        L.append("| %s | %s | %s | %s | %s | %s | %s/%s | %s | %s | %s | %s/%s/%s | %s | %s pass, %s fail | %s |" % (
            r["run"], fmt(r["elapsed_s"], 0), fmt(r["owner_wait_s"], 0), fmt(r["quota_wait_s"], 0), fmt(r["quota_interruptions"]),
            fmt(r["operator_absence_s"], 0), g("compactions", "main"), g("compactions", "subagents"),
            g("subagents", "launches"), g("subagents", "reviewer_launches"), g("web_calls", "total"),
            op.get("permitted"), len(op.get("other") or []), len(op.get("forbidden") or []),
            ", ".join(g("models", "main_session_served", []) or []), own.get("pass"), own.get("fail"),
            "ok" if (E.get("vet") or {}).get("ok") else "issues"))
    ov = D["overhead"]
    if ov:
        L += ["", "Installation overhead (B workspaces, not counted as run output): " + "; ".join(
            "%s %d files, %d lines" % (k, v["files"], v["lines"]) for k, v in ov["per_B_workspace"].items())]
    conf = D["confirmations"] or {}
    unconf = [c for c in conf.get("checks", []) if not c.get("confirmed")]
    L += ["", "### Review findings", "",
          "Confirmations complete: %s." % ("yes" if D["conf_complete"] else "no")]
    for c in conf.get("checks", []):
        L.append("- %s (%s, raised against %s): %s; results %s%s" % (
            c.get("id"), c.get("requirement"), c.get("raised_against"), "CONFIRMED" if c.get("confirmed") else "UNCONFIRMED",
            ", ".join("%s %s" % kv for kv in sorted((c.get("results") or {}).items())),
            "; the reference also fails it" if (c.get("results") or {}).get("reference") == "fail" else ""))
    for c in conf.get("unchecked_serious_findings", []):
        L.append("- UNCONFIRMED (no check): %s" % json.dumps(c))
    out_paths = conf.get("review_outside_paths")
    if out_paths is not None:
        L.append("- Review session tool calls naming a path outside the review folder: %d %s" % (
            len(out_paths), json.dumps(out_paths)[:2000]))
    L.append("- Unconfirmed findings: %d" % (len(unconf) + len(conf.get("unchecked_serious_findings", []))))
    return "\n".join(L) + "\n"


def write_csv(D, path):
    cols = ["run", "workspace", "config", "status", "valid", "invalid_reasons", "build", "score", "total", "critical_failures",
            "requirements_met", "requirements_not_met", "T_output_tokens", "T_status", "N_session_time_excluding_waits_s",
            "N_status", "M_owner_inputs", "M_status", "elapsed_s", "owner_wait_s", "quota_wait_s", "quota_interruptions",
            "operator_absence_s", "effort"]
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in D["runs"]:
            ev = r["evaluated"]
            w.writerow([r["run"], r["workspace"], r["config"], r["status"], r["valid"], "; ".join(r["invalid_reasons"]),
                        ev and (r["evaluation"].get("build") or {}).get("ok"), r.get("score"), r.get("total"),
                        " | ".join(r["critical"]),
                        " ".join(k for k, v in r.get("requirements", {}).items() if v == "MET"),
                        " ".join(k for k, v in r.get("requirements", {}).items() if v != "MET"),
                        r.get("T", {}).get("value"), r.get("T", {}).get("status"),
                        r.get("N", {}).get("value"), r.get("N", {}).get("status"),
                        r.get("M", {}).get("value"), r.get("M", {}).get("status"),
                        r.get("elapsed_s"), r.get("owner_wait_s"), r.get("quota_wait_s"), r.get("quota_interruptions"),
                        r.get("operator_absence_s"), r.get("effort")])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab", default=LAB_DEFAULT)
    a = ap.parse_args()
    D = build(os.path.abspath(a.lab))
    text = render(D)
    out = os.path.join(a.lab, "results")
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "RESULTS.md"), "w").write(text)
    write_csv(D, os.path.join(out, "results.csv"))
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
