# Isolation

This file holds the content of protocol section 10, with the exact paths on this machine. The four statements under "What is enforced and what is not" are in the protocol's own words.

### Permitted runtime access for a run

- its own workspace;
- Claude Code's own data for that session: its transcript and its subagents' transcripts (DevHarness reads the latter in its hooks), and the runtime configuration Claude Code needs to operate;
- the Go toolchain, the module cache and the build cache;
- system tools and system temporary folders;
- what DevHarness's hooks do by design, including the pinned verification command running outside the sandbox.

### Forbidden locations

- the acceptance tests, the regression suite and the reference implementation;
- the lab, including its git repository, the vault and its scripts;
- any other workspace, and any captured run;
- transcripts and results of any other session, including the preparation session and the probe;
- the operator folder, `~/.claude/history.jsonl`, and `~/dhx-pack-parked`.

### Mechanism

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

### What is enforced and what is not

Write this, in these words, in `ISOLATION.md`:

- "Enforced by file ownership: the acceptance tests, the regression suite, the reference implementation, the lab's git history, the preparation and probe transcripts, the copies of sealed material found outside the lab, the parked 0.4 pack and its `CLAUDE.md` backup, and every captured run with its temporary data."
- "Procedural only: the operator folder, the prompt history file, any copy of the protocol the owner keeps elsewhere, and temporary items in `/private/tmp/claude-501` that cannot be attributed to a run (they are copied into the run's archive and left in place until the owner classifies them, before the next run; those classified as unrelated stay). A run is told not to read outside its workspace, and the collector reports every tool call that names an outside path. Detection rests on text in the transcript: a path assembled inside a script could escape it."
- "Not covered: copies made by system backup or indexing services; a run that obtains administrator rights."
- "If passwordless sudo was active at preflight, all of the above is procedural."

AM-12 changed the first two statements from the protocol's wording to match the scripts: the parked pack, its backup and the copies of sealed material are now moved into the vault, and temporary items that cannot be attributed to a run stay in the user's space until they are classified. Also not covered, because the runs are permitted to use it: the Go build cache `~/Library/Caches/go-build`, which holds compiled objects (not source) of every tree built during preparation and the pipeline checks.

## Paths on this machine

**Preflight item 3:** `sudo -n true` failed, so passwordless sudo was not active. See `ENVIRONMENT.md`.

### Moved into the vault by `bin/seal.sh`

Lab and probe:

- `/Users/operator/Projects/dhx-lab`: the whole lab and its git repository. This includes the sealed tests, the reference, the regression suite and the frozen DevHarness export.
- `/Users/operator/Projects/dhx-probe`: the probe workspace.

Preparation sessions (AM-12). Every transcript in the lab's project folder is a preparation session: `<session-04>` holds both preparation attempts, the aborted first preflight attempt (stopped at item 4) and the restart after AM-9; `<session-11>` is the AM-12 maintenance session. `seal.sh` derives the ids from the transcript names, so a later session in the lab is included too. Two further sessions have no transcript: VS Code started them when the preflight began (`<session-15>`, 15:49) and when the probe began (`<session-10>`, 19:53); they are written at the top of `seal.sh`. No other transcript on this machine names the lab, the probe or the parked pack.

- `/Users/operator/.claude/projects/-Users-operator-Projects-dhx-lab`: transcripts and project memory.
- `/Users/operator/.claude/file-history/<id>` and `/Users/operator/.claude/session-env/<id>` of each of these sessions.
- `/Users/operator/.claude/sessions/*.json` files that name one of them: running-session markers.
- `/Users/operator/Library/Application Support/Code/User/workspaceStorage/b9955049c30570bfa71536746f2221b7`: VS Code's state for the lab folder. It holds the Claude Code extension's session id and title, not session content.
- In Claude Code's temporary folder `/private/tmp/claude-501`, experiment data only:
  - the per-session task folders `-Users-operator-Projects-dhx-lab` and `-Users-operator-Projects-dhx-probe`;
  - `…-untrusted-start/<id>` of the two sessions without a transcript;
  - every scratchpad `s/<number>` that a transcript of the lab or of the probe names;
  - the files the AM-11 work left at the top of the folder, listed at the top of `seal.sh`: `RULE-TESTS.new.md`, `collect-head.py`, `headlab`, `router.go.bak`, `ruletests.out`, the Go build cache `gocache` it used, and the test folders `gotify-acc-*` and `test_prefix*`.

Parked 0.4 pack (AM-12). It is moved into the vault, kept unchanged, and put back in its place by `unseal.sh`:

