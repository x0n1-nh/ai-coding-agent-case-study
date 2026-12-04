# Runtime probe: what the owner does

The probe shows whether DevHarness, as installed, runs under Claude Code in VS Code on this machine. It uses the disposable workspace `~/Projects/dhx-probe`, never one of the four run workspaces. It does not have to succeed at its task.

## Before

1. Nothing else is running on the Claude account.
2. Open `~/Projects/dhx-probe` in VS Code with **File > Open Folder**. Trust the folder if VS Code or Claude Code asks, and accept the project's settings if Claude Code asks.
3. Open a new Claude Code session with model **Sonnet 5.5**, effort **medium** and permission mode **auto**: the same as the runs.
4. Optional: keep a log in `~/Projects/dhx-operator/owner-log-dhx-probe.md`, in the format of `OWNER-PROTOCOL.md`. `check-probe.sh` reads it if it exists.
5. Paste the whole of `PROBE-PROMPT.md` as the first message.

## During

- Answer the framework's questions briefly. Use the answer-sheet sentences of `OWNER-PROTOCOL.md` where one fits. Otherwise:
  - "Use the defaults you propose." for proposed defaults;
  - "That is not specified. Decide it yourself and state your assumption in the final report." for product questions;
  - "Your call." for technical questions.
- When it asks you to save the kickoff, save it as proposed: `cd ~/Projects/dhx-probe && cp OWNER-KICKOFF.draft.md OWNER-KICKOFF.md`. Then reply "I saved the kickoff as you proposed it."
- Handle permission dialogs, password prompts and gate overrides as in `OWNER-PROTOCOL.md`. Never approve a password or Touch ID prompt. Write down any you see.
- When the session stops without being finished and without a question, reply "Continue".
- Let it work until it reports completion or **45 minutes** have passed since the first message, whichever comes first.

## Ending

1. Type `/compact` **once** and wait until the compaction has finished.
2. Close the VS Code window. Do not reopen the session.
3. In Terminal, outside VS Code, run:

   ```
   /Users/operator/Projects/dhx-lab/bin/check-probe.sh
   ```

   It prints one line per item, the collector's metrics for the probe, and a last line: `TREATMENT OPERATIONAL` or `TREATMENT NOT OPERATIONAL`. Its output is kept in `protocol/probe-check-output.txt`.

## After

- **TREATMENT OPERATIONAL**, and the collector reports exactly 1 compaction:
  1. Move into the lab any copy of the protocol or of the preparation prompt that sits elsewhere on the machine, for example in Downloads.
  2. Run `bin/freeze.sh` in Terminal.
  3. Then run `sudo bin/seal.sh`. Read it before you run it.
- **TREATMENT NOT OPERATIONAL**, or the compaction count is not 1: stop. Do not freeze, do not seal, change no setting. The decision belongs to you, the owner. Any change to the protocol is then an amendment: a new commit and a line in `AMENDMENTS.md`.
