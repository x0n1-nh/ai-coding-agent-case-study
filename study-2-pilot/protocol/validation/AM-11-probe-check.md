# AM-11 check on the probe

Input: the probe transcript `<session-13>.jsonl`, lines 1 to 523, which run to the end of the probe. The same session continued afterwards with the lab work, and those lines are left out. The tree is `~/Projects/dhx-probe` as left by the probe. Collector run: `GIT_OPTIONAL_LOCKS=0 /usr/bin/python3 -I bin/collect.py <run_dir>`. The collector at `3c43d88` reproduces the `check-probe.sh` metrics on this input exactly.

## The /compact record (item 2)

| Line | Type | Time (UTC) | Content |
|---|---|---|---|
| 488 | `system` `stop_hook_summary` | 19:05:59.622 | end of the last turn before the command |
| 503 | `user`, `isMeta` | 19:08:22.427 | `<local-command-caveat>…` |
| 504 | `user`, no `origin`, not `isMeta` | 19:08:22.427 | `<command-name>/compact</command-name> <command-message>compact</command-message> <command-args></command-args>` |
| 500 | `system` `compact_boundary` | 19:09:05.511 | trigger `manual` |
| 505 | `user` | 19:09:06.148 | `<local-command-stdout>Compacted …` |

There is no `system` `local_command` record. The collector at `3c43d88` found typed commands only through `local_command`, and found owner messages only through `origin.kind == "human"`. It therefore listed no command, and it counted no wait before the command. The 142.805 s from line 488 to line 504 is the owner's wait before typing `/compact`, and it belongs in `owner_wait`. The collector would also have missed a command typed during a run, so it was changed.

## Results (items 2 to 4)

| Metric | `3c43d88` | AM-11, no owner log | AM-11, sample owner log |
|---|---|---|---|
| `time.status` | incomplete | incomplete | **ok** |
| `elapsed_s` | 916.747 | 916.747 | 916.747 |
| `owner_wait_s` | 0 | 142.805 | 22.805 (the logged absence 19:06 to 19:08 local, 120 s, is subtracted) |
| `quota_wait_s` / `operator_absence_s` | 0 / 0 | 0 / 0 | 120 / 120 |
| `session_time_excluding_waits_s` | 916.747 | 773.942 | 653.942 |
| `quota_interruptions` / `operator_absences` | 0 / 0 | 0 / 0 | 1 / 1 |
| `owner_inputs.status` | incomplete | incomplete | **ok** |
| `owner_inputs.slash_commands` | [] | [/compact, 19:08:22.427Z, slash, no args] | same |
| `owner_inputs.by_type.other` / `actions_outside_chat` / `total` | 0 / 0 / 0 | 1 / 0 / 1 | 1 / 1 / 2 |
| `run_status` | unavailable | unavailable | **ok**, `completed` |
| `size` process files / lines added | 29 / 1732 | 28 / 1722 | 28 / 1722 |
| `size.prompt_files_not_counted` | absent | `PROBE-PROMPT.md` (10 lines) | same |

The other metrics are identical in all three columns, and so are the other size categories. Sample log: `owner-log-probe-sample.md`. Its quota interruption, absence and action are invented.

## capture.sh owner-log check (item 3)

The test ran on a copy of `capture.sh` with the root check removed and the paths pointed at a scratch tree. The plan prompt was answered `no`. `bash -n` passed.

| Owner log | Exit | Message |
|---|---|---|
| missing | 1 | the owner log is missing: … |
| sample | 1 | (check passed; plan shown; "not confirmed; nothing was changed") |
| `STRT` instead of `START` | 1 | 0 START lines, exactly 1 needed |
| END date `2026-12-3` | 1 | line 9 not in the form YYYY-MM-DD HH:MM EVENT …; 0 END lines, exactly 1 needed |
| no STATUS line | 1 | 0 STATUS lines, exactly 1 needed |
| `STATUS done` | 1 | STATUS 'done' is not one of completed, stopped_at_budget, stopped_at_calendar_limit, abandoned |
| two STATUS lines | 1 | 2 STATUS lines, exactly 1 needed |
| END before START | 1 | END (line 9) is before START (line 3) |

No archive was written in any case.

## Rule tests and pipeline check

- Rule tests: `bin/test_report.py` gave 37 of 37 passed, and the generated part equals `RULE-TESTS.md`. `report.py` is unchanged, so the sensitivity check still holds.
- Pipeline check in the Claude Code sandbox, on the two trees described in `PIPELINE-CHECK.md` (`capture.json` giving start commit `e6361ca`):
  - build and vet: ok;
  - collector metrics: identical to `pipeline-{baseline,reference}-metrics.json`, and to the collector at `3c43d88`, apart from `size.prompt_files_not_counted: {}`.
  - Regression and acceptance did not run here. The sandbox forbids local ports, so the router integration, OIDC and stream tests and the acceptance server failed or did not run. That says nothing about the pipeline. AM-11 does not change `evaluate.sh`, `prepare-tree.sh`, the regression step or `run_acceptance.py`.
- The full check is re-run outside the sandbox, by the procedure in `PIPELINE-CHECK.md`, before the freeze. Expected: the two console lines there.
