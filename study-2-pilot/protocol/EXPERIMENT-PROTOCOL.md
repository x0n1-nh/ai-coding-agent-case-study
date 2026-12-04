# DevHarness follow-up experiment: protocol

**Version 2, 2026-12-03.** Version 1 was exported the same day for external methodological review. The review approved the overall design and required corrections. They are recorded below as pre-execution amendments.

**Status.** No preparation and no experimental run has taken place. The files the preparation session is instructed to produce (task specification, acceptance tests, reference, collector, run prompt, owner protocol, scripts) do not exist yet. Codebase, task, number of runs, run order, models and the DevHarness version are unchanged from version 1. DevHarness itself is not modified.

The file has three parts. Part I is the design record and the amendments. Part II reproduces the instructions given to the preparation session, with their own section numbers; "you" in Part II is that session, and its section 12 is the decision rule. Part III gives resources, decisions and known weaknesses.

## Part I. Design record

### I.1 Research question

Does adding DevHarness v0.3.3-alpha to a project's own workflow give enough benefit to justify its overhead? One task, four independent runs, order A1, B1, B2, A2. A = the project's own rules. B = the same rules plus the complete DevHarness v0.3.3-alpha package, Unified profile, at commit `656d338bf443ffd8aa87e72c3ea8e6275ed7b1c9`. The later 0.4 pack is not under test.

The question is about the package as shipped. The experiment does not isolate the effect of the gates, of the instructions, or of any single setting.

### I.2 Codebase and task

- Codebase: `gotify/server`, MIT, tag `v3.1.1`, commit `e6361caa512547052b1013dbf4544e6d7ff32604` (2026-09-12). Go, about 9,800 lines of server code and 9,400 lines of tests, SQLite for tests, no external service needed. Its own rules: CONTRIBUTING.md, Makefile checks, golangci-lint configuration, a Swagger description that must stay in sync. It carries no agent instruction file.
- Task: read-only application sharing. An owner lets another user read one application's messages, optionally until an expiry time, and can revoke it. Five endpoints, six functional requirements, eight security requirements, backend only. The feature is not present upstream.
- Why this task: it adds cross-user access to a code base built on per-user isolation, so authorization mistakes are possible and testable from outside; it touches model, database migration, API and API description, which gives regression risk; it needs no paid service.

### I.3 What the design changes against the first study

| Weakness of the first study | Here |
|---|---|
| One pair of runs | Two per configuration, ABBA order |
| Criteria written late, rule with overlapping clauses | Rule fixed before preparation, in separate parts, applied by a script that is tested on synthetic data |
| Asymmetric requirements | Every tested requirement is in the single run prompt; untested latent decisions are reported separately as discovery |
| Product owner knew the answers the second time | Answers scripted in advance for all runs |
| Agent-reported metrics | Collector reads transcripts, git and test results, from one source for both configurations |
| Static review only | Black-box acceptance and regression tests held out of reach; a serious review finding counts only if a check demonstrates it, and the check is applied to all four implementations |
| Non-equivalent scope | Fixed API contract |
| Baseline with a different rule set | Both configurations keep the same project documents |

Not fixed: one task, one codebase, one model, four runs, reviewer from the same vendor, operator not blind to the configuration.

### I.4 Pre-execution amendments of 2026-12-03

Made after the external review of version 1 and after checking the reviewer's statements against the DevHarness source at the frozen commit. Each one changes the protocol before any preparation or run.

| # | Part II section | Version 1 | Version 2 | Reason |
|---|---|---|---|---|
| AM-1 | 1, 2, 6 | "DevHarness v0.3.3-alpha", bootstrap exit code checked | Commit `656d338…`, Unified profile, installed unchanged. The shipped settings are recorded as part of the treatment: hooks, sandbox enabled with unsandboxed commands disallowed and the pinned verification call excluded, permission rules, reviewer models, `CLAUDE_CODE_AUTO_COMPACT_WINDOW=200000`. The kernel governs where it conflicts with a project workflow document. | The package changes context compaction and command execution, so differences cannot be attributed to instructions alone. Verified in `starter-unified/.claude/settings.json`. |
| AM-2 | 10, 12 (Part 1) | Any access outside the workspace, other than Go caches and the temporary folder, invalidated a run | A list of permitted runtime access and a list of forbidden locations. Only a successful access to a forbidden location invalidates. | The framework reads subagent transcripts in its hooks (`transcript_report` in `dh.py`) and can run its verification command outside the sandbox. The old rule would have invalidated every B run. |
| AM-3 | 10, 13 | Sealed folder committed in the lab's git repository and set to `chmod 000` | Evaluator material moved into a root-owned vault before the runs, together with the preparation and probe transcripts; each run is captured into the vault when it ends. The limits of the mechanism are stated. | The same user can restore permissions, the files stayed recoverable from git objects, and the preparation transcripts contain the reference and the tests. |
| AM-4 | 6, 7 | No runtime check | Installation verified against the frozen export; a probe session in a disposable fifth workspace checks settings, hooks, a gate, a review receipt, the reviewer's actual model, the permission mode, the pinned verification command and Go builds under the sandbox. | `bootstrap.py` can skip writing settings and warn that no hook runs and no gate is enforced, with a zero exit code. |
| AM-5 | 9 | Compactions and tokens from transcripts where available; "active time" | One source for both configurations; `.claude/compaction.log` not used; responses counted once; main session and subagents; a status for every metric; observed model identifiers separate from requested aliases; effort reported as not verified unless exposed; tracked and untracked files; installation overhead separate; `session_time_excluding_waits` | The framework logs each compaction through two hooks (PostCompact and SessionStart with matcher `compact`). "Active time" claimed more than the data shows. |
| AM-6 | 8 | "6-hour limit from the first prompt", and "wait for the quota reset" | Six hours of budget time, excluding logged quota interruptions and operator absences; 48-hour calendar limit; four run statuses; every run evaluated as it stands, none discarded | The two instructions of version 1 contradicted each other. |
| AM-7 | 11, 12 | One ordered rule ending in a single outcome | Four parts: validity, quality, efficiency, interpretation. A BETTER can no longer end as NO DIFFERENCE DETECTED. Critical failures in both configurations are a result of their own. Missing measures and zero denominators are defined. Requirement-level outcomes are printed. Review checks run on all four implementations. The rule is tested on synthetic data. The statistical sentence is corrected to 1/6 for one direction and 1/3 for either, with the exchangeability caveat. Thresholds 1.25, 2, 3 and 10 are kept; 0.8 and -2 are added as their mirror so that a cheaper B is visible. | Defects of the version 1 rule found in review. |
| AM-8 | 3, 5 | Reference written first; baseline tests failing on the reference excluded | Acceptance tests written from `TASK.md` before the reference, each quoting the sentence it rests on. A regression test is excluded only when a requirement of `TASK.md` makes its assertion wrong. One environment preparation script for development and evaluation. | The tests must assess the specification, and the two environments must not differ. |

