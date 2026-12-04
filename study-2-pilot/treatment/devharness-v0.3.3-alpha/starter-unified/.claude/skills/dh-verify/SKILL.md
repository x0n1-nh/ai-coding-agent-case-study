---
name: dh-verify
description: Evidence before completion claims. Use before saying the work is done, fixed or passing, and to close it with dh verify, dh accept and dh complete.
---
<!--
Adapted from https://github.com/obra/superpowers
Original path: skills/verification-before-completion/SKILL.md
Commit: 22f0b463e7a5e579904dd6211a520321035526f7
License: MIT. Copyright (c) 2025 Jesse Vincent
Changes: PROVENANCE.md (DevHarness repository). License text: .devharness/THIRD-PARTY-NOTICES.md
-->

# Verification Before Completion

## Overview

**Core principle:** Evidence before claims, always.

## The Iron Law

```
NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE
```

Applies to completion claims about the work, not to all wording. If you haven't run the check since the last change, you cannot claim it passes.

## Sequence (`dh` = `python3 .claude/hooks/dh.py`)

1. Verify and baseline: [pinned.md](pinned.md). Read the output: exit code, failures, test count.
2. `dh accept AC-n --run "<cmd>"`, or `--evidence evidence/<file>` naming AC-n, per criterion.
3. Tick `tasks.md`, then run the review gates (`dh-review`, `dh-secure`).
4. `dh complete`. Give the owner the summary line it prints, unchanged, then say in plain language what they can now do and what remains risky. The gate table stays technical detail. A later file change reopens the work.

If `/verify` is listed in this session, use it to watch the change run; otherwise start the app or call the changed entry point yourself and save the observed output under `evidence/`. Log which ran in `PROJECT_LOG.md`. Neither replaces `dh verify`.

## Common Failures

| Claim | Requires | Not Sufficient |
|-------|----------|----------------|
| Tests pass | Test command output: 0 failures | Previous run, "should pass" |
| Build succeeds | Build command: exit 0 | Linter passing, logs look good |
| Bug fixed | Test original symptom: passes | Code changed, assumed fixed |
| Regression test works | Red-green cycle verified | Test passes once |
| Agent completed | VCS diff shows changes | Agent reports "success" |
| Requirements met | Line-by-line checklist | Tests passing |

## Rationalization Prevention

| Excuse | Reality |
|--------|---------|
| "Should work now" | RUN the verification |
| "I'm confident" | Confidence ≠ evidence |
| "Just this once" | No exceptions |
| "Linter passed" | Linter ≠ compiler |
| "Agent said success" | Verify independently |
| "Partial check is enough" | Partial proves nothing |

## Key Patterns

**Tests:**
```
✅ [Run test command] [See: 34/34 pass] "All tests pass"
❌ "Should pass now" / "Looks correct"
```

**Regression tests (TDD Red-Green):**
```
✅ Write → Run (pass) → Revert fix → Run (MUST FAIL) → Restore → Run (pass)
❌ "I've written a regression test" (without red-green verification)
```

**Requirements:**
```
✅ Re-read plan → Create checklist → Verify each → Report gaps or completion
❌ "Tests pass, phase complete"
```

**Agent delegation:**
```
✅ Agent reports success → Check VCS diff → Verify changes → Report actual state
❌ Trust agent report
```
