# Review summary

A condensed account of the static review of the two implementations. The complete report cites private code and is not published. This summary is drawn from the comparison record, which condensed that report.

The reviewer was one fresh session on a stronger model than the one that wrote the code. It read source and tests. **It did not build, run or test either application**, and no finding below was confirmed at runtime by anyone.

In the review the versions were labelled X and Y. Here they are named by workflow: *framework* and *project rules*.

## Verdict by area

| Area | Preferred | Confidence | What decided it |
|---|---|---|---|
| A. Security | Framework | medium | The project-rules version offered a paid model client as the only model, put no per-user cap on paid calls, and sent personal records to the provider and stored them with no retention rule. The framework's version built its labels on the server and sent a fixed phrase when the user picked a choice. In the other version's favour: a stronger confirmation mechanism that survives a restart. |
| B. Correctness | Project rules | medium | It restores conversations and pending actions after a reload or restart, and handles stale and concurrent confirmations. The framework's version loses the conversation on reload and pending actions on restart, and denies access to some roles that should have it. |
| C. Tests | Equivalent | medium | Both have a test for each rule, run against a real database, with only the model faked. Read statically: the tests were not executed. |
| D. Fit and maintainability | Project rules | medium | Its changes are additive, apart from one change to a shared component. The framework's version edits core creation paths and a shared log, duplicates validation and keeps state in memory. About 1,500 of its lines are simulation code that would be thrown away. |
| E. Distance to production with a real model | Project rules | high | It would discard little. The framework's version still needs a model adapter, conversation history, tool descriptions, a shared store for pending actions and rate limits. |

Area E was added to the checklist after the second run's final report had been read. See [decision-criteria.md](decision-criteria.md).

## Findings by severity

| | Serious | Moderate | Minor |
|---|---|---|---|
| Framework | 0 | 3 | 7 |
| Project rules | 1 | 3 | 7 |

Severity as defined in the review prompt: serious means a stated rule can be violated or a stated behaviour is wrong.

## What kind of findings these are

The area is called "Security" because that is the name on the checklist. The deciding findings are of different kinds, and none is a confirmed vulnerability.

| Kind | In this review |
|---|---|
| Confirmed security vulnerability | None. The reviewer reported no exploitable flaw in either version, and nothing was tested at runtime. |
| Potential weakness | The moderate and minor findings on both sides. They are not itemized here because they cite private code. |
| Financial exposure | Project rules: paid model calls with no per-user cap. |
| Privacy and data governance | Project rules: personal records sent to an external provider, and conversations stored, with no retention rule. |
| Architectural decision | Framework: state kept in memory, edits to shared paths, simulated model. Project rules: real model client, stored conversations, one schema migration. |
| Requirements discovery | Project rules: built on a paid service, against a requirement it had never been given (the one serious finding). It also left out one of the product owner's two example use cases. |

## The serious finding

The project-rules version registered a paid model client as the only model, against rule 6 of the checklist: no paid service may be required to develop and test during this phase.

Two facts qualify it:

- Rule 6 came from the framework run's discovery questions. The project-rules run was never given it.
- The project-rules session had developed against a free local stand-in for the paid API. The stand-in was kept outside the repository, so the reviewer could not see it. The comparison record qualifies the finding as "not shipped in the repository", not as "impossible".

## Why the framework's version was judged safer

Mostly because it did less: no real model, no stored conversations, 7 tools against 31. On the ground the two versions share (permissions, tenant isolation, confirmation before any write) the comparison record judged the other version at least as strong.

## Recorded verdict

**Mixed, and on balance against the framework.** Three areas out of five is a count. It was not weighted and is not a quality score.

The verdict does not follow mechanically from the decision rule. [decision-criteria.md](decision-criteria.md) explains the discrepancy.

## Author's interpretation, made afterwards

- Requirements discovery: the framework did better.
- Implementation against requirements both runs had received: the reviewer preferred the project-rules version.
- The workflow as a whole: the project-rules run cost far less.

Five reviews by a stronger model and almost three times the test cases did not produce better tests or more maintainable code in this comparison.

## Limits of this review

- One reviewer, from the same model vendor as both builders.
- Static reading only.
- Labels were hidden. Whether the reviewer could guess the origin of each version from the code was not tested.
- The checklist held one rule that only one of the runs had received.
- The reviewer's findings were not independently verified.
