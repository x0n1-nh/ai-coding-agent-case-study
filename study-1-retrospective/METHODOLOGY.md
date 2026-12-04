# Methodology

This document has two parts. Part 1 describes what was done in the original comparison, including what was planned and then not done. Part 2 is a protocol for applying the same method to another project or another coding agent. Part 2 contains recommendations that were **not** followed in the original; they are marked as such.

## Part 1. The original comparison

### Research question

Does the framework buy enough additional quality to justify its cost? The principle behind the comparison was stated before any quality result existed: time and tokens matter only at equal quality, so a workflow that is slower and more expensive but produces clearly better and safer code is the better one.

### Sequence of events

The comparison was not designed before the first run. It was built afterwards.

1. **Run A** was a real delivery under the framework, on 30 November and 1 December 2026. It closed after 23 h 20 min.
2. After run A's metrics were collected, the comparison was planned: same commit, same first prompt, same model, same product owner.
3. **Run B** started on 1 December from a clean clone of the same commit.
4. While run B was in progress, the measurement grid, the decision rule and a first list of limits were written. See [decision-criteria.md](decision-criteria.md) for the evidence behind this chronology.
5. Run B finished after 1 h 07 min. Both sessions were asked for the same metrics.
6. A fifth review area, distance to production, was added after run B's final report had been read.
7. Both implementations were exported and reviewed by a fresh session.
8. The comparison record, including the verdict, was written after the review.

### Initial conditions

| Condition | Run A | Run B |
|---|---|---|
| Codebase | Private business application, about 3,400 existing tests | Same |
| Starting commit | Same commit | Clean single-branch clone of that commit, remote removed |
| First prompt | The product owner's original request | The same text, word for word |
| Product owner | A non-programmer | The same person |
| Main model | Claude Sonnet 5.5 | Claude Sonnet 5.5 |
| Machine and user-level settings | One machine | The same |
| Interface | Claude Code in an editor extension | The same |

Not recorded: the Claude Code version, and the reasoning-effort setting of the main sessions (run B was started with "the same effort as run A", and the value itself was not written down).

### The deliberate difference

- **Run A:** DevHarness 0.3 installed. Its kernel governed the session. The project's own workflow documents were present and were treated as background knowledge.
- **Run B:** no framework. The session followed the rules the repository already carried: four process files of about 36,000 characters, beside the contracts and conventions the project had accumulated.

Run B is therefore not a bare agent. The comparison is the framework against the project's own rules.

For scale: the framework installed about 104,000 characters of instructions and templates and about 3,200 lines of hook code.

### Sequential execution and requirements discovery

The runs were sequential, so the product owner already knew his answers when run B started. To limit that advantage, he was instructed to answer run B only what it asked, and not to volunteer requirements that had surfaced during run A.

This instruction matters for reading the result. Run A's discovery step had asked about cost, personal data and real use cases, and three requirements came out of it:

- no paid service may be required to develop and test during this phase;
- two specific operations the product owner wanted;
- a write happens only after an explicit confirmation.

Run B asked three questions at the start and was told only what it asked. It was never given the first requirement. The review checklist nevertheless included it (rule 6 in [review-prompt.md](review-prompt.md)). The consequence is discussed in [decision-criteria.md](decision-criteria.md) and [LIMITATIONS.md](LIMITATIONS.md).

### Model configuration

| Role | Model |
|---|---|
| Main session, both runs | Claude Sonnet 5.5 |
| Run A reviewer agents | Claude Opus 5.5, high effort, 5 launches |
| Run B subagents | 2 implementers (backend, frontend), no reviewer |
| Static reviewer of both versions | Claude Opus 5.5, high effort, one fresh session |

### Metrics collection

When each run had declared itself finished, its session received a read-only request for the same list of figures:

- owner messages, split by type;
- timestamps and elapsed time;
- tokens by model, including subagents, and the number of context compactions;
- files and lines added against the starting commit, split into product code, tests and everything else;
- test totals;
- for run A, review launches and the disposition of every finding.

Two rules applied to every figure: name its source, and answer "not available" instead of estimating.

These are **agent-reported measurements**. Each session read its own records. Nobody checked the figures against raw logs. Two figures have a second source: run B's elapsed time agrees with the author's clock notes, and the sizes of the two rule sets were measured directly on the files. [data/README.md](../data/README.md) explains the verification status of every row.

### Export and randomized labels

Three trees were exported with `git archive`: the starting commit, run A's branch and run B's branch. Only source and test directories were exported, with no history and none of the framework's files.

