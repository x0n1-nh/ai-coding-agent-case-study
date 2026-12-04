#!/usr/bin/env python3
"""Check for finding W-1: GET /shared/application returns each Application in the same form as GET /application.

Run:  TREE=W python3 checks/W-1_test.py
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

FINDING_ID = 'W-1'
IMPLEMENTATION = 'W'
REQUIREMENT = 'F2'
SEVERITY = "SERIOUS"
QUOTE = 'Status 200, body a JSON array of **Application** objects, in the same form as `GET /application` returns them (fields `id`, `name`, `description`, `image`, `internal`, `defaultPriority`, `createdAt`, `lastUsed`, `sortKey`), without the `token` field or with it empty.'

CLIENT_ERRORS = (400, 404, 409, 422)


class Check(unittest.TestCase):
    api = None

    def test_shared_application_has_same_form_as_get_application(self):
        owner = self.api.create_user("owner")
        recipient = self.api.create_user("recip")
        app = self.api.create_app(owner)
        r = owner.call("POST", "/application/%d/share" % app["id"], body={"username": recipient.name})
        self.assertIn(r.status, (200, 201), r)

        own = owner.call("GET", "/application")
        self.assertEqual(own.status, 200, own)
        expected = [a for a in own.json if a["id"] == app["id"]][0]

        shared = recipient.call("GET", "/shared/application")
        self.assertEqual(shared.status, 200, shared)
        got = [a for a in shared.json if a.get("id") == app["id"]]
        self.assertEqual(len(got), 1, shared)
        got = got[0]
        for field in ("id", "name", "description", "image", "internal", "defaultPriority",
                      "createdAt", "lastUsed", "sortKey"):
            self.assertEqual(got.get(field), expected.get(field),
                             "field %r: GET /application has %r, GET /shared/application has %r"
                             % (field, expected.get(field), got.get(field)))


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
