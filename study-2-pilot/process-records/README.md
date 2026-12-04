# Process records of the B runs

What DevHarness and the session wrote in the two B workspaces (B1 = `dhx-ws-2`, B2 = `dhx-ws-3`) besides product code, tests and the API description. Product changes are in `../implementations/B1.patch` and `B2.patch`. The files the framework installed before the run are in `../treatment/devharness-v0.3.3-alpha/starter-unified/` and are not repeated here.

The file list is the collector's: every changed or new file of category `process` in `../results/runs/<workspace>/metrics.json` (`size.files`), plus the files git ignored, which the collector lists under `ignored_files_not_counted`.

| Path | Written by | Content |
|---|---|---|
| `.devharness/state.json` | the framework's gate helper (`dh.py`) | Installed with a starting fingerprint, then updated during the run: baseline, work items, history, stop blocks, notes |
| `.devharness/receipts/*.json` | the SubagentStop hook | One receipt per reviewer launch, with the file fingerprints it covered |
| `.devharness/receipts/local/*.json` | the SubagentStop hook | Local pointer from a receipt to the reviewer's transcript (path only; transcripts are not published) |
| `.devharness/lock` | the gate helper | Empty lock file |
| `.claude/compaction.log` (B1 only) | the compaction hooks | One line per hook call: time, event, session placeholder |
| `evidence/<work-id>/` | the session, through the framework's commands | Verification output (`verify-*.txt`), reviewer reports (`code-*`, `recheck-*`, `security-*`), acceptance and completion records |
| `openspec/changes/<change>/` | the session | Proposal, specification and task list in the framework's OpenSpec-derived format |
| `PROJECT_LOG.md` | the gate helper (`dh.py`), on the session's commands | One dated line per framework event: work started, change set, verify command, review decisions |

Session identifiers and home-folder paths in these files were replaced (see [../README.md](../README.md), "Sanitization"). Nothing else was changed.

Line counts of these records by run are in `../../data/pilot-runs.csv` (`process_lines`) and in each `metrics.json` (`size.by_category.process`).
