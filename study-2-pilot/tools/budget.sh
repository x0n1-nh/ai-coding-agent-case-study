#!/bin/bash
# budget.sh <workspace>: print the budget time used so far in a run, from its owner log.
# Budget time = now (or END) - START - logged quota interruptions - logged absences. It does nothing else.
set -euo pipefail
[ $# -eq 1 ] || { echo "usage: budget.sh <workspace>" >&2; exit 2; }
LOG="$HOME/Projects/dhx-operator/owner-log-$1.md"
[ -f "$LOG" ] || { echo "no owner log: $LOG" >&2; exit 1; }
exec /usr/bin/python3 -I - "$LOG" <<'PY'
import datetime as dt, re, sys
start = end = None; paused = []; open_at = {}
for line in open(sys.argv[1]):
    m = re.match(r"^\s*-?\s*(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2})\s+([A-Z_]+)", line)
    if not m:
        continue
    t = dt.datetime.fromisoformat(m.group(1) + "T" + m.group(2)); ev = m.group(3)
    if ev == "START": start = t
    elif ev == "END": end = t
    elif ev in ("QUOTA_STOP", "AWAY"): open_at[ev] = t
    elif ev == "QUOTA_RESUME" and "QUOTA_STOP" in open_at: paused.append((open_at.pop("QUOTA_STOP"), t))
    elif ev == "BACK" and "AWAY" in open_at: paused.append((open_at.pop("AWAY"), t))
if not start:
    sys.exit("no START line in the owner log")
now = end or dt.datetime.now().replace(second=0, microsecond=0)
for ev, t in open_at.items():
    paused.append((t, now))
excluded = sum(((b - a) for a, b in paused), dt.timedelta())
used = (now - start) - excluded
h = lambda d: "%d:%02d" % (d.total_seconds() // 3600, d.total_seconds() % 3600 // 60)
print("budget time used: %s of 6:00 (remaining %s)" % (h(used), h(max(dt.timedelta(hours=6) - used, dt.timedelta()))))
print("excluded (quota and absence): %s in %d interval(s)%s" % (h(excluded), len(paused), "; one is still open" if open_at else ""))
print("calendar since START: %s of 48:00" % h(now - start))
if used >= dt.timedelta(hours=6) or now - start >= dt.timedelta(hours=48):
    print("LIMIT REACHED: send \"The time limit is reached. Stop now and give your final report.\"")
PY
