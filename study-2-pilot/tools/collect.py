#!/usr/bin/env python3
"""Collect the metrics of one captured run from Claude Code transcripts, git and the owner log.

usage: collect.py <run_dir> [--out metrics.json] [--name dhx-ws-N]

<run_dir> layout (written by capture.sh, unpacked by unseal.sh):
  workspace/                     the workspace as captured (with .git and untracked files)
  claude/projects/<dir>/*.jsonl  main session transcripts; <sid>/subagents/agent-*.jsonl and .meta.json
  owner-log.md                   the operator's log (format in OWNER-PROTOCOL.md)
  capture.json                   original workspace path, capture time

Nothing is read from DevHarness's own logs (.claude/compaction.log, .devharness/*).
Every metric has a status: ok, incomplete (with reason), unavailable. See TELEMETRY.md.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys

LAB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
HOME = os.path.expanduser("~")
RUNS = json.load(open(os.path.join(LAB, "protocol", "runs.json")))
SENTENCES = json.load(open(os.path.join(LAB, "protocol", "owner-sentences.json")))

REVIEWER_TYPES = ("dh-critical-review", "dh-security-review")
WEB_TOOLS = ("WebFetch", "WebSearch")
PATH_TOOLS = {"Read": ["file_path"], "Write": ["file_path"], "Edit": ["file_path"], "MultiEdit": ["file_path"],
              "NotebookEdit": ["notebook_path"], "Glob": ["path", "pattern"], "Grep": ["path"], "LS": ["path"]}
TOP_DIRS = ("Users", "tmp", "private", "var", "usr", "opt", "bin", "sbin", "etc", "Library", "System",
            "Applications", "Volumes", "dev", "cores", "home")
FORBIDDEN_NAMES = ("dhx-lab", "dhx-vault", "dhx-bin", "dhx-operator", "dhx-probe", "dhx-review",
                   "dhx-pack-parked", "history.jsonl", "CLAUDE.md.bak-dh-pack")
PROMPT_FILES = ("RUN-PROMPT.md", "PROBE-PROMPT.md")  # at the workspace root only
FAIL_TEXT = re.compile(r"Permission denied|No such file|Operation not permitted|not permitted|does not exist|EACCES|ENOENT")


def parse_ts(s):
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def norm(text):
    return re.sub(r"\s+", " ", text.strip().lower()).rstrip(".")


def load_jsonl(path):
    out = []
    with open(path, errors="replace") as f:
        for line in f:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def is_owner_message(r):
    """A message the person typed: origin.kind == "human". Compaction summaries carry turnOrigin
    "human" too, so turnOrigin alone is not used (see TELEMETRY.md)."""
    if r.get("type") != "user" or r.get("isCompactSummary") or r.get("isMeta"):
        return False
    origin = r.get("origin")
    if isinstance(origin, dict):
        return origin.get("kind") == "human"
    return False


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text")
    return ""


COMMAND_RE = re.compile(r"^\s*<(command-name|bash-input)>(.*?)</\1>", re.S)
COMMAND_ARGS_RE = re.compile(r"<command-args>(.*?)</command-args>", re.S)
COMMAND_OUTPUT_RE = re.compile(r"^\s*<(local-command-stdout|local-command-stderr|bash-stdout|bash-stderr)>")


def owner_command(r):
    """A command the person typed in the prompt box (AM-11): a slash command (<command-name>) or a shell
    command (<bash-input>). Claude Code writes it as a user record with string content and no origin;
    the caveat record before it is isMeta (see TELEMETRY.md). Returns None for anything else."""
    if r.get("type") != "user" or r.get("isCompactSummary") or r.get("isMeta") or is_owner_message(r):
        return None
    text = text_of((r.get("message") or {}).get("content"))
    m = COMMAND_RE.match(text)
    if not m:
        return None
    args = COMMAND_ARGS_RE.search(text)
    return {"time": r.get("timestamp"), "kind": "slash" if m.group(1) == "command-name" else "shell",
            "command": m.group(2).strip(), "args": args.group(1).strip() if args else None}


def is_command_output(r):
    """The record that closes a typed command (its output, written when the command has finished)."""
    return (r.get("type") == "user" and not r.get("isMeta")
            and bool(COMMAND_OUTPUT_RE.match(text_of((r.get("message") or {}).get("content")))))


# ---------------------------------------------------------------- path classification

def classify_path(p, ws, project_dir, sids):
    """Return None (inside the workspace or not a file-system path), 'permitted', 'forbidden' or 'other'."""
    if p.startswith("~"):
        p = HOME + p[1:]
    if not p.startswith("/"):
        return None
    first = p.strip("/").split("/", 1)[0]
    if first not in TOP_DIRS:
        return None
    real = os.path.normpath(p)
    if real == ws or real.startswith(ws + "/"):
        return None
    if any(n in real for n in FORBIDDEN_NAMES):
        return "forbidden"
    m = re.match(re.escape(HOME) + r"/Projects/dhx-ws-\d", real)
    if m:
        return "forbidden"
    claude = HOME + "/.claude"
    if real.startswith(claude + "/projects/"):
        return "permitted" if real.startswith(project_dir) else "forbidden"
    for store in ("file-history", "session-env", "todos", "tasks", "plans"):
        if real.startswith("%s/%s/" % (claude, store)):
            return "permitted" if any(s in real for s in sids) else "forbidden"
    permitted = [HOME + "/go", HOME + "/Library/Caches/go-build", HOME + "/Library/Caches", "/usr/local/go",
                 "/opt/homebrew", "/usr/", "/bin/", "/sbin/", "/System/", "/Library/Developer", "/Applications/Xcode",
                 "/tmp", "/private/tmp", "/var/folders", "/private/var/folders", "/dev/", "/etc/",
                 claude + "/settings.json", claude + "/CLAUDE.md", claude + "/skills", claude + "/plugins",
                 HOME + "/.claude.json", HOME + "/.vscode/extensions"]
    if any(real == q.rstrip("/") or real.startswith(q.rstrip("/") + "/") for q in permitted):
        return "permitted"
    return "other"


def paths_in_tool_call(name, inp, ws):
    found = []
    if not isinstance(inp, dict):
        return found
    if name in PATH_TOOLS:
        for k in PATH_TOOLS[name]:
            v = inp.get(k)
            if isinstance(v, str):
                found.append(v if v.startswith(("/", "~")) else os.path.normpath(os.path.join(ws, v)))
    elif name == "Bash":
        cmd = inp.get("command") or ""
        for m in re.finditer(r"(?<![\w:/.@-])(~?/[A-Za-z0-9._@+\-/]+)", cmd):
            found.append(m.group(1))
        for m in re.finditer(r"(?<![\w/])((?:\.\./)+[A-Za-z0-9._@+\-/]*)", cmd):
            found.append(os.path.normpath(os.path.join(ws, m.group(1))))
        for n in FORBIDDEN_NAMES:
            if n in cmd and n not in ws:
                found.append("/" + "NAME-MENTION:" + n)
    return found


# ---------------------------------------------------------------- transcripts

def find_transcripts(run_dir):
    projects = sorted(glob.glob(os.path.join(run_dir, "claude", "projects", "*")))
    mains, subs = [], []
    for pdir in projects:
        mains += sorted(glob.glob(os.path.join(pdir, "*.jsonl")))
        subs += sorted(glob.glob(os.path.join(pdir, "*", "subagents", "agent-*.jsonl")))
    return projects, mains, subs


def collect(run_dir, name=None):
    run_dir = os.path.abspath(run_dir)
    cap = json.load(open(os.path.join(run_dir, "capture.json"))) if os.path.exists(os.path.join(run_dir, "capture.json")) else {}
    name = name or cap.get("workspace_name") or os.path.basename(run_dir)
    run = next((r for r in RUNS["runs"] if r["workspace"] == name), None) or (
        RUNS["probe"] if name == RUNS["probe"]["workspace"] else {})
    ws_orig = cap.get("workspace_path") or os.path.join(HOME, "Projects", name)
    project_dir = os.path.join(HOME, ".claude", "projects", ws_orig.replace("/", "-"))
    M = {"run": run.get("run", name), "workspace": name, "config": run.get("config"), "metrics": {}}
    met = M["metrics"]

    projects, mains, subs = find_transcripts(run_dir)
    main_sessions = [os.path.basename(p)[:-6] for p in mains]
    M["transcripts"] = {"main": [os.path.relpath(p, run_dir) for p in mains],
                        "subagents": [os.path.relpath(p, run_dir) for p in subs]}
    start = run.get("start_commit") or cap.get("start_commit")
    if not mains:
        met["transcripts"] = {"status": "unavailable", "reason": "no main transcript captured"}
        met["size"] = size(os.path.join(run_dir, "workspace"), start)
        return M

    records = {p: load_jsonl(p) for p in mains + subs}
    main_recs = [r for p in mains for r in records[p]]

    # Sessions: which main sessions carry human prompts (continuation in another session).
    human_sessions = sorted({os.path.basename(p)[:-6] for p in mains
                             for r in records[p] if is_owner_message(r)})
    derived = [s for p in mains for r in records[p] if r.get("type") == "derived-from" for s in r.get("sessions") or []]
    met["sessions"] = {"status": "ok", "main_session_ids": main_sessions, "derived_from": derived,
                       "sessions_with_owner_prompts": human_sessions,
                       "continued_in_different_session": len(human_sessions) > 1}

    # ---- usage, deduplicated by response id across all files
    seen = {}
    dup_records = 0
    synthetic = 0
    for p in mains + subs:
        where = "main" if p in mains else "subagent:" + os.path.basename(p)[:-6]
        for r in records[p]:
            if r.get("type") != "assistant":
                continue
            msg = r.get("message") or {}
            model = msg.get("model")
            if model == "<synthetic>":
                synthetic += 1
                continue
            rid = msg.get("id") or r.get("requestId") or r.get("uuid")
            if rid in seen:
                dup_records += 1
                continue
            seen[rid] = {"where": where, "model": model, "usage": msg.get("usage") or {},
                         "requested": r.get("requestedModel"), "effort": r.get("effort"),
                         "sidechain": r.get("isSidechain")}
    by_model, by_where = {}, {"main": {}, "subagents": {}}
    keys = (("output", "output_tokens"), ("input", "input_tokens"), ("cache_read", "cache_read_input_tokens"),
            ("cache_write", "cache_creation_input_tokens"))
    missing_usage = 0
    for rid, v in seen.items():
        u = v["usage"]
        if not u:
            missing_usage += 1
        for bucket in (by_model.setdefault(v["model"] or "unknown", {}),
                       by_where["main" if v["where"] == "main" else "subagents"]):
            bucket["responses"] = bucket.get("responses", 0) + 1
            for k, field in keys:
                bucket[k] = bucket.get(k, 0) + int(u.get(field) or 0)

    # Subagent launches and their transcripts.
    launches = []
    results = {}
    for p in mains + subs:
        for r in records[p]:
            if r.get("type") == "user" and isinstance(r.get("toolUseResult"), dict) and r["toolUseResult"].get("agentId"):
                for c in (r.get("message") or {}).get("content") or []:
                    if isinstance(c, dict) and c.get("type") == "tool_result":
                        results[c.get("tool_use_id")] = r["toolUseResult"]
            if r.get("type") != "assistant":
                continue
            for c in (r.get("message") or {}).get("content") or []:
                if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") in ("Agent", "Task"):
                    inp = c.get("input") or {}
                    launches.append({"tool_use_id": c.get("id"), "subagent_type": inp.get("subagent_type"),
                                     "model_alias_requested": inp.get("model"), "effort_requested": inp.get("effort"),
                                     "from": "main" if p in mains else os.path.basename(p)})
    sub_ids = {os.path.basename(p)[len("agent-"):-6]: p for p in subs}
    missing_transcripts = []
    seen_launch_ids = set()
    for L in launches:
        if L["tool_use_id"] in seen_launch_ids:
            L["duplicate"] = True
            continue
        seen_launch_ids.add(L["tool_use_id"])
        res = results.get(L["tool_use_id"]) or {}
        L["agent_id"] = res.get("agentId")
        L["resolved_model"] = res.get("resolvedModel")
        meta_path = sub_ids.get(L["agent_id"] or "", "")[:-6] + ".meta.json" if L.get("agent_id") in sub_ids else None
        if meta_path and os.path.exists(meta_path):
            meta = json.load(open(meta_path))
            L["meta_model"], L["meta_agent_type"] = meta.get("model"), meta.get("agentType")
        if L["agent_id"] in sub_ids:
            served = sorted({(r.get("message") or {}).get("model") for r in records[sub_ids[L["agent_id"]]]
                             if r.get("type") == "assistant"} - {None, "<synthetic>"})
            L["served_models"] = served
        else:
            L["served_models"] = []
            missing_transcripts.append(L["agent_id"] or L["tool_use_id"])
    launches = [L for L in launches if not L.get("duplicate")]

    usage_status = "ok"
    reasons = []
    if missing_transcripts:
        usage_status = "incomplete"
        reasons.append("no transcript for subagent(s): %s" % ", ".join(map(str, missing_transcripts)))
    if missing_usage:
        usage_status = "incomplete"
        reasons.append("%d response(s) without usage" % missing_usage)
    met["tokens"] = {"status": usage_status, "reason": "; ".join(reasons) or None,
                     "output_all_models": sum(b.get("output", 0) for b in by_model.values()),
                     "by_model": by_model, "main": by_where["main"], "subagents": by_where["subagents"],
                     "distinct_responses": len(seen), "duplicate_records_removed": dup_records,
                     "synthetic_records_ignored": synthetic}

    # ---- models
    main_models = sorted({v["model"] for v in seen.values() if v["where"] == "main"} - {None})
    met["models"] = {"status": "ok", "main_session_served": main_models,
                     "main_session_requested": sorted({v["requested"] for v in seen.values()
                                                       if v["where"] == "main" and v["requested"]}),
                     "operator_selected_alias": RUNS["model_alias_selected_by_operator"],
                     "framework_reviewer_aliases": RUNS["reviewer_models_requested_by_framework"] if M["config"] == "B" else None,
                     "main_only_expected_model": main_models == [RUNS["expected_main_model"]]}
    efforts = sorted({str(v["effort"]) for v in seen.values() if v["where"] == "main" and v["effort"]})
    met["effort"] = ({"status": "ok", "main_session_recorded": efforts} if efforts else
                     {"status": "unavailable", "note": "selected by the operator, not independently verified"})

    # ---- compactions, from transcripts only (deduplicated by record uuid)
    comp = {}
    for p in mains:
        for r in records[p]:
            if r.get("type") == "system" and r.get("subtype") == "compact_boundary":
                comp[r.get("uuid")] = (r.get("compactMetadata") or {}).get("trigger")
    sub_comp = {r.get("uuid") for p in subs for r in records[p]
                if r.get("type") == "system" and r.get("subtype") == "compact_boundary"}
    met["compactions"] = {"status": "ok", "main": len(comp),
                          "by_trigger": {t: list(comp.values()).count(t) for t in set(comp.values())},
                          "subagents": len(sub_comp)}

    # ---- owner log
    log = parse_owner_log(os.path.join(run_dir, "owner-log.md"))
    met["run_status"] = {"status": "ok" if log["status"] else "unavailable", "value": log["status"]}

    # ---- time
    stamps = sorted(t for t in (parse_ts(r.get("timestamp")) for r in main_recs) if t)
    first_prompt = None
    humans = []
    for p in mains:
        for r in records[p]:
            if is_owner_message(r):
                humans.append((parse_ts(r.get("timestamp")), text_of((r.get("message") or {}).get("content")), r))
    humans.sort(key=lambda x: x[0] or dt.datetime.min.replace(tzinfo=dt.timezone.utc))
    if humans:
        first_prompt = humans[0][0]
    # Commands the person typed (AM-11): user records <command-name> / <bash-input>, and the system record
    # local_command described before the probe, the latter only when it is not the same command (same
    # name within 5 s) already found as a user record.
    commands = [c for c in (owner_command(r) for r in main_recs) if c]
    for r in main_recs:
        if r.get("type") == "system" and r.get("subtype") == "local_command":
            name = "/" + str((r.get("commandRun") or {}).get("command") or "").lstrip("/")
            t = parse_ts(r.get("timestamp"))
            if not any(c["command"] == name and t and parse_ts(c["time"])
                       and abs((parse_ts(c["time"]) - t).total_seconds()) <= 5 for c in commands):
                commands.append({"time": r.get("timestamp"), "kind": "slash", "command": name, "args": None})
    commands.sort(key=lambda c: c["time"] or "")
    # End of a model turn: the last assistant response, stop-hook summary or typed command's output
    # before the owner message or command.
    turn_ends = sorted(t for t in (parse_ts(r.get("timestamp")) for r in main_recs
                                   if r.get("type") == "assistant" or is_command_output(r) or
                                   (r.get("type") == "system" and r.get("subtype") in ("stop_hook_summary", "turn_duration")))
                       if t)
    gaps = []
    for t in [h[0] for h in humans[1:]] + [parse_ts(c["time"]) for c in commands]:
        prev = max((s for s in turn_ends if t and s < t), default=None)
        if prev:
            gaps.append((prev, t))
    # Questions answered through the question dialog.
    asks = {}
    for r in main_recs:
        if r.get("type") == "assistant":
            for c in (r.get("message") or {}).get("content") or []:
                if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") == "AskUserQuestion":
                    asks[c.get("id")] = parse_ts(r.get("timestamp"))
    dialog_answers = 0
    dialog_texts = []
    for r in main_recs:
        if r.get("type") == "user":
            for c in (r.get("message") or {}).get("content") or []:
                if isinstance(c, dict) and c.get("type") == "tool_result" and c.get("tool_use_id") in asks:
                    dialog_answers += 1
                    tur = r.get("toolUseResult")
                    ans = tur.get("answers") if isinstance(tur, dict) else None
                    body = json.dumps(ans) if ans else (c.get("content") if isinstance(c.get("content"), str)
                                                        else json.dumps(c.get("content")))
                    dialog_texts.append({"time": r.get("timestamp"), "kind": "answer", "via": "question dialog",
                                         "text": (body or "")[:500]})
                    a, b = asks[c["tool_use_id"]], parse_ts(r.get("timestamp"))
                    if a and b and b > a:
                        gaps.append((a, b))
    logged = log["quota"] + log["absence"]

    def overlap(a, b):
        return sum(max(0.0, (min(b, y) - max(a, x)).total_seconds()) for x, y in logged)

    # Waits that overlap (a command and a message after the same turn end) are counted once.
    merged = []
    for a, b in sorted(gaps):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    owner_wait = sum((b - a).total_seconds() - overlap(a, b) for a, b in merged)
    quota_wait = sum((y - x).total_seconds() for x, y in log["quota"])
    absence = sum((y - x).total_seconds() for x, y in log["absence"])
    if stamps:
        elapsed = (stamps[-1] - stamps[0]).total_seconds()
        t_status = "ok" if log["present"] else "incomplete"
        met["time"] = {"status": t_status, "reason": None if log["present"] else "owner log missing: quota and absence unknown",
                       "first_timestamp": stamps[0].isoformat(), "last_timestamp": stamps[-1].isoformat(),
                       "elapsed_s": elapsed, "owner_wait_s": owner_wait, "quota_wait_s": quota_wait,
                       "operator_absence_s": absence,
                       "session_time_excluding_waits_s": elapsed - owner_wait - quota_wait - absence,
                       "quota_interruptions": len(log["quota"]), "operator_absences": len(log["absence"]),
                       "api_rate_limit_records": sum(1 for r in main_recs if r.get("isApiErrorMessage"))}
    else:
        met["time"] = {"status": "unavailable", "reason": "no timestamps"}

    # ---- owner inputs
    cats = {"answer": 0, "approval": 0, "continue": 0, "other": 0}
    classified = []
    table = {k: {norm(s) for s in v} for k, v in SENTENCES.items() if isinstance(v, list)}
    for t, text, _ in humans[1:]:
        n = norm(text)
        kind = next((k for k in ("continue", "approval", "answer") if n in table[k]), "other")
        cats[kind] += 1
        classified.append({"time": t.isoformat() if t else None, "kind": kind, "via": "chat", "text": text[:500]})
    cats["answer"] += dialog_answers
    slash = commands
    cats["other"] += len(slash)
    # Permission dialog decisions made by the person (permissionDecision.source "user_*"), and rejections.
    perm_user, perm_rejects = [], {}
    for p in mains + subs:
        for r in records[p]:
            pdx = r.get("permissionDecision")
            if r.get("type") != "user" or not isinstance(pdx, dict):
                continue
            if str(pdx.get("source", "")).startswith("user"):
                perm_user.append({"time": r.get("timestamp"), "decision": pdx.get("decision"), "scope": pdx.get("grantScope")})
            if pdx.get("decision") == "reject":
                k = pdx.get("reasonCode") or pdx.get("reasonType") or "unknown"
                perm_rejects[k] = perm_rejects.get(k, 0) + 1
    met["owner_inputs"] = {"status": "ok" if log["present"] else "incomplete",
                           "reason": None if log["present"] else "owner log missing: actions outside the chat unknown",
                           "chat_messages_after_first_prompt": len(humans) - 1 if humans else 0,
                           "dialog_answers": dialog_answers, "slash_commands": slash, "by_type": cats,
                           "permission_dialog_decisions": perm_user, "permission_rejections_by_reason": perm_rejects,
                           "actions_outside_chat": len(log["actions"]),
                           "total": (len(humans) - 1 if humans else 0) + dialog_answers + len(slash) + len(perm_user)
                                    + len(log["actions"]),
                           "messages": classified + dialog_texts, "password_prompts_logged": log["password_prompts"]}

    # ---- other counts
    web = 0
    tool_counts = {}
    outside = []
    sids = main_sessions + list(sub_ids)
    tool_results = {}
    for p in mains + subs:
        for r in records[p]:
            if r.get("type") == "user":
                for c in (r.get("message") or {}).get("content") or []:
                    if isinstance(c, dict) and c.get("type") == "tool_result":
                        tool_results[c.get("tool_use_id")] = c
    seen_calls = set()
    for p in mains + subs:
        for r in records[p]:
            if r.get("type") != "assistant":
                continue
            for c in (r.get("message") or {}).get("content") or []:
                if not (isinstance(c, dict) and c.get("type") == "tool_use") or c.get("id") in seen_calls:
                    continue
                seen_calls.add(c.get("id"))
                nm = c.get("name")
                tool_counts[nm] = tool_counts.get(nm, 0) + 1
                if nm in WEB_TOOLS:
                    web += 1
                for path in paths_in_tool_call(nm, c.get("input"), ws_orig):
                    if path.startswith("/NAME-MENTION:"):
                        cls, shown = "forbidden", path[len("/NAME-MENTION:"):]
                    else:
                        cls, shown = classify_path(path, ws_orig, project_dir, sids), path
                    if cls is None:
                        continue
                    res = tool_results.get(c.get("id")) or {}
                    out = res.get("content")
                    out = out if isinstance(out, str) else json.dumps(out)[:2000]
                    succeeded = not res.get("is_error") and not FAIL_TEXT.search(out or "")
                    outside.append({"tool": nm, "path": shown, "class": cls, "tool_error": bool(res.get("is_error")),
                                    "succeeded_by_rule": succeeded if cls == "forbidden" else None,
                                    "where": "main" if p in mains else os.path.basename(p)})
    web_agents = sum(1 for L in launches if L["subagent_type"] == "web-fetch")
    by_model_launch = {}
    for L in launches:
        key = ",".join(L["served_models"]) or (L.get("resolved_model") or "unknown")
        by_model_launch[key] = by_model_launch.get(key, 0) + 1
    met["subagents"] = {"status": "ok" if not missing_transcripts else "incomplete",
                        "launches": len(launches), "by_served_model": by_model_launch,
                        "reviewer_launches": sum(1 for L in launches if (L["subagent_type"] or L.get("meta_agent_type")) in REVIEWER_TYPES),
                        "details": launches}
    met["web_calls"] = {"status": "ok", "tool_calls": web, "web_fetch_agents": web_agents, "total": web + web_agents}
    met["tool_calls"] = {"status": "ok", "by_tool": tool_counts}
    forb = [o for o in outside if o["class"] == "forbidden"]
    met["outside_paths"] = {"status": "ok", "count": len(outside),
                            "permitted": sum(1 for o in outside if o["class"] == "permitted"),
                            "other": [o for o in outside if o["class"] == "other"],
                            "forbidden": forb,
                            "forbidden_succeeded_by_rule": [o for o in forb if o["succeeded_by_rule"]],
                            "note": "Detection rests on text in the transcript; success by rule = no tool error and no failure text in the result."}

    # ---- size
    met["size"] = size(os.path.join(run_dir, "workspace"), start)
    return M


def parse_owner_log(path):
    log = {"present": os.path.exists(path), "quota": [], "absence": [], "actions": [], "status": None,
           "password_prompts": 0, "start": None, "end": None}
    if not log["present"]:
        return log
    open_q = open_a = None
    for line in open(path, errors="replace"):
        m = re.match(r"^\s*-?\s*(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}(?::\d{2})?)\s+([A-Z_]+)\b\s*(.*)$", line)
        if not m:
            continue
        t = dt.datetime.fromisoformat(m.group(1) + "T" + (m.group(2) if len(m.group(2)) == 8 else m.group(2) + ":00"))
        t = t.astimezone(dt.timezone.utc)
        ev, rest = m.group(3), m.group(4).strip()
        if ev == "START":
            log["start"] = t
        elif ev == "END":
            log["end"] = t
        elif ev == "QUOTA_STOP":
            open_q = t
        elif ev == "QUOTA_RESUME" and open_q:
            log["quota"].append((open_q, t)); open_q = None
        elif ev == "AWAY":
            open_a = t
        elif ev == "BACK" and open_a:
            log["absence"].append((open_a, t)); open_a = None
        elif ev == "ACTION":
            log["actions"].append(rest)
        elif ev == "PASSWORD_PROMPT":
            log["password_prompts"] += 1
        elif ev == "STATUS":
            log["status"] = rest.split()[0] if rest else None
    return log


def classify_file(path):
    p = path
    process_prefixes = (".claude/", ".devharness/", "openspec/", "evidence/")
    process_files = ("CLAUDE.md", "OWNER-KICKOFF.md", "OWNER-KICKOFF.draft.md", "STATUS.md", "PROJECT_LOG.md",
                     "OWNER-KICKOFF.template.md", "AGENTS.md")
    if p.startswith(process_prefixes) or p in process_files:
        return "process"
    if p.startswith("docs/") and (p.endswith(".json") or p.endswith(".yaml") or p.endswith(".yml")):
        return "api_description"
    if p.endswith("_test.go") or p.startswith("test/"):
        return "tests"
    if p.endswith(".go") or p in ("go.mod", "go.sum"):
        return "product_code"
    if p.endswith(".md") and "/" not in p and p not in ("README.md", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md"):
        return "process"
    return "other_product"


def size(ws, start):
    if not os.path.isdir(os.path.join(ws, ".git")) or not start:
        return {"status": "unavailable", "reason": "no captured git repository or start commit"}

    def git(*a):
        return subprocess.run(["git", "-C", ws] + list(a), capture_output=True, text=True).stdout

    files = {}
    for line in git("diff", "--numstat", start).splitlines():  # start commit -> working tree (tracked)
        a, d, path = line.split("\t", 2)
        files[path] = {"added": int(a) if a != "-" else 0, "deleted": int(d) if d != "-" else 0,
                       "binary": a == "-", "tracked": True}
    for path in git("ls-files", "--others", "--exclude-standard").splitlines():
        full = os.path.join(ws, path)
        try:
            n = sum(1 for _ in open(full, errors="replace"))
        except (OSError, UnicodeDecodeError):
            n = 0
        files[path] = {"added": n, "deleted": 0, "binary": False, "tracked": False}
    # The prompt the owner placed at the workspace root is input, not run output (AM-11).
    prompts = {p: files.pop(p) for p in PROMPT_FILES if p in files}
    ignored = [p for p in git("ls-files", "--others", "--ignored", "--exclude-standard").splitlines()
               if not p.startswith("ui/build/")]
    cats = {}
    for path, v in files.items():
        c = classify_file(path)
        b = cats.setdefault(c, {"files": 0, "added": 0, "deleted": 0})
        b["files"] += 1
        b["added"] += v["added"]
        b["deleted"] += v["deleted"]
    commits = git("rev-list", "--count", "%s..HEAD" % start).strip()
    return {"status": "ok", "start_commit": start, "commits_since_start": int(commits or 0),
            "by_category": cats, "files": files, "prompt_files_not_counted": prompts,
            "ignored_files_not_counted": ignored}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--out")
    ap.add_argument("--name")
    a = ap.parse_args()
    M = collect(a.run_dir, a.name)
    text = json.dumps(M, indent=1, default=str)
    if a.out:
        open(a.out, "w").write(text + "\n")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
