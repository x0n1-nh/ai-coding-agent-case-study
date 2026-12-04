# Data

`metrics.csv` holds every figure used in this repository and in the article. One row is one value for one workflow in one experiment.

## Columns

| Column | Meaning |
|---|---|
| `experiment_id` | Which body of evidence the row belongs to. See below. |
| `workflow` | `framework`, `project-rules`, or `both` for a judgment that compares the two |
| `metric` | Name of the measure |
| `value` | A number, or a category for `unit = category`. Empty when the value does not exist. |
| `unit` | `minutes`, `tokens`, `lines`, `characters`, `count`, `category` |
| `approximate` | `true` when the value is rounded, estimated or known to be incomplete. Empty when there is no value. |
| `source_type` | Where the value comes from. See below. |
| `verification_status` | How far the value was checked. See below. |
| `notes` | Definition details, breakdowns and caveats |

## Experiments

| `experiment_id` | What it is |
|---|---|
| `direct-comparison` | The two runs on the same starting commit. One deliberate difference, one pair of runs, sequential. |
| `second-project-observation` | The framework on a second codebase. No run without the framework exists. These rows describe cost and behaviour and cannot be compared with anything. |
| `framework-artifacts` | Facts about the framework itself, read from its repository. |

## Source types

| `source_type` | Meaning |
|---|---|
| `session-report` | Reported by the agent session about its own run, from its own records, on request. The request required a named source for each figure and "not available" instead of an estimate. |
| `reviewer-report` | A judgment or count from the static review session |
| `derived` | Computed by the author from other reported values |
| `author-measurement` | Counted by the author directly on files |
| `release-report` | Read from one of the framework's own validation reports |
| `not-measured` | The quantity was never measured |

## Verification status

| `verification_status` | Meaning |
|---|---|
| `unverified` | Taken as reported. Not checked against raw logs or the repository. |
| `cross-checked` | Agrees with a second, independent source. Only one row: run B's elapsed time against the author's clock notes. |
| `artifact-verified` | Counted on the files themselves while preparing this repository |
| `reviewer-judgment` | The opinion of one static reviewer. Not a measurement and not verified. |
| `not-retained` | The session reported a value, and it was not kept in the record |
| `not-measured` | No value exists |

Most rows are `unverified`. That is the honest state of the data: the sessions measured themselves.

## Definitions

- **Elapsed wall-clock time.** From the first owner message to the session's final report. It includes waiting. Active execution time was not recorded.
- **Output tokens, cache-read tokens.** Summed over all models and subagents of a run. They are not a measure of cost: both runs used a subscription plan, and neither cost nor plan usage was measured.
- **Context compactions in the main session.** How many times the main session's context was compacted. Subagents are not counted.
- **Owner messages.** Messages typed by the product owner or the author from the first prompt to closure. `clarifying_questions_at_start` is a different measure: questions the session asked before starting.
- **Separate review agents.** Launches of a reviewer agent on a stronger model. `subagents_total` also counts non-reviewer subagents.
- **Product code, test code.** Lines added against the starting commit, as split by the session.
- **Test cases added.** Executed test cases after, minus before. For the project-rules run the author computed it from suite totals.
- **Framework files and process records committed.** Everything the run committed that is neither product code, tests nor specifications.
- **Static review findings.** Counts by severity as defined in [../review-prompt.md](../study-1-retrospective/review-prompt.md).

## Approximation

- Values the record gives as "about" are stored rounded, with `approximate = true`.
- The framework's token rows are exact sums of what was reported, and are still marked approximate: the build phase was summed from transcripts, and the session itself estimated an undercount of about 30%.
- `test_cases_added` for the project-rules run is derived, so it is marked approximate.

## Known inconsistencies and gaps

- **Tokens are not like for like in precision.** Exact reported sums for one run, rounded totals for the other.
- **Elapsed time for the project-rules run.** The session reported 1 h 07 min; the author's clock notes give 68 minutes.
- **Instruction size.** The dataset has 103,889 characters for everything the framework installs. The article says "about 100,000 characters of instructions".
- **Process records.** The article rounds 836,554 lines to "about 836,000".
- **No cost data.**
- **Second project.** The session's own note says it was assessing its own work.

## Reading the dataset

Filter on `experiment_id = direct-comparison` to compare the two workflows. Do not compare `second-project-observation` rows with anything. Treat every `unverified` row as a claim by the system being measured.

The figures in `../figures/` take their numbers for figures 1, 4 and 6 from this file.
