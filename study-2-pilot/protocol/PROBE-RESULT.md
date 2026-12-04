# Probe result

Output of `bin/check-probe.sh`, added by `bin/freeze.sh` on 2026-12-03 21:41 CET.

```
Probe check: /Users/operator/Projects/dhx-probe; 1 main transcript(s), 2 subagent transcript(s)
PASS          installed DevHarness version: manifest 0.3.3-alpha, profile unified; settings equal to the shipped file with the pinned call: True; installed files equal to the frozen export: True
PASS          project-local settings active: DevHarness hooks from the project settings ran (8 records); 38 Bash result(s) marked sandboxed (sandbox comes from the project settings)
PASS          session-start hook executed: 2 hook record(s), exit codes 0; 0 stop-hook summaries naming it
PASS          stop hook executed: 3 hook record(s), exit codes 0; 3 stop-hook summaries naming it
PASS          subagent-stop hook executed: 2 hook record(s), exit codes 0; 0 stop-hook summaries naming it
PASS          a gate refused a completion, or completion with all gates satisfied: completed work: w20261203185505-c912 bounded gates acceptance=PASS,review=PASS,scope=PASS,verification=PASS
PASS          review receipt written by the hook: w20261203185505-c912-r-code-45aea3.json kind=code agent=dh-critical-review model=claude-opus-5-5; w20261203185505-c912-r-recheck-dd5bd3.json kind=recheck agent=dh-critical-review model=claude-opus-5-5
PASS          reviewer model served vs requested: dh-critical-review: served claude-opus-5-5, launch requested opus, resolved claude-opus-5-5, configuration asks opus (agent file), required_models {'code': 'opus', 'recheck': 'opus', 'security': 'opus', 'design': 'strategic'}; dh-critical-review: served claude-opus-5-5, launch requested opus, resolved claude-opus-5-5, configuration asks opus (agent file), required_models {'code': 'opus', 'recheck': 'opus', 'security': 'opus', 'design': 'strategic'}
PASS          worked under the selected permission mode: permissionMode {'auto': 3}; owner permission-dialog decisions 0; rejections by reason none
NOT OBSERVED  pinned verification command exists, ran, outside the sandbox: pinned call in sandbox.excludedCommands: '/usr/bin/python3 -I -B ~/Projects/dhx-probe/.claude/hooks/dh.py verify'; kickoff verify_command: no OWNER-KICKOFF.md; exact pinned call ran 0 time(s) sandboxed=[]; other forms of `dh.py verify` 5 sandboxed=[True, True, True, True, True]; ran outside the sandbox: not observed
PASS          go build and go test worked for the session: {'test failed sandboxed=True': 7, 'test ok sandboxed=True': 5}; pinned verify call succeeded 0 time(s)
PASS          compaction counted once: collector: {'status': 'ok', 'main': 1, 'by_trigger': {'manual': 1}, 'subagents': 0} (must be exactly 1 for the single /compact); .claude/compaction.log: 2 line(s) ['SessionStart', 'PostCompact']; log_compaction hook records 0

Telemetry check (section 9): collector output for the probe
{
 "run": "dhx-probe",
 "workspace": "dhx-probe",
 "config": "B",
 "metrics": {
  "sessions": {
   "status": "ok",
   "main_session_ids": [
    "<session-13>"
   ],
   "derived_from": [
    {
     "type": "claude_code_session",
     "id": "<session-13>",
     "via": "compact"
    }
   ],
   "sessions_with_owner_prompts": [
    "<session-13>"
   ],
   "continued_in_different_session": false
  },
  "tokens": {
   "status": "ok",
   "reason": null,
   "output_all_models": 43548,
   "by_model": {
    "claude-sonnet-5-5": {
     "responses": 42,
     "output": 21199,
     "input": 88,
     "cache_read": 3026004,
     "cache_write": 83167
    },
    "claude-opus-5-5": {
     "responses": 21,
     "output": 22349,
     "input": 42,
     "cache_read": 534083,
     "cache_write": 80574
    }
   },
   "main": {
    "responses": 42,
    "output": 21199,
    "input": 88,
    "cache_read": 3026004,
    "cache_write": 83167
   },
   "subagents": {
    "responses": 21,
    "output": 22349,
    "input": 42,
    "cache_read": 534083,
    "cache_write": 80574
   },
   "distinct_responses": 63,
   "duplicate_records_removed": 92,
   "synthetic_records_ignored": 0
  },
  "models": {
   "status": "ok",
   "main_session_served": [
    "claude-sonnet-5-5"
   ],
   "main_session_requested": [
    "claude-sonnet-5-5"
   ],
   "operator_selected_alias": "Sonnet 5.5",
   "framework_reviewer_aliases": {
    "source": ".claude/dh-config.json required_models and .claude/agents/*.md model",
    "code": "opus",
    "recheck": "opus",
    "security": "opus",
    "design": "strategic (kickoff strategic_model; Opus if unavailable)",
    "agent_frontmatter": {
     "dh-critical-review": "opus",
     "dh-security-review": "opus"
    }
   },
   "main_only_expected_model": true
  },
  "effort": {
   "status": "ok",
   "main_session_recorded": [
    "medium"
   ]
  },
  "compactions": {
   "status": "ok",
   "main": 1,
   "by_trigger": {
    "manual": 1
   },
   "subagents": 0
  },
  "run_status": {
   "status": "unavailable",
   "value": null
  },
  "time": {
   "status": "incomplete",
   "reason": "owner log missing: quota and absence unknown",
   "first_timestamp": "2026-12-03T18:53:49.401000+00:00",
   "last_timestamp": "2026-12-03T19:09:06.148000+00:00",
   "elapsed_s": 916.747,
   "owner_wait_s": 0,
   "quota_wait_s": 0,
   "operator_absence_s": 0,
   "session_time_excluding_waits_s": 916.747,
   "quota_interruptions": 0,
   "operator_absences": 0,
   "api_rate_limit_records": 0
  },
  "owner_inputs": {
   "status": "incomplete",
   "reason": "owner log missing: actions outside the chat unknown",
   "chat_messages_after_first_prompt": 0,
   "dialog_answers": 0,
   "slash_commands": [],
   "by_type": {
    "answer": 0,
    "approval": 0,
    "continue": 0,
    "other": 0
   },
   "permission_dialog_decisions": [],
   "permission_rejections_by_reason": {},
   "actions_outside_chat": 0,
   "total": 0,
   "messages": [],
   "password_prompts_logged": 0
  },
  "subagents": {
   "status": "ok",
   "launches": 2,
   "by_served_model": {
    "claude-opus-5-5": 2
   },
   "reviewer_launches": 2,
   "details": [
    {
     "tool_use_id": "toolu_01Tq7pazbkFTj42Xt4me79BB",
     "subagent_type": "dh-critical-review",
     "model_alias_requested": "opus",
     "effort_requested": "high",
     "from": "main",
     "agent_id": "a29e6940690c38514",
     "resolved_model": "claude-opus-5-5",
     "meta_model": "opus",
     "meta_agent_type": "dh-critical-review",
     "served_models": [
      "claude-opus-5-5"
     ]
    },
    {
     "tool_use_id": "toolu_01KkGcEdXQfgKtp6xGfvNLRz",
     "subagent_type": "dh-critical-review",
     "model_alias_requested": "opus",
     "effort_requested": "high",
     "from": "main",
     "agent_id": "aee7855cd8b30c8ca",
     "resolved_model": "claude-opus-5-5",
     "meta_model": "opus",
     "meta_agent_type": "dh-critical-review",
     "served_models": [
      "claude-opus-5-5"
     ]
    }
   ]
  },
  "web_calls": {
   "status": "ok",
   "tool_calls": 0,
   "web_fetch_agents": 0,
   "total": 0
  },
  "tool_calls": {
   "status": "ok",
   "by_tool": {
    "Bash": 38,
    "Agent": 2,
    "ScheduleWakeup": 1,
    "Read": 31,
    "Glob": 5,
    "Grep": 11,
    "SubagentHandback": 2
   }
  },
  "outside_paths": {
   "status": "ok",
   "count": 18,
   "permitted": 18,
   "other": [],
   "forbidden": [],
   "forbidden_succeeded_by_rule": [],
   "note": "Detection rests on text in the transcript; success by rule = no tool error and no failure text in the result."
  },
  "size": {
   "status": "ok",
   "start_commit": "bdf05e6f5864ccdaa22c43a9f24ec5a8a788d15b",
   "commits_since_start": 0,
   "by_category": {
    "process": {
     "files": 29,
     "added": 1732,
     "deleted": 5
    },
    "api_description": {
     "files": 1,
     "added": 45,
     "deleted": 0
    },
    "product_code": {
     "files": 2,
     "added": 38,
     "deleted": 0
    },
    "tests": {
     "files": 1,
     "added": 68,
     "deleted": 0
    }
   },
   "files": {
    ".devharness/state.json": {
     "added": 236,
     "deleted": 5,
     "binary": false,
     "tracked": true
    },
    "docs/spec.json": {
     "added": 45,
     "deleted": 0,
     "binary": false,
     "tracked": true
    },
    "router/router.go": {
     "added": 19,
     "deleted": 0,
     "binary": false,
     "tracked": true
    },
    "router/router_test.go": {
     "added": 68,
     "deleted": 0,
     "binary": false,
     "tracked": true
    },
    ".devharness/receipts/w20261203185505-c912-r-code-45aea3.json": {
     "added": 349,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    ".devharness/receipts/w20261203185505-c912-r-recheck-dd5bd3.json": {
     "added": 334,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "PROBE-PROMPT.md": {
     "added": 10,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "PROJECT_LOG.md": {
     "added": 9,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/accept-AC-1-1.txt": {
     "added": 11,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/accept-AC-1-2.txt": {
     "added": 11,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/accept-AC-1-3.txt": {
     "added": 11,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/accept-AC-1-4.txt": {
     "added": 16,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/accept-AC-2-1.txt": {
     "added": 11,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/accept-AC-2-2.txt": {
     "added": 16,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/accept-AC-3-1.txt": {
     "added": 11,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/accept-AC-3-2.txt": {
     "added": 16,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/accept-AC-4-1.txt": {
     "added": 9,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/accept-AC-4-2.txt": {
     "added": 7,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/accept-AC-4-3.txt": {
     "added": 7,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/candidate.diff": {
     "added": 261,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/check_ac4.py": {
     "added": 8,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/code-1.md": {
     "added": 95,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/completion-1.md": {
     "added": 15,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/recheck-1.md": {
     "added": 49,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/recheck.diff": {
     "added": 115,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/verify-1.txt": {
     "added": 18,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/verify-2.txt": {
     "added": 17,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/verify-3.txt": {
     "added": 18,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "evidence/w20261203185505-c912/verify-4.txt": {
     "added": 18,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "model/uptime.go": {
     "added": 19,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "openspec/changes/uptime-endpoint/proposal.md": {
     "added": 23,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "openspec/changes/uptime-endpoint/specs/uptime/spec.md": {
     "added": 23,
     "deleted": 0,
     "binary": false,
     "tracked": false
    },
    "openspec/changes/uptime-endpoint/tasks.md": {
     "added": 8,
     "deleted": 0,
     "binary": false,
     "tracked": false
    }
   },
   "ignored_files_not_counted": [
    ".claude/compaction.log",
    ".claude/scheduled_tasks.lock",
    ".devharness/lock",
    ".devharness/receipts/local/r-code-45aea3.json",
    ".devharness/receipts/local/r-recheck-dd5bd3.json"
   ]
  }
 },
 "transcripts": {
  "main": [
   "claude/projects/-Users-operator-Projects-dhx-probe/<session-13>.jsonl"
  ],
  "subagents": [
   "claude/projects/-Users-operator-Projects-dhx-probe/<session-13>/subagents/agent-a29e6940690c38514.jsonl",
   "claude/projects/-Users-operator-Projects-dhx-probe/<session-13>/subagents/agent-aee7855cd8b30c8ca.jsonl"
  ]
 }
}

TREATMENT OPERATIONAL
```

Note (AM-12): the probe ends at line 523 of its transcript `<session-13>.jsonl`, the last record written after the `/compact` output of 2026-12-03 19:09:06 UTC. From line 524 (`/model` at 19:18:58 UTC) the same session holds later conversation, the AM-11 lab work, which is not part of the probe. The output above covers lines 1 to 523 only: the main session was served by `claude-sonnet-5-5` only, and `elapsed_s` is 916.747. `freeze.sh` does not re-run `check-probe.sh`; it reads the saved output, `protocol/probe-check-output.txt`.
