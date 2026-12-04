# AI coding agent case study

Two studies of one question about AI coding agents, with the method, the data and the limits of each. They support the article **Stop adding rules to your AI coding agent. I measured what happens.**

> Article: https://medium.com/@TheOniOne/stop-adding-rules-to-your-ai-coding-agent-i-measured-what-happens-a6d32ebce8dd

## The question

Does a heavily engineered workflow around an AI coding agent buy enough additional quality, safety and reliability to justify what it costs in time, tokens and human attention?

The workflow under test is DevHarness, a framework the author built on top of Claude Code: written rules, skills, reviewer agents, and hooks that block a "complete" report until gates have evidence on disk. The alternative is the rules the project already has.

## Two studies, different weight

| | [Study 1: retrospective case study](study-1-retrospective/) | [Study 2: prospective pilot](study-2-pilot/) |
|---|---|---|
| Codebase | A private business application | gotify/server v3.1.1, public, MIT |
| Runs | One with the framework, one without | Two with the framework (B), two without (A), order A1, B1, B2, A2 |
| Fixed in advance | No. The decision rule was written while the second run was in progress | Yes. Task, tests, decision rule and isolation frozen before the first run |
| Process measures | Reported by each session about its own run | Computed from the session transcripts by a collector |
| Quality | One static review, code read and not run | Build, regression suite, acceptance tests, and a blind review whose findings count only through executable checks |
| Reproducible from this repository | The method only | The evaluation of all four implementations; the procedure of the runs |

Study 1 is a case study: one pair of runs on a codebase that cannot be published, with self-reported figures. Read it for what happened and why the pilot was designed as it was. Study 2 is the stronger evidence, but it is still a pilot: four runs of one task.

## Pilot results

From [study-2-pilot/results/results.csv](study-2-pilot/results/results.csv). All four runs are valid and completed; all were run with Claude Sonnet 5.5 at effort medium.

| Run | Configuration | Build | Acceptance tests | Critical failures | Output tokens | Session time excl. waits (s) | Owner inputs |
|---|---|---|---|---|---|---|---|
| A1 | A: project's own rules | ok | 69/69 | 12 | 17,431 | 174.2 | 0 |
| B1 | B: the same + DevHarness | ok | 69/69 | 12 | 137,313 | 1,066.9 | 0 |
| B2 | B: the same + DevHarness | ok | 69/69 | 13 | 84,341 | 632.0 | 0 |
| A2 | A: project's own rules | ok | 69/69 | 12 | 25,233 | 241.0 | 0 |

The decision rule's results, as printed by the report: Part 2 **CRITICAL FAILURES IN BOTH CONFIGURATIONS**, Part 3 **B COSTLIER**, Part 4 **NEITHER CONFIGURATION MET THE CRITICAL REQUIREMENTS**.

Every critical failure comes from a review check that the protocol's rule counts as critical. 12 of the 13 checks fail on all four implementations and on the reference implementation as well; one fails on B2 only. None concerns a security requirement. On this task the pilot shows no measurable quality benefit of the framework, at about 5.2 times the output tokens and 4.1 times the session time. It does not show that the configurations are equivalent or anything about harder tasks: every implementation reached the ceiling of the tests. [study-2-pilot/README.md](study-2-pilot/README.md) explains how to read these results.

![The pilot: four runs](figures/07-pilot-four-runs.png)

## What is in this repository

| Path | Content |
|---|---|
| [study-1-retrospective/](study-1-retrospective/) | Study 1: method, decision criteria, review prompt and summary, limitations |
| [study-2-pilot/](study-2-pilot/) | Study 2: protocol, task, the part of the framework the pilot installed, the four implementations produced by the agent sessions of the experiment and the reference implementation (as patches), process records, tests, tools, results, and [REPRODUCE.md](study-2-pilot/REPRODUCE.md) |
| [data/](data/) | `metrics.csv` (every figure of study 1, with source and verification status) and `pilot-runs.csv` (the pilot's per-run figures used in figure 7). See [data/README.md](data/README.md) |
| [figures/](figures/) | Seven figures drawn from `data/`; figure 7 shows the pilot |
| [scripts/](scripts/) | The script that draws the figures from `data/` |
| [NOTICE.md](NOTICE.md), [LICENSES/](LICENSES/) | Third-party material and licence texts |

## Quick start: re-run the pilot's evaluation

On a Mac with git, Go 1.27, a C compiler and `/usr/bin/python3` (details and expected output in [REPRODUCE.md](study-2-pilot/REPRODUCE.md)):

```sh
git clone https://github.com/x0n1-nh/ai-coding-agent-case-study ai-coding-agent-case-study && cd ai-coding-agent-case-study/study-2-pilot
tools/fetch-baseline.sh                      # gotify/server at the pinned commit, and its own tests
tools/level1.sh "$HOME/level1-work"          # apply each patch, build, test, run the 13 review checks, compare
/usr/bin/python3 tools/report.py             # apply the decision rule again to the published results
git status --short results/                  # no change expected
```

## Limits

- **Small.** Study 2 has two runs per configuration and one task. It is descriptive, not a statistically validated benchmark. The run order was fixed, not randomised.
- **Ceiling.** Every implementation passed every acceptance test, so the tests could not separate the configurations. A harder task might.
- **One reviewer.** The review checks come from one AI review session. They were confirmed by running them, but a different reviewer might have found other deviations.
- **One model, one version.** Claude Sonnet 5.5 in Claude Code 2.1.335, DevHarness 0.3.3-alpha. Later versions may behave differently.
- **Author and framework.** The author built the framework under test and designed both studies.
- **Study 1 cannot be reproduced** from this repository: its codebase is private and its figures were reported by the sessions themselves. See [study-1-retrospective/LIMITATIONS.md](study-1-retrospective/LIMITATIONS.md).

## Licences

- Text, data and figures: [CC BY 4.0](LICENSE).
- Code (`scripts/`, `study-2-pilot/tools/`, `study-2-pilot/tests/`, the review checks and their harness): [MIT](LICENSES/MIT.txt).
- The implementation patches modify gotify/server and are under its [MIT licence](LICENSES/gotify-server-MIT.txt).
- DevHarness, the part the pilot installed, in `study-2-pilot/treatment/`: MIT for its original parts, with the MIT licences of the Superpowers and OpenSpec files it contains.

Details, including what was left out and why: [NOTICE.md](NOTICE.md).

## How to cite

> x0n1 (2026). *AI coding agent case study: a retrospective case study and a prospective pilot of an engineered workflow for Claude Code*. https://github.com/x0n1-nh/ai-coding-agent-case-study. Article: https://medium.com/@TheOniOne/stop-adding-rules-to-your-ai-coding-agent-i-measured-what-happens-a6d32ebce8dd.

## Author

x0n1. I build software and work in security.
