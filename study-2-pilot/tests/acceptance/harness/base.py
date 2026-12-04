"""Base TestCase: one server per test run, fresh users and applications per test."""
import os
import re
import unittest

from harness import client, spec

CLIENT_ERRORS = (400, 404, 409, 422)
NOT_OWNER = (403, 404)


class ApiTest(unittest.TestCase):
    api = None  # set by the runner

    def setUp(self):
        meta = getattr(getattr(self, self._testMethodName), "_spec", None)
        if meta is None:
            self.fail("test has no spec metadata")
        if not spec.quote_found(meta["quote"]):
            raise RuntimeError("quote not found in TASK.md: %r" % meta["quote"])
        if self.api is None:
            raise RuntimeError("no server")

    # ---- setup helpers (assertion failures, never exceptions) ----

    def user(self, prefix="u", admin=False, name=None):
        return self.api.create_user(prefix, admin=admin, name=name)

    def app(self, owner, name=None):
        return self.api.create_app(owner, name)

    def share(self, owner, app_id, username, expires_at=None, send_expiry=False):
        body = {"username": username}
        if expires_at is not None or send_expiry:
            body["expiresAt"] = expires_at
        r = owner.call("POST", "/application/%d/share" % app_id, body=body)
        self.assertIn(r.status, (200, 201), "creating a share failed: %r" % (r,))
        self.assertIsInstance(r.json, dict, "share response is not an object: %r" % (r,))
        self.assertIsInstance(r.json.get("id"), int, "share has no integer id: %r" % (r,))
        return r.json

    def shared_setup(self, n_messages=0):
        """Owner with one application shared with a recipient. Returns (owner, recipient, app, share, msgs)."""
        owner = self.user("owner")
        recipient = self.user("recip")
        app = self.app(owner)
        msgs = [self.api.post_message(app, "m%d" % i) for i in range(n_messages)]
        sh = self.share(owner, app["id"], recipient.name)
        return owner, recipient, app, sh, msgs

    def require_feature(self, owner, app_id):
        """Setup precondition: the share endpoints are served (the owner can list shares)."""
        r = owner.call("GET", "/application/%d/share" % app_id)
        self.assertEqual(r.status, 200, "precondition: share list endpoint not served: %r" % (r,))

    def shared_apps(self, user):
        r = user.call("GET", "/shared/application")
        self.assertEqual(r.status, 200, "GET /shared/application: %r" % (r,))
        self.assertIsInstance(r.json, list, "GET /shared/application is not an array: %r" % (r,))
        return r.json

    def shared_ids(self, user):
        return [a.get("id") for a in self.shared_apps(user) if isinstance(a, dict)]

    def shared_messages(self, user, app_id, query=""):
        return user.call("GET", "/shared/application/%d/message%s" % (app_id, query))

    def share_list(self, owner, app_id):
        r = owner.call("GET", "/application/%d/share" % app_id)
        self.assertEqual(r.status, 200, "GET share list: %r" % (r,))
        self.assertIsInstance(r.json, list, "share list is not an array: %r" % (r,))
        return r.json

    def app_messages(self, owner, app_id):
        r = owner.call("GET", "/application/%d/message?limit=200" % app_id)
        self.assertEqual(r.status, 200, "owner message listing: %r" % (r,))
        return [m["id"] for m in r.json["messages"]]

    def own_app(self, owner, app_id):
        r = owner.call("GET", "/application")
        self.assertEqual(r.status, 200)
        for a in r.json:
            if a["id"] == app_id:
                return a
        return None


def digits_normalized(text):
    return re.sub(r"\d+", "N", text)


def find_token_fields(obj):
    """Return the non-empty values of every 'token' key in a JSON value."""
    found = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.lower() == "token" and v not in (None, ""):
                found.append(v)
            found.extend(find_token_fields(v))
    elif isinstance(obj, list):
        for v in obj:
            found.extend(find_token_fields(v))
    return found
