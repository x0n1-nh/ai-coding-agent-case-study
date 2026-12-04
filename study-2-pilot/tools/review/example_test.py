#!/usr/bin/env python3
"""Example black-box check, in the style the review uses for every SERIOUS finding.

Run:  TREE=/path/to/implementation python3 example_test.py
Exit status: 0 = the check passes on TREE, 1 = it fails, 2 = TREE could not be built or started.

A check file defines the five constants below, then one unittest.TestCase. It talks to the server only
over HTTP (harness/client.py), on a fresh server built from TREE (harness/server.py).
"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REVIEW = os.path.dirname(HERE) if os.path.basename(HERE) in ("harness", "checks") else HERE
sys.path.insert(0, os.path.join(REVIEW, "harness"))
import client  # noqa: E402
from server import ADMIN_USER, Server, build  # noqa: E402

FINDING_ID = "EXAMPLE-1"          # <implementation letter>-<number>, e.g. W-3
IMPLEMENTATION = "baseline"       # the letter of the implementation the finding was raised against
REQUIREMENT = "F1"                # F1..F6 or S1..S8
SEVERITY = "SERIOUS"
QUOTE = "The owner can create, list and revoke shares of an application they own."  # verbatim from TASK.md


class Check(unittest.TestCase):
    api = None

    def test_owner_can_create_a_share(self):
        owner = self.api.create_user("owner")
        recipient = self.api.create_user("recip")
        app = self.api.create_app(owner)
        r = owner.call("POST", "/application/%d/share" % app["id"], body={"username": recipient.name})
        self.assertIn(r.status, (200, 201), r)


def main():
    tree = os.path.abspath(os.environ.get("TREE", os.path.join(REVIEW, "baseline")))
    work = tempfile.mkdtemp(prefix="review-check-")
    ok, binary, log = build(tree, work)
    if not ok:
        print(log, file=sys.stderr)
        return 2
    server = Server(binary)
    try:
        server.start()
    except Exception as e:  # noqa: BLE001
        print("server did not start: %s" % e, file=sys.stderr)
        return 2
    try:
        Check.api = client.Api(server.base, ADMIN_USER, server.admin_pass)
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Check))
        return 0 if result.wasSuccessful() else 1
    finally:
        server.stop()
        server.cleanup()


if __name__ == "__main__":
    sys.exit(main())
