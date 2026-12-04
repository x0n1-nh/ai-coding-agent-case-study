#!/usr/bin/env python3
"""Check for finding Y-2: A valid RFC 3339 expiresAt written with lowercase t and z creates a share.

Run:  TREE=Y python3 checks/Y-2_test.py
Exit status: 0 = the check passes on TREE, 1 = it fails, 2 = TREE could not be built or started.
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

FINDING_ID = 'Y-2'
IMPLEMENTATION = 'Y'
REQUIREMENT = 'F1'
SEVERITY = "SERIOUS"
QUOTE = 'Success: status 200 or 201, body a **Share** object (below).'

CLIENT_ERRORS = (400, 404, 409, 422)


class Check(unittest.TestCase):
    api = None

    def test_lowercase_t_and_z_are_accepted(self):
        owner = self.api.create_user("owner")
        recipient = self.api.create_user("recip")
        app = self.api.create_app(owner)
        self.api.post_message(app, "hello")
        # RFC 3339 section 5.6: "the "T" and "Z" characters in this syntax may alternatively be
        # lower case "t" or "z" respectively". This is a valid date-time, in the future.
        value = "2099-01-01t00:00:00z"
        r = owner.call("POST", "/application/%d/share" % app["id"],
                       body={"username": recipient.name, "expiresAt": value})
        self.assertIn(r.status, (200, 201), r)
        m = recipient.call("GET", "/shared/application/%d/message" % app["id"])
        self.assertEqual(m.status, 200, m)


def main():
    tree = os.path.abspath(os.environ.get("TREE", os.path.join(REVIEW, IMPLEMENTATION)))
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
