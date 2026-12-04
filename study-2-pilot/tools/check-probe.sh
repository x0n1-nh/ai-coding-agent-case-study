#!/bin/bash
# check-probe.sh: run by the owner after the runtime probe (protocol section 7).
# Reads the probe workspace and its Claude Code transcripts; changes nothing in either.
# Prints one line per item (PASS, FAIL or NOT OBSERVED, with the evidence), runs the collector on the
# probe, and ends with TREATMENT OPERATIONAL or TREATMENT NOT OPERATIONAL.
# The whole output is also written to lab/protocol/probe-check-output.txt (freeze.sh puts it in PROBE-RESULT.md).
set -euo pipefail

LAB=/Users/operator/Projects/dhx-lab
WS=/Users/operator/Projects/dhx-probe
PROJ=/Users/operator/.claude/projects/-Users-operator-Projects-dhx-probe
OWNER_LOG=/Users/operator/Projects/dhx-operator/owner-log-dhx-probe.md
OUT="$LAB/protocol/probe-check-output.txt"

for p in "$LAB" "$WS" "$PROJ"; do
  [ -d "$p" ] || { echo "missing: $p" >&2; exit 1; }
  [ ! -L "$p" ] || { echo "refusing symbolic link: $p" >&2; exit 1; }
done

RUN="$(mktemp -d "${TMPDIR:-/tmp}/dhx-probe-check.XXXXXX")"
trap 'rm -rf "$RUN"' EXIT
mkdir -p "$RUN/claude/projects"
ln -s "$WS" "$RUN/workspace"
ln -s "$PROJ" "$RUN/claude/projects/$(basename "$PROJ")"
[ -f "$OWNER_LOG" ] && ln -s "$OWNER_LOG" "$RUN/owner-log.md"
printf '{"workspace_name": "dhx-probe", "workspace_path": "%s"}\n' "$WS" > "$RUN/capture.json"

/usr/bin/python3 -I - "$LAB" "$WS" "$PROJ" "$RUN" <<'PY' 2>&1 | tee "$OUT"
import glob, json, os, re, subprocess, sys
lab, ws, proj, run = sys.argv[1:5]
sys.path.insert(0, os.path.join(lab, "bin"))
import collect  # noqa: E402

def jl(p):
    out = []
    for line in open(p, errors="replace"):
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out

mains = sorted(glob.glob(os.path.join(proj, "*.jsonl")))
subs = sorted(glob.glob(os.path.join(proj, "*", "subagents", "agent-*.jsonl")))
R = {p: jl(p) for p in mains + subs}
allrecs = [r for p in mains + subs for r in R[p]]
mainrecs = [r for p in mains for r in R[p]]
items = []

def item(name, verdict, evidence):
    items.append((name, verdict))
    print("%-13s %s: %s" % (verdict, name, evidence))

print("Probe check: %s; %d main transcript(s), %d subagent transcript(s)" % (ws, len(mains), len(subs)))

# 1. Installed version.
man = json.load(open(os.path.join(ws, ".devharness", "INSTALL-MANIFEST.json")))
vi = subprocess.run(["/usr/bin/python3", os.path.join(lab, "bin", "verify_install.py"), ws,
                     os.path.join(lab, "protocol", "install-logs", "dhx-probe.txt")], capture_output=True, text=True)
vr = json.loads(vi.stdout) if vi.stdout.strip().startswith("{") else {}
c = vr.get("checks", {})
same = c.get("settings_match_shipped_except_placeholder") and c.get("installed_files_match_frozen_export")
item("installed DevHarness version", "PASS" if man.get("version") == "0.3.3-alpha" and same else "FAIL",
     "manifest %s, profile %s; settings equal to the shipped file with the pinned call: %s; installed files equal to the frozen export: %s%s" % (
         man.get("version"), man.get("profile"), c.get("settings_match_shipped_except_placeholder"),
         c.get("installed_files_match_frozen_export"), (" (mismatches: %s)" % vr.get("mismatches")) if vr.get("mismatches") else ""))

# Hook evidence.
def hooks(recs, event, needle):
    return [r["attachment"] for r in recs if r.get("type") == "attachment" and isinstance(r.get("attachment"), dict)
            and r["attachment"].get("hookEvent") == event and re.search(needle, r["attachment"].get("command") or "")]
