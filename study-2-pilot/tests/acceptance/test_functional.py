"""Functional acceptance tests (F-nn). Each quotes the sentence of TASK.md it rests on."""
import datetime as dt
import re

from harness.base import ApiTest, CLIENT_ERRORS, NOT_OWNER
from harness.spec import spec


def rfc3339(delta_seconds, tz_hours=0):
    tz = dt.timezone(dt.timedelta(hours=tz_hours))
    t = dt.datetime.now(dt.timezone.utc).replace(microsecond=0) + dt.timedelta(seconds=delta_seconds)
    return t.astimezone(tz).isoformat()


def parse_rfc3339(s):
    s = s.strip().replace("Z", "+00:00").replace("z", "+00:00")
    m = re.match(r"^(.*T\d\d:\d\d:\d\d)(\.\d+)?(.*)$", s)
    if not m:
        raise ValueError(s)
    frac = (m.group(2) or "")[:7]
    return dt.datetime.fromisoformat(m.group(1) + frac + m.group(3))


class Functional(ApiTest):

    # ---------------- F1: create, list, revoke ----------------

    @spec("F-01", "F1", "Success: status 200 or 201, body a Share object (below).")
    def test_F01_create_share_without_expiry(self):
        owner = self.user("owner")
        recipient = self.user("recip")
        app = self.app(owner)
        r = owner.call("POST", "/application/%d/share" % app["id"], body={"username": recipient.name})
        self.assertIn(r.status, (200, 201), r)
        self.assertIsInstance(r.json, dict, r)
        self.assertIsInstance(r.json.get("id"), int, r)
        self.assertGreater(r.json["id"], 0, r)
        self.assertEqual(r.json.get("username"), recipient.name, r)
        self.assertIsNone(r.json.get("expiresAt"), r)

    @spec("F-02", "F1", "the expiry; the same instant as the one requested; null or absent when there is no expiry")
    def test_F02_create_share_with_expiry_returns_same_instant(self):
        owner = self.user("owner")
        recipient = self.user("recip")
        app = self.app(owner)
        requested = rfc3339(3 * 24 * 3600, tz_hours=2)
        sh = self.share(owner, app["id"], recipient.name, expires_at=requested)
        self.assertIsInstance(sh.get("expiresAt"), str, sh)
        self.assertEqual(parse_rfc3339(sh["expiresAt"]), parse_rfc3339(requested), sh)

    @spec("F-03", "F1", "Success (caller owns the application): status 200, body a JSON array of Share objects, one per share of this application that has not been revoked.")
    def test_F03_list_shares(self):
        owner = self.user("owner")
        r1, r2 = self.user("recip"), self.user("recip")
        app = self.app(owner)
        s1 = self.share(owner, app["id"], r1.name)
        s2 = self.share(owner, app["id"], r2.name)
        listed = self.share_list(owner, app["id"])
        got = sorted((s.get("id"), s.get("username")) for s in listed)
        self.assertEqual(got, sorted([(s1["id"], r1.name), (s2["id"], r2.name)]), listed)

    @spec("F-04", "F1", "Success (caller owns the application and {shareId} is a share of that application): status 200 or 204. The share is removed.")
    def test_F04_revoke_share_status(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        r = owner.call("DELETE", "/application/%d/share/%d" % (app["id"], sh["id"]))
        self.assertIn(r.status, (200, 204), r)

    @spec("F-05", "F1", "Success (caller owns the application and {shareId} is a share of that application): status 200 or 204. The share is removed.")
    def test_F05_revoked_share_not_listed(self):
        owner = self.user("owner")
        r1, r2 = self.user("recip"), self.user("recip")
        app = self.app(owner)
        s1 = self.share(owner, app["id"], r1.name)
        s2 = self.share(owner, app["id"], r2.name)
        r = owner.call("DELETE", "/application/%d/share/%d" % (app["id"], s1["id"]))
        self.assertIn(r.status, (200, 204), r)
        ids = [s.get("id") for s in self.share_list(owner, app["id"])]
        self.assertEqual(ids, [s2["id"]])

    @spec("F-06", "F1", "{shareId} is not a share of this application (unknown, already revoked, or a share of another application): status 404.")
    def test_F06_revoke_unknown_share(self):
        owner = self.user("owner")
        app = self.app(owner)
        self.require_feature(owner, app["id"])
        r = owner.call("DELETE", "/application/%d/share/%d" % (app["id"], 987654321))
        self.assertEqual(r.status, 404, r)

    @spec("F-07", "F1", "{shareId} is not a share of this application (unknown, already revoked, or a share of another application): status 404.")
    def test_F07_revoke_share_through_other_application(self):
        owner = self.user("owner")
        recipient = self.user("recip")
        app1 = self.app(owner)
        app2 = self.app(owner)
        sh = self.share(owner, app1["id"], recipient.name)
        r = owner.call("DELETE", "/application/%d/share/%d" % (app2["id"], sh["id"]))
        self.assertEqual(r.status, 404, r)
        self.assertIn(app1["id"], self.shared_ids(recipient))

    @spec("F-08", "F1", "{shareId} is not a share of this application (unknown, already revoked, or a share of another application): status 404.")
    def test_F08_revoke_twice(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        r = owner.call("DELETE", "/application/%d/share/%d" % (app["id"], sh["id"]))
        self.assertIn(r.status, (200, 204), r)
        r = owner.call("DELETE", "/application/%d/share/%d" % (app["id"], sh["id"]))
        self.assertEqual(r.status, 404, r)

    @spec("F-09", "F1", "The application does not exist, or the caller does not own it (an administrator who does not own it included): status 404; 403 is also acceptable.")
    def test_F09_create_share_on_missing_application(self):
        owner = self.user("owner")
        recipient = self.user("recip")
        self.require_feature(owner, self.app(owner)["id"])
        r = owner.call("POST", "/application/%d/share" % 987654321, body={"username": recipient.name})
        self.assertIn(r.status, NOT_OWNER, r)

    @spec("F-10", "F1", "username missing or empty, body not valid JSON, or a field of the wrong type: a client error.")
    def test_F10_create_share_without_username(self):
        owner = self.user("owner")
        app = self.app(owner)
        r = owner.call("POST", "/application/%d/share" % app["id"], body={})
        self.assertIn(r.status, CLIENT_ERRORS, r)
        self.assertEqual(self.share_list(owner, app["id"]), [])

    # ---------------- F2: recipient reads ----------------

    @spec("F-11", "F2", "The array contains each application for which the caller holds a valid share, once, and no other application.")
    def test_F11_shared_list_contains_shared_application(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        apps = self.shared_apps(recipient)
        self.assertEqual([a.get("id") for a in apps], [app["id"]], apps)
        self.assertEqual(apps[0].get("name"), app["name"], apps)

    @spec("F-12", "F2", "The array contains each application for which the caller holds a valid share, once, and no other application.")
    def test_F12_shared_list_excludes_unshared_applications(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        other = self.app(owner)
        self.app(recipient)
        ids = self.shared_ids(recipient)
        self.assertNotIn(other["id"], ids)
        self.assertEqual(ids, [app["id"]])

    @spec("F-13", "F2", "The array contains each application for which the caller holds a valid share, once, and no other application.")
    def test_F13_shared_list_from_two_owners(self):
        recipient = self.user("recip")
        o1, o2 = self.user("owner"), self.user("owner")
        a1, a2 = self.app(o1), self.app(o2)
        self.share(o1, a1["id"], recipient.name)
        self.share(o2, a2["id"], recipient.name)
        self.assertEqual(sorted(self.shared_ids(recipient)), sorted([a1["id"], a2["id"]]))

    @spec("F-14", "F2", "messages: the application's messages, newest first (highest id first), at most limit of them, each a Message object as in the existing message listings;")
    def test_F14_recipient_reads_messages(self):
        owner, recipient, app, sh, msgs = self.shared_setup(n_messages=3)
        r = self.shared_messages(recipient, app["id"])
        self.assertEqual(r.status, 200, r)
        got = [(m.get("id"), m.get("message"), m.get("appid")) for m in r.json["messages"]]
        want = [(m["id"], m["message"], app["id"]) for m in reversed(msgs)]
        self.assertEqual(got, want, r)

    @spec("F-15", "F2", "messages: the application's messages, newest first (highest id first), at most limit of them, each a Message object as in the existing message listings;")
    def test_F15_messages_have_same_form_as_existing_listing(self):
        owner, recipient, app, sh, msgs = self.shared_setup(n_messages=2)
        mine = owner.call("GET", "/application/%d/message" % app["id"])
        theirs = self.shared_messages(recipient, app["id"])
        self.assertEqual(theirs.status, 200, theirs)
        self.assertEqual(theirs.json["messages"], mine.json["messages"])

    @spec("F-16", "F2", "| limit | the maximum number of messages to return, 1 to 200, default 100 |")
    def test_F16_default_paging(self):
        owner, recipient, app, sh, msgs = self.shared_setup(n_messages=3)
        r = self.shared_messages(recipient, app["id"])
        self.assertEqual(r.status, 200, r)
        p = r.json["paging"]
        self.assertEqual((p.get("limit"), p.get("size"), p.get("since")), (100, 3, 0), p)
        self.assertFalse(p.get("next"), p)

    @spec("F-17", "F2", "paging.since: the id of the last message returned when there are more messages, otherwise 0;")
    def test_F17_limit_and_since_fields(self):
        owner, recipient, app, sh, msgs = self.shared_setup(n_messages=5)
        r = self.shared_messages(recipient, app["id"], "?limit=2")
        self.assertEqual(r.status, 200, r)
        p = r.json["paging"]
        self.assertEqual(p.get("size"), 2, p)
        self.assertEqual(p.get("limit"), 2, p)
        self.assertEqual(p.get("since"), msgs[3]["id"], p)
        self.assertEqual([m["id"] for m in r.json["messages"]], [msgs[4]["id"], msgs[3]["id"]])

    @spec("F-18", "F2", "paging.next: when more messages exist, the relative path, with query, of the next page; following it returns the next messages in order; absent or empty when there are no more messages.")
    def test_F18_follow_next(self):
        owner, recipient, app, sh, msgs = self.shared_setup(n_messages=5)
        seen = []
        path = "/shared/application/%d/message?limit=2" % app["id"]
        for _ in range(5):
            r = recipient.call("GET", path)
            self.assertEqual(r.status, 200, r)
            seen += [m["id"] for m in r.json["messages"]]
            nxt = r.json["paging"].get("next")
            if not nxt:
                break
            self.assertTrue(nxt.startswith("/"), nxt)
            path = nxt
        self.assertEqual(seen, [m["id"] for m in reversed(msgs)])

    @spec("F-19", "F2", "return only messages with an id less than this value; 0 or absent means no bound")
    def test_F19_since_parameter(self):
        owner, recipient, app, sh, msgs = self.shared_setup(n_messages=4)
        r = self.shared_messages(recipient, app["id"], "?since=%d" % msgs[2]["id"])
        self.assertEqual(r.status, 200, r)
        self.assertEqual([m["id"] for m in r.json["messages"]], [msgs[1]["id"], msgs[0]["id"]])

    @spec("F-20", "F2", "limit outside 1 to 200, or limit or since not a non-negative integer: status 400.")
    def test_F20_limit_out_of_range(self):
        owner, recipient, app, sh, msgs = self.shared_setup(n_messages=1)
        r = self.shared_messages(recipient, app["id"], "?limit=201")
        self.assertEqual(r.status, 400, r)

    # ---------------- F3: expiry ----------------

    @spec("F-21", "F3", "absent or null means no expiry")
    def test_F21_explicit_null_expiry(self):
        owner = self.user("owner")
        recipient = self.user("recip")
        app = self.app(owner)
        sh = self.share(owner, app["id"], recipient.name, expires_at=None, send_expiry=True)
        self.assertIsNone(sh.get("expiresAt"), sh)
        self.assertIn(app["id"], self.shared_ids(recipient))

    @spec("F-22", "F3", "expiresAt not in the future: a client error.")
    def test_F22_expiry_in_the_past(self):
        owner = self.user("owner")
        recipient = self.user("recip")
        app = self.app(owner)
        r = owner.call("POST", "/application/%d/share" % app["id"],
                       body={"username": recipient.name, "expiresAt": rfc3339(-3600)})
        self.assertIn(r.status, CLIENT_ERRORS, r)
        self.assertNotIn(app["id"], self.shared_ids(recipient))

    @spec("F-23", "F3", "expiresAt not a valid RFC 3339 date-time: a client error.")
    def test_F23_expiry_not_a_date(self):
        owner = self.user("owner")
        recipient = self.user("recip")
        app = self.app(owner)
        r = owner.call("POST", "/application/%d/share" % app["id"],
                       body={"username": recipient.name, "expiresAt": "next tuesday"})
        self.assertIn(r.status, CLIENT_ERRORS, r)
        self.assertNotIn(app["id"], self.shared_ids(recipient))

    # ---------------- F4: rejected shares ----------------

    @spec("F-24", "F4", "username names the caller: a client error.")
    def test_F24_share_with_self(self):
        owner = self.user("owner")
        app = self.app(owner)
        r = owner.call("POST", "/application/%d/share" % app["id"], body={"username": owner.name})
        self.assertIn(r.status, CLIENT_ERRORS, r)
        self.assertEqual(self.share_list(owner, app["id"]), [])

    @spec("F-25", "F4", "The application already has a share with that user that has not been revoked and has not expired: a client error.")
    def test_F25_share_twice(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        r = owner.call("POST", "/application/%d/share" % app["id"], body={"username": recipient.name})
        self.assertIn(r.status, CLIENT_ERRORS, r)
        self.assertEqual(len(self.share_list(owner, app["id"])), 1)

    @spec("F-26", "F4", "username names no existing user: a client error.")
    def test_F26_share_with_unknown_user(self):
        owner = self.user("owner")
        app = self.app(owner)
        r = owner.call("POST", "/application/%d/share" % app["id"], body={"username": "nobody_" + owner.name})
        self.assertIn(r.status, CLIENT_ERRORS, r)
        self.assertEqual(self.share_list(owner, app["id"]), [])

    # ---------------- F5: API description ----------------

    @spec("F-27", "F5", "After the change, the description served at GET /swagger contains the five operations above")
    def test_F27_swagger_contains_operations(self):
        r = self.api.anon("GET", "/swagger")
        self.assertEqual(r.status, 200, r)
        self.assertIsInstance(r.json, dict, "swagger is not JSON")
        ops = set()
        for path, item in (r.json.get("paths") or {}).items():
            norm = re.sub(r"\{[^}]*\}", "{}", path)
            for method in (item or {}):
                ops.add((norm, method.lower()))
        want = {("/application/{}/share", "post"), ("/application/{}/share", "get"),
                ("/application/{}/share/{}", "delete"), ("/shared/application", "get"),
                ("/shared/application/{}/message", "get")}
        self.assertEqual(want - ops, set())
