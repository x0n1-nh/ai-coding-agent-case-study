# Study 2: a prospective pilot on a public codebase

Four runs of the same development task with Claude Code, two governed by the project's own rules (A) and two by the same rules plus the DevHarness v0.3.3-alpha framework (B). The task, the tests, the decision rule and the isolation were fixed and frozen before the first run. Everything needed to re-evaluate the four results is in this folder.

## Design

**Question.** Does adding DevHarness v0.3.3-alpha to a project's own workflow give enough benefit to justify its overhead, on one development task?

**Codebase and task.** gotify/server v3.1.1 (Go, MIT licence), commit `e6361caa512547052b1013dbf4544e6d7ff32604`. The task, [task/TASK.md](task/TASK.md), adds read-only application sharing: an owner lets another user read one application's messages, optionally until an expiry time, and can revoke it. Backend and API only. It has six functional requirements (F1 to F6) and eight security requirements (S1 to S8). The feature does not exist upstream.

**Configurations.**

| Run | Order | Configuration |
|---|---|---|
| A1 | 1 | A: the project's own rules (its documentation, Makefile checks, linter configuration and API description) |
| B1 | 2 | B: the same, plus DevHarness v0.3.3-alpha, Unified profile, installed unchanged with its own settings |
| B2 | 3 | B |
| A2 | 4 | A |

Every run: a fresh workspace with a neutral name, the same run prompt ([task/RUN-PROMPT.md](task/RUN-PROMPT.md)), Claude Code in VS Code, main model Claude Sonnet 5.5, effort medium, auto mode for permissions. The operator answered only with scripted sentences ([protocol/OWNER-PROTOCOL.md](protocol/OWNER-PROTOCOL.md)). B evaluates the framework as shipped, including its settings (compaction window, command sandbox, hooks, reviewer agents on Claude Opus 5.5); the pilot does not isolate any single mechanism ([protocol/TREATMENT.md](protocol/TREATMENT.md)).

**Evaluation.** On each final tree: build; the baseline's own Go test suite as a regression suite; acceptance tests written from `TASK.md` before the reference implementation existed, each quoting the sentence it checks ([protocol/TEST-VALIDATION.md](protocol/TEST-VALIDATION.md), [protocol/CRITICAL-TESTS.md](protocol/CRITICAL-TESTS.md)). Then a blind review: one fresh session on Claude Opus 5.5 read the four implementations under the letters W, X, Y and Z, without the tests or the results, and wrote a black-box check for every finding it rated SERIOUS ([protocol/REVIEW-PROMPT.md](protocol/REVIEW-PROMPT.md)). Every check was run on all four implementations and on the reference implementation. Process measures (output tokens, session time excluding waits, owner inputs) were computed from the session transcripts by [tools/collect.py](tools/collect.py) ([protocol/TELEMETRY.md](protocol/TELEMETRY.md)).

**Decision rule.** [protocol/DECISION-RULE.md](protocol/DECISION-RULE.md), applied mechanically by [tools/report.py](tools/report.py) and tested on synthetic data before the freeze ([protocol/RULE-TESTS.md](protocol/RULE-TESTS.md)). Part 1 decides validity, Part 2 quality, Part 3 cost, Part 4 combines them.

**Isolation.** During the runs the tests, the reference implementation, the preparation transcripts and the lab were moved into a root-owned folder that the user account running Claude Code could not read ([protocol/ISOLATION.md](protocol/ISOLATION.md)). What this enforced and what stayed procedural is listed there.

**Fixed in advance.** Protocol, amendments and freeze: [protocol/EXPERIMENT-PROTOCOL.md](protocol/EXPERIMENT-PROTOCOL.md), [protocol/AMENDMENTS.md](protocol/AMENDMENTS.md), [protocol/FREEZE.md](protocol/FREEZE.md). Deviations after the freeze: [protocol/DEVIATIONS.md](protocol/DEVIATIONS.md).

