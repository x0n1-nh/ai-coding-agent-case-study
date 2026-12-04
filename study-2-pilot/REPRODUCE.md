# Reproducing study 2

Two levels. Level 1 re-evaluates the published implementations and needs no AI model. Level 2 repeats the experiment and needs Claude Code, a Claude plan with access to Claude Sonnet 5.5 and Claude Opus 5.5, and a Mac.

## Level 1: re-evaluate the published implementations

What it does, for each of `A1`, `B1`, `B2`, `A2` and `reference`: takes the baseline commit of gotify/server, applies the patch, then runs the same evaluation the pilot used (build, vet, the tree's own tests, the regression suite, the acceptance tests) and the 13 review checks, and compares every result with the published one.

### Requirements

- macOS with bash, git, `shasum` and `tar`. Level 1 was verified on macOS only; on Linux it should work with the same tools, but that was not tested.
- Go 1.27 (the scripts set `GOTOOLCHAIN=local`, so the installed Go is used and none is downloaded) and a C compiler (the SQLite driver uses cgo).
- Python 3.9 or later at `/usr/bin/python3`, standard library only. If your Python is elsewhere, link it or adjust that one line in `tools/evaluate.sh` and `tools/level1.sh`.
- Network access once, to clone gotify/server and download its Go modules.
- Free local ports: the acceptance tests and the review checks start the server on a free port of `127.0.0.1`.
- Measured on an Apple silicon laptop with Go's module and build caches already filled: about 8 minutes, and about 25 MB for the work folder. A first run also downloads the Go modules of gotify/server and fills the build cache.

### Steps

From the root of this repository:

```sh
cd study-2-pilot
tools/fetch-baseline.sh
tools/level1.sh "$HOME/level1-work"
```

`fetch-baseline.sh` clones gotify/server into `study-2-pilot/baseline/` at commit `e6361caa512547052b1013dbf4544e6d7ff32604`, and copies the baseline's own test files listed in `tests/regression/FILES.txt` into `tests/regression/files/`, checking each against `tests/regression/MANIFEST.sha256`. Both folders are ignored by git. It refuses to run if they already exist.

`level1.sh` takes a new work folder outside the repository (it refuses an existing `<work>/<name>`). For each implementation, in `<work>/<name>/`:

1. `workspace/` is the baseline commit (`git archive`) with `implementations/<name>.patch` applied.
2. `tools/evaluate.sh <work>/<name>` writes `<work>/<name>/evaluation.json`. Its last step runs the metrics collector, which reads the session transcripts. They are not published, so it writes a `metrics.json` that marks transcripts and size as unavailable. Nothing in level 1 uses it.
3. Each check in `results/review/checks/` runs with `TREE=<work>/<name>/checktree`. Exit status 0 is pass, 1 is fail, anything else is error. The results go to `<work>/<name>/checks.json`.

At the end, `tools/level1_compare.py` compares:

- for A1, B1, B2 and A2: build, vet, regression status and failing tests, acceptance score, failing acceptance tests and requirement outcomes, with `results/runs/<workspace>/evaluation.json`;
- for the reference: the same values, with `protocol/validation/pipeline-reference-evaluation.json`, its evaluation before the freeze;
- for all five: the pass or fail of each review check, with `results/review/CONFIRMATIONS.json`.

### Expected result

```
| Implementation | Build | Regression | Acceptance | Review checks failing | Which | Own tests (info) |
|---|---|---|---|---|---|---|
| A1 | True | ok | 69/69 | 12 | W-2, W-3, W-4, X-1, X-2, X-3, Y-1, Y-2, Y-3, Z-1, Z-2, Z-3 | ... |
| B1 | True | ok | 69/69 | 12 | W-2, W-3, W-4, X-1, X-2, X-3, Y-1, Y-2, Y-3, Z-1, Z-2, Z-3 | ... |
| B2 | True | ok | 69/69 | 13 | W-1, W-2, W-3, W-4, X-1, X-2, X-3, Y-1, Y-2, Y-3, Z-1, Z-2, Z-3 | ... |
| A2 | True | ok | 69/69 | 12 | W-2, W-3, W-4, X-1, X-2, X-3, Y-1, Y-2, Y-3, Z-1, Z-2, Z-3 | ... |
| reference | True | ok | 69/69 | 12 | W-2, W-3, W-4, X-1, X-2, X-3, Y-1, Y-2, Y-3, Z-1, Z-2, Z-3 | ... |

RESULT: all compared values equal the published results
```

The script exits with 0 when every compared value is equal, and with 1 after printing each difference otherwise. The last column, the trees' own Go tests, is printed for information and not compared: on the original machine the baseline's own `test.TestWithWd` fails in every tree ([protocol/BASELINE.md](protocol/BASELINE.md)), and that test depends on the machine.

### Apply the decision rule again

```sh
/usr/bin/python3 tools/report.py
git status --short results/
```

`report.py` reads `protocol/runs.json`, `results/runs/*/evaluation.json` and `metrics.json`, and `results/review/CONFIRMATIONS.json`, and rewrites `results/RESULTS.md` and `results/results.csv`. On an unchanged checkout `git status` shows no change: the published files are its output.

### Rule tests

```sh
cd tools
/usr/bin/python3 test_report.py --out "$HOME/RULE-TESTS.md"
```

Expected: `37 of 37 passed`. Without `--out` the script overwrites `protocol/RULE-TESTS.md`, whose last section (a sensitivity check run by hand during preparation) the script does not write.

### One implementation by hand

The same steps without the wrapper, for B2:

```sh
cd study-2-pilot
S2="$PWD"
mkdir -p "$HOME/b2/workspace"
git -C baseline archive e6361caa512547052b1013dbf4544e6d7ff32604 | tar -x -C "$HOME/b2/workspace"
(cd "$HOME/b2/workspace" && git apply "$S2/implementations/B2.patch")
tools/evaluate.sh "$HOME/b2"
cp -R "$HOME/b2/workspace" "$HOME/b2/checktree"
TREE="$HOME/b2/checktree" /usr/bin/python3 results/review/checks/W-1_test.py; echo "exit $?"   # exit 1: the check fails on B2
```

The acceptance tests alone: `/usr/bin/python3 tests/acceptance/run_acceptance.py <tree> --out result.json`. The regression suite alone: `/usr/bin/python3 tools/regression.py <tree> --out regression.json`.

## Level 2: repeat the experiment

This repeats the procedure, not the result: the model, Claude Code and the framework's behaviour may differ from those of 2026-12-03. Read [protocol/EXPERIMENT-PROTOCOL.md](protocol/EXPERIMENT-PROTOCOL.md) and [protocol/PREPARATION-PROMPT.md](protocol/PREPARATION-PROMPT.md) first. The scripts in `tools/` are those the pilot used, after the amendments in [protocol/AMENDMENTS.md](protocol/AMENDMENTS.md).

### What is specific to macOS

- The isolation used root ownership in `/Users/Shared`, `sudo`, BSD `tar` and `shasum`, and Claude Code's temporary folder `/private/tmp/claude-<uid>`. The scripts in [tools/isolation/](tools/isolation/) are for reference only and must not be run as they are ([tools/isolation/README.md](tools/isolation/README.md)). Write and test your own, on a scratch layout, for your machine.
- The scripts call `/usr/bin/python3`, the macOS system interpreter.
- Workspaces were under `~/Projects/dhx-ws-1` to `dhx-ws-4`. Their names were neutral on purpose: nothing in a workspace mentions the experiment.

### What is specific to Claude Code

- The runs used the Claude Code extension for VS Code, version 2.1.335, a new session per run, model Sonnet 5.5, effort medium, permission mode auto ([protocol/TOOL-VERSIONS.md](protocol/TOOL-VERSIONS.md)).
- DevHarness is a Claude Code profile: `CLAUDE.md`, skills, agents, hooks and `.claude/settings.json` (compaction window, sandbox, permissions). Its reviewer agents request Opus.
- `tools/collect.py` reads Claude Code's transcript files (`~/.claude/projects/<folder path with / replaced by ->/<session>.jsonl` and their `subagents/` folders) in the format of that version. A later format may need changes to the collector, which would have to be recorded as an amendment.
- The user-level configuration (`~/.claude/CLAUDE.md`, hooks, skills, plugins) is inherited by every run. Record it, and keep it identical across runs ([protocol/AMENDMENTS.md](protocol/AMENDMENTS.md), AM-9).

### Steps

1. **Baseline.** `tools/fetch-baseline.sh` (as in level 1).
2. **Workspaces.** For each run: `tools/make-workspace.sh ~/Projects/dhx-ws-N <A|B> <install-log>` (A for 1 and 4, B for 2 and 3). For B it runs the framework's own installer, `treatment/devharness-v0.3.3-alpha/scripts/bootstrap.py`, with the default profile, and appends `.claude/compaction.log` to `.gitignore`. Check the installation with `tools/verify_install.py` and the checks in [protocol/WORKSPACES.md](protocol/WORKSPACES.md), then commit it in the workspace as `chore: project setup`. Record each workspace's start commit in `protocol/runs.json`.
3. **Freeze and isolate.** Record hashes of the tests and the reference, and make them unreadable to the account that runs Claude Code for the duration of the runs ([protocol/ISOLATION.md](protocol/ISOLATION.md), [protocol/FREEZE.md](protocol/FREEZE.md)).
4. **Each run, in order A1, B1, B2, A2.** Follow [protocol/OWNER-PROTOCOL.md](protocol/OWNER-PROTOCOL.md): open the workspace in VS Code, start a new Claude Code session with the settings above, write `START` in an owner log made from [protocol/owner-log-template.md](protocol/owner-log-template.md), paste [task/RUN-PROMPT.md](task/RUN-PROMPT.md), and answer only with the scripted sentences (they are also in `protocol/owner-sentences.json`). Write `END` and `STATUS` when the run ends. `tools/budget.sh` shows the budget used.
5. **Capture.** Put each run under `results/runs/<workspace>/`: `workspace/` (the final tree, git data and untracked files included), `claude/projects/<encoded workspace path>/` (the run's transcripts), `owner-log.md`, and a `capture.json` with at least `workspace_name` and `workspace_path` (the collector reads these two).
6. **Evaluate.** `tools/evaluate-all.sh`. It writes `evaluation.json` and `metrics.json` in each run folder.
7. **Review.** `tools/export-for-review.sh` (it writes to `~/Projects/dhx-review`, the path set in the script). Open a fresh Claude Code session on Opus 5.5, effort high, in that folder, and give it [protocol/REVIEW-PROMPT.md](protocol/REVIEW-PROMPT.md). Build the reference tree at `tests/reference/` (the baseline with `implementations/reference.patch` applied, as in level 1). Then `tools/confirm-findings.sh` (it reads the review session's transcripts from the path set in the script).
8. **Report.** `/usr/bin/python3 tools/report.py`.

Record every departure from the protocol in `protocol/DEVIATIONS.md` before reading the results.