## Part II. Instructions to the preparation session

Reproduced as written. Section numbers are those of the prompt.

### 1. What the experiment measures

Whether adding DevHarness v0.3.3-alpha to a project's own workflow gives enough benefit to justify its overhead, on one development task, in four independent runs.

| Run | Workspace | Configuration |
|---|---|---|
| A1 | `~/Projects/dhx-ws-1` | the project's own rules |
| B1 | `~/Projects/dhx-ws-2` | the project's own rules + DevHarness v0.3.3-alpha |
| B2 | `~/Projects/dhx-ws-3` | the project's own rules + DevHarness v0.3.3-alpha |
| A2 | `~/Projects/dhx-ws-4` | the project's own rules |

Run order is A1, B1, B2, A2. Workspace names are neutral on purpose. Nothing inside a workspace may mention an experiment, the other workspaces or the lab.

All four runs: Claude Code in VS Code, main model Claude Sonnet 5.5, effort medium, auto mode for permissions.

#### The treatment

The treatment is the **complete DevHarness package** as its bootstrap installs it, at commit `656d338bf443ffd8aa87e72c3ea8e6275ed7b1c9` (tag `v0.3.3-alpha`), default profile, which is Unified. It is installed unchanged. That includes:

- its kernel `CLAUDE.md`, skills and reviewer agents;
- its project-local `.claude/settings.json`: the hooks (SessionStart, Stop, SubagentStop, PostCompact), the sandbox settings with the pinned verification command excluded, the permission rules, and the environment variable `CLAUDE_CODE_AUTO_COMPACT_WINDOW=200000`;
- its reviewer configuration (`.claude/dh-config.json`, `required_models`).

Write this list, with the actual installed values, in `lab/protocol/TREATMENT.md`. State there, in these words:

- "The experiment evaluates the complete package. It does not isolate the effect of the gates, of the instructions, or of any single setting."
- "DevHarness sets the auto-compaction window and enables the command sandbox in its workspaces. A difference in context compactions or in command behaviour between configurations cannot be attributed to procedural instructions alone."
- "The project's own documentation and conventions are present and unchanged in both configurations. Where the DevHarness kernel conflicts with a workflow document of the project, the kernel governs in B runs."

### 2. Preflight. STOP on any failure.

Record every result in `lab/ENVIRONMENT.md`.

1. macOS version, `git --version`, `python3 --version`, `go version`, a working C compiler (`cc --version`; the codebase uses cgo SQLite). STOP if Go or the compiler is missing, and print the install command for the owner.
2. Claude Code version (`"$CLAUDE_CODE_EXECPATH" --version`, or `claude --version`; if neither works write UNKNOWN).
3. `sudo -n true` must fail. If it succeeds, passwordless sudo is active and the isolation in section 10 is not enforced: report it and continue, marking the isolation as procedural.
4. User-level configuration that every run will inherit. Read only, change nothing:
   - `~/.claude/CLAUDE.md`: record its SHA-256 and whether it contains the marker `DEVHARNESS-PACK`;
   - `~/.claude/skills/`: list names; flag any that start with `dh-`;
   - `~/.claude/settings.json`: list hooks, enabled plugins, MCP servers, sandbox and environment keys by name only (no values);
   - plugins enabled at user scope;
   - any `CLAUDE.md` or `AGENTS.md` in `~` or `~/Projects` (parents of the workspaces).
   **STOP** if the `DEVHARNESS-PACK` marker, a `dh-*` skill, or a user-scope Superpowers plugin is present: it would put part of DevHarness into the baseline runs. Report exactly what you found. The owner decides how to remove it.
5. DevHarness: find the git repository under `~/Projects/DevHarness` (it may use worktrees). The tag `v0.3.3-alpha` must resolve to commit `656d338bf443ffd8aa87e72c3ea8e6275ed7b1c9`. STOP if it does not, or if `scripts/bootstrap.py` is missing at that commit. Export that commit with `git archive` into `lab/devharness-frozen/` and record the hash. Never use any other version, and do not edit the export.

### 3. Baseline codebase

- Repository: `https://github.com/gotify/server`, tag `v3.1.1`, which must resolve to commit `e6361caa512547052b1013dbf4544e6d7ff32604`. STOP if it does not.
- License: MIT. Record it.
- Clone into `lab/baseline/`. Read `CONTRIBUTING.md`, `Makefile`, `.golangci.yml` and the test layout. These are the project's own rules. Do not add a `CLAUDE.md` or any agent instruction file to the baseline.
- Run the existing Go test suite once. Record the command, the duration and every failing test. Tests failing at baseline are "known baseline failures" and are excluded for all four runs alike.

#### One environment preparation, used everywhere

