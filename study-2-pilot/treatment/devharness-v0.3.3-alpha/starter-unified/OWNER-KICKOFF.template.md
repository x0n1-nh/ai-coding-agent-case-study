# Owner kickoff

This file and any brief it names are my instructions and approvals. I answer the questions under **Your answers** in my own words. DevHarness fills in the rest, with a reason for each choice. DevHarness only drafts `OWNER-KICKOFF.draft.md`; I save it as `OWNER-KICKOFF.md`.

## Your answers
No technical knowledge is needed. "I don't know" is a valid answer.

- What should it do? <your answer>
- Who is it for? <your answer>
- What must never happen? <for example: lost data, a stranger seeing private information, a surprise charge>
- What would make it a success? <how you will judge it>
- Limit on time: <how long DevHarness may work before it stops and reports>
- Limit on spending: <what it may cost; "nothing beyond my current subscription" is the safe answer>

## What saving this file approves
- DevHarness may read, create and change files inside this project, keep saved versions of its work on this computer, and run its own tests.
- DevHarness may look things up on the public web, up to the number on the `web_calls` line below, without putting any private information into a search. If you do not want this, write "no web research" under Things to treat as risky.
- **One command runs with your full access.** It is the test command on the verify_command line below. Saving this file lets that one command run on your computer outside the protection that normally limits DevHarness, so it can reach your files, your network and your other programs as you can. It runs the project's tests and scripts, which DevHarness writes and changes, so what happens inside the command can change without a new save from you. If that line says "none", every test stays inside the protection. Your app may still ask you to allow each run. A different command takes effect only when you save a new version of this file.
- Not approved: installing anything or using code made by other people; sending your information or the project anywhere; publishing; spending beyond my answer above; changing DevHarness's own safety rules; touching anything outside this project (the one command above can technically reach outside it; it is approved only to run the tests).
- Anything else needs a new decision from me. DevHarness asks once, in plain language: what it recommends and why, what changes for me and for my users, and what it will do if I do not decide.

## Choices DevHarness makes for me
DevHarness chooses these and records why. I do not need to change them. Each name starts its own line and its value stays on that line.

strategic_model: opus
  reason: the design review needs a strong model, and this is the one the other required reviews use
verify_command: <chosen by DevHarness: the project's test command, or none>
  reason: chosen from the project's own tests when the work starts; DevHarness writes the reason here
verify_limits: none
  reason: changes only if some checks cannot run on this computer; the text is then repeated in every completion statement
web_calls: 20
  reason: enough to check what already exists without open-ended research
review_launches: 6
  reason: one review for each required check and two repeat checks, with no open-ended review rounds

## Things to treat as risky
- DevHarness lists here, from my answers, anything that needs extra checking. I may add my own.

## Working rules
- Keep every evidence file inside this project under evidence/. Do not use the session scratchpad for anything the result depends on.
- Record the runtime version from "$CLAUDE_CODE_EXECPATH" --version (if the variable is unset, record UNKNOWN), and the interface in which a behaviour was observed.
- If any prompt mentions usage credits or billing, decline it. If the stronger model chosen for the design review is unavailable, the design review may use Opus; tell me when that happens. No review ever uses a model weaker than Opus: if Opus is unavailable, pause and tell me.
- Ask me only if something here is contradictory or impossible, or an approval is missing.
