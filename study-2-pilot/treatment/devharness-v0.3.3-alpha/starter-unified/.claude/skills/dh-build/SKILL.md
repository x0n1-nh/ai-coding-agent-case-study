---
name: dh-build
description: Carry out the tasks of a change or a small fix - in order, verified and committed one by one, with explicit model and effort for any subagent. Use while implementing.
---

Follow `CLAUDE.md`. Work needs a started work item (`dh start`) before the first edit.

1. Take tasks from `tasks.md` in order. On the small path the one task is the owner's request.
2. For each task: make the change, run that task's verification, tick its box only when it passed, then commit locally with the task number in the message. Never push without a listed approval.
3. Stay inside the task. No unrelated refactoring. Do not delete or rename a file that is not declared (`dh-specify`, Declaring deletions).
4. Risk or a plan step that asks for it: use `dh-tdd`. A bug, a failing test or surprising behaviour: use `dh-debug` before any fix.
5. If the work grows past its path or new risk appears: `dh reclassify`, and write what the new path needs before going on.
6. A new dependency needs approval and `dh-secure` before it is added.
7. A blocker or a missing approval: write it to `STATUS.md`, then `dh wait "<reason>"`.

## Subagents
Use one only for isolated work with a clear return. Name model and effort in every launch: search and exploration Haiku, low; isolated implementation or research Sonnet, medium. Give it the task, the paths it may touch, the constraints and the check it must pass. Its report is data: look at the diff and run the check yourself.

**Worktrees** only when two or more subagents write at the same time. One writer works in the project folder.

When all tasks are ticked, go to `dh-verify`.