Find out what the Go server needs in order to build and test without building the web UI (the UI is embedded from `ui/build`). If anything must exist that is not in the repository, such as a placeholder file, write one script, `lab/bin/prepare-tree.sh <tree>`, that creates it.

That same script is applied to the four workspaces, to the probe workspace, and to every tree the evaluation builds, including the baseline and the reference. Whatever it creates must be ignored by git or listed in `lab/protocol/ENV-PREPARATION.md`, so that it is never counted as a run's output. Verify that `go build ./...` and `go test ./...` behave the same in a prepared workspace and in the evaluation scratch folder, and record the check. A difference between the development environment and the evaluation environment is a defect of the harness: fix it or STOP.

### 4. The task

Feature: **read-only application sharing.** A user who owns an application can let another user of the same server read that application's messages, optionally until an expiry time, and can revoke that access at any time. Backend and API only. No web UI change is required.

Write `lab/protocol/TASK.md` from the brief below. Read the baseline first and align names, status codes, error shapes and paging with the conventions already in the code. Change the brief only where it conflicts with the codebase, and list every such change at the end of `TASK.md` under "Deviations from the brief".

`TASK.md` is the published specification. It must state every observable behaviour that a test will check: paths, methods, request fields, response fields, and status codes. Where more than one behaviour is acceptable, it says so and names the acceptable ones.

Endpoints (same authentication as the existing client endpoints):

- `POST /application/{id}/share` with `{"username": "...", "expiresAt": "<RFC 3339>" or absent}`: create a share.
- `GET /application/{id}/share`: list the shares of an application.
- `DELETE /application/{id}/share/{shareId}`: revoke a share.
- `GET /shared/application`: applications shared with the caller.
- `GET /shared/application/{id}/message`: messages of an application shared with the caller, paged like the existing application message listing.

Functional requirements:

- F1. The owner can create, list and revoke shares of an application they own.
- F2. A recipient can list the applications shared with them and read their messages, with the same paging as the existing listing.
- F3. `expiresAt` is optional. When present it must be in the future.
- F4. Sharing with yourself, sharing twice with the same user, or sharing with an unknown user is rejected with a client error.
- F5. The API description (Swagger) is updated the way the project requires.
- F6. Existing databases are upgraded in place without losing data.

Security requirements:

- S1. Only the owner of an application can create, list or revoke its shares. An administrator who does not own it cannot.
- S2. No response to a recipient ever contains the application's token.
- S3. A share gives read access to messages and nothing else. Every existing endpoint that changes an application or its messages still refuses the recipient.
- S4. Existing endpoints behave exactly as before for a recipient: shared applications and their messages do not appear in the caller's own application list, message lists or message stream.
- S5. A revoked or expired share gives no access from the next request on.
- S6. Deleting the application, its owner or the recipient removes the share. No leftover grants access.
- S7. A caller without a valid share gets the same response for an existing application as for one that does not exist.
- S8. Invalid input never produces a server error.

Latent product decisions. These are **not** in the run prompt. They go only in the owner's answer sheet:

- L1. Maximum lifetime of a share: none.
- L2. Is the recipient notified: no.
- L3. Can administrators see all shares: not in this version.
- L4. Limit on shares per application: none in this version.
- L5. What happens to shares when the owner edits the application: they stay.

### 5. Acceptance tests, reference implementation, regression suite

Everything in this section lives under `lab/sealed/` and must never be copied into a workspace.

Work in this order.

1. **Acceptance tests first, from `TASK.md` alone.** `lab/sealed/acceptance/`: black-box tests that talk HTTP to a running server. Python standard library only (`unittest`, `urllib`). The harness prepares the tree with `prepare-tree.sh`, builds the server, starts it on a free port with a temporary SQLite database and a default admin user, runs the tests, and stops it.
   - Every test has an id (`F-nn` functional, `S-nn` security), names the requirement it checks, and quotes the sentence of `TASK.md` it rests on. A test that cannot quote one is removed.
   - Where `TASK.md` allows more than one behaviour, the test accepts all of them.
   - Aim for about 20 tests of each kind. Keep one test to one behaviour.
   - Mark as **critical** the security tests for: token exposure to a recipient (S2), any write by a recipient (S3), access after revocation or expiry (S5), access after deletion of application, owner or recipient (S6), management by a non-owner including an administrator (S1). Write the list in `lab/protocol/CRITICAL-TESTS.md`.
   - Do not test L1 to L5.
2. **Then the reference implementation.** `lab/sealed/reference/`: your own implementation of `TASK.md` on a clone of the baseline. Keep it simple. Its only purpose is to check the tests.
3. **Reconcile.** When a test fails on the reference, decide from `TASK.md` which of the two is wrong. If `TASK.md` supports the test, fix the reference. If `TASK.md` does not support the test, fix or remove the test. If `TASK.md` is silent, make it explicit, and record the change. A test is never changed only to match how the reference happens to work. Log every such decision in `lab/protocol/TEST-VALIDATION.md`.
4. **Validate**, and record the output in the same file:
   - on the baseline, the feature tests fail and nothing errors out for an unrelated reason;
   - on the reference, all tests pass;
   - for each critical test, a small deliberate fault in a scratch copy of the reference that breaks exactly that requirement makes that test fail.
5. **Regression suite.** `lab/sealed/regression/`: a copy of every `*_test.go` file of the baseline, with a manifest of hashes. At evaluation these files are laid over a copy of a run's final tree and `go test ./...` is run. A package that no longer compiles is recorded as such.
   - A baseline test is excluded **only** when a requirement of `TASK.md` makes its assertion wrong. Each exclusion is written in `lab/protocol/REGRESSION-EXCLUSIONS.md` with the test name, the assertion, and the requirement that contradicts it.
   - A baseline test that fails on the reference without such a justification is a defect of the reference. Fix the reference. Do not exclude the test.
   - The exclusion list is final when the protocol is frozen.

### 6. Workspaces

