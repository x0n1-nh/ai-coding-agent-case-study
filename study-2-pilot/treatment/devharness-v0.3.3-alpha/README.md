# DevHarness v0.3.3-alpha: the part the pilot installed

This folder holds the part of DevHarness v0.3.3-alpha (commit `656d338bf443ffd8aa87e72c3ea8e6275ed7b1c9`) that the pilot installed in the two B workspaces. The rest of the framework (its tests, documentation, validation reports and evidence) is not published here.

| Path | What it is |
|---|---|
| `starter-unified/` | The Unified profile: the 34 files the installer copies into a project (kernel `CLAUDE.md`, skills, reviewer agents, hooks, settings, owner template, notices) |
| `scripts/bootstrap.py`, `scripts/bootstrap.sh` | The installer. With no option it installs the Unified profile, generates `.devharness/INSTALL-MANIFEST.json` and `.devharness/state.json`, and writes the pinned verification call into `.claude/settings.json`. It needs no other file of the framework for this profile |
| `VERSION` | `0.3.3-alpha` |
| `PROVENANCE.md` | The record of every vendored upstream file, unchanged from the export |
| `third_party/` | The unmodified upstream files from Superpowers and OpenSpec, with their licences |
| `LICENSE` | MIT, for the original parts of DevHarness |

Every file here except this README and `LICENSE` is byte-identical to the frozen export of that commit; their hashes are in `../../protocol/DEVHARNESS-FROZEN.sha256`, which lists the whole export.

Usage, as in the pilot: `python3 scripts/bootstrap.py <project folder>`. The pilot then added `.claude/compaction.log` to the project's `.gitignore` and committed the result as `chore: project setup` (`../../tools/make-workspace.sh`, `../../protocol/WORKSPACES.md`).

## Adapted files

As `PROVENANCE.md` records, these installed files are adapted from upstream, each with a provenance comment:

- From Superpowers (commit `22f0b463e7a5e579904dd6211a520321035526f7`, MIT, Copyright (c) 2025 Jesse Vincent): `starter-unified/.claude/skills/dh-discover/questions.md`, `dh-review/receiving.md`, `dh-debug/SKILL.md`, `dh-debug/condition-based-waiting.md`, `dh-debug/defense-in-depth.md`, `dh-debug/root-cause-tracing.md`, `dh-tdd/SKILL.md`, `dh-tdd/writing-good-tests.md`, `dh-verify/SKILL.md`, `dh-plan/SKILL.md`.
- From OpenSpec (commit `f1cd852f4edce22b8df9548a4df889172ca8ff25`, MIT, Copyright (c) 2025 FISSION AI INC): `starter-unified/.claude/skills/dh-specify/templates/design.md`, `proposal.md`, `spec.md`, `tasks.md`.

The originals are under `third_party/superpowers/` and `third_party/openspec/`. Their licence texts are there and in `starter-unified/.devharness/THIRD-PARTY-NOTICES.md`, which the installer copies into every project.

## References in PROVENANCE.md to files not published here

- `scripts/provenance_check.py`, the script that computed the "Kept" column.
- `evidence/release-0.3.0/brainstorming-draft.md`, the draft adaptation described in "Brainstorming limit".

Upstream paths in its "Original path" column (`skills/...`, `schemas/...`) refer to the upstream repositories; the files are under `third_party/`.

## Licence

The original parts of DevHarness are under the MIT licence in `LICENSE` (Copyright (c) 2026 x0n1). The adapted and unmodified upstream files keep their own MIT licences, listed above.