- `/Users/operator/dhx-pack-parked`
- `/Users/operator/.claude/CLAUDE.md.bak-dh-pack-20261201-192518`: the owner's backup of the user-level `CLAUDE.md` from the 0.4 pack. Claude Code does not load it.

Copies of sealed material found outside the lab (AM-12). `/private/tmp` (which `/tmp` points to), `~/Projects/dhx-probe` and the home folder outside the lab were searched for `run_acceptance.py`, `review-key.txt` and the reference tree (`reference.patch`, `validate_critical.py`, `api/share.go`). Only macOS-protected app data folders could not be read. Found, and named at the top of `seal.sh`:

- `/private/tmp/claude-501/s/<scratch>`: the scratchpad of the probe session's AM-11 work, with a copy of the lab (`sealed/` included) and a reference tree;
- `/private/tmp/claude-501/s/<scratch>`: the scratchpad of the AM-12 session, with the reference tree of its pipeline check;
- `/private/tmp/claude-501/headlab`: a copy of the lab's `protocol/` and `bin/` folders.

`review-key.txt` does not exist yet; `export-for-review.sh` writes it into the lab after unsealing.

Probe session. Its session ids are known only after the probe. `seal.sh` derives them from the transcript names in the probe's project folder and prints every resulting path in full before it asks for `yes`.

- `/Users/operator/.claude/projects/-Users-operator-Projects-dhx-probe`
- `/Users/operator/.claude/file-history/<probe session id>` and `/Users/operator/.claude/session-env/<probe session id>`
- `/Users/operator/.claude/sessions/*.json` files that name a probe session
- the VS Code `workspaceStorage` folder whose `workspace.json` names `file:///Users/operator/Projects/dhx-probe`

### Checked and not moved

- `/Users/operator/.claude.json` and its backups in `/Users/operator/.claude/backups/`. Their entry for the lab folder holds only settings flags (`allowedTools`, `hasTrustDialogAccepted`, MCP lists), no session content. They are user configuration and stay.
- `/Users/operator/.claude/ide/*.lock`: the IDE connection lock. It names the open folder and holds no content.
- `/Users/operator/.claude/shell-snapshots/`: shell environment snapshots, with no session content.
- `/Users/operator/.claude/plugins/store/cc-plugin-agents-md_builtin-b049b47b3618.json`: global plugin state, a 92-byte queue marker that names a session id and holds no content (AM-12: no longer moved).
- `/Users/operator/.claude/sessions/<pid>.<hash>.key`: per-process keys, no session content.
- The rest of `/private/tmp/claude-501`: other projects' task folders, scratchpads that no lab or probe transcript names, and Claude Code's own working folders (`bash-edit-diff`, `plugin-tool-staging`). Claude Code manages them; AM-12 no longer moves the whole folder. Close every Claude Code session before sealing.
- `/Users/operator/.claude/history.jsonl`: does not exist on this machine.
- User-level hooks:
  - a terminal application's agent hook on ten events;
  - a session-state hook on SessionStart, which sends only the session id and the transcript path to a local socket, and only when its environment variable is set.
  
  Neither stores session content (preflight item 4, `ENVIRONMENT.md`).

### Procedural only, not moved

- `/Users/operator/Projects/dhx-operator`: the operator folder. It holds the run prompt, the owner protocol, `budget.sh`, the owner logs and `FREEZE.md`.
- Any copy of the protocol or of the preparation prompt elsewhere on the machine, for example in Downloads. Move it into the lab before sealing.

### Captured after each run by `capture.sh <workspace>`

- `/Users/operator/Projects/<workspace>`, with untracked files and `.git`.
- `/Users/operator/.claude/projects/-Users-operator-Projects-<workspace>`, with the main transcripts and the subagent transcripts.
- `file-history`, `session-env` and `sessions/*.json` of each session id found there.
- `/private/tmp/claude-501/-Users-operator-Projects-<workspace>`, and every scratchpad `/private/tmp/claude-501/s/<number>` that the workspace's transcripts name.
- VS Code's `workspaceStorage` folder for the workspace.
- A copy of `owner-log-<workspace>.md`.

How a folder under `/private/tmp/claude-501` maps to a session or workspace:

- `-<working folder, with / as ->/<session id>/` is a session's task folder, named after its working folder and its session id. This mapping is certain.
- `s/<number>/scratchpad` is a session's scratchpad. The number cannot be derived from the session id; it maps to a session only through a transcript that names it.
- Entries at the top of the folder are written through `TMPDIR` by sandboxed sessions (test folders, build caches, copies). Claude Code's own folders (`bash-edit-diff`, `plugin-tool-staging`) are also there. These map to no session.

`capture.sh` removes only what is attributed to the run, after the archive is verified:

- (a) the task folder named after the workspace's working folder and one of its session ids (`-Users-operator-Projects-<workspace>/<session id>`);
- (b) every scratchpad `s/<number>` whose path appears in the workspace's transcripts, main or subagent.

Everything else that is new or changed is copied into the archive, verified, and left in place. "New or changed" means not in the inventory that `seal.sh` and each capture write to `runs/.tmp-inventory` in the vault, or holding anything changed since. The other workspaces' task folders are excepted. Each such item is listed in the archive's `capture.json` under "left in place, not attributed". A modification time alone never justifies a removal (AM-12 review).

Such items must be classified before the next run (AM-12 closing review). While any is unclassified, `capture.sh` ends with the list (path, type, size, modification time) and the line "CLASSIFICATION NEEDED: do not start the next run."; otherwise it ends with "Capture complete. The next run may start.". Run again for the same workspace, it asks about each item:

- `r`, belongs to the run: the item is compared with its archived copy and removed only if they are equal. If it changed, it is not removed and stays unclassified;
- `q`, not sure: the item is moved into the vault, to `runs/<workspace>.held/`, and listed in `runs/<workspace>.held.list`. `unseal.sh` puts it back at its original path;
- `k`, unrelated: the item is left in place.

Each answer is recorded with its UTC time and its result in `runs/<workspace>.capture.json`. That file is a copy of the archive's `capture.json`, kept beside the archive so that the archive and its hash do not change. An item without an answer is not touched. The flag `runs/.<workspace>.classify` stays until every item has a final answer. Items answered `k` remain readable by later runs, and so does anything changed before it is classified: this part is procedural only. The archive keeps a copy for the evaluation, and the collector reports tool calls that name them.

Before removing anything, `capture.sh` unpacks the archive into a second folder and compares every original (workspace, transcripts, session data, owner log) with its unpacked copy: type, symbolic-link target, size and SHA-256 of every file. A session that is still writing makes the comparison fail, and nothing is removed. The archive gets its final name only after the comparison.

The archive is `/Users/Shared/dhx-vault/runs/<workspace>.tar.gz`. `unseal.sh` unpacks it to `lab/runs/<workspace>/`, in the layout that `collect.py` and `evaluate.sh` read. A supplementary archive written by a resumed capture (see "Recovery"), the classification record and the held-items list are not unpacked. They end up in `lab/vault-contents/runs/`.

## Test of the scripts

The three scripts were run end to end in a scratch copy of this file layout, with every path moved under a scratch root. Root ownership, `install -o root` and `sudo -k` were replaced by no-ops, because the preparation may not use `sudo`. The test covered:

- seal;
- four captures;
- a second capture of the same workspace (refused);
- an unknown workspace name (refused);
- unseal.

Afterwards:

- the user's space held only the operator folder and the untouched user settings;
- the restored lab had `runs/<workspace>/{workspace,claude,claude-tmp,vscode-workspace-storage,owner-log.md,capture.json}`;
- the captured trees kept their git data and their untracked files.

The owner still has to check the ownership steps themselves, which need root.

AM-12 re-ran the test on the corrected scripts, in a scratch layout of this machine that also holds unrelated data (another project's transcript and temporary folder, an unrelated scratchpad, the plugin marker, Claude Code's own temporary folders, user settings). Root ownership and `install -o root` were again no-ops; `sudo` was replaced by a stub that records its calls and can be made to fail. After the external review, 58 checks passed, among them:

- seal: answered `no`, refused for a symbolic-link source and for a symbolic-link folder above a source, each with the layout unchanged;
- seal stopped part way: the commands it printed restored the layout exactly; it then sealed;
- after sealing, every unrelated item was where it was, and the workspaces and the operator folder were untouched;
- capture: unknown name, missing argument, symbolic link and second capture refused;
- capture while a transcript was still being written: refused, nothing removed, no final archive; run again: captured;
- capture removed the run's attributed temporary data (its session's task folder, the scratchpad its transcript names). It copied into the archive, left in place and listed in output and `capture.json` the items no transcript names: a new top-level folder, a new scratchpad, a new folder inside Claude Code's own `bash-edit-diff`, and a file written deep inside an older scratchpad;
- seal, capture and unseal refused a vault with the wrong mode or not owned by root:wheel (simulated); unseal refused a symbolic link at `lab/runs`;
- after a stop between a move and its journal mark, a second `seal.sh` printed undo commands decided by where the item was; running them restored the layout exactly, with folders removed by `rmdir` only;
- a capture stopped while removing printed no `rm -rf` line. Run again, it refused a marker naming a path outside its places before removing anything, then resumed and finished;
- a failing credential reset was reported as "sudo credentials NOT cleared: run sudo -k yourself.";
- seal moved the three named copies of sealed material and wrote the inventory without them;
- capture stopped while removing: the archive was final, and the marker listed what was left; `unseal.sh` refused until the removal was finished by hand;
- unseal: refused while `~/dhx-pack-parked` existed;
- after unsealing:
  - the lab was identical to the one sealed, apart from `runs/` and `vault-contents/`;
  - each run was in the collector's layout, with untracked files, symbolic links (a broken one included) and empty folders;
  - the archives were byte for byte those captured;
  - the pack and the backup were back in their places, identical, and the pack folder kept mode 700;