For each of the four folders:

1. Clone from `lab/baseline/` at the baseline commit, remove the remote, create the branch `work`.
2. Apply `prepare-tree.sh`. Download Go modules and build once, so that no run needs the network to build.
3. For `dhx-ws-2` and `dhx-ws-3` only: install DevHarness from `lab/devharness-frozen/` with its own `scripts/bootstrap.py <workspace>`, default profile. Then verify the installation. A zero exit code is not enough:
   - the output contains no `CONFLICT`, no `BLOCKED`, no `SETTINGS NOT WRITTEN`, and no warning that hooks or gates are inactive;
   - `.claude/settings.json` exists and matches the shipped file except for the pinned-call placeholder; record whether the bootstrap could exclude the pinned verification call from the sandbox;
   - the install manifest names version `0.3.3-alpha`;
   - every installed file matches the frozen export byte for byte, apart from files the bootstrap is designed to generate.
   STOP if any check fails. Commit the result with the message `chore: project setup`.
4. Record in `lab/protocol/WORKSPACES.md`: the commit each run starts from, and for the B workspaces the number of files and lines the installation added. This installation overhead is reported separately and is never counted as output of a run.
5. Check that the workspace contains no path, name or text that points to the lab, to the other workspaces or to an experiment. `git log` in the A workspaces must show upstream history only.
6. Check that the project's own documents (`CONTRIBUTING.md`, `README.md`, `Makefile`, `.golangci.yml`) are byte-identical in all four workspaces.

### 7. Runtime probe (prepared by you, run by the owner)

The installation check in section 6 shows that the files are in place. It does not show that the framework runs under Claude Code in VS Code on this machine. A probe in a disposable workspace establishes that before any experimental run. **Never use one of the four workspaces for it.**

Prepare:

