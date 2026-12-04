---
name: dh-design
description: Design a new project, several components or a design change - design.md, short decision records, a threat model, and the design review gate. Use on the architectural path before building.
---

Follow `CLAUDE.md`. The change folder comes from `dh-specify`.

## Decisions for the owner
Every question that asks the owner to choose gives: your recommendation and why; what changes for the owner (cost, time, effort); what changes for the owner's users; and what DevHarness will do if the owner does not decide. A purely technical choice is yours: make it and record it; do not ask. Never offer a residual technical risk for acceptance: state each with its consequence in plain words and one label: **handled**, **acceptable for a prototype**, or **needs expert review before real use**. Ask about a risk only if it has a product consequence: cost, data, users, or something that cannot be undone.

## Write
1. `design.md` from [../dh-specify/templates/design.md](../dh-specify/templates/design.md). Fill **Context**, **Goals / Non-Goals**, **Decisions** and **Risks / Trade-offs**; `dh complete` refuses empty sections. Show components, interfaces, data, failure and recovery, and how it will be verified and rolled back.
2. A decision record for each choice that is costly to reverse, from [templates/decision-record.md](templates/decision-record.md), inside **Decisions** or as `decisions/<n>-<name>.md` in the change folder.
3. `threat-model.md` from [templates/threat-model.md](templates/threat-model.md). All four sections must say something specific. "No threat" needs its reason. Under **Residual risks** give each its plain-words consequence and one of the three labels above; the owner accepts none of the technical ones.

## Design gate
1. Finish both files first. Editing either after the review makes the receipt stale: unless you are fixing a FAIL (recheck), it needs a new design review.
2. `dh expect design`, then launch `dh-critical-review` with model = the kickoff's `strategic_model` (opus or fable; opus if none) and effort high. The strategic model replaces Opus; do not launch both. If it is unavailable or a usage-credit or billing prompt appears, decline and use Opus: `dh` records the substitution and the owner's line says so. Nothing lighter than Opus satisfies the gate; if Opus is unavailable too, `dh wait` and tell the owner in plain language.
3. Give the reviewer the specifications, both files, the constraints and one question per concern, not your reasoning.
4. Save nothing yourself: the hook records the receipt and the report. If `dh status` says the report was not exposed, run `dh save-report <receipt> --file <path>` with the report unchanged.
5. Decide every finding (`dh-review`). A FAIL marked `fix` needs a recheck after the design files change.

**One full review.** After it, `design.md` and `threat-model.md` change only to fix a FAIL, and the recheck covers that fix alone. A CONCERN or NOTE rarely needs either file: decide `defer` or `reject` with the reason, or record the refinement as a task. If a change beyond the recheck is truly needed, make it, and ask for the second full review with `dh expect design --reason "<what changed>"`. `dh` refuses a second review when nothing changed beyond the first.

The harness checks the order of nothing: designing before building is your responsibility, not a gate.
