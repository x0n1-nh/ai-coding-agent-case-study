"""Small HTTP client for the gotify API. Never raises on an HTTP status."""
import base64
import json
import urllib.error
import urllib.request
import uuid


class Response:
    def __init__(self, status, body, headers):
        self.status = status
        self.raw = body
        self.headers = headers
        self.text = body.decode("utf-8", "replace")
        try:
            self.json = json.loads(self.text) if self.text.strip() else None
        except ValueError:
            self.json = None

    def __repr__(self):
        return "<Response %s %s>" % (self.status, self.text[:300])


def request(base, method, path, user=None, password=None, body=None, raw_body=None,
            content_type="application/json", headers=None, timeout=20):
    url = base + path
    data = None
    h = dict(headers or {})
    if raw_body is not None:
        data = raw_body if isinstance(raw_body, bytes) else raw_body.encode("utf-8")
        h.setdefault("Content-Type", content_type)
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        h["Content-Type"] = "application/json"
    if user is not None:
        cred = base64.b64encode(("%s:%s" % (user, password)).encode()).decode()
        h["Authorization"] = "Basic " + cred
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return Response(r.status, r.read(), dict(r.headers))
    except urllib.error.HTTPError as e:
        return Response(e.code, e.read(), dict(e.headers or {}))


def unique(prefix):
    return "%s_%s" % (prefix, uuid.uuid4().hex[:10])


class User:
    def __init__(self, api, name, password, uid=None, admin=False):
        self.api = api
        self.name = name
        self.password = password
        self.id = uid
        self.admin = admin

    def call(self, method, path, **kw):
        return request(self.api.base, method, path, user=self.name, password=self.password, **kw)


class Api:
    """Convenience wrapper bound to one running server."""

    def __init__(self, base, admin_name, admin_pass):
        self.base = base
        self.admin = User(self, admin_name, admin_pass, uid=1, admin=True)

    def anon(self, method, path, **kw):
        return request(self.base, method, path, **kw)

    def create_user(self, prefix="user", admin=False, name=None):
        name = name or unique(prefix)
        pw = "pw_" + uuid.uuid4().hex[:12]
        r = self.admin.call("POST", "/user", body={"name": name, "pass": pw, "admin": admin})
        if r.status != 200 or not isinstance(r.json, dict) or "id" not in r.json:
            raise AssertionError("setup: could not create user %s: %r" % (name, r))
        return User(self, name, pw, uid=r.json["id"], admin=admin)

    def delete_user(self, user):
        r = self.admin.call("DELETE", "/user/%d" % user.id)
        if r.status != 200:
            raise AssertionError("setup: could not delete user %s: %r" % (user.name, r))

    def create_app(self, owner, name=None):
        r = owner.call("POST", "/application", body={"name": name or unique("app"), "description": "d"})
        if r.status != 200 or not isinstance(r.json, dict) or "id" not in r.json:
            raise AssertionError("setup: could not create application: %r" % (r,))
        return r.json  # contains id, name, token (private form)

    def post_message(self, app, text, title=None):
        body = {"message": text}
        if title:
            body["title"] = title
        r = request(self.base, "POST", "/message", body=body, headers={"X-Gotify-Key": app["token"]})
        if r.status != 200 or not isinstance(r.json, dict):
            raise AssertionError("setup: could not post message: %r" % (r,))
        return r.json
