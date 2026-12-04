# Limitations

The purpose of this list is to let a reader weigh the evidence. It is not a disclaimer of the result.

## What the study supports

- On one real feature, in one codebase with mature conventions, the framework's run cost far more elapsed time, more tokens and more human attention than a run under the project's own rules.
- A static review did not find the framework's implementation better in correctness, tests or maintainability. It found it better on cost and data exposure, mostly because it did less.
- The framework's discovery step surfaced owner-level decisions that the other run took alone.
- On a second project, the framework's procedure consumed five hours and about as many output tokens as the whole first build, in a stage that was an audit.
- Some of the framework's controls produced defects of their own: a gate that could not be satisfied without an override, and a closing statement that was wrong in both projects.

## What it does not support

- That light workflows are better in general.
- That enforcement outside the model cannot pay for itself.
- Any estimate of how large the difference would be on another task, codebase, model or agent.
- Any statement about monetary cost.

## Design

1. **One direct comparison.** One pair of runs on one task.
2. **No repeated trials.** Agent runs vary. A single pair cannot separate the workflow from the variance of the run.
3. **Sequential execution.** The framework's run came first. The comparison was designed after it had finished.
4. **Prior knowledge of the product owner.** He had answered every question once before the second run. He was asked not to volunteer what he had learned, which limits the advantage and does not remove it.
5. **Criteria written late.** The decision rule was written after the first run's cost was known and while the second run was in progress. One review area was added after the second run's report had been read. Nothing was preregistered. See [decision-criteria.md](decision-criteria.md).
6. **A rule with overlapping clauses.** The recorded verdict does not follow mechanically from it.
7. **The baseline is not a bare agent.** The second run followed the project's own rules and could draw on the documents the project had accumulated. On a repository without conventions the gap could close or reverse. That case was not measured.

## Implementations

8. **Non-equivalent scope.** The framework's version simulated the model and exposed 7 tools. The other connected a real model and exposed 31. Part of every measured difference is a difference in scope.
9. **Different architectures.** Stored against in-memory state, additive changes against edits to shared paths. Line and test counts are not like for like.
10. **Asymmetric requirements.** One requirement on the reviewer's checklist had surfaced only in the framework's run and was never given to the other. The only serious finding is a violation of that requirement.
11. **A free substitute the reviewer could not see.** The second run was developed against a free local stand-in for the paid API, kept outside the repository.

## Measurement

12. **Agent-reported figures.** Every process metric was reported by a session about its own run. Only a few were cross-checked. See [data/README.md](../data/README.md).
13. **Incomplete resource accounting.** No active execution time, no monetary cost, no subscription usage. The framework's token figures are probably undercounted for its build phase. For the second run only rounded output and cache-read totals were retained.
14. **Elapsed time includes waiting.** The 23 hours include a night and waits for human answers.
15. **Planned checks that were not done.** Running both test suites independently, the same manual trials on both versions, and fault injection. See [METHODOLOGY.md](METHODOLOGY.md).

## Review

16. **One static reviewer.** It read code and ran nothing. No finding was confirmed at runtime.
17. **Same vendor.** The reviewer and both builders are models from the same vendor.
18. **Limited blinding.** The labels were hidden and the reviewer was not told a framework was involved. An informed reader could tell the versions apart from their content. Whether the reviewer could was not tested.
19. **Medium confidence.** The reviewer rated its own confidence as medium in four areas out of five.

## Other observations

20. **Second project: no control run.** It shows what the procedure cost there. It cannot show what another workflow would have cost.
21. **Earlier light version: no control run.** Its good results on the first project are observations from the sessions' own logs.

## Verification by others

22. **Private source code.** The applications, the transcripts, the full review report and the projects' rule files are not public. A reader cannot verify the figures or the findings.
23. **Chronology on the author's word.** The order of events rests on a private working log.

## What would change the picture

A repeat of the comparison on a codebase with no conventions of its own, with both runs in parallel, the criteria fixed in advance, both versions run and tested by a person, and a reviewer from another vendor.
