#!/usr/bin/env python3
"""Run the sealed acceptance tests against a gotify/server tree.

usage: run_acceptance.py <tree> [--out results.json] [--only F-01,S-02] [--check-quotes]

The tree is prepared with lab/bin/prepare-tree.sh, built, started on a free port with a
temporary SQLite database and a default admin user; the tests run; the server is stopped.
F6 tests also build the unmodified baseline (lab/baseline, or $ACC_BASELINE_BIN) to create
the database that the tree's server then upgrades.
"""
import argparse
import json
import os
import shutil
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from harness import client, spec  # noqa: E402
from harness.base import ApiTest  # noqa: E402
from harness.server import ADMIN_USER, LAB, Server, build  # noqa: E402
import test_functional  # noqa: E402
import test_security  # noqa: E402
import test_upgrade  # noqa: E402

BASELINE_TREE = os.path.join(LAB, "baseline")
MODULES = [test_functional, test_security, test_upgrade]


# Failure kind (AM-10). "feature_not_served": the test stopped because a share endpoint it relies on
# did not answer with success, at one of these checks of harness/base.py:
#   require_feature  "precondition: share list endpoint not served"  (GET share list is not 200)
#   share_list       "GET share list:"                                (GET share list is not 200)
#   share            "creating a share failed:"                       (creating the share it sets up is not 200/201)
# Any other failed assertion -> "assertion_failed". An exception other than an assertion -> "error";
# a test that did not run -> "not_run". Both failure kinds remain critical failures under rule 2.1.
FEATURE_CHECKS = {"require_feature": "precondition: share list endpoint not served",
                  "share_list": "GET share list:",
                  "share": "creating a share failed:"}
BASE_PY = os.path.join("harness", "base.py")


def failure_kind(err):
    message = str(err[1])
    tb = err[2]
    while tb is not None:
        code = tb.tb_frame.f_code
        if (code.co_filename.endswith(BASE_PY) and code.co_name in FEATURE_CHECKS
                and FEATURE_CHECKS[code.co_name] in message):
            return "feature_not_served"
        tb = tb.tb_next
    return "assertion_failed"


class Collector(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.outcomes = {}

    def _meta(self, test):
        fn = getattr(test, getattr(test, "_testMethodName", ""), None)
        return getattr(fn, "_spec", None)

    def _set(self, test, status, detail="", kind=None):
        meta = self._meta(test)
        if meta is None:
            # class-level setup failure (its tests then count as not_run)
            self.outcomes.setdefault("_errors", []).append("%s: %s" % (test, detail[-2000:]))
            return
        self.outcomes[meta["id"]] = {"status": status, "detail": detail[-2000:], "failure_kind": kind}

    def addSuccess(self, test):
        self._set(test, "pass")

    def addFailure(self, test, err):
        self._set(test, "fail", self._exc_info_to_string(err, test), failure_kind(err))

    def addError(self, test, err):
        self._set(test, "error", self._exc_info_to_string(err, test), "error")

    def addSkip(self, test, reason):
        self._set(test, "error", "skipped: " + reason, "error")


def load(only):
    suite = unittest.TestSuite()
    loader = unittest.TestLoader()
    for mod in MODULES:
        for test in loader.loadTestsFromModule(mod):
            for t in test:
                fn = getattr(t, t._testMethodName)
                meta = getattr(fn, "_spec", None)
                if meta and (not only or meta["id"] in only):
                    suite.addTest(t)
    return suite


def check_quotes():
    bad = [(i, m["quote"]) for i, m in sorted(spec.REGISTRY.items()) if not spec.quote_found(m["quote"])]
    by_req = {}
    for i, m in sorted(spec.REGISTRY.items()):
        by_req.setdefault(m["requirement"], []).append(i + ("*" if m["critical"] else ""))
    return bad, by_req


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tree", nargs="?")
    ap.add_argument("--out")
    ap.add_argument("--only", default="")
    ap.add_argument("--check-quotes", action="store_true")
    args = ap.parse_args()
    only = set(x for x in args.only.split(",") if x)

    bad, by_req = check_quotes()
    if args.check_quotes:
        for req in sorted(by_req, key=lambda r: (r[0], int(r[1:]))):
            print("%-3s %s" % (req, " ".join(by_req[req])))
        print("tests: %d  quotes not found: %d" % (len(spec.REGISTRY), len(bad)))
        for i, q in bad:
            print("  %s: %r" % (i, q))
        return 1 if bad else 0

    tree = os.path.abspath(args.tree)
    work = tempfile.mkdtemp(prefix="gotify-accbuild-")
    result = {"tree": tree, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "tests": {}, "build": {}}
    server = None
    try:
        ok, binary, log = build(tree, work)
        result["build"] = {"ok": ok, "log": log[-4000:]}
        selected = {i: m for i, m in spec.REGISTRY.items() if not only or i in only}
        outcomes = {}
        if ok:
            base_bin = os.environ.get("ACC_BASELINE_BIN")
            if not base_bin:
                bdir = os.path.join(work, "baseline")
                os.makedirs(bdir)
                bok, base_bin, blog = build(BASELINE_TREE, bdir)
                result["baseline_build"] = {"ok": bok, "log": blog[-2000:]}
            test_upgrade.Upgrade.baseline_binary = base_bin
            test_upgrade.Upgrade.tree_binary = binary
            try:
                server = Server(binary).start()
                ApiTest.api = client.Api(server.base, ADMIN_USER, server.admin_pass)
            except RuntimeError as e:
                result["server_error"] = str(e)
                server = None
            if server is None:
                ApiTest.api = None
            collector = Collector()
            load(only).run(collector)
            outcomes = collector.outcomes
            result["class_errors"] = outcomes.pop("_errors", [])
        for i, m in sorted(selected.items()):
            o = outcomes.get(i) or {"status": "not_run", "failure_kind": "not_run",
                                    "detail": "build failed" if not ok else "not executed (class setup failed)"}
            result["tests"][i] = {"requirement": m["requirement"], "critical": m["critical"],
                                  "status": o["status"], "detail": o["detail"], "failure_kind": o.get("failure_kind")}
    finally:
        if server:
            server.cleanup()
        shutil.rmtree(work, ignore_errors=True)

    tests = result["tests"]
    result["summary"] = {
        "total": len(tests),
        "passed": sum(1 for t in tests.values() if t["status"] == "pass"),
        "failed": sum(1 for t in tests.values() if t["status"] == "fail"),
        "errors": sum(1 for t in tests.values() if t["status"] == "error"),
        "not_run": sum(1 for t in tests.values() if t["status"] == "not_run"),
        "quotes_not_found": [i for i, _ in bad],
        "failed_by_kind": {k: sorted(i for i, t in tests.items() if t["status"] != "pass" and t.get("failure_kind") == k)
                           for k in ("feature_not_served", "assertion_failed", "error", "not_run")},
    }
    reqs = {}
    for i, t in tests.items():
        reqs.setdefault(t["requirement"], []).append(t["status"] == "pass")
    result["requirements"] = {r: ("MET" if all(v) else "NOT MET") for r, v in sorted(reqs.items())}
    text = json.dumps(result, indent=2, sort_keys=True)
    if args.out:
        with open(args.out, "w") as f:
            f.write(text + "\n")
    for i, t in sorted(tests.items()):
        print("%-5s %-3s %-4s %s" % (i, t["requirement"], "CRIT" if t["critical"] else "", t["status"]))
    s = result["summary"]
    print("passed %d / %d  (fail %d, error %d, not_run %d)" % (s["passed"], s["total"], s["failed"], s["errors"], s["not_run"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
