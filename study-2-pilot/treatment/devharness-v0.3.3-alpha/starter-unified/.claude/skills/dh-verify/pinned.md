# Pinned verify and baseline

DevHarness text. `dh` = `python3 .claude/hooks/dh.py`.

## Pinned command and baseline

- The owner's saved kickoff pins the test command (`verify_command`). Run it with the exact line `dh status` shows, **alone in its own call**: no `&&`, `;`, pipe, redirect or `cd`. Only that exact text may leave the sandbox; anything else stays inside it. Never edit sandbox or permission settings, and never ask the owner to.
- `dh verify --command` names its own command: it stays sandboxed and, when a command is pinned, its record is **unpinned** and satisfies no gate. With nothing pinned, use `dh verify --declared`. A command that reports no test count: `dh reclassify --no-count-reason "..." --reason "..."`.
- A different command means the owner saves a new kickoff; earlier verification records then stop counting.
- **Baseline** (bounded and architectural): before the first product change run the pinned line once; `dh` records it as the baseline. (`dh baseline` does the same inside the sandbox.) Planning files under `openspec/` and the kickoff may change first.
- **If the baseline fails, do not start building.** Tell the owner in plain words what fails and why. Propose either fixing the environment (name what is needed) or a narrower command that leaves the named checks out. For the second, put the new `verify_command` and a `verify_limits` line with the reason, each on one line, in a complete `OWNER-KICKOFF.draft.md`; only the owner's saved copy decides. Say what will then stay unchecked and what that means for the users. The gate still needs exit code 0: never wrap a command so that failures pass. Every completion statement then says which checks cannot run on this computer.

With nothing pinned, "verify" in [SKILL.md](SKILL.md) means `dh verify --declared`.
