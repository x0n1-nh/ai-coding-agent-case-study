#!/usr/bin/env python3
"""Append one line per compaction hook event to .claude/compaction.log.

Line format: <UTC timestamp> <event name> <session_id>
Standard library only, Python 3.9. Prints nothing and always exits 0.
"""
import datetime
import json
import os
import stat
import sys


def clean(value):
    """Return a single log token; UNKNOWN if the value is missing or unusable."""
    if not isinstance(value, str):
        return "UNKNOWN"
    token = "".join(c for c in value if c.isascii() and c.isprintable() and c != " ")
    return token[:128] or "UNKNOWN"


def main():
    try:
        payload = json.loads(sys.stdin.buffer.read(1000000).decode("utf-8", "replace"))
    except Exception:
        payload = None
    if not isinstance(payload, dict):
        payload = {}
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    line = "{} {} {}\n".format(
        stamp,
        clean(payload.get("hook_event_name")),
        clean(payload.get("session_id")),
    )
    claude_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(claude_dir, "compaction.log")
    # Hooks are not sandboxed: never write through a link or into a special file.
    flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(path, flags, 0o644)
    try:
        info = os.fstat(fd)
        if stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
            os.write(fd, line.encode("ascii"))
    finally:
        os.close(fd)


if __name__ == "__main__":
    try:
        main()
    except BaseException:
        pass
    sys.exit(0)
