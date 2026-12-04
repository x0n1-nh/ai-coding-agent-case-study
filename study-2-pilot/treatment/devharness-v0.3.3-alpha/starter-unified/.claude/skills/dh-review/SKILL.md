---
name: dh-review
description: The review gate and how to act on findings - when to review, dh expect, one reviewer, one round, a targeted recheck of FAIL fixes, dh decide. Use on the bounded and architectural paths, on risk, or when feedback arrives.
---

Follow `CLAUDE.md`. Before acting on any feedback, read [receiving.md](receiving.md).

## When
`dh status` shows whether the gate applies. Review after the last task, after any archive step, and after `dh verify` passes. Review a candidate once: finish it first.

## Optional first pass
If `/code-review` is listed in this session, you may use it for a first pass over the local diff, with no flag that posts or edits and never the `ultra` level; otherwise read your own diff in full against the acceptance ids: unmet criteria, missing failure handling, unrequested changes, tests that cannot fail. Log which ran. Neither satisfies the gate.

## Gate
1. Commit the candidate. Write the diff since the work started to `evidence/<work-id>/candidate.diff` (files under `evidence/` do not make results stale).
2. `dh expect code`, immediately followed by launching `dh-critical-review` with the model it prints (opus) and effort high. A lighter or unidentified model does not count. While it runs you may end the turn.
3. Give it the diff, the acceptance criteria, the evidence paths and the focus areas. Do not give it your reasoning or your verdict.
4. Change no file until it finishes; if anything changes, the receipt does not count.
5. The hook records the receipt and saves the report under `evidence/<work-id>/`. Only if `dh status` says the report was not exposed: save it unchanged and run `dh save-report <receipt> --file <path>`.

## Decide
`dh decide <finding> fix|reject|defer --reason "..."` for every finding; add `--receipt` if two reports share an id. A FAIL cannot stay undecided or deferred. Reject only with a reason that can be checked.

## Recheck
A recheck exists only for a FAIL decided `fix`, and it extends a review only when that FAIL was raised on files the review had seen. After fixing: run `dh verify` and the acceptance records again, then `dh expect recheck` and launch `dh-critical-review` (opus, high) with the FAIL findings and the whole diff since the reviewed candidate. One round of review; a recheck is limited to those fixes. Put nothing else in that diff: other changes after a review need a new review. **One full review per gate.** `dh` refuses another while the first (with its recheck) still covers the files. A second one is only for reviewed files that changed beyond the recheck's scope: `dh expect <kind> --reason "<what changed>"`, which is logged. A FAIL you reject in a code or security review is disclosed to the owner as needing expert review. At most two rechecks per work item: after that the work is `waiting_owner`, stays so across file changes, and only the owner decides what happens next.

If no receipt appears at all, the runtime may not expose them: report it and stop with `dh wait`. Only the owner may ask for `dh override`.