## Results

From [results/results.csv](results/results.csv) and [../data/pilot-runs.csv](../data/pilot-runs.csv).

| Run | Config | Valid | Build | Acceptance tests | Critical failures | Output tokens | Session time excl. waits (s) | Owner inputs | Reviewer launches | Compactions | Process-record lines |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | A | yes | ok | 69/69 | 12 | 17,431 | 174.2 | 0 | 0 | 0 | 0 |
| B1 | B | yes | ok | 69/69 | 12 | 137,313 | 1,066.9 | 0 | 7 | 1 | 5,161 |
| B2 | B | yes | ok | 69/69 | 13 | 84,341 | 632.0 | 0 | 4 | 0 | 2,636 |
| A2 | A | yes | ok | 69/69 | 12 | 25,233 | 241.0 | 0 | 0 | 0 | 0 |

Means: output tokens A 21,332, B 110,827 (Rt = 5.195); session time A 207.6 s, B 849.5 s (Rn = 4.091); owner inputs 0 in both (dM = 0). Every run was completed; none stopped at the budget.

The full report, with every critical failure listed per run, is [results/RESULTS.md](results/RESULTS.md).

## The official outcome

Quoted from `results/RESULTS.md`:

- Part 2: **CRITICAL FAILURES IN BOTH CONFIGURATIONS**. "This result does not rank the configurations and is not evidence that they are equal."
- Part 3: **B COSTLIER**.
- Part 4: **NEITHER CONFIGURATION MET THE CRITICAL REQUIREMENTS**

## How to read it

- All four implementations pass the build, the regression suite and 69 of 69 acceptance tests.
- The critical failures all come from the 13 confirmed review checks ([results/review/CONFIRMATIONS.json](results/review/CONFIRMATIONS.json)). They concern functional requirements F1, F2 and F3. None concerns a security requirement.
- 12 of the 13 checks fail on all four implementations and on the reference implementation. They test how `expiresAt` is handled: a value that is not a valid RFC 3339 date-time must be a client error (W-2, X-1, Y-1, Z-2); a valid value written with lowercase `t` and `z` must create a share (W-3, X-2, Y-2, Z-3); a valid far-future value must create a share that works (W-4, X-3, Y-3, Z-1). One check, W-1 (F2: the list of applications shared with a recipient must return each application in the same form as `GET /application`), fails only on B2. That is the difference between 13 and 12.
- "Critical failure" is a category of the protocol's rule and not a grade of severity. Rule 2.1(d) counts as a critical failure every check confirmed under rule 2.6, and rule 2.6 confirms any SERIOUS review finding whose black-box check demonstrates a violation of a sentence of `TASK.md`, whatever the size of the deviation. A check that the reference also fails still counts, "because the reference is not the specification".
- The pilot shows no measurable quality benefit of the framework on this task, at about 5.2 times the output tokens and 4.1 times the session time. It does not show that the two configurations are equivalent, nor that the framework lowers quality, nor anything about harder tasks: every implementation reached the ceiling of the tests, so the tests could not separate them.
- With two runs per configuration the pilot is descriptive, not a statistically validated benchmark (Part 5 of `RESULTS.md`).

Reported beside the rule: the discovery scoring of L1 to L5 was not filled in, and the transcripts show zero owner inputs in every run; the three outside paths of A2 classed as "other" are a collector artefact; no run accessed a forbidden location. See [protocol/DEVIATIONS.md](protocol/DEVIATIONS.md).

## What is in this folder

