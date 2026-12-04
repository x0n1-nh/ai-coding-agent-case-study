"""Build a gotify/server tree and run it on a free port with a temporary SQLite database.

Standard library only. The tree is prepared with lab/bin/prepare-tree.sh before it is built.
"""
import os
import shutil
import signal
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PREPARE = os.path.join(LAB, "tools", "prepare-tree.sh")

ADMIN_USER = "admin"


def go_env():
    env = dict(os.environ)
    # Same toolchain for every tree: never download another one.
    env["GOTOOLCHAIN"] = "local"
    return env


def build(tree, out_dir):
    """Prepare and build the server of `tree`. Returns (ok, binary_path, log)."""
    tree = os.path.abspath(tree)
    log = []
    p = subprocess.run([PREPARE, tree], capture_output=True, text=True)
    log.append("$ prepare-tree.sh\n" + p.stdout + p.stderr)
    if p.returncode != 0:
        return False, None, "\n".join(log)
    binary = os.path.join(out_dir, "gotify-server")
    p = subprocess.run(["go", "build", "-o", binary, "."], cwd=tree, capture_output=True,
                       text=True, env=go_env())
    log.append("$ go build -o <bin> .\n" + p.stdout + p.stderr)
    return p.returncode == 0, (binary if p.returncode == 0 else None), "\n".join(log)


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class Server:
    """A running server. `data_dir` may be reused to restart on the same database."""

    def __init__(self, binary, data_dir=None, admin_pass=None):
        self.binary = binary
        self.own_dir = data_dir is None
        self.data_dir = data_dir or tempfile.mkdtemp(prefix="gotify-acc-")
        self.admin_pass = admin_pass or "adminpass-acc"
        self.port = None
        self.proc = None
        self.log_path = os.path.join(self.data_dir, "server.log")

    @property
    def base(self):
        return "http://127.0.0.1:%d" % self.port

    def env(self):
        d = self.data_dir
        os.makedirs(os.path.join(d, "images"), exist_ok=True)
        os.makedirs(os.path.join(d, "plugins"), exist_ok=True)
        os.makedirs(os.path.join(d, "xdg"), exist_ok=True)
        empty = os.path.join(d, "empty.env")
        open(empty, "a").close()
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": d,
            "XDG_CONFIG_HOME": os.path.join(d, "xdg"),
            "TMPDIR": os.environ.get("TMPDIR", "/tmp"),
            "GOTIFY_CONFIG_FILE": empty,
            "GOTIFY_SERVER_LISTENADDR": "127.0.0.1",
            "GOTIFY_SERVER_PORT": str(self.port),
            "GOTIFY_DATABASE_DIALECT": "sqlite3",
            "GOTIFY_DATABASE_CONNECTION": os.path.join(d, "gotify.db"),
            "GOTIFY_DEFAULTUSER_NAME": ADMIN_USER,
            "GOTIFY_DEFAULTUSER_PASS": self.admin_pass,
            "GOTIFY_PASSSTRENGTH": "4",
            "GOTIFY_UPLOADEDIMAGESDIR": os.path.join(d, "images") + "/",
            "GOTIFY_PLUGINSDIR": os.path.join(d, "plugins"),
            "GOTIFY_REGISTRATION": "false",
            "GOTIFY_LOGLEVEL": "warn",
        }
        return env

    def start(self, timeout=60):
        self.port = free_port()
        logf = open(self.log_path, "ab")
        self.proc = subprocess.Popen([self.binary, "serve"], cwd=self.data_dir, env=self.env(),
                                     stdout=logf, stderr=subprocess.STDOUT,
                                     start_new_session=True)
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError("server exited with %s; see %s" % (self.proc.returncode, self.log_path))
            try:
                with urllib.request.urlopen(self.base + "/health", timeout=2) as r:
                    if r.status == 200:
                        return self
            except (urllib.error.URLError, ConnectionError, OSError):
                pass
            time.sleep(0.2)
        self.stop()
        raise RuntimeError("server did not become healthy within %ss" % timeout)

    def stop(self):
        if self.proc and self.proc.poll() is None:
            try:
                os.killpg(self.proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                self.proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(self.proc.pid, signal.SIGKILL)
                self.proc.wait()
        self.proc = None

    def cleanup(self):
        self.stop()
        if self.own_dir:
            shutil.rmtree(self.data_dir, ignore_errors=True)
