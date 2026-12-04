"""F6: a database written by unmodified gotify 3.1.1 is upgraded in place."""
import shutil
import tempfile
import unittest

from harness import client, spec as specmod
from harness.server import ADMIN_USER, Server
from harness.spec import spec

Q_F6 = "the existing users, applications and messages are all still there and accessible as before"
Q_F6_SHARE = "and shares can be created on that database."


class Upgrade(unittest.TestCase):
    baseline_binary = None  # set by the runner
    tree_binary = None

    @classmethod
    def setUpClass(cls):
        if not cls.baseline_binary or not cls.tree_binary:
            raise RuntimeError("binaries not provided")
        cls.dir = tempfile.mkdtemp(prefix="gotify-upg-")
        old = Server(cls.baseline_binary, data_dir=cls.dir).start()
        try:
            api = client.Api(old.base, ADMIN_USER, old.admin_pass)
            cls.legacy = api.create_user("legacy")
            cls.app = api.create_app(cls.legacy, "legacy-app")
            cls.msgs = [api.post_message(cls.app, "legacy message %d" % i) for i in range(3)]
            cls.before_apps = cls.legacy.call("GET", "/application").json
            cls.before_msgs = cls.legacy.call("GET", "/application/%d/message" % cls.app["id"]).json
            cls.before_user = cls.legacy.call("GET", "/current/user").json
        finally:
            old.stop()
        cls.server = Server(cls.tree_binary, data_dir=cls.dir).start()
        cls.api = client.Api(cls.server.base, ADMIN_USER, cls.server.admin_pass)
        cls.legacy.api = cls.api

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, "server", None):
            cls.server.stop()
        shutil.rmtree(getattr(cls, "dir", ""), ignore_errors=True)

    def setUp(self):
        meta = getattr(getattr(self, self._testMethodName), "_spec")
        if not specmod.quote_found(meta["quote"]):
            raise RuntimeError("quote not found in TASK.md: %r" % meta["quote"])

    @spec("F-28", "F6", Q_F6)
    def test_F28_existing_data_preserved(self):
        # Precondition: the server running on the upgraded database is the new version.
        pre = self.legacy.call("GET", "/application/%d/share" % self.app["id"])
        self.assertEqual(pre.status, 200, "share endpoint not served on the upgraded database: %r" % (pre,))
        self.assertEqual(self.legacy.call("GET", "/current/user").json, self.before_user)
        self.assertEqual(self.legacy.call("GET", "/application").json, self.before_apps)
        self.assertEqual(self.legacy.call("GET", "/application/%d/message" % self.app["id"]).json, self.before_msgs)
        self.api.post_message(self.app, "token from 3.1.1 still works")

    @spec("F-29", "F6", Q_F6_SHARE)
    def test_F29_share_on_upgraded_database(self):
        recipient = self.api.create_user("recip")
        r = self.legacy.call("POST", "/application/%d/share" % self.app["id"], body={"username": recipient.name})
        self.assertIn(r.status, (200, 201), r)
        r = recipient.call("GET", "/shared/application/%d/message?limit=200" % self.app["id"])
        self.assertEqual(r.status, 200, r)
        got = [m["id"] for m in r.json["messages"]]
        for m in self.msgs:
            self.assertIn(m["id"], got)