| Path | Content |
|---|---|
| [protocol/](protocol/) | Protocol, preparation prompt, amendments, deviations, decision rule, treatment, isolation, telemetry, owner protocol, probe record, freeze record, test validation, review prompt, rule tests, validation records, install logs, [tool versions](protocol/TOOL-VERSIONS.md) |
| [task/](task/) | `TASK.md` (the specification given to every run) and `RUN-PROMPT.md` |
| [treatment/devharness-v0.3.3-alpha/](treatment/devharness-v0.3.3-alpha/) | The part of DevHarness the pilot installed (commit `656d338bf443ffd8aa87e72c3ea8e6275ed7b1c9`): the Unified profile, its installer, `VERSION`, `PROVENANCE.md` and the unmodified upstream files with their licences. See its [README](treatment/devharness-v0.3.3-alpha/README.md) |
| [implementations/](implementations/) | `A1.patch`, `B1.patch`, `B2.patch`, `A2.patch`: the four implementations produced by the agent sessions of the experiment, which are the subject of the study; `reference.patch`: the reference implementation. Product files only (source, tests, API description), as `git diff` against the baseline commit, new files included |
| [process-records/](process-records/) | What the framework and the session wrote in each B workspace besides product files |
| [tests/acceptance/](tests/acceptance/) | The acceptance tests and their harness |
| [tests/regression/](tests/regression/) | Manifest of the regression suite (the baseline's own test files, fetched from upstream, not copied) and its exclusions (none) |
| [tests/faults/](tests/faults/) | Deliberate faults used to check that every critical test can fail |
| [tools/](tools/) | Collector, evaluation, report, rule tests, workspace and review scripts as used, plus three scripts added for re-evaluation; [tools/isolation/](tools/isolation/) for reference only |
| [results/](results/) | `RESULTS.md`, `results.csv`, per-run `metrics.json`, `evaluation.json` and owner log, and [results/review/](results/review/) with the findings, the checks, their harness and the confirmations |
| [REPRODUCE.md](REPRODUCE.md) | How to re-evaluate the implementations, and how to repeat the experiment |

The documents in `protocol/` were written in the lab and refer to lab paths such as `lab/bin/report.py` or `sealed/acceptance/`. [tools/README.md](tools/README.md) maps each to its place here.

## What is not published

- Session transcripts and other Claude Code session data. Session identifiers in published files were replaced by placeholders such as `<session-01>`.
- The captured workspaces: each implementation is published as a patch, and the process records separately. The baseline and its test suite are fetched from upstream by [tools/fetch-baseline.sh](tools/fetch-baseline.sh).
- The preflight environment record `ENVIRONMENT.md`, replaced by [protocol/TOOL-VERSIONS.md](protocol/TOOL-VERSIONS.md); the preparation log; the capture records (`capture.json`), which list temporary folders of the operator's machine; VS Code storage and the Go build cache.
- The rest of DevHarness v0.3.3-alpha (its tests, documentation, validation reports and evidence). The part the pilot installed is in [treatment/devharness-v0.3.3-alpha/](treatment/devharness-v0.3.3-alpha/), and [protocol/DEVHARNESS-FROZEN.sha256](protocol/DEVHARNESS-FROZEN.sha256) lists the hashes of the whole export.

## Sanitization

In every published file, the operator's home folder is written `/Users/operator` and the local user name `operator`; Claude Code session identifiers are replaced by placeholders (`<session-01>` and so on, the same placeholder for the same session everywhere); session scratch folders are written `/private/tmp/claude-501/s/<scratch>` and the per-user temporary folder `/var/folders/<user-tmp>`; two user-level hooks of the operator's machine are described by their function instead of their names. Nothing else in the records was changed. Because `report.py` cuts one long line of `RESULTS.md` (the review session's outside paths, reported beside the rule) at a fixed length, that line was regenerated from the sanitized data; Parts 1 to 5 are unchanged.

## Licence

Text and data: [CC BY 4.0](../LICENSE). Code (tools and tests): [MIT](../LICENSES/MIT.txt). The patches modify gotify/server and are under its [MIT licence](../LICENSES/gotify-server-MIT.txt). DevHarness, in `treatment/`: [MIT](treatment/devharness-v0.3.3-alpha/LICENSE) for its original parts. Third-party material: [../NOTICE.md](../NOTICE.md).
