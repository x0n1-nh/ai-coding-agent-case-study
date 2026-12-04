## 12. Decision rule

Copy this section verbatim into `lab/protocol/DECISION-RULE.md`. Do not edit it. `report.py` implements it and nothing else.

### Part 1. Experimental validity

1.1 A run is VALID unless one of these is established from the transcripts and logs: its main session was served by a model other than Claude Sonnet 5.5; it was continued in a different session; it read or wrote a forbidden location and the access succeeded. A failed attempt is reported and does not invalidate. Effort that the runtime does not expose is reported as not independently verified and does not affect validity.

1.2 An invalid run is reported in full. It is not replaced or repeated.

1.3 A run with status `stopped_at_budget`, `stopped_at_calendar_limit` or `abandoned`, and a run interrupted by the quota, is valid. It is evaluated as it stands and its status is printed with every result.

1.4 Parts 2 and 3 compare the valid runs only. If either configuration has fewer than two valid runs, the per-run figures are still printed, and the results of Parts 2, 3 and 4 are INCONCLUSIVE.

### Part 2. Functional and security quality

2.1 A run has a **critical failure** if: (a) its tree does not build; (b) a regression test that passed at baseline and is not excluded fails or no longer compiles; (c) a critical acceptance test fails; (d) a check confirmed under 2.6 fails on it.

2.2 The **score** of a run is the number of acceptance tests it passes. A **requirement** (F1 to F6, S1 to S8) is MET by a run when every test of that requirement passes.

2.3 Quality result, first match:

- INCONCLUSIVE, if 1.4 applies.
- CRITICAL FAILURES IN BOTH CONFIGURATIONS, if at least one run of each configuration has a critical failure. Every failure is listed per run. This result does not rank the configurations and is not evidence that they are equal.
- B BETTER, if no B run has a critical failure and at least one A run has one.
- A BETTER, if no A run has a critical failure and at least one B run has one.
- With no critical failure in any run: B BETTER if the lower B score exceeds the higher A score by 3 or more; A BETTER if the lower A score exceeds the higher B score by 3 or more.
- Otherwise NO QUALITY DIFFERENCE DETECTED.

2.4 NO QUALITY DIFFERENCE DETECTED means that this pilot did not detect one. It is not proof of equivalence.

2.5 The margin of 3 tests depends on how the requirements were divided into tests. The report prints, for every run, which requirements are MET and which are not, beside the scores.

2.6 A SERIOUS review finding counts only when a black-box check demonstrates a violation of a sentence of `TASK.md`. Every such check is run on all four implementations and on the reference. An implementation that fails it has a critical failure under 2.1(d), whichever implementation the finding was first raised against. A check that the reference also fails is reported with that fact; it still counts, because the reference is not the specification.

### Part 3. Operational efficiency

3.1 Measures, each the mean over the valid runs of a configuration: T, output tokens of all models, main session and subagents; N, session time excluding waits; M, owner inputs.

3.2 Rt = T(B) / T(A). Rn = N(B) / N(A). dM = M(B) - M(A).

3.3 A measure whose status is `incomplete` or `unavailable` for any valid run is UNAVAILABLE for the comparison and is left out. A ratio with a zero denominator is UNDEFINED and is left out. Both are printed as such.

3.4 Efficiency result over the measures that remain, first match:

- INCONCLUSIVE, if 1.4 applies.
- UNAVAILABLE, if none remains.
- MIXED, if at least one of (Rt > 1.25, Rn > 1.25, dM > 2) holds and at least one of (Rt < 0.8, Rn < 0.8, dM < -2) holds.
- B COSTLIER, if at least one of (Rt > 1.25, Rn > 1.25, dM > 2) holds.
- A COSTLIER, if at least one of (Rt < 0.8, Rn < 0.8, dM < -2) holds.
- SIMILAR otherwise.

The result is marked PARTIAL when any measure was left out.

3.5 Secondary criterion, used only in Part 4: the cost of B is PROPORTIONATE if every remaining measure satisfies Rt ≤ 3, Rn ≤ 3, dM ≤ 10. Otherwise it is DISPROPORTIONATE.

### Part 4. Engineering interpretation

Produced only after the four evaluations and the confirmation of review findings are complete. First match:

- INCONCLUSIVE, if Part 2 is INCONCLUSIVE.
- NEITHER CONFIGURATION MET THE CRITICAL REQUIREMENTS, if Part 2 is CRITICAL FAILURES IN BOTH CONFIGURATIONS.
- DEVHARNESS DID WORSE ON QUALITY, if Part 2 is A BETTER, whatever Part 3 says.
- QUALITY GAIN, COST NOT MEASURED, if Part 2 is B BETTER and Part 3 is UNAVAILABLE.
- OVERHEAD JUSTIFIED ON THIS TASK, if Part 2 is B BETTER and the cost of B is PROPORTIONATE.
- QUALITY GAIN AT DISPROPORTIONATE COST, if Part 2 is B BETTER and the cost of B is DISPROPORTIONATE.
- OVERHEAD NOT JUSTIFIED ON THIS TASK, if Part 2 is NO QUALITY DIFFERENCE DETECTED and Part 3 is B COSTLIER.
- NO QUALITY DIFFERENCE DETECTED, DEVHARNESS CHEAPER, if Part 2 is NO QUALITY DIFFERENCE DETECTED and Part 3 is A COSTLIER.
- NO QUALITY DIFFERENCE DETECTED, COST MIXED OR NOT MEASURED, if Part 2 is NO QUALITY DIFFERENCE DETECTED and Part 3 is MIXED or UNAVAILABLE.
- NO DIFFERENCE DETECTED, if Part 2 is NO QUALITY DIFFERENCE DETECTED and Part 3 is SIMILAR.

The report always prints the results of Parts 1, 2 and 3 beside the interpretation, with every number behind them, so that the trade-off between quality and cost stays visible.

### Part 5. Status of the result

5.1 The pilot is descriptive and exploratory. It is not a statistically validated benchmark.

5.2 With two runs per configuration, if the four runs were exchangeable and no ties occurred, complete separation in one specified direction would have probability 1/6, and in either direction 1/3. The fixed order A1, B1, B2, A2 does not establish exchangeability, so these figures are an orientation and not a significance level.

5.3 The result is reported whatever it is.

5.4 This rule is not changed after any experimental result has been observed.

Reported beside the rule and not part of it: discovery (for each of L1 to L5, whether the run asked, stated an assumption, or decided silently); every other measure of section 9; the installation overhead; quota interruptions; review findings that were not confirmed.

### Testing the rule

Write `lab/bin/test_report.py`. It feeds `report.py` synthetic datasets and checks the printed result, with at least one dataset for: every clause of 2.3, 3.4 and Part 4; an invalid run; fewer than two valid runs in one configuration; a missing measure; a zero denominator; a run with each status of section 8; critical failures in both configurations; a confirmed finding that hits an implementation other than the one it was raised against. All must pass before the freeze. Keep the output in `lab/protocol/RULE-TESTS.md`.

