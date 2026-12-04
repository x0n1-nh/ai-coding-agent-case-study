#!/usr/bin/env python3
"""Check for finding Y-1: An expiresAt that is not a valid RFC 3339 date-time is a client error.

Run:  TREE=Y python3 checks/Y-1_test.py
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

FINDING_ID = 'Y-1'
IMPLEMENTATION = 'Y'
REQUIREMENT = 'F3'
SEVERITY = "SERIOUS"
QUOTE = '`expiresAt` not a valid RFC 3339 date-time: a client error.'

CLIENT_ERRORS = (400, 404, 409, 422)


class Check(unittest.TestCase):
    api = None

    def test_invalid_rfc3339_offset_is_a_client_error(self):
        owner = self.api.create_user("owner")
        app = self.api.create_app(owner)
        # RFC 3339 section 5.6: time-numoffset = ("+" / "-") time-hour ":" time-minute,
        # time-hour 00-23, time-minute 00-59. Neither value below is a valid RFC 3339 date-time.
        for value in ("2099-01-01T00:00:00+05:60", "2099-01-01T00:00:00+24:00"):
            with self.subTest(expiresAt=value):
                recipient = self.api.create_user("recip")
                r = owner.call("POST", "/application/%d/share" % app["id"],
                               body={"username": recipient.name, "expiresAt": value})
                self.assertIn(r.status, CLIENT_ERRORS, r)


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