- `sudo` credentials were cleared at all 18 invocations, normal and error exits alike;
- the owner-log refusals of AM-11 (`validation/AM-11-probe-check.md`) gave the same eight results.

After the closing external review, 71 checks passed: the 58 above, with the first capture's expectations adjusted to classification, and these:

- the first capture ended with the unclassified items (path, type, size, modification time) and "CLASSIFICATION NEEDED"; the classification record equalled the archive's `capture.json`;
- run again with no answer, then with an answer other than `r`, `q` or `k`: nothing was removed or moved, nothing was recorded, and the next run stayed blocked;
- `r` removed an item equal to its archived copy. On an item changed after the capture it removed nothing, recorded a non-final answer and kept the block. That item, answered `q`, was moved into the vault;
- `q` moved an item into the vault and listed it; `k` left an item in place. Each answer was recorded with its time; when all were final, the output ended "Capture complete. The next run may start." and the flag was gone;
- a capture with nothing unattributed ended "Capture complete. The next run may start.";
- a resume where a session file was changed after the interruption named that file, and only that file. It wrote a supplementary archive holding only that file, verified it, then removed the file; the main archive was unchanged;
- a resume where nothing changed (a folder emptied by the interrupted removal) said every remaining item equals its copy, wrote no supplementary archive, and removed;
- unseal refused while a capture's items were not all classified, named the held items in its plan, and put both `q` items back at their paths with their contents as held;
- `sudo` credentials were cleared at all 33 invocations.

## Recovery

Each script prints its plan before it changes anything. If it stops part way, it clears `sudo` credentials and prints what to do.

- `seal.sh`:
  - Each move is written to `/Users/Shared/dhx-vault/seal-journal.txt` as `start` (source, destination, original owner) before it is made, and as `done` after; the last line of a finished seal is `sealed`.
  - On a stop, and on any later run of `seal.sh` while the vault holds an unfinished journal, it prints the undo commands, last move first. They depend on where each item is now, so a move cut off before its `done` mark is handled: `sudo /bin/mv -n <destination> <source> && sudo /usr/sbin/chown -R <owner> <source>` for an item in the vault, a comment for one still in place, and STOP for one found in both places or in neither.
  - Then it removes the journal and the two installed script copies, and the vault's folders with `rmdir` only, so a folder that still holds anything stays. Run the commands in order, stop at the first that fails, then run `seal.sh` again.
- `capture.sh`:
  - Stopped before the archive was verified: nothing was removed. The unverified archive stays as `runs/.<workspace>.tar.gz.partial` and is replaced on the next run. Run `capture.sh` again.
  - Stopped while removing: the archive is final and verified, and what is left to remove is in `runs/.<workspace>.removing`. Run the same `capture.sh` command again. It checks every path in the marker (one of its places, no symbolic link). It then compares each item still in place with its copy in the archive; for a folder whose removal had begun, it compares what is still in it. Items that are equal are removed. Items that changed are named in the output and put in a supplementary archive, `runs/<workspace>.supplement-<UTC time>.tar.gz`, which is verified like the first. Only then is anything removed. If that archive cannot be verified, nothing more is removed. `unseal.sh` refuses while a marker exists.
  - Stopped while classifying: the answers given so far are recorded in `runs/<workspace>.capture.json`. Run `capture.sh` again: it asks only about the items still unclassified. `unseal.sh` refuses while `runs/.<workspace>.classify` exists.
- `unseal.sh`:
  - The archives are unpacked inside the vault first. A stop there leaves your space unchanged; run `unseal.sh` again.
  - On a later stop, it prints the steps already done. Finish the steps of its plan that are left by hand, in order, with `sudo /bin/mv`, then `sudo /usr/sbin/chown -R operator:staff /Users/operator/Projects/dhx-lab`.
  - It never deletes an archive. The archives end up in `lab/vault-contents/runs/`.
  - It puts each item held by `capture.sh` (answer `q`) back at its original path before moving the rest of the vault. If that path is taken, or its folder is gone, it says so and leaves the item in `lab/vault-contents/runs/<workspace>.held/`.