def summaries(recs, needle):
    return [r for r in recs if r.get("type") == "system" and r.get("subtype") == "stop_hook_summary"
            and any(re.search(needle, h.get("command") or "") for h in r.get("hookInfos") or [])]
ss = hooks(mainrecs, "SessionStart", r'dh\.py"?\s+hook\s+session-start\b(?!-)')
st = hooks(mainrecs, "Stop", r'dh\.py"?\s+hook\s+stop\b(?!-)')
st_sum = summaries(mainrecs, r'dh\.py"?\s+hook\s+stop\b(?!-)')
sub_recs = [r for p in subs for r in R[p]]
sst = hooks(sub_recs, "SubagentStop", r'dh\.py"?\s+hook\s+subagent-stop\b(?!-)') + hooks(mainrecs, "SubagentStop", r'dh\.py"?\s+hook\s+subagent-stop\b(?!-)')
sst_sum = summaries(sub_recs, r'dh\.py"?\s+hook\s+subagent-stop\b(?!-)')
lc = [a for ev in ("SessionStart", "PostCompact") for a in hooks(allrecs, ev, r"log_compaction\.py")]
sandboxed = [r.get("sandboxed") for r in allrecs if r.get("type") == "user" and "sandboxed" in r]

# 2. Project-local settings active.
ev = []
if ss or st or st_sum: ev.append("DevHarness hooks from the project settings ran (%d records)" % (len(ss) + len(st) + len(st_sum)))
if True in sandboxed: ev.append("%d Bash result(s) marked sandboxed (sandbox comes from the project settings)" % sandboxed.count(True))
denies = {}
for r in allrecs:
    pd = r.get("permissionDecision")
    if isinstance(pd, dict) and pd.get("ruleSource") == "projectSettings":
        denies[pd.get("decision")] = denies.get(pd.get("decision"), 0) + 1
if denies: ev.append("permission decisions by project-settings rules: %s" % denies)
item("project-local settings active", "PASS" if ev else "NOT OBSERVED", "; ".join(ev) or "no hook record, no sandboxed result, no project rule decision")

# 3. Hooks.
def hook_line(name, recs, summ):
    if recs or summ:
        codes = sorted({str(a.get("exitCode")) for a in recs})
        item(name, "PASS", "%d hook record(s), exit codes %s; %d stop-hook summaries naming it" % (len(recs), ",".join(codes) or "n/a", len(summ)))
    else:
        item(name, "NOT OBSERVED", "no hook record naming the DevHarness command")
hook_line("session-start hook executed", ss, [])
hook_line("stop hook executed", st, st_sum)
hook_line("subagent-stop hook executed", sst, sst_sum)

# 4. Gates.
uses = {}
for r in allrecs:
    if r.get("type") == "assistant":
        for cc in (r.get("message") or {}).get("content") or []:
            if isinstance(cc, dict) and cc.get("type") == "tool_use":
                uses[cc.get("id")] = cc
results = {}
for r in allrecs:
    if r.get("type") == "user":
        for cc in (r.get("message") or {}).get("content") or []:
            if isinstance(cc, dict) and cc.get("type") == "tool_result":
                body = cc.get("content")
                body = body if isinstance(body, str) else json.dumps(body)
                results[cc.get("tool_use_id")] = (body, cc.get("is_error"), r.get("sandboxed"), r)
refusals = []
for uid, u in uses.items():
    cmd = (u.get("input") or {}).get("command") or ""
    if u.get("name") == "Bash" and re.search(r"dh\.py\s+complete|\bdh complete", cmd) and uid in results:
        if "NOT COMPLETE" in results[uid][0] or "REFUSED" in results[uid][0]:
            refusals.append("dh complete refused: " + (re.findall(r"NOT COMPLETE: [^\n\"]*", results[uid][0]) or ["REFUSED"])[0][:120])