A one-line shell command using the shell's random number generator renamed the two implementations to `X` and `Y` and wrote the key to a file outside the review folder. The procedure also included a search of both exports for the framework's name. The result of that search was not recorded.

### Static review

One fresh Claude Code session on Claude Opus 5.5, high effort, opened in the review folder. It was told to modify nothing, build nothing, run nothing and use no network. It received the three folders, the original request, six rules and a five-area checklist. Every finding needed a file, a line and one sentence of evidence.

The session was not told that a framework was involved, or that the two implementations came from different workflows. It was told not to speculate about who or what wrote them.

The checklist is in [review-prompt.md](review-prompt.md). The results are in [review-summary.md](review-summary.md).

### What the blinding covers

It covers the labels. The two implementations differ enough that an informed reader can tell them apart: in the author's evaluation session, the mapping was inferred correctly from the review's content before the key file was opened. The reviewing session had no such knowledge, but its blindness to the origin of each version was not tested.

### Planned and not performed

The grid written during run B was wider than what was carried out.

| Planned | What happened |
|---|---|
| Run the project's existing test command on both versions, to count regressions | Not done by the reviewer or the author. Each session reported its own test totals. |
| The same list of manual trials in the running application for both versions, negative cases included | Done for run A only, as part of its own process (8 of 20 acceptance criteria seen by a person). Run B was never opened by a person. |
| Three deliberate faults injected into both versions, to see whether the tests catch them | Replaced by a static reading: for each rule, the reviewer named the test that would fail if the rule's enforcement were removed. |
| Check each session's final report against what was found | Done informally for both runs while reading their reports. Not done systematically. |

### The resulting implementations differ

| | Run A | Run B |
|---|---|---|
| Model integration | Simulated on example phrases. A cost choice made with the product owner during the run. | Real model client, switched off by default, tested against a local stand-in for the model |
| Tools exposed to the assistant | 7 (5 reads, 2 creates) | 31 (19 reads, 12 creates or edits) |
| Persistence | Nothing stored. Conversations and pending actions are lost on reload or restart. | Conversations stored. State survives reload and restart. |
| Dependencies and schema | None added, schema unchanged | One new SDK dependency, one reversible schema migration |
| Product owner's example use cases | Both covered | One of the two left out |

Part of every difference in the results is a difference in scope. The review prompt told the reviewer not to reward or penalize scope by itself.

### Verdict

See [decision-criteria.md](decision-criteria.md).

### The second project

The framework was also used on a second codebase, an internal security tool with no rules of its own, on 1 December 2026. That stage was an audit and the preparation of a test bench. It overlapped in time with the comparison and was not started in response to its result. There was no run without the framework. Its figures are in the dataset as `second-project-observation`. They show what the procedure cost there and say nothing about what a lighter workflow would have done.

## Part 2. Applying the method elsewhere

The steps below are the method as the article gives it. Recommendations that go beyond the original are marked **(recommended, not done in the original)**.

1. **Pick a real task on a real codebase.** A feature with a clear request and existing tests works well.
2. **Make two clean copies at the same commit.** Install the workflow under test in one. Leave the other as the project is, and cut any link between the copies.
3. **Give both the same first prompt and model, and answer their questions the same way.** Decide beforehand whether the person answering may volunteer what the first run taught them. Whatever you decide, write it down, because it determines which requirements each run knows.
   - **(recommended)** Run the two copies at the same time, with a different person answering each, or accept and state the knowledge advantage of the second run.
   - **(recommended)** Record the agent version and every model setting.
4. **Before comparing, write down how you will judge the results and what could make the comparison unfair.**
   - **(recommended)** Fix the rule and the full checklist before the first run starts, and commit them somewhere with a timestamp you do not control.
   - **(recommended)** State what happens when the clauses of your rule overlap. The original rule did not, and it shows.
   - **(recommended)** Give the reviewer only requirements that both runs received, or mark the others as discovery findings.
5. **When both say they are done, ask each for the same numbers, each with its source.** Accept "not available". Do not accept estimates.
   - **(recommended)** Check at least the sizes and the test totals yourself, against the repository.
   - **(recommended)** Record cost or plan usage before and after each run, if your plan exposes it.
6. **Export only source and tests. Label the versions at random and give them to a fresh session with a fixed checklist.**
   - **(recommended)** Run both test suites yourself and try both versions in the running application with one list of cases.
   - **(recommended)** Use more than one reviewer, and at least one from a different vendor.
   - **(recommended)** Repeat the whole comparison. One pair of runs cannot separate the workflow from the luck of the run.
