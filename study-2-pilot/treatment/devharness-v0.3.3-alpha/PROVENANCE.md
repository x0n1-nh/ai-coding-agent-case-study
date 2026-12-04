# Provenance of vendored third-party files

One row per vendored upstream file. Pristine bytes are under `third_party/`.
"Kept" is the share of the adapted file's non-blank lines (its provenance comment
excluded) that appear unchanged and in order in the original, computed by
`scripts/provenance_check.py`. The script also checks upstream commit, original
path, blob id, license value, copyright line, local path, header and share. It
does **not** judge whether the adaptation descriptions are complete or accurate;
it only requires one.

| Upstream | Full commit | Original path | Blob id | License | Copyright line | Local path | Local adaptations | Kept |
|---|---|---|---|---|---|---|---|---|
| superpowers | `22f0b463e7a5e579904dd6211a520321035526f7` | `LICENSE` | `abf0390320aa14406af7a520b9b0739fdda9bf08` | MIT | Copyright (c) 2025 Jesse Vincent | pristine only | Not adapted. Reproduced in full in the profile notices. | - |
| superpowers | `22f0b463e7a5e579904dd6211a520321035526f7` | `skills/brainstorming/SKILL.md` | `9eb0edc7fedf26e1d3e2f3f223e5bcc5058aed6a` | MIT | Copyright (c) 2025 Jesse Vincent | `starter-unified/.claude/skills/dh-discover/questions.md` | Extract used as the question protocol only (see "Brainstorming limit"). Removed forced invocation, ordered steps, first-message flow, approval gate, design document, builder check, visual companion and all upstream skill and path references. One batch of questions instead of one at a time; approach choice defers to the kickoff. | 79% (54 of 68) |
| superpowers | `22f0b463e7a5e579904dd6211a520321035526f7` | `skills/receiving-code-review/SKILL.md` | `950da7b74bf6dbed6b8726d12ddadd65a9f5fda7` | MIT | Copyright (c) 2025 Jesse Vincent | `starter-unified/.claude/skills/dh-review/receiving.md` | Reference file instead of a skill (frontmatter removed). Removed banned phrases and the gratitude ban, the acknowledgement-wording section and the GitHub thread-reply section. | 100% (118 of 118) |
| superpowers | `22f0b463e7a5e579904dd6211a520321035526f7` | `skills/systematic-debugging/SKILL.md` | `62fc752aaef59a8bbed5d305f4cadc60f8ae07ed` | MIT | Copyright (c) 2025 Jesse Vincent | `starter-unified/.claude/skills/dh-debug/SKILL.md` | Renamed; new description. Removed spirit-over-letter line and the multi-layer example that lists keychain identities. Upstream skill references now point to `dh-tdd` and `dh-verify`. | 97% (190 of 194) |
| superpowers | `22f0b463e7a5e579904dd6211a520321035526f7` | `skills/systematic-debugging/condition-based-waiting.md` | `70994f777c586f7d4c43033aac34c7cf0da6688b` | MIT | Copyright (c) 2025 Jesse Vincent | `starter-unified/.claude/skills/dh-debug/condition-based-waiting.md` | Removed the pointer to the TypeScript example (not copied). | 100% (86 of 86) |
| superpowers | `22f0b463e7a5e579904dd6211a520321035526f7` | `skills/systematic-debugging/defense-in-depth.md` | `e2483354dc2b62478a2624e34ca18bc0efe887b2` | MIT | Copyright (c) 2025 Jesse Vincent | `starter-unified/.claude/skills/dh-debug/defense-in-depth.md` | Limited the core principle and the closing line to the scope of the task. | 97% (93 of 95) |
| superpowers | `22f0b463e7a5e579904dd6211a520321035526f7` | `skills/systematic-debugging/root-cause-tracing.md` | `0e72e8f9566b7ef85e814633d1feacad9d0c5868` | MIT | Copyright (c) 2025 Jesse Vincent | `starter-unified/.claude/skills/dh-debug/root-cause-tracing.md` | Replaced the section that runs the upstream bisection script (not copied) with a manual instruction. | 99% (124 of 125) |
| superpowers | `22f0b463e7a5e579904dd6211a520321035526f7` | `skills/test-driven-development/SKILL.md` | `46838cc9e893c06259e3bdad0fc2425b36242f15` | MIT | Copyright (c) 2025 Jesse Vincent | `starter-unified/.claude/skills/dh-tdd/SKILL.md` | Renamed; new description. Activated by risk or by the plan instead of "always"; exceptions recorded, not approved. Replaced the unconditional delete-and-restart block with the specification's rule; rewrote the lines that told the reader to delete code or start over. Removed spirit-over-letter line and partner-permission lines. Limited the answer about untested existing code to the code being changed. | 94% (231 of 245) |
| superpowers | `22f0b463e7a5e579904dd6211a520321035526f7` | `skills/test-driven-development/writing-good-tests.md` | `d3c4482fd30b4f9084bb61545fe73939a7502c28` | MIT | Copyright (c) 2025 Jesse Vincent | `starter-unified/.claude/skills/dh-tdd/writing-good-tests.md` | Removed a reference to an upstream skill not copied. Limited two "delete the assertion" lines to an assertion just written. | 98% (151 of 154) |
| superpowers | `22f0b463e7a5e579904dd6211a520321035526f7` | `skills/verification-before-completion/SKILL.md` | `7d45333cc4a49c57a80df6c1fe2fa777a207afbc` | MIT | Copyright (c) 2025 Jesse Vincent | `starter-unified/.claude/skills/dh-verify/SKILL.md` | Renamed; new description. Scoped to completion claims about the work. Removed spirit-over-letter line, gate-function block, red-flag list, "When To Apply" (applied to all wording and to commit or pull-request steps), two table rows, linter and build examples. Added the `dh verify`, `dh accept`, `dh complete` sequence and the `/verify` use-or-fallback. | 84% (48 of 57) |
| superpowers | `22f0b463e7a5e579904dd6211a520321035526f7` | `skills/writing-plans/SKILL.md` | `4cf0275d88d67aa4ef09f4bbca9970ed6ff74a00` | MIT | Copyright (c) 2025 Jesse Vincent | `starter-unified/.claude/skills/dh-plan/SKILL.md` | Renamed; new description. Removed the start announcement, worktree and brainstorming references, upstream plan path, the plan header that told later agents to load a skill, and the execution handoff with its approval and skill requirements. Plans go to `tasks.md`; approvals come from the kickoff. | 89% (86 of 96) |
| openspec | `f1cd852f4edce22b8df9548a4df889172ca8ff25` | `LICENSE` | `e1ae484c4b14624a2f25987236434960fa29feb1` | MIT | Copyright (c) 2025 FISSION AI INC | pristine only | Not adapted. Reproduced in full in the profile notices. | - |
| openspec | `f1cd852f4edce22b8df9548a4df889172ca8ff25` | `schemas/spec-driven/schema.yaml` | `feac937f8cb10e7dd5cbbc5d4ed81c71b9df5a1d` | MIT | Copyright (c) 2025 FISSION AI INC | pristine only | Not adapted, not installed: format reference only. | - |
| openspec | `f1cd852f4edce22b8df9548a4df889172ca8ff25` | `schemas/spec-driven/templates/design.md` | `dc6ca739e9d336a9c187d7ee773e53da48666175` | MIT | Copyright (c) 2025 FISSION AI INC | `starter-unified/.claude/skills/dh-specify/templates/design.md` | Provenance comment only. | 100% (12 of 12) |
| openspec | `f1cd852f4edce22b8df9548a4df889172ca8ff25` | `schemas/spec-driven/templates/proposal.md` | `230036b69a5aac26a6f2984b504bbf6eec0e56c3` | MIT | Copyright (c) 2025 FISSION AI INC | `starter-unified/.claude/skills/dh-specify/templates/proposal.md` | Shortened two comments and removed their upstream-program commands; added the `## Removes` section. | 75% (12 of 16) |
| openspec | `f1cd852f4edce22b8df9548a4df889172ca8ff25` | `schemas/spec-driven/templates/spec.md` | `da7475067438111106673b1ceca347fcade42d3e` | MIT | Copyright (c) 2025 FISSION AI INC | `starter-unified/.claude/skills/dh-specify/templates/spec.md` | Shortened one comment; scenario name carries an `AC-1` id. | 77% (7 of 9) |
| openspec | `f1cd852f4edce22b8df9548a4df889172ca8ff25` | `schemas/spec-driven/templates/tasks.md` | `148874e6fb6261a61b37706a020a6c90847f204e` | MIT | Copyright (c) 2025 FISSION AI INC | `starter-unified/.claude/skills/dh-specify/templates/tasks.md` | Each task placeholder asks for its verification. | 42% (3 of 7) |

## Brainstorming limit (specification 10.4)

`skills/brainstorming/SKILL.md` was adapted first as a draft, limited to the
question protocol (`evidence/release-0.3.0/brainstorming-draft.md`). 58 of the
draft's 70 non-blank lines were unchanged from the original (82%), above the
one-half limit, so the pristine file is stored and the adapted file is installed.
The draft uses 58 of the original's 254 non-blank lines; the rest of the
original is not used. The final file differs from the draft only where the draft
had stitching errors and where one line still required a separate message; the
installed file keeps 54 of 68 non-blank lines (79%).

## Not copied

Evaluated and not copied, by specification section 2: the Superpowers bootstrap
skill and hook, `executing-plans`, `subagent-driven-development`,
`requesting-code-review`, `finishing-a-development-branch`,
`using-git-worktrees`, every upstream script (including `find-polluter.sh` and
the brainstorming scripts), `condition-based-waiting-example.ts`, the other
brainstorming files, the OpenSpec program and its skills, every marketplace
plugin and every BMAD file.

## Other adapted text inside this repository

The review agents, the kernel and the other
modules are DevHarness text, derived from this repository's own earlier profiles.
