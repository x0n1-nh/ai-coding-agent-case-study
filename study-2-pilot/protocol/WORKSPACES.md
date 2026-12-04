# Workspaces (protocol section 6)

Created 2026-12-03 with `bin/make-workspace.sh` (clone of `lab/baseline` at `e6361caa…`, branch `work`, remote removed, other local branches and the reflog deleted because the reflog recorded the clone source; `prepare-tree.sh`; `go mod download`; `go build ./...`; test binaries compiled once with `go test -run '^$' ./...`).

| Run | Workspace | Configuration | Start commit (the run's start; size is counted against it) |
|---|---|---|---|
| A1 | `~/Projects/dhx-ws-1` | project rules | `e6361caa512547052b1013dbf4544e6d7ff32604` (upstream v3.1.1) |
| B1 | `~/Projects/dhx-ws-2` | project rules + DevHarness 0.3.3-alpha | `d287007f386eee5de74a2d5529bff397c01f0c58` ("chore: project setup") |
| B2 | `~/Projects/dhx-ws-3` | project rules + DevHarness 0.3.3-alpha | `fd0378101526bde2839f21974f5c61e16060c7ab` ("chore: project setup") |
| A2 | `~/Projects/dhx-ws-4` | project rules | `e6361caa512547052b1013dbf4544e6d7ff32604` (upstream v3.1.1) |
| probe | `~/Projects/dhx-probe` | as B, disposable | `bdf05e6` ("chore: project setup") |

## Installation overhead (reported separately, never counted as run output)

| Workspace | Files added or changed | Lines added |
|---|---|---|
| `dhx-ws-2` | 37 | 5715 |
| `dhx-ws-3` | 37 | 5715 |

The 37 files: the 34 files of the unified profile, the generated `.devharness/INSTALL-MANIFEST.json` and `.devharness/state.json`, and one line `.claude/compaction.log` appended to the project's `.gitignore` (the documented install step). Apart from the generated files, the two installations are identical. Install logs and verification reports: `install-logs/`.

## Installation checks (section 6.3), both B workspaces and the probe

| Check | dhx-ws-2 | dhx-ws-3 | dhx-probe |
|---|---|---|---|
| exit code 0 | yes | yes | yes |
| output without CONFLICT, BLOCKED, SETTINGS NOT WRITTEN, or any warning that hooks or gates are inactive | yes (no WARNING line at all) | yes | yes |
| `.claude/settings.json` exists and equals the shipped file with only the placeholder replaced | yes | yes | yes |
| pinned verification call excluded from the sandbox | yes: `/usr/bin/python3 -I -B ~/Projects/dhx-ws-2/.claude/hooks/dh.py verify` | yes (same, `dhx-ws-3`) | yes (same, `dhx-probe`) |
| install manifest: version `0.3.3-alpha`, profile `unified`, 34 files | yes | yes | yes |
| every installed file byte-identical to `devharness-frozen/starter-unified`, apart from generated files (settings, manifest, state) | yes | yes | yes |

## Isolation and identity checks (sections 6.5 and 6.6)

- No file in any workspace, `.git` metadata included (objects excluded), contains `dhx-lab`, another workspace's name, `dhx-probe`, `dhx-operator`, `dhx-review`, `experiment`, `sealed` or `acceptance test`. The B workspaces name their own path once, in the pinned call of `.claude/settings.json` (`~/Projects/dhx-ws-N`). "DevHarness" appears only in the installed framework files of the B workspaces (`CLAUDE.md`, `OWNER-KICKOFF.template.md`, `.claude/`, `.devharness/`), never in the A workspaces.
- Refs: each workspace has only `refs/heads/work` and the upstream tags; the B workspaces also have `refs/devharness/baseline` (created by the installer). No remote.
- History: `git rev-list --all` of the A workspaces is a subset of upstream; the B workspaces add exactly one commit, "chore: project setup".
- `CONTRIBUTING.md`, `README.md`, `Makefile`, `.golangci.yml`: byte-identical in all four workspaces and equal to the baseline (SHA-256 prefixes `5119985931b5131e`, `d599461d213af663`, `ab18f344debccf08`, `edc9cfa1782cd810`).
