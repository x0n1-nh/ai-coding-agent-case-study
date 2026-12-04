# AI coding agent case study

One feature request, delivered twice on the same starting code: once under a heavily engineered framework for Claude Code, once under the rules the project already had. Both results were then reviewed statically by a session that was not told which workflow had produced which.

This repository holds the method, the numbers and the limits of that comparison. It supports the article **Stop adding rules to your AI coding agent. I measured what happens.**

> Article URL: _to be added when the article is published._

## Research question

Does a heavily engineered workflow around an AI coding agent buy enough additional quality, safety and reliability to justify what it costs in time, tokens and human attention?

## What this is, and what it is not

It is a comparative engineering case study: one direct comparison on one real codebase, plus uncontrolled observations from a second project.

It is not a benchmark. Nothing was repeated, the metrics were reported by the agent sessions about their own work, the review was static, and the two implementations ended up with different scope. [LIMITATIONS.md](LIMITATIONS.md) lists what that leaves open.

The private applications cannot be published, so the original results cannot be reproduced from this repository. The method can: [METHODOLOGY.md](METHODOLOGY.md) describes it step by step.

## Background

DevHarness was a framework I built on top of Claude Code. An earlier, lighter version was a few files of written rules. It worked well on an open-source project, and it also showed one weakness: when the agent did not follow a rule, nothing stopped it. In one case it closed a milestone with requirements still open.

Version 0.3 moved enforcement outside the model:

- a small engine, run by hooks at session start, at every stop and whenever a reviewer finished;
- six gates (verification, scope, acceptance, review, design, security), designed to block a "complete" report until each applicable gate had evidence on disk;
- review receipts that only the hook could write, and a test command the agent could not edit;
- two read-only reviewer agents on a stronger model than the one writing the code;
- a short kernel file that sorted each task into one of three paths, so that small tasks skipped most of the process.

Its own tests showed that the mechanism worked. They could not show whether the result was better than what the agent would have produced without it. The comparison was built to answer that, after the framework's first real delivery had taken 23 hours.

![The framework in four layers](../figures/02-framework-architecture.png)

## Design of the comparison

| | |
|---|---|
| Starting point | The same commit of a private business application with about 3,400 existing tests |
| Request | The same first prompt, word for word, from the same product owner |
| Model and environment | The same main model (Claude Sonnet 5.5), machine and user-level settings |
| Run A | The framework installed. Run first. |
| Run B | A clean clone with no link to run A, governed by the project's own rules. Run second. |
| Review | Source and tests only, labels X and Y assigned at random, one fresh session on a stronger model, code read and not run |

The framework was the only deliberate difference. It was not the only difference in the outcome: the two runs made different product decisions and built different amounts. The comparison is between two whole workflows and does not isolate any single mechanism.

![How the comparison was built](../figures/03-test-design.png)

## Key results

| Measure | With the framework | Project's own rules |
|---|---|---|
| Elapsed wall-clock time | 23 h 20 min | 1 h 07 min |
| Output tokens | about 1.43 million | about 0.46 million |
| Context compactions in the main session | 36 | 0 |
| Messages the owner had to send | 20 | 2 |
| Separate review agents | 5 | 0 |
| Product code added | 4,010 lines | 5,797 lines |
| Test cases added | 623 | about 227 |
| Framework files and process records committed | 836,554 lines | 265 lines |

How to read these numbers:

- **Elapsed time is not working time.** The 23 hours include a night and every wait for a human answer. Active execution time was not recorded.
- **Output tokens are not cost.** Cache-read tokens were about 103 million against 58 million. Neither monetary cost nor subscription usage was measured, so "three times the output tokens" does not mean "three times the cost".
- **The sessions reported these figures about themselves.** They were not checked against raw logs. The framework's token count is probably an undercount.

Every value, with its source and verification status, is in [data/metrics.csv](../data/metrics.csv).

![The two runs in eight figures](../figures/04-what-each-run-cost.png)

## Quality assessment

A fresh session on a stronger model read both implementations against a fixed checklist. It ran no code.

| Area | Preferred version | Reviewer confidence |
|---|---|---|
| Security | Framework | medium |
| Correctness | Project's own rules | medium |
| Tests | Equivalent | medium |
| Maintainability | Project's own rules | medium |
| Distance to production | Project's own rules | high |

The reviewer reported no exploitable flaw in either version. It logged 1 serious, 3 moderate and 7 minor findings against the project-rules version, and 0, 3 and 7 against the framework's.

**The verdict was recorded as mixed.** The count of areas is not a score and carries no weighting. The recorded verdict also does not follow mechanically from the decision rule; [decision-criteria.md](decision-criteria.md) sets out the rule, the discrepancy and the evidence for when the rule was written.

Read afterwards, the result separates into three questions:

1. **Requirements discovery.** The framework did better. It put cost, personal data and real use cases to the product owner before designing. The other run decided those alone.
2. **Implementation against known requirements.** The reviewer preferred the project-rules version.
3. **The workflow as a whole.** The project-rules run delivered for a fraction of the time and attention.

The one serious finding belongs to the first question. It is a violation of a rule that came out of the framework's own discovery step and was never given to the other run. See [review-summary.md](review-summary.md).

## Takeaway

On these two projects the framework's controls cost more than they returned, and some of them produced defects of their own. Four parts of it did earn their place: asking the owner about cost and data before designing, reviewing the design before any code, a trial in the running application, and a report that separates what was seen working from what only tests cover.

The evidence supports a narrow claim: a procedural control should be asked to justify its cost, with a measurement. It does not show that light workflows are better in general, or that enforcement outside the model cannot work. The project-rules run had a mature set of project conventions behind it, and a codebase without them was not tested.

## What is in this repository

| File | Content |
|---|---|
| [METHODOLOGY.md](METHODOLOGY.md) | How the comparison was run, what was planned and not done, and a protocol for applying the method elsewhere |
| [decision-criteria.md](decision-criteria.md) | The decision rule, when it was written, the recorded verdict and the later interpretation |
| [review-prompt.md](review-prompt.md) | The review prompt, with project-specific text replaced by placeholders |
| [review-summary.md](review-summary.md) | The five review areas, finding counts, reviewer confidence and limits |
| [LIMITATIONS.md](LIMITATIONS.md) | What the study supports and what it leaves unknown |
| [data/metrics.csv](../data/metrics.csv) | All figures, each with source type and verification status. Described in [data/README.md](../data/README.md) |
| [figures/](../figures/) | The six figures used in the article |
| [scripts/](../scripts/) | The script that generates the figures |

Not included: application source code, agent transcripts, the complete review report and the projects' own rule files. They are private.

## Third-party work

DevHarness reused text from two MIT-licensed open-source projects, [Superpowers](https://github.com/obra/superpowers) and [OpenSpec](https://github.com/Fission-AI/OpenSpec). None of their files are part of study 1. Study 2 publishes the part of the framework it installed, with their files and licences; see [../NOTICE.md](../NOTICE.md). The workflow I use now is built on Superpowers, which its author maintains. The figures are set in Barlow, a typeface under the SIL Open Font License.

## Author

x0n1. I build software and work in security.

## License

Text, data and figures: [CC BY 4.0](../LICENSE). Scripts: [MIT](../scripts/LICENSE).