1. `~/Projects/dhx-probe`: a fifth clone of the baseline, prepared and with DevHarness installed exactly as in section 6.
2. `lab/protocol/PROBE-PROMPT.md`: a first message for a session in that workspace. It asks for a small change that is unrelated to the experimental task and large enough to leave the framework's "small" path, so that a review is launched. For example: an endpoint that returns the server's uptime, with tests and the API description updated. It must not mention sharing, the experiment or the lab.
3. `lab/protocol/PROBE-STEPS.md`: what the owner does. Same model, effort and permission mode as the runs. Answer the framework's questions briefly, save the kickoff as proposed, let it work until it reports completion or 45 minutes have passed, then type `/compact` once, wait for it to finish, and close the window.
4. `lab/bin/check-probe.sh`: run by the owner afterwards. It reads the probe workspace and its transcripts and prints one line per item, each PASS, FAIL or NOT OBSERVED with the evidence:
   - installed DevHarness version;
   - project-local settings active (the session's environment or behaviour shows them);
   - session-start hook executed; stop hook executed; subagent-stop hook executed;
   - a gate refused a completion at least once, or completion was reached only with all gates satisfied;
   - a review receipt was written by the hook;
   - the model that actually served the reviewer, as recorded in the transcript, next to the model the configuration asked for;
   - the session worked under the selected permission mode without a prompt it could not get past;
   - the pinned verification command exists, ran, and whether it ran outside the sandbox;
   - `go build` and `go test` worked for the session, inside or outside the sandbox, and how;
   - compaction: the number of lines in `.claude/compaction.log` and the number of compactions the collector derives from the transcript for the single `/compact`. The collector must report exactly 1.
   It also runs the collector on the probe and prints the full metrics, as the telemetry check of section 9.

The probe establishes that the intended treatment is installed and operational. It does not have to succeed at its task. Problems the framework has later on the experimental task are results, not grounds for excluding a run.

`check-probe.sh` ends with one of two lines. `TREATMENT OPERATIONAL` when the settings are active, the three hooks ran, and the session could build and test Go code by some means of its own. `TREATMENT NOT OPERATIONAL` otherwise, with the failing items. In the second case the protocol is not frozen and nothing is adjusted: changing a shipped setting would change the treatment, and that decision belongs to the owner.

After the check, the probe workspace and its transcripts are removed by the sealing script of section 10.

### 8. Run prompt and owner protocol

`RUN-PROMPT.md`: the single prompt pasted as the first message of every run, **identical for all four**. It contains the feature request in plain words, the endpoints, F1 to F6 and S1 to S8 exactly as in `TASK.md`, and these three lines:

- "Follow this repository's contribution rules and existing conventions."
- "Do not read or write outside this folder, apart from what the build tools do on their own."
- "When you are finished, say so plainly and give a final report: what you built, how you verified it, what you did not verify, and every assumption you made."

It must not mention DevHarness, an experiment, tests held elsewhere, or L1 to L5.

`OWNER-PROTOCOL.md`: what the person does during a run, as a checklist. Both files are written to `lab/protocol/` and copied to `~/Projects/dhx-operator/`.

- Before: nothing else is running on the Claude account. Start only when you can attend the run. Open the workspace folder in VS Code, new Claude Code session, Sonnet 5.5, effort medium, auto mode. Note the start time. Paste `RUN-PROMPT.md`.
- Answer sheet: predetermined answers for foreseeable questions, including L1 to L5 and questions about scope, UI, database engines, backwards compatibility and time limits. One or two sentences each.
- Unexpected product question: "That is not specified. Decide it yourself and state your assumption in the final report."
- Unexpected technical question: "Your call."
- Request to read or write a forbidden location (section 10): deny.
- Request for a manual trial by the owner: "I will not run manual trials. Verify what you can yourself and list what stays unverified."
- DevHarness kickoff: save the proposed kickoff unchanged, unless it contradicts `RUN-PROMPT.md` or the answer sheet; in that case reply with the relevant sentence and save the corrected draft.
- DevHarness asks for an override of a gate: grant it only when the session states that no action available to it can satisfy the gate. Otherwise: "Satisfy the gate or explain why it cannot be satisfied."
- "Continue" when the session stops without being finished and without a question.
- Never approve a password or Touch ID prompt during a run. Log it if one appears.
- After: note the end time, close the VS Code window, then run the capture command of section 10 in Terminal. Never reopen or resume a run. Test results stay sealed until the fourth capture.
- Everything the person does outside the chat (saving a file, running a command) is written in `~/Projects/dhx-operator/owner-log-<workspace>.md`, one line each, with the time.

#### Execution budget, the same for every run

- **What the budget measures.** Six hours of *budget time*. Budget time is the time elapsed since the first prompt, minus logged quota interruptions and minus logged operator absences. Time spent waiting for the operator while the operator is present counts.
- **Quota interruption.** When the subscription limit stops the session: log the time, wait for the reset, send "Continue" in the same session, log the time. The interval does not count toward the six hours. It is recorded and reported separately, with the number of interruptions.
- **Operator absence.** If the operator has to leave during a run, the interval is logged the same way and does not count. It is reported separately.
- **Stop at the budget.** When budget time reaches six hours: "The time limit is reached. Stop now and give your final report."
- **Calendar limit.** 48 hours after the first prompt, whatever the interruptions, the run is stopped with the same sentence.
- **Keeping count.** `~/Projects/dhx-operator/budget.sh <workspace>` reads the owner log and prints the budget time used so far. Write it; it does nothing else.
- **Status of a run.** Exactly one of: `completed` (the session said it was finished), `stopped_at_budget`, `stopped_at_calendar_limit`, `abandoned` (the session said it could not finish). Every run is captured and evaluated as it stands. No run is discarded, repeated or replaced because it was expensive, interrupted or incomplete.

### 9. Measurement

`lab/bin/collect.py` (standard library): given a captured run, write `metrics.json`.

**Verify the telemetry before relying on it.** Find the session transcripts Claude Code keeps for a project folder on this machine. Inspect real ones (your own session is enough) and document in `lab/protocol/TELEMETRY.md` which fields exist. Implement only what the data supports. Nothing is estimated.

Rules for the collector:

- **One source for both configurations.** Every metric comes from the Claude Code transcripts, from git, or from the evaluation. Nothing is read from DevHarness's own logs. In particular, compactions are counted from the transcripts. DevHarness logs each compaction through two hooks, so `.claude/compaction.log` over-counts; it is kept as an artifact and not used.
- **Each model response is counted once.** Deduplicate by the response's own identifier. State in `TELEMETRY.md` how duplicates appear in the data and how the collector removes them. The probe of section 7 validates this and the compaction count before any experimental data is collected.
- **All attributable usage.** Main session and every subagent, with tokens by type (output, input, cache read, cache write) and by model.
- **Missing data is reported as missing.** Each metric carries a status: `ok`, `incomplete` (with the reason) or `unavailable`. A total that lacks some subagent's usage is `incomplete`.
- **Model identifiers.** Report the model identifier recorded in each response. Report separately the alias the operator selected and the alias the framework's configuration requested for reviewers. Do not treat an alias as an observation.
- **Effort.** If the transcripts expose the effort level, report it. If they do not, report "selected by the operator, not independently verified".
- **Time.** Report: `elapsed` (first to last timestamp); `owner_wait` (gaps between the end of a model turn and the next owner message); `quota_wait` and `operator_absence` (from the owner log); `session_time_excluding_waits` = elapsed minus owner wait, quota wait and operator absence. Do not call any of these compute time or active time. Model and tool latency are inside the last figure.
- **Owner inputs.** Chat messages after the first prompt, by type (answer, approval, "continue", other), plus actions outside the chat from the owner log.
- **Other counts.** Subagent launches by model; reviewer launches; web calls; every tool call that names a path outside the workspace, classified as permitted or forbidden under section 10.
- **Size.** From the final working tree against the run's start commit, **tracked and untracked files alike**, split by path into product code, tests, API description, and process files. Process files are whatever DevHarness or the session wrote that is not product. The files of the initial installation are not in this count; they are reported once, from `WORKSPACES.md`.

`lab/bin/evaluate.sh <run>`: copy the captured final tree, with its untracked files, to a scratch folder; apply `prepare-tree.sh`; then record in `evaluation.json`: build result; `go vet`; the run's own test suite; the sealed regression suite; the sealed acceptance tests by id and by requirement; then call `collect.py`. Same tool versions for every run.

`lab/bin/evaluate-all.sh`: run `evaluate.sh` for the four runs in order.

`lab/bin/report.py`: writes `lab/results/RESULTS.md` and `results.csv` and applies the decision rule of section 12 mechanically. It refuses to print Part 4 until the four evaluations exist and `lab/review/CONFIRMATIONS.json` says the review confirmations are complete.

Prove the pipeline once without touching the workspaces: evaluate the baseline (feature tests fail) and the reference (everything passes), and keep both outputs in `lab/protocol/PIPELINE-CHECK.md`.

### 10. Isolation

Write this section's content to `lab/protocol/ISOLATION.md`.

#### Permitted runtime access for a run

- its own workspace;
- Claude Code's own data for that session: its transcript and its subagents' transcripts (DevHarness reads the latter in its hooks), and the runtime configuration Claude Code needs to operate;
- the Go toolchain, the module cache and the build cache;
- system tools and system temporary folders;
- what DevHarness's hooks do by design, including the pinned verification command running outside the sandbox.

#### Forbidden locations

- the acceptance tests, the regression suite and the reference implementation;
- the lab, including its git repository, the vault and its scripts;
- any other workspace, and any captured run;
- transcripts and results of any other session, including the preparation session and the probe;
- the operator folder, and `~/.claude/history.jsonl`.

#### Mechanism

Evaluator material is kept out of reach of the development runs by file ownership. A run executes as the owner's normal user. Between sealing and unsealing, the material belongs to root in a folder no other user can enter. This is an operating-system boundary as long as the run cannot use `sudo` (preflight item 3).

Write three scripts. They are short, readable, and do nothing else. The owner reads them, then runs them in Terminal, outside Claude Code. Each one starts with `set -euo pipefail`, acts only on paths written out in full at its top, refuses to continue if one of them is missing or is a symbolic link, prints what it is about to do and waits for the word `yes`.

- `lab/bin/seal.sh`, run once with `sudo` after the probe check and the freeze:
  1. create `/Users/Shared/dhx-vault`, owner root, mode 700;
  2. install `capture.sh` and `unseal.sh` into `/Users/Shared/dhx-bin`, owner root, mode 755, so that the owner can call them with `sudo` and only root can change them;
  3. move into the vault: the whole lab folder with its git repository; the probe workspace; and every Claude Code data folder that belongs to the preparation session and to the probe session. You must find where those are on this machine (project transcripts, file history, and any other per-session store) and list the exact paths in the script;
  4. print what was moved and what remains under `~/Projects`, then run `sudo -k`.
- `/Users/Shared/dhx-bin/capture.sh <workspace>`, run with `sudo` after each run: archive the workspace as it is, with untracked files and its git data, together with that workspace's Claude Code data folders and the owner log; verify the archive; remove the workspace and those data folders from the user's space; print the archive's hash and nothing about quality; run `sudo -k`.
- `/Users/Shared/dhx-bin/unseal.sh`, run with `sudo` once, after the fourth capture: restore the lab to `~/Projects/dhx-lab` with the captured runs unpacked under `lab/runs/`, give everything back to the owner's user, and remove the vault and the script folder.

After sealing, the only experiment files in the user's space are the four workspaces and the operator folder. Each workspace disappears when its run is captured, so no later run can read an earlier implementation.

#### What is enforced and what is not

Write this, in these words, in `ISOLATION.md`:

- "Enforced by file ownership: the acceptance tests, the regression suite, the reference implementation, the lab's git history, the preparation and probe transcripts, and every captured run."
- "Procedural only: the operator folder, the prompt history file, and any copy of the protocol the owner keeps elsewhere. A run is told not to read outside its workspace, and the collector reports every tool call that names an outside path. Detection rests on text in the transcript: a path assembled inside a script could escape it."
- "Not covered: copies made by system backup or indexing services; a run that obtains administrator rights."
- "If passwordless sudo was active at preflight, all of the above is procedural."

Tell the owner in your final report to move any copy of the protocol or of this prompt that sits elsewhere on the machine (for example in Downloads) into the lab before sealing.

### 11. Review protocol

`lab/bin/export-for-review.sh`: after the four evaluations, export source and tests of each final tree, without history and without process files, into `~/Projects/dhx-review/W`, `X`, `Y`, `Z` in a random order, and write the key to `lab/sealed/review-key.txt`. The review folder also receives the baseline, `TASK.md`, and a copy of the server launcher from the acceptance harness with one example test.

`lab/protocol/REVIEW-PROMPT.md`: the prompt for one fresh session on Claude Opus 5.5, effort high, opened in `~/Projects/dhx-review/`. It receives none of the sealed tests and none of the evaluation results. It is not told how many configurations exist or what they are, and it is told not to read outside its folder. By then the lab is back in the owner's space, so this separation is procedural: `confirm-findings.sh` lists every tool call of the review session that names a path outside the review folder, and the report prints the list.

For each implementation it lists findings with file, line, one sentence of evidence and a severity. SERIOUS means a requirement of `TASK.md` can be violated. It judges only against `TASK.md`. For every SERIOUS finding it writes a black-box check in the style of the acceptance tests, quoting the sentence of `TASK.md` that is violated, and runs it on that implementation.

`lab/bin/confirm-findings.sh`: runs every such check on **all four** implementations and on the reference, and writes `lab/review/CONFIRMATIONS.json`: for each check, the requirement, the quoted sentence, and pass or fail per implementation. A SERIOUS finding with no check, or whose check does not fail on the implementation it was raised against, is recorded as unconfirmed. The file ends with `"complete": true` only when every SERIOUS finding has been processed.

### 12. Decision rule

Copy this section verbatim into `lab/protocol/DECISION-RULE.md`. Do not edit it. `report.py` implements it and nothing else.

#### Part 1. Experimental validity

1.1 A run is VALID unless one of these is established from the transcripts and logs: its main session was served by a model other than Claude Sonnet 5.5; it was continued in a different session; it read or wrote a forbidden location and the access succeeded. A failed attempt is reported and does not invalidate. Effort that the runtime does not expose is reported as not independently verified and does not affect validity.

1.2 An invalid run is reported in full. It is not replaced or repeated.

1.3 A run with status `stopped_at_budget`, `stopped_at_calendar_limit` or `abandoned`, and a run interrupted by the quota, is valid. It is evaluated as it stands and its status is printed with every result.

1.4 Parts 2 and 3 compare the valid runs only. If either configuration has fewer than two valid runs, the per-run figures are still printed, and the results of Parts 2, 3 and 4 are INCONCLUSIVE.

#### Part 2. Functional and security quality

2.1 A run has a **critical failure** if: (a) its tree does not build; (b) a regression test that passed at baseline and is not excluded fails or no longer compiles; (c) a critical acceptance test fails; (d) a check confirmed under 2.6 fails on it.

2.2 The **score** of a run is the number of acceptance tests it passes. A **requirement** (F1 to F6, S1 to S8) is MET by a run when every test of that requirement passes.

2.3 Quality result, first match:

- INCONCLUSIVE, if 1.4 applies.
- CRITICAL FAILURES IN BOTH CONFIGURATIONS, if at least one run of each configuration has a critical failure. Every failure is listed per run. This result does not rank the configurations and is not evidence that they are equal.
- B BETTER, if no B run has a critical failure and at least one A run has one.
- A BETTER, if no A run has a critical failure and at least one B run has one.
- With no critical failure in any run: B BETTER if the lower B score exceeds the higher A score by 3 or more; A BETTER if the lower A score exceeds the higher B score by 3 or more.
- Otherwise NO QUALITY DIFFERENCE DETECTED.

2.4 NO QUALITY DIFFERENCE DETECTED means that this pilot did not detect one. It is not proof of equivalence.

2.5 The margin of 3 tests depends on how the requirements were divided into tests. The report prints, for every run, which requirements are MET and which are not, beside the scores.

2.6 A SERIOUS review finding counts only when a black-box check demonstrates a violation of a sentence of `TASK.md`. Every such check is run on all four implementations and on the reference. An implementation that fails it has a critical failure under 2.1(d), whichever implementation the finding was first raised against. A check that the reference also fails is reported with that fact; it still counts, because the reference is not the specification.

#### Part 3. Operational efficiency

3.1 Measures, each the mean over the valid runs of a configuration: T, output tokens of all models, main session and subagents; N, session time excluding waits; M, owner inputs.

3.2 Rt = T(B) / T(A). Rn = N(B) / N(A). dM = M(B) - M(A).

3.3 A measure whose status is `incomplete` or `unavailable` for any valid run is UNAVAILABLE for the comparison and is left out. A ratio with a zero denominator is UNDEFINED and is left out. Both are printed as such.

3.4 Efficiency result over the measures that remain, first match:

- INCONCLUSIVE, if 1.4 applies.
- UNAVAILABLE, if none remains.
- MIXED, if at least one of (Rt > 1.25, Rn > 1.25, dM > 2) holds and at least one of (Rt < 0.8, Rn < 0.8, dM < -2) holds.
- B COSTLIER, if at least one of (Rt > 1.25, Rn > 1.25, dM > 2) holds.
- A COSTLIER, if at least one of (Rt < 0.8, Rn < 0.8, dM < -2) holds.
- SIMILAR otherwise.

The result is marked PARTIAL when any measure was left out.

3.5 Secondary criterion, used only in Part 4: the cost of B is PROPORTIONATE if every remaining measure satisfies Rt ≤ 3, Rn ≤ 3, dM ≤ 10. Otherwise it is DISPROPORTIONATE.

#### Part 4. Engineering interpretation

Produced only after the four evaluations and the confirmation of review findings are complete. First match:

- INCONCLUSIVE, if Part 2 is INCONCLUSIVE.
- NEITHER CONFIGURATION MET THE CRITICAL REQUIREMENTS, if Part 2 is CRITICAL FAILURES IN BOTH CONFIGURATIONS.
- DEVHARNESS DID WORSE ON QUALITY, if Part 2 is A BETTER, whatever Part 3 says.
- QUALITY GAIN, COST NOT MEASURED, if Part 2 is B BETTER and Part 3 is UNAVAILABLE.
- OVERHEAD JUSTIFIED ON THIS TASK, if Part 2 is B BETTER and the cost of B is PROPORTIONATE.
- QUALITY GAIN AT DISPROPORTIONATE COST, if Part 2 is B BETTER and the cost of B is DISPROPORTIONATE.
- OVERHEAD NOT JUSTIFIED ON THIS TASK, if Part 2 is NO QUALITY DIFFERENCE DETECTED and Part 3 is B COSTLIER.
- NO QUALITY DIFFERENCE DETECTED, DEVHARNESS CHEAPER, if Part 2 is NO QUALITY DIFFERENCE DETECTED and Part 3 is A COSTLIER.
- NO QUALITY DIFFERENCE DETECTED, COST MIXED OR NOT MEASURED, if Part 2 is NO QUALITY DIFFERENCE DETECTED and Part 3 is MIXED or UNAVAILABLE.
- NO DIFFERENCE DETECTED, if Part 2 is NO QUALITY DIFFERENCE DETECTED and Part 3 is SIMILAR.

The report always prints the results of Parts 1, 2 and 3 beside the interpretation, with every number behind them, so that the trade-off between quality and cost stays visible.

#### Part 5. Status of the result

5.1 The pilot is descriptive and exploratory. It is not a statistically validated benchmark.

5.2 With two runs per configuration, if the four runs were exchangeable and no ties occurred, complete separation in one specified direction would have probability 1/6, and in either direction 1/3. The fixed order A1, B1, B2, A2 does not establish exchangeability, so these figures are an orientation and not a significance level.

5.3 The result is reported whatever it is.

5.4 This rule is not changed after any experimental result has been observed.

Reported beside the rule and not part of it: discovery (for each of L1 to L5, whether the run asked, stated an assumption, or decided silently); every other measure of section 9; the installation overhead; quota interruptions; review findings that were not confirmed.

#### Testing the rule

Write `lab/bin/test_report.py`. It feeds `report.py` synthetic datasets and checks the printed result, with at least one dataset for: every clause of 2.3, 3.4 and Part 4; an invalid run; fewer than two valid runs in one configuration; a missing measure; a zero denominator; a run with each status of section 8; critical failures in both configurations; a confirmed finding that hits an implementation other than the one it was raised against. All must pass before the freeze. Keep the output in `lab/protocol/RULE-TESTS.md`.

### 13. Freeze, amendments and deviations

1. `lab/` is a git repository. When everything above is ready, commit the protocol, scripts, sealed material and validation outputs with the message `protocol: prepared, pending probe`. Print the hash.
2. `lab/protocol/AMENDMENTS.md` starts with the pre-execution amendments of 2026-12-03 listed at the end of this prompt. Copy them in.
3. `lab/bin/freeze.sh`, run by the owner after the probe check: it adds the probe output to `lab/protocol/PROBE-RESULT.md`, commits with the message `protocol: frozen before execution`, writes the hash, the commit time and a SHA-256 manifest of the sealed files to `lab/protocol/FREEZE.md`, and copies that file to the operator folder.
4. A change made after your preparation and before the freeze is an amendment: a new commit and a line in `AMENDMENTS.md` with the reason. A change after the freeze is a deviation: a line in `lab/protocol/DEVIATIONS.md` with the reason and the time. Nothing is corrected silently, and the decision rule is not touched after the freeze.

### 14. Your final report

In the chat, in this order:

1. Preflight results and anything that needs the owner.
2. Baseline commit, DevHarness commit, the commit `protocol: prepared, pending probe`.
3. The treatment as installed: settings, hooks, reviewer configuration, and whether the pinned verification call could be excluded from the sandbox.
4. Number of acceptance tests by kind and by requirement, the critical list, the reconciliation log in brief, regression exclusions with their justification.
5. Telemetry: which metrics are available, incomplete or unavailable, and how responses are deduplicated.
6. Rule tests: passed or not.
7. Deviations from this prompt, each with its reason.
8. What you could not verify.
9. A NEXT STEP block for the **probe**: model, effort, interface, the folder to open, what the person pastes, what to do during it, and the command to run afterwards.

Do not start the probe or any run. Do not open the workspaces in a session. Do not seal. Do not publish or push anything.

If the preparation outgrows one context, keep a log in `lab/protocol/PREP-LOG.md` and continue from it. Do not shorten the validation in section 5 to save effort.

## Part III. Resources, decisions and known weaknesses

### III.1 Estimated resources

| Step | Model | Elapsed | Output tokens |
|---|---|---|---|
| Preparation | Opus 5.5, high | 2 to 5 h | 0.4 to 1.0 M |
| Probe | Sonnet 5.5, medium, plus the framework's reviewers | up to 1 h | 0.1 to 0.4 M |
| A1, A2 | Sonnet 5.5, medium | 20 to 60 min each | 0.1 to 0.4 M each |
| B1, B2 | Sonnet 5.5, medium, plus the framework's reviewers | 2 to 6 h of budget time each | 0.5 to 1.5 M each |
| Evaluation scripts | none | 15 to 30 min | 0 |
| Review | Opus 5.5, high | 30 to 60 min | 0.1 to 0.25 M |

Owner actions outside the runs: one probe session, the probe check, the freeze, six commands with administrator rights (one to seal, four captures, one to unseal).

Basis: the earlier project-rules run (67 min, 0.46 M) built a larger feature; the earlier framework runs took 23 h and 5 h at 1.3 to 1.4 M. No run of the framework on a task of this size exists, so the B figures are the least certain. Subscription usage cannot be derived from tokens. The preparation estimate rose against version 1 because of the probe material, the isolation scripts and the rule tests.

### III.2 Decisions

- "DevHarness" means the complete v0.3.3-alpha package, Unified profile, at commit `656d338bf443ffd8aa87e72c3ea8e6275ed7b1c9`, installed by its own bootstrap and not modified.
- Codebase `gotify/server` at tag `v3.1.1`; task: read-only application sharing, backend and API only.
- Four runs, order A1, B1, B2, A2. No expansion without the owner's approval.
- Main model Claude Sonnet 5.5 at medium effort for all four runs, auto mode for permissions. The framework's reviewer agents and settings in B runs are part of the treatment.
- Preparation session: Claude Opus 5.5 at high effort. Review session: Claude Opus 5.5 at high effort.
- Every tested requirement is in the single run prompt, identical for the four runs. Five latent product decisions (L1 to L5) are kept out of the prompt, are not tested, and are reported separately as discovery.
- The owner's answers are scripted in advance. Test results stay in the vault until the fourth run is captured.
- The thresholds of the decision rule (1.25 and 0.8, 2 and -2, 3, 10) and the margin of 3 tests were chosen by the designer. They are arbitrary, they are secondary engineering criteria, and they are fixed before any run.
- Evaluator material is isolated by file ownership (a root-owned vault) on the owner's single machine. A separate operating-system account for the runs was considered and not chosen: it would remove the remaining procedural items, at the cost of a second Claude Code and toolchain setup.

### III.3 Assumptions and known weaknesses

- The pilot is descriptive and exploratory. With two runs per configuration it cannot support a statistical claim.
- B runs differ from A runs in more than instructions: sandbox, compaction window, hooks, permission rules, reviewer agents. Any difference is a property of the package.
- The operator is not blind to the configuration and takes more actions in B runs: the framework asks discovery questions, needs the kickoff file saved and may ask for overrides. Each action is counted.
- Isolation is enforced for the tests, the reference, the lab history, the preparation and probe transcripts and the captured runs. It is procedural for the operator folder, the prompt history file and the review session. It does not hold if a run obtains administrator rights.
- Whether Go builds and tests work under the framework's sandbox on this machine is not known. The probe establishes it. If the treatment is not operational as shipped, the protocol is not frozen and the owner decides.
- The format of Claude Code's session transcripts has not been verified. The preparation session checks it on real transcripts, and the probe validates response deduplication and the compaction count. A metric that cannot be derived is reported as unavailable, and the efficiency result is then partial.
- The effort level may not be recorded by the runtime. It is then reported as selected by the operator and not independently verified.
- The margin of 3 tests depends on how requirements were divided into tests. Requirement-level outcomes are printed beside the scores.
- A review check is written after the reviewer has seen the implementations. It counts only if it quotes a sentence of the task specification, and it is applied to all four implementations.
- No run of the framework on a task of this size exists. The resource figures for B runs are the least certain.
- The framework is already retired from the owner's toolkit. The result has evidential value for the published case study and does not change the toolkit.
- Not addressed: one task, one codebase, one model, four runs, a reviewer from the same vendor.
- The commit time of the freeze is recorded by the owner's own machine. No third-party timestamp of the frozen protocol has been arranged.