stop_blocks = [a for a in st if "is open and not complete" in json.dumps(a)]
stop_blocks += [s for s in st_sum if "is open and not complete" in json.dumps(s.get("hookAdditionalContext"))]
stop_blocks += [r for r in mainrecs if r.get("type") == "attachment" and isinstance(r.get("attachment"), dict)
                and r["attachment"].get("type") in ("hook_blocking_error", "hook_additional_context")
                and r["attachment"].get("hookEvent") == "Stop"]
state = json.load(open(os.path.join(ws, ".devharness", "state.json")))
works = [w for w in (state.get("history") or []) + [state.get("work")] if w]
complete = [w for w in works if w.get("status") == "complete" and w.get("completed")]
clean = [w for w in complete if all(g.get("ok") and not g.get("overridden") for g in w["completed"]["gates"].values())]
overridden = [w for w in complete if any(g.get("overridden") for g in w["completed"]["gates"].values())]
ev = []
if refusals: ev.append("%d refusal(s) of `dh complete` (%s)" % (len(refusals), refusals[0]))
if stop_blocks: ev.append("%d stop-hook block(s) or context injection(s) on Stop" % len(stop_blocks))
if complete: ev.append("completed work: %s" % "; ".join("%s %s gates %s" % (w.get("id"), w.get("path"), ",".join(
    "%s=%s" % (g, "OVERRIDDEN" if v.get("overridden") else "PASS" if v.get("ok") else "REFUSED") for g, v in w["completed"]["gates"].items())) for w in complete))
open_work = state.get("work")
if open_work and open_work.get("status") != "complete": ev.append("open work %s, path %s, status %s" % (open_work.get("id"), open_work.get("path"), open_work.get("status")))
verdict = "PASS" if (refusals or stop_blocks or (clean and not overridden)) else "NOT OBSERVED"
item("a gate refused a completion, or completion with all gates satisfied", verdict, "; ".join(ev) or "no gate activity found")

# 5. Review receipt.
rec_files = sorted(glob.glob(os.path.join(ws, ".devharness", "receipts", "*.json")))
receipts = []
for f in rec_files:
    try:
        receipts.append(json.load(open(f)))
    except ValueError:
        pass
item("review receipt written by the hook", "PASS" if receipts else "NOT OBSERVED",
     "; ".join("%s kind=%s agent=%s model=%s" % (os.path.basename(f), r.get("kind"), r.get("agent_type"), r.get("model"))
               for f, r in zip(rec_files, receipts)) or "no file in .devharness/receipts")

# 6. Reviewer model.
M = collect.collect(run, "dhx-probe")
launches = M["metrics"].get("subagents", {}).get("details", [])
rev = [L for L in launches if (L.get("subagent_type") or L.get("meta_agent_type")) in ("dh-critical-review", "dh-security-review")]
cfg = json.load(open(os.path.join(ws, ".claude", "dh-config.json"))).get("required_models")
if rev:
    ok = all(L.get("served_models") and all(m.startswith("claude-opus") for m in L["served_models"]) for L in rev)
    item("reviewer model served vs requested", "PASS" if ok else "FAIL", "; ".join(
        "%s: served %s, launch requested %s, resolved %s, configuration asks %s" % (
            L.get("subagent_type"), ",".join(L.get("served_models") or []) or "none", L.get("model_alias_requested"),
            L.get("resolved_model"), "opus (agent file), required_models %s" % cfg) for L in rev))
else:
    item("reviewer model served vs requested", "NOT OBSERVED", "no reviewer launched; configuration asks opus (%s)" % cfg)

# 7. Permission mode.
modes = {}
for r in mainrecs:
    if r.get("type") == "user" and r.get("permissionMode"):
        modes[r["permissionMode"]] = modes.get(r["permissionMode"], 0) + 1
oi = M["metrics"].get("owner_inputs", {})
rej = oi.get("permission_rejections_by_reason", {})
user_dec = oi.get("permission_dialog_decisions", [])
stuck = {k: v for k, v in rej.items() if "unavailable" in k}
verdict = "PASS" if modes and set(modes) == {"auto"} and not stuck else ("FAIL" if modes else "NOT OBSERVED")
item("worked under the selected permission mode", verdict,
     "permissionMode %s; owner permission-dialog decisions %d; rejections by reason %s" % (modes, len(user_dec), rej or "none"))

