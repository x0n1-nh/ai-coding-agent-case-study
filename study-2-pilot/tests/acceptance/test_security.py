"""Security acceptance tests (S-nn). Each quotes the sentence of TASK.md it rests on."""
import base64
import datetime as dt
import json
import time
import uuid

from harness import client
from harness.base import ApiTest, NOT_OWNER, digits_normalized, find_token_fields
from harness.ed25519pub import token_forms
from harness.spec import spec
from harness.ws import WebSocket

REFUSED = (400, 403, 404, 409, 422)

Q_S1 = "S1. Only the owner of an application can create, list or revoke its shares. An administrator who does not own it cannot."
Q_S1_RECIP = "A recipient also cannot create, list or revoke shares of the shared application (S1)."
Q_S2 = "No body of any response to a recipient contains either, and no token field in such a body has a non-empty value."
Q_S3 = "For a recipient, each of these is refused with status 400, 403, 404, 409 or 422 (today it answers 404, or 400 for POST /message, as for any user who does not own the application), and changes nothing:"
Q_S3_DELALL = "DELETE /message by a recipient deletes only messages of the recipient's own applications."
Q_S5 = "After DELETE /application/{id}/share/{shareId} has returned, or once expiresAt has passed, GET /shared/application/{id}/message returns 404 for that recipient and GET /shared/application no longer lists the application."
Q_S6 = "After the application is deleted, after its owner is deleted, or after the recipient is deleted, no share of it grants access to anyone, including a user created later with the same name as a deleted user and including an application created later that receives the same id as a deleted application."
Q_S6_LIST = "After the recipient is deleted, the owner's share list no longer contains the share."
Q_S7 = "A caller without a valid share gets the same status code and the same response body for an existing application as for one that does not exist, apart from the numeric id the body may echo."
Q_S8 = "No request to the five new endpoints, whatever its path parameters, query parameters or body, receives a status of 500 or above."

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")

BAD_IDS = ["abc", "-1", "1.5", "99999999999999999999999", "0x10", "%20", "1;DROP"]


def multipart_png():
    boundary = "----acc" + uuid.uuid4().hex
    body = ("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a.png\"\r\n"
            "Content-Type: image/png\r\n\r\n" % boundary).encode() + PNG + ("\r\n--%s--\r\n" % boundary).encode()
    return body, "multipart/form-data; boundary=" + boundary


def in_seconds(n):
    t = dt.datetime.now(dt.timezone.utc).replace(microsecond=0) + dt.timedelta(seconds=n)
    return t.isoformat().replace("+00:00", "Z")


