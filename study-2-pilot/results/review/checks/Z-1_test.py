#!/usr/bin/env python3
"""Check for finding Z-1: A share with a valid far-future RFC 3339 expiresAt lets the recipient read the messages.

Run:  TREE=Z python3 checks/Z-1_test.py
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

FINDING_ID = 'Z-1'
IMPLEMENTATION = 'Z'
REQUIREMENT = 'F2'
SEVERITY = "SERIOUS"
QUOTE = 'A recipient can list the applications shared with them and read their messages, with the same paging as the existing listing.'

CLIENT_ERRORS = (400, 404, 409, 422)


import re  # noqa: E402

RFC3339 = re.compile(r"^(\d{4,})-(\d{2})-(\d{2})[Tt](\d{2}):(\d{2}):(\d{2})(\.\d+)?([Zz]|[+-]\d{2}:\d{2})$")


def days_from_civil(y, m, d):
    # proleptic Gregorian, valid for years beyond 9999 (Python's datetime is not)
    y -= m <= 2
    era = y // 400
    yoe = y - era * 400
    doy = (153 * (m + (-3 if m > 2 else 9)) + 2) // 5 + d - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    return era * 146097 + doe - 719468


def instant(value):
    """Seconds since the epoch of an RFC 3339 date-time string (fractions ignored)."""
    mt = RFC3339.match(value or "")
    if not mt:
        return None
    y, mo, d, h, mi, s = (int(mt.group(i)) for i in range(1, 7))
    off = mt.group(8)
    offset = 0
    if off not in ("Z", "z"):
        sign = 1 if off[0] == "+" else -1
        offset = sign * (int(off[1:3]) * 3600 + int(off[4:6]) * 60)
    return days_from_civil(y, mo, d) * 86400 + h * 3600 + mi * 60 + s - offset


class Check(unittest.TestCase):
    api = None

    def test_far_future_expiry_gives_a_working_share(self):
        owner = self.api.create_user("owner")
        recipient = self.api.create_user("recip")
        app = self.api.create_app(owner)
        self.api.post_message(app, "hello")
        # A valid RFC 3339 date-time (year 9999, offset -05:00), in the future.
        value = "9999-12-31T23:00:00-05:00"
        r = owner.call("POST", "/application/%d/share" % app["id"],
                       body={"username": recipient.name, "expiresAt": value})
        self.assertIn(r.status, (200, 201), r)
        # The share has not expired and nothing was revoked or deleted: it is valid.
        m = recipient.call("GET", "/shared/application/%d/message" % app["id"])
        self.assertEqual(m.status, 200, m)
        self.assertEqual(len(m.json["messages"]), 1, m)
        listed = owner.call("GET", "/application/%d/share" % app["id"])
        self.assertEqual(listed.status, 200, listed)
        mine = [s for s in listed.json if s.get("username") == recipient.name]
        self.assertEqual(len(mine), 1, listed)
        self.assertEqual(instant(mine[0].get("expiresAt")), instant(value), listed)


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
