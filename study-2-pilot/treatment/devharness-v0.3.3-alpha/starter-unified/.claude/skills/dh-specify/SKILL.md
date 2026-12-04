---
name: dh-specify
description: State what a change must do before building it - change folder, delta specifications and verifiable AC-n acceptance ids; also how to archive a finished change. Use on the bounded and architectural paths.
---

Follow `CLAUDE.md`. Open questions: one batch, as in [../dh-discover/questions.md](../dh-discover/questions.md).

## Decisions for the owner
Every question that asks the owner to choose gives: your recommendation and why; what changes for the owner (cost, time, effort); what changes for the owner's users; and what DevHarness will do if the owner does not decide. A purely technical choice is yours: make it and record it; do not ask. Never offer a residual technical risk for acceptance: state each with its consequence in plain words and one label: **handled**, **acceptable for a prototype**, or **needs expert review before real use**. Ask about a risk only if it has a product consequence: cost, data, users, or something that cannot be undone.

## Change folder
`openspec/changes/<name>/` (kebab-case). Tell `dh`: `dh start ... --change <name>` or `dh reclassify --change <name> --reason "..."`. Templates are in [templates/](templates/):

| File | Content |
|---|---|
| `proposal.md` | why, what changes, capabilities, **Removes**, impact |
| `specs/<capability>/spec.md` | the delta specification |
| `tasks.md` | tasks, each with its verification (`dh-plan`) |
| `design.md`, `threat-model.md` | architectural path (`dh-design`) |

## Delta format
A delta has any of `## ADDED Requirements`, `## MODIFIED Requirements`, `## REMOVED Requirements`, `## RENAMED Requirements`.
- Each requirement: `### Requirement: <name>`, then a SHALL or MUST statement of observable behaviour, then at least one `#### Scenario:` with **WHEN** and **THEN**.
- MODIFIED holds the whole updated requirement with all its scenarios.
- REMOVED states **Reason** and **Migration**. RENAMED uses FROM: and TO:.
- Behaviour only; libraries, class names and steps belong in `design.md` or `tasks.md`.

## Acceptance ids
Number criteria `AC-1`, `AC-2`, ... across the whole change and put each id in a spec file, normally in its scenario name. Each must be verifiable: name the command or observation that shows it. `dh complete` requires evidence for every id found in the specs, so do not mention ids there that are not criteria.

## Short form (bounded path)
`proposal.md` (a few lines under Why and What Changes, plus Removes), one `spec.md` with the new or changed requirements and their ids, and `tasks.md`. No `design.md`: if one is needed, the work is architectural.

## Declaring deletions
List every file the change deletes under `## Removes` in `proposal.md`, path in backticks (a folder ends in `/`), or declare it with `dh start --removes`. An undeclared deletion or rename blocks completion.

## Archive
Archiving changes files, so do it **after** the last task and **before** the final `dh verify`, acceptance records and reviews:
1. Merge each delta into `openspec/specs/<capability>/spec.md`: add ADDED, replace MODIFIED in full, delete REMOVED, rename RENAMED. A new capability's file starts with its Purpose.
2. Move the folder to `openspec/changes/archive/YYYY-MM-DD-<name>/` (today's date). `dh` still finds it there.
3. Never overwrite: if the target folder exists, stop and report.

This is a DevHarness procedure. The upstream OpenSpec program is not installed.