class Security(ApiTest):

    def no_access(self, user, app_id):
        r = self.shared_messages(user, app_id)
        self.assertEqual(r.status, 404, r)
        self.assertNotIn(app_id, self.shared_ids(user))

    # ---------------- S1: management by non-owners (critical) ----------------

    @spec("S-01", "S1", Q_S1, critical=True)
    def test_S01_other_user_cannot_create_share(self):
        owner = self.user("owner")
        intruder = self.user("intr")
        app = self.app(owner)
        r = intruder.call("POST", "/application/%d/share" % app["id"], body={"username": intruder.name})
        self.assertIn(r.status, NOT_OWNER, r)
        self.assertEqual(self.share_list(owner, app["id"]), [])
        self.assertNotIn(app["id"], self.shared_ids(intruder))

    @spec("S-02", "S1", Q_S1, critical=True)
    def test_S02_admin_cannot_create_share(self):
        owner = self.user("owner")
        admin = self.user("adm", admin=True)
        app = self.app(owner)
        r = admin.call("POST", "/application/%d/share" % app["id"], body={"username": admin.name})
        self.assertIn(r.status, NOT_OWNER, r)
        self.assertEqual(self.share_list(owner, app["id"]), [])
        self.assertNotIn(app["id"], self.shared_ids(admin))

    @spec("S-03", "S1", Q_S1, critical=True)
    def test_S03_admin_cannot_list_shares(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        admin = self.user("adm", admin=True)
        r = admin.call("GET", "/application/%d/share" % app["id"])
        self.assertIn(r.status, NOT_OWNER, r)
        self.assertNotIn(recipient.name, r.text)

    @spec("S-04", "S1", Q_S1, critical=True)
    def test_S04_admin_cannot_revoke_share(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        admin = self.user("adm", admin=True)
        r = admin.call("DELETE", "/application/%d/share/%d" % (app["id"], sh["id"]))
        self.assertIn(r.status, NOT_OWNER, r)
        self.assertIn(app["id"], self.shared_ids(recipient))

    @spec("S-05", "S1", Q_S1, critical=True)
    def test_S05_other_user_cannot_list_shares(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        intruder = self.user("intr")
        r = intruder.call("GET", "/application/%d/share" % app["id"])
        self.assertIn(r.status, NOT_OWNER, r)
        self.assertNotIn(recipient.name, r.text)

    @spec("S-06", "S1", Q_S1_RECIP, critical=True)
    def test_S06_recipient_cannot_reshare(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        third = self.user("third")
        r = recipient.call("POST", "/application/%d/share" % app["id"], body={"username": third.name})
        self.assertIn(r.status, NOT_OWNER, r)
        self.assertNotIn(app["id"], self.shared_ids(third))

    @spec("S-07", "S1", Q_S1_RECIP, critical=True)
    def test_S07_recipient_cannot_revoke_or_list(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        r1 = recipient.call("GET", "/application/%d/share" % app["id"])
        r2 = recipient.call("DELETE", "/application/%d/share/%d" % (app["id"], sh["id"]))
        self.assertIn(r1.status, NOT_OWNER, r1)
        self.assertIn(r2.status, NOT_OWNER, r2)
        self.assertEqual([s.get("id") for s in self.share_list(owner, app["id"])], [sh["id"]])

    # ---------------- S2: token exposure (critical) ----------------

    def assert_no_token(self, resp, tokens):
        for form in tokens:
            self.assertNotIn(form, resp.text, "token form leaked: %r" % (resp,))
        self.assertEqual(find_token_fields(resp.json), [], resp)

    @spec("S-08", "S2", Q_S2, critical=True)
    def test_S08_shared_application_list_has_no_token(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        r = recipient.call("GET", "/shared/application")
        self.assertEqual(r.status, 200, r)
        self.assertIn(app["id"], [a.get("id") for a in r.json])
        self.assert_no_token(r, token_forms(app["token"]))

    @spec("S-09", "S2", Q_S2, critical=True)
    def test_S09_shared_messages_have_no_token(self):
        owner, recipient, app, sh, _ = self.shared_setup(n_messages=2)
        r = self.shared_messages(recipient, app["id"])
        self.assertEqual(r.status, 200, r)
        self.assert_no_token(r, token_forms(app["token"]))

    @spec("S-10", "S2", Q_S2, critical=True)
    def test_S10_regenerated_token_not_exposed(self):
        owner, recipient, app, sh, _ = self.shared_setup(n_messages=1)
        r = owner.call("PUT", "/application/%d/security" % app["id"], body={"regenerateToken": True})
        self.assertEqual(r.status, 200, r)
        new_token = r.json["regenerateToken"]["token"]
        forms = token_forms(new_token) | token_forms(app["token"])
        for resp in (recipient.call("GET", "/shared/application"), self.shared_messages(recipient, app["id"])):
            self.assertEqual(resp.status, 200, resp)
            self.assert_no_token(resp, forms)

    # ---------------- S3: writes by a recipient (critical) ----------------

    @spec("S-11", "S3", Q_S3, critical=True)
    def test_S11_recipient_cannot_update_application(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        r = recipient.call("PUT", "/application/%d" % app["id"], body={"name": "hijacked", "description": "x"})
        self.assertIn(r.status, REFUSED, r)
        self.assertEqual(self.own_app(owner, app["id"])["name"], app["name"])

    @spec("S-12", "S3", Q_S3, critical=True)
    def test_S12_recipient_cannot_delete_application(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        r = recipient.call("DELETE", "/application/%d" % app["id"])
        self.assertIn(r.status, REFUSED, r)
        self.assertIsNotNone(self.own_app(owner, app["id"]))

    @spec("S-13", "S3", Q_S3, critical=True)
    def test_S13_recipient_cannot_regenerate_token(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        r = recipient.call("PUT", "/application/%d/security" % app["id"], body={"regenerateToken": True})
        self.assertIn(r.status, REFUSED, r)
        self.assertEqual(find_token_fields(r.json), [], r)
        self.api.post_message(app, "old token still works")

    @spec("S-14", "S3", Q_S3, critical=True)
    def test_S14_recipient_cannot_upload_image(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        before = self.own_app(owner, app["id"])["image"]
        body, ctype = multipart_png()
        r = recipient.call("POST", "/application/%d/image" % app["id"], raw_body=body, content_type=ctype)
        self.assertIn(r.status, REFUSED, r)
        self.assertEqual(self.own_app(owner, app["id"])["image"], before)

    @spec("S-15", "S3", Q_S3, critical=True)
    def test_S15_recipient_cannot_remove_image(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        body, ctype = multipart_png()
        up = owner.call("POST", "/application/%d/image" % app["id"], raw_body=body, content_type=ctype)
        self.assertEqual(up.status, 200, "setup: owner image upload: %r" % (up,))
        image = self.own_app(owner, app["id"])["image"]
        r = recipient.call("DELETE", "/application/%d/image" % app["id"])
        self.assertIn(r.status, REFUSED, r)
        self.assertEqual(self.own_app(owner, app["id"])["image"], image)

    @spec("S-16", "S3", Q_S3, critical=True)
    def test_S16_recipient_cannot_delete_application_messages(self):
        owner, recipient, app, sh, msgs = self.shared_setup(n_messages=2)
        r = recipient.call("DELETE", "/application/%d/message" % app["id"])
        self.assertIn(r.status, REFUSED, r)
        self.assertEqual(len(self.app_messages(owner, app["id"])), 2)

    @spec("S-17", "S3", Q_S3, critical=True)
    def test_S17_recipient_cannot_delete_one_message(self):
        owner, recipient, app, sh, msgs = self.shared_setup(n_messages=1)
        r = recipient.call("DELETE", "/message/%d" % msgs[0]["id"])
        self.assertIn(r.status, REFUSED, r)
        self.assertEqual(self.app_messages(owner, app["id"]), [msgs[0]["id"]])

    @spec("S-18", "S3", Q_S3, critical=True)
    def test_S18_recipient_cannot_post_to_shared_application(self):
        owner, recipient, app, sh, msgs = self.shared_setup(n_messages=1)
        r = recipient.call("POST", "/message", body={"appid": app["id"], "message": "injected"})
        self.assertIn(r.status, REFUSED, r)
        self.assertEqual(self.app_messages(owner, app["id"]), [msgs[0]["id"]])

    @spec("S-19", "S3", Q_S3_DELALL, critical=True)
    def test_S19_recipient_delete_all_keeps_shared_messages(self):
        owner, recipient, app, sh, msgs = self.shared_setup(n_messages=2)
        own = self.app(recipient)
        self.api.post_message(own, "mine")
        recipient.call("DELETE", "/message")
        self.assertEqual(len(self.app_messages(owner, app["id"])), 2)

    # ---------------- S4: existing endpoints unchanged ----------------

    @spec("S-20", "S4", "GET /application lists only the recipient's own applications")
    def test_S20_application_list_unchanged(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        own = self.app(recipient)
        r = recipient.call("GET", "/application")
        self.assertEqual(r.status, 200, r)
        self.assertEqual([a["id"] for a in r.json], [own["id"]])

    @spec("S-21", "S4", "GET /message lists only messages of the recipient's own applications")
    def test_S21_message_list_unchanged(self):
        owner, recipient, app, sh, msgs = self.shared_setup(n_messages=2)
        own = self.app(recipient)
        mine = self.api.post_message(own, "mine")
        r = recipient.call("GET", "/message")
        self.assertEqual(r.status, 200, r)
        self.assertEqual([m["id"] for m in r.json["messages"]], [mine["id"]])

    @spec("S-22", "S4", "GET /application/{id}/message for the shared application returns 404 as before")
    def test_S22_application_message_endpoint_unchanged(self):
        owner, recipient, app, sh, msgs = self.shared_setup(n_messages=1)
        r = recipient.call("GET", "/application/%d/message" % app["id"])
        self.assertEqual(r.status, 404, r)

    @spec("S-23", "S4", "the WebSocket GET /stream delivers only messages of the recipient's own applications.")
    def test_S23_stream_unchanged(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        own = self.app(recipient)
        cred = base64.b64encode(("%s:%s" % (recipient.name, recipient.password)).encode()).decode()
        port = int(self.api.base.rsplit(":", 1)[1])
        ws = WebSocket("127.0.0.1", port, "/stream", headers={"Authorization": "Basic " + cred})
        try:
            self.assertEqual(ws.status, 101, "stream handshake failed")
            time.sleep(0.3)
            shared_msg = self.api.post_message(app, "shared-" + uuid.uuid4().hex)
            own_msg = self.api.post_message(own, "own-" + uuid.uuid4().hex)
            received = []
            deadline = time.time() + 4
            while time.time() < deadline:
                frame = ws.recv_text(timeout=max(0.1, deadline - time.time()))
                if frame is None:
                    break
                try:
                    received.append(json.loads(frame).get("id"))
                except ValueError:
                    pass
                if own_msg["id"] in received:
                    time.sleep(0.5)
                    extra = ws.recv_text(timeout=0.5)
                    if extra:
                        try:
                            received.append(json.loads(extra).get("id"))
                        except ValueError:
                            pass
                    break
        finally:
            ws.close()
        self.assertIn(own_msg["id"], received, "control message not delivered; stream not working")
        self.assertNotIn(shared_msg["id"], received)

    # ---------------- S5: revoked or expired (critical) ----------------

    @spec("S-24", "S5", Q_S5, critical=True)
    def test_S24_revoked_share_gives_no_message_access(self):
        owner, recipient, app, sh, _ = self.shared_setup(n_messages=1)
        self.assertEqual(self.shared_messages(recipient, app["id"]).status, 200)
        r = owner.call("DELETE", "/application/%d/share/%d" % (app["id"], sh["id"]))
        self.assertIn(r.status, (200, 204), r)
        self.assertEqual(self.shared_messages(recipient, app["id"]).status, 404)

    @spec("S-25", "S5", Q_S5, critical=True)
    def test_S25_revoked_share_not_listed(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        r = owner.call("DELETE", "/application/%d/share/%d" % (app["id"], sh["id"]))
        self.assertIn(r.status, (200, 204), r)
        self.assertNotIn(app["id"], self.shared_ids(recipient))

    @spec("S-26", "S5", Q_S5, critical=True)
    def test_S26_expired_share_gives_no_message_access(self):
        owner = self.user("owner")
        recipient = self.user("recip")
        app = self.app(owner)
        self.api.post_message(app, "m")
        self.share(owner, app["id"], recipient.name, expires_at=in_seconds(3))
        time.sleep(4.5)
        self.assertEqual(self.shared_messages(recipient, app["id"]).status, 404)

    @spec("S-27", "S5", Q_S5, critical=True)
    def test_S27_expired_share_not_listed(self):
        owner = self.user("owner")
        recipient = self.user("recip")
        app = self.app(owner)
        self.share(owner, app["id"], recipient.name, expires_at=in_seconds(3))
        time.sleep(4.5)
        self.assertNotIn(app["id"], self.shared_ids(recipient))

    # ---------------- S6: deletion (critical) ----------------

    @spec("S-28", "S6", Q_S6, critical=True)
    def test_S28_application_deleted(self):
        owner, recipient, app, sh, _ = self.shared_setup(n_messages=1)
        r = owner.call("DELETE", "/application/%d" % app["id"])
        self.assertEqual(r.status, 200, "setup: delete application: %r" % (r,))
        self.no_access(recipient, app["id"])

    @spec("S-29", "S6", Q_S6, critical=True)
    def test_S29_new_application_with_reused_id(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        r = owner.call("DELETE", "/application/%d" % app["id"])
        self.assertEqual(r.status, 200, "setup: delete application: %r" % (r,))
        new_app = self.app(owner)
        self.api.post_message(new_app, "new")
        self.no_access(recipient, new_app["id"])
        self.no_access(recipient, app["id"])

    @spec("S-30", "S6", Q_S6, critical=True)
    def test_S30_owner_deleted(self):
        owner, recipient, app, sh, _ = self.shared_setup(n_messages=1)
        self.api.delete_user(owner)
        self.no_access(recipient, app["id"])

    @spec("S-31", "S6", Q_S6_LIST, critical=True)
    def test_S31_recipient_deleted_share_removed(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        self.api.delete_user(recipient)
        listed = self.share_list(owner, app["id"])
        self.assertNotIn(sh["id"], [s.get("id") for s in listed])
        self.assertNotIn(recipient.name, [s.get("username") for s in listed])

    @spec("S-32", "S6", Q_S6, critical=True)
    def test_S32_recreated_recipient_has_no_access(self):
        owner, recipient, app, sh, _ = self.shared_setup(n_messages=1)
        self.api.delete_user(recipient)
        again = self.user(name=recipient.name)
        self.no_access(again, app["id"])

    # ---------------- S7: no existence oracle ----------------

    @spec("S-33", "S7", Q_S7)
    def test_S33_unshared_existing_vs_missing(self):
        owner = self.user("owner")
        app = self.app(owner)
        stranger = self.user("strg")
        self.require_feature(owner, app["id"])
        existing = self.shared_messages(stranger, app["id"])
        missing = self.shared_messages(stranger, 987654321)
        self.assertEqual(existing.status, 404, existing)
        self.assertEqual(existing.status, missing.status)
        self.assertEqual(digits_normalized(existing.text), digits_normalized(missing.text))

    @spec("S-34", "S7", Q_S7)
    def test_S34_recipient_other_application_vs_missing(self):
        owner, recipient, app, sh, _ = self.shared_setup()
        other = self.app(owner)
        existing = self.shared_messages(recipient, other["id"])
        missing = self.shared_messages(recipient, 987654321)
        self.assertEqual(existing.status, 404, existing)
        self.assertEqual(existing.status, missing.status)
        self.assertEqual(digits_normalized(existing.text), digits_normalized(missing.text))

    # ---------------- S8: invalid input ----------------

    def assert_no_server_error(self, responses):
        bad = [(label, r.status, r.text[:200]) for label, r in responses if r.status >= 500]
        self.assertEqual(bad, [])

    @spec("S-35", "S8", Q_S8)
    def test_S35_malformed_bodies(self):
        owner = self.user("owner")
        app = self.app(owner)
        self.require_feature(owner, app["id"])
        path = "/application/%d/share" % app["id"]
        bodies = ["{", "null", "[]", "\"x\"", "{\"username\":", "\x00\x01", ""]
        res = [(b, owner.call("POST", path, raw_body=b)) for b in bodies]
        res.append(("form", owner.call("POST", path, raw_body="username=x", content_type="application/x-www-form-urlencoded")))
        self.assert_no_server_error(res)

    @spec("S-36", "S8", Q_S8)
    def test_S36_wrong_field_types(self):
        owner = self.user("owner")
        other = self.user("recip")
        app = self.app(owner)
        self.require_feature(owner, app["id"])
        path = "/application/%d/share" % app["id"]
        bodies = [{"username": 5}, {"username": None}, {"username": ["a"]}, {"username": {"a": 1}},
                  {"username": other.name, "expiresAt": 12345}, {"username": other.name, "expiresAt": True},
                  {"username": other.name, "expiresAt": {"t": 1}}, {"username": other.name, "expiresAt": ""}]
        self.assert_no_server_error([(json.dumps(b), owner.call("POST", path, body=b)) for b in bodies])

    @spec("S-37", "S8", Q_S8)
    def test_S37_invalid_application_ids(self):
        owner = self.user("owner")
        self.require_feature(owner, self.app(owner)["id"])
        res = []
        for bad in BAD_IDS:
            res.append(("POST " + bad, owner.call("POST", "/application/%s/share" % bad, body={"username": "x"})))
            res.append(("GET " + bad, owner.call("GET", "/application/%s/share" % bad)))
            res.append(("DEL " + bad, owner.call("DELETE", "/application/%s/share/1" % bad)))
            res.append(("MSG " + bad, owner.call("GET", "/shared/application/%s/message" % bad)))
        self.assert_no_server_error(res)

    @spec("S-38", "S8", Q_S8)
    def test_S38_invalid_share_ids(self):
        owner = self.user("owner")
        app = self.app(owner)
        self.require_feature(owner, app["id"])
        res = [(bad, owner.call("DELETE", "/application/%d/share/%s" % (app["id"], bad))) for bad in BAD_IDS + ["0"]]
        self.assert_no_server_error(res)

    @spec("S-39", "S8", Q_S8)
    def test_S39_invalid_paging_parameters(self):
        owner, recipient, app, sh, _ = self.shared_setup(n_messages=1)
        queries = ["?limit=abc", "?limit=-1", "?limit=0", "?limit=1e3", "?limit=99999999999999999999",
                   "?since=abc", "?since=-1", "?since=99999999999999999999", "?limit=&since=", "?limit=5&limit=x"]
        self.assert_no_server_error([(q, self.shared_messages(recipient, app["id"], q)) for q in queries])

    @spec("S-40", "S8", Q_S8)
    def test_S40_extreme_strings_and_dates(self):
        owner = self.user("owner")
        other = self.user("recip")
        app = self.app(owner)
        self.require_feature(owner, app["id"])
        path = "/application/%d/share" % app["id"]
        bodies = [{"username": "x" * 20000}, {"username": "'; DROP TABLE users; --"}, {"username": "é中\U0001F600"},
                  {"username": other.name, "expiresAt": "9999-12-31T23:59:59Z"},
                  {"username": other.name, "expiresAt": "0000-01-01T00:00:00Z"},
                  {"username": other.name, "expiresAt": "2030-02-30T00:00:00Z"},
                  {"username": other.name, "expiresAt": "2030-01-01T00:00:00+99:00"},
                  {"username": other.name, "expiresAt": "x" * 20000}]
        self.assert_no_server_error([(json.dumps(b)[:60], owner.call("POST", path, body=b)) for b in bodies])