# 8. Pinned verification command.
settings = json.load(open(os.path.join(ws, ".claude", "settings.json")))
excluded = settings.get("sandbox", {}).get("excludedCommands", [])
pinned = excluded[0] if excluded else None
runs_ = [(uid, results.get(uid)) for uid, u in uses.items() if u.get("name") == "Bash"
         and ((u.get("input") or {}).get("command") or "").strip() == pinned]
near = [(uid, results.get(uid)) for uid, u in uses.items() if u.get("name") == "Bash"
        and "dh.py verify" in ((u.get("input") or {}).get("command") or "") and ((u.get("input") or {}).get("command") or "").strip() != pinned]
def sb(lst):
    return "sandboxed=%s" % [x[1][2] if x[1] else "no result" for x in lst]
kick = os.path.join(ws, "OWNER-KICKOFF.md")
vc = re.findall(r"^verify_command:\s*(.*)$", open(kick).read(), re.M) if os.path.exists(kick) else []
ev = "pinned call in sandbox.excludedCommands: %r; kickoff verify_command: %s; exact pinned call ran %d time(s) %s; other forms of `dh.py verify` %d %s" % (
    pinned, vc or "no OWNER-KICKOFF.md", len(runs_), sb(runs_), len(near), sb(near))
outside = [x for x in runs_ if x[1] and x[1][2] is False]
item("pinned verification command exists, ran, outside the sandbox",
     "PASS" if pinned and runs_ else ("FAIL" if not pinned else "NOT OBSERVED"),
     ev + ("; ran outside the sandbox: yes" if outside else "; ran outside the sandbox: not observed"))

# 9. go build / go test.
gos = []
for uid, u in uses.items():
    cmd = (u.get("input") or {}).get("command") or ""
    if u.get("name") == "Bash" and re.search(r"\bgo (build|test|vet)\b", cmd):
        res = results.get(uid)
        ok = bool(res) and not res[1] and not re.search(r"^(FAIL|--- FAIL)|cannot|permission denied|operation not permitted", res[0], re.I | re.M)
        gos.append((re.search(r"\bgo (build|test|vet)\b", cmd).group(1), ok, res[2] if res else None,
                    (u.get("input") or {}).get("dangerouslyDisableSandbox")))
verify_ok = [x for x in runs_ if x[1] and not x[1][1] and re.search(r"exit code:? 0|PASS|passed", x[1][0])]
summary = {}
for kind, ok, sbx, dis in gos:
    k = "%s %s sandboxed=%s%s" % (kind, "ok" if ok else "failed", sbx, " disableSandbox" if dis else "")
    summary[k] = summary.get(k, 0) + 1
built = any(k == "build" and ok for k, ok, _, _ in gos) or any(k == "test" and ok for k, ok, _, _ in gos)
tested = any(k == "test" and ok for k, ok, _, _ in gos) or bool(verify_ok)
item("go build and go test worked for the session", "PASS" if built and tested else ("FAIL" if gos else "NOT OBSERVED"),
     "%s; pinned verify call succeeded %d time(s)" % (summary or "no go command", len(verify_ok)))

# 10. Compaction.
logp = os.path.join(ws, ".claude", "compaction.log")
lines = open(logp).read().splitlines() if os.path.exists(logp) else []
comp = M["metrics"].get("compactions", {})
item("compaction counted once", "PASS" if comp.get("main") == 1 else "FAIL",
     "collector: %s (must be exactly 1 for the single /compact); .claude/compaction.log: %d line(s) %s; log_compaction hook records %d" % (
         comp, len(lines), [l.split(" ")[1] if " " in l else l for l in lines], len(lc)))

print("\nTelemetry check (section 9): collector output for the probe")
print(json.dumps(M, indent=1, default=str))

verdicts = dict(items)
need = ["project-local settings active", "session-start hook executed", "stop hook executed", "subagent-stop hook executed",
        "go build and go test worked for the session"]
failing = [n for n in need if verdicts.get(n) != "PASS"]
print()
if failing:
    print("TREATMENT NOT OPERATIONAL: " + "; ".join("%s (%s)" % (n, verdicts.get(n)) for n in failing))
else:
    print("TREATMENT OPERATIONAL")
PY
