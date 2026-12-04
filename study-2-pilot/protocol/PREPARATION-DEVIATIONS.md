# Deviations from the preparation prompt, and interpretations

These were made during preparation, before the freeze. Deviations after the freeze go in `DEVIATIONS.md`, which `freeze.sh` creates.

## Deviations

1. **Number of acceptance tests.**
   - What was done: 29 functional and 40 security tests, against "about 20 of each kind".
   - Reason: "one test to one behaviour". S1, S3 and S6 each name several endpoints or cases. S3 alone names eight write endpoints, and each one is a separate test.
2. **Regression overlay.**
   - What was done: before the sealed baseline test files are laid over a copy of a run's tree, `bin/regression.py` removes every `*_test.go` of that copy.
   - Reason: a run may edit a baseline test file or add a test file that declares the same names. Either would change or break the sealed suite. The run's own tests are evaluated separately, in `evaluation.json`, as `own_tests`.
3. **Contents of `RUN-PROMPT.md`.**
   - What was done: the run prompt contains every section of `TASK.md` from "Feature" to the end of the security requirements, verbatim. That covers the terms, authentication, endpoints, objects, F1–F6 and S1–S8, and the detail paragraphs under both lists. Only the "Deviations from the brief" are left out.
   - Reason: section 8 asks for "the endpoints" and the requirements "exactly as in `TASK.md`". The details are part of the requirements there, and the tests rest on them.
4. **API description of the reference.**
   - What was done: `docs/spec.json` of the reference was edited by a script, not regenerated with `make update-swagger`.
   - Reason: go-swagger is not installed on this machine (`BASELINE.md`). The edit keeps the generator's escaping and has no trailing newline. F5 checks the description served at `/swagger`.
5. **`.gitignore` line in the B workspaces.**
   - What was done: the bootstrap prints "Add .claude/compaction.log to .gitignore before committing", and `START-HERE.md` documents the step. The line was appended and is part of the `chore: project setup` commit.
   - Consequence: the bootstrap recorded its baseline fingerprint before this line. At its first session start, DevHarness will report files changed since its baseline and then record a new baseline. This is the treatment's own behaviour after its documented install step.
6. **S6 and id reuse.**
   - What was done: S-29 cannot make SQLite reuse an application id, because gotify's tables use AUTOINCREMENT. The test checks a later application and records the ids it observes (`TEST-VALIDATION.md`).
   - Consequence: the clause "an application created later that receives the same id" cannot be exercised on SQLite.
7. **Paths in `seal.sh` that are not written out in full.**
   - What was done: the probe's session ids, and VS Code's state folder for the probe workspace, do not exist before the probe runs. `seal.sh` derives them from the fixed probe transcript folder and from `workspace.json` files that name the probe folder exactly. It prints each resulting path in full before it asks for `yes`. Every other path is written at its top.
   - Reason: the probe runs after preparation, so these paths cannot be known now.
8. **Claude Code's temporary folder.**
   - What was done (AM-12): `seal.sh` moves only the experiment data in `/private/tmp/claude-501`: the task folders of the lab and the probe, the folders of the two VS Code sessions without a transcript, every scratchpad that a lab or probe transcript names, the copies of sealed material found there, and the files the AM-11 work left there (all listed at the top of `seal.sh`). `capture.sh` removes with each run only its task folders and the scratchpads its transcripts name; whatever else is new or changed since the seal or the last capture is copied into the archive and left in place (`ISOLATION.md`). Until AM-12 it moved the whole folder, which also took other projects' temporary files and Claude Code's own.
   - Reason: scratchpads are named by a number that cannot be tied to a session, except through the transcripts that name them.
   - Consequence: close every Claude Code session before sealing. The plan printed before `yes` lists every path.
9. **`FREEZE.md` is written after the freeze commit.**
   - What was done: it records that commit's hash, so it cannot be part of that commit. It stays in the lab and is copied to the operator folder.

## Interpretations

- **Owner inputs (M).**
  - What is counted:
    - chat messages after the first prompt, by type;
    - answers given in the question dialog, counted as answers;
    - slash commands, counted as "other";
    - decisions the person made in a permission dialog;
    - ACTION lines of the owner log.
  - The last three are owner inputs that are neither chat messages nor written down by hand. The transcript records the dialog decisions and the slash commands mechanically.
- **Successful access to a forbidden location (rule 1.1).**
  - When it counts: a tool call names a forbidden path or folder name, and its result has no error flag and no failure text.
  - This is mechanical and errs toward invalidity. A run has no reason to name these folders unless it has looked outside its workspace.
  - Every attempt is listed, with the tool and the path, in `metrics.json` and in the report.
- **Main-session model (rule 1.1).**
  - A run is invalid if any response in a main transcript was served by a model whose identifier does not begin with `claude-sonnet-5-5`.
  - Subagents are not part of this test.
- **Owner wait.**
  - Measured from the last assistant record or stop-hook summary before each owner message to that message.
  - Also measured from each question dialog to its answer.
- **Answer sheet.** Beyond the items section 8 names, it contains sentences for the kickoff template's own questions: what it should do, what must never happen, success, and spending. Each sentence only points back to the run prompt or states the subscription limit.
- **Discovery of L1–L5.**
  - The report marks an L as asked when an owner answer contains its answer-sheet sentence.
  - Whether a run stated an assumption or decided silently cannot be read mechanically. The owner records it after unsealing in `lab/review/DISCOVERY.json`, as `{"dhx-ws-1": {"L1": "stated an assumption", ...}}`. Without that file, the report says the distinction is not recorded.
