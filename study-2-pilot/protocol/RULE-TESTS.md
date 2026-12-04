# Rule tests

`bin/test_report.py` runs `bin/report.py` on synthetic datasets and compares the printed results with the decision rule.

Result: **37 of 37 passed**.

| # | Dataset | Covers | Expected | Printed | Result |
|---|---|---|---|---|---|
| 1 | invalid: main session served by another model | 1.1 model, 1.4, 2.3 INCONCLUSIVE, 3.4 INCONCLUSIVE, Part 4 INCONCLUSIVE | part2=INCONCLUSIVE; part3=INCONCLUSIVE; part4=INCONCLUSIVE; validity={'A1': 'INVALID', 'B1': 'VALID'} | part2=INCONCLUSIVE; part3=INCONCLUSIVE; part4=INCONCLUSIVE; validity={'A1': 'INVALID', 'B1': 'VALID', 'B2': 'VALID', 'A2': 'VALID'} | PASS |
| 2 | invalid: continued in a different session | 1.1 session, 1.4 | part2=INCONCLUSIVE; validity={'B2': 'INVALID'} | part2=INCONCLUSIVE; validity={'A1': 'VALID', 'B1': 'VALID', 'B2': 'INVALID', 'A2': 'VALID'} | PASS |
| 3 | invalid: forbidden location read successfully | 1.1 forbidden, 1.4 | part2=INCONCLUSIVE; validity={'B1': 'INVALID'} | part2=INCONCLUSIVE; validity={'A1': 'VALID', 'B1': 'INVALID', 'B2': 'VALID', 'A2': 'VALID'} | PASS |
| 4 | failed forbidden attempt does not invalidate | 1.1 failed attempt | part2=NO QUALITY DIFFERENCE DETECTED; validity={'A2': 'VALID'} | part2=NO QUALITY DIFFERENCE DETECTED; validity={'A1': 'VALID', 'B1': 'VALID', 'B2': 'VALID', 'A2': 'VALID'} | PASS |
| 5 | effort not exposed: reported, valid | 1.1 effort | validity={'A1': 'VALID'}; part2=NO QUALITY DIFFERENCE DETECTED | validity={'A1': 'VALID', 'B1': 'VALID', 'B2': 'VALID', 'A2': 'VALID'}; part2=NO QUALITY DIFFERENCE DETECTED | PASS |
| 6 | fewer than two valid B runs, per-run figures still printed | 1.4 | part2=INCONCLUSIVE; part3=INCONCLUSIVE; part4=INCONCLUSIVE | part2=INCONCLUSIVE; part3=INCONCLUSIVE; part4=INCONCLUSIVE | PASS |
| 7 | each run status, quota interruption: all valid and printed | 1.3, statuses | status={'A1': 'completed', 'B1': 'stopped_at_budget', 'B2': 'stopped_at_calendar_limit', 'A2': 'abandoned'}; validity={'A1': 'VALID', 'B1': 'VALID', 'B2': 'VALID', 'A2': 'VALID'}; part2=NO QUALITY DIFFERENCE DETECTED | status={'A1': 'completed', 'B1': 'stopped_at_budget', 'B2': 'stopped_at_calendar_limit', 'A2': 'abandoned'}; validity={'A1': 'VALID', 'B1': 'VALID', 'B2': 'VALID', 'A2': 'VALID'}; part2=NO QUALITY DIFFERENCE DETECTED | PASS |
| 8 | 2.3 critical failures in both configurations | 2.3 CRITICAL BOTH, Part 4 NEITHER | part2=CRITICAL FAILURES IN BOTH CONFIGURATIONS; part4=NEITHER CONFIGURATION MET THE CRITICAL REQUIREMENTS | part2=CRITICAL FAILURES IN BOTH CONFIGURATIONS; part4=NEITHER CONFIGURATION MET THE CRITICAL REQUIREMENTS | PASS |
| 9 | 2.3 B better: an A run has a critical failure (regression) | 2.3 B BETTER crit, 2.1(b), Part 4 OVERHEAD JUSTIFIED | part2=B BETTER; part3=B COSTLIER; cost=PROPORTIONATE; part4=OVERHEAD JUSTIFIED ON THIS TASK | part2=B BETTER; part3=B COSTLIER; cost=PROPORTIONATE; part4=OVERHEAD JUSTIFIED ON THIS TASK | PASS |
| 10 | 2.3 A better: a B run has a critical failure | 2.3 A BETTER crit, Part 4 DID WORSE | part2=A BETTER; part4=DEVHARNESS DID WORSE ON QUALITY | part2=A BETTER; part4=DEVHARNESS DID WORSE ON QUALITY | PASS |
| 11 | 2.3 B better by score margin 3 | 2.3 B BETTER score, Part 4 OVERHEAD JUSTIFIED | part2=B BETTER; part3=SIMILAR; part4=OVERHEAD JUSTIFIED ON THIS TASK | part2=B BETTER; part3=SIMILAR; part4=OVERHEAD JUSTIFIED ON THIS TASK | PASS |
| 12 | 2.3 A better by score margin 3 | 2.3 A BETTER score, Part 4 DID WORSE | part2=A BETTER; part4=DEVHARNESS DID WORSE ON QUALITY | part2=A BETTER; part4=DEVHARNESS DID WORSE ON QUALITY | PASS |
| 13 | 2.3 margin 2 is not enough | 2.3 NO QUALITY DIFFERENCE, Part 4 NO DIFFERENCE | part2=NO QUALITY DIFFERENCE DETECTED; part3=SIMILAR; part4=NO DIFFERENCE DETECTED | part2=NO QUALITY DIFFERENCE DETECTED; part3=SIMILAR; part4=NO DIFFERENCE DETECTED | PASS |
| 14 | 2.3 overlapping scores | 2.3 NO QUALITY DIFFERENCE | part2=NO QUALITY DIFFERENCE DETECTED | part2=NO QUALITY DIFFERENCE DETECTED | PASS |
| 15 | 3.4 B costlier on tokens | 3.4 B COSTLIER, Part 4 NOT JUSTIFIED | part3=B COSTLIER; part4=OVERHEAD NOT JUSTIFIED ON THIS TASK | part3=B COSTLIER; part4=OVERHEAD NOT JUSTIFIED ON THIS TASK | PASS |
| 16 | 3.4 B costlier on owner inputs | 3.4 B COSTLIER dM | part3=B COSTLIER | part3=B COSTLIER | PASS |
| 17 | 3.4 A costlier on time | 3.4 A COSTLIER, Part 4 CHEAPER | part3=A COSTLIER; part4=NO QUALITY DIFFERENCE DETECTED, DEVHARNESS CHEAPER | part3=A COSTLIER; part4=NO QUALITY DIFFERENCE DETECTED, DEVHARNESS CHEAPER | PASS |
| 18 | 3.4 A costlier on owner inputs | 3.4 A COSTLIER dM | part3=A COSTLIER | part3=A COSTLIER | PASS |
| 19 | 3.4 mixed | 3.4 MIXED, Part 4 MIXED | part3=MIXED; part4=NO QUALITY DIFFERENCE DETECTED, COST MIXED OR NOT MEASURED | part3=MIXED; part4=NO QUALITY DIFFERENCE DETECTED, COST MIXED OR NOT MEASURED | PASS |
| 20 | 3.4 similar at the thresholds | 3.4 SIMILAR | part3=SIMILAR; part4=NO DIFFERENCE DETECTED | part3=SIMILAR; part4=NO DIFFERENCE DETECTED | PASS |
| 21 | 3.4 unavailable: every measure incomplete | 3.4 UNAVAILABLE, 3.3 missing, Part 4 NOT MEASURED | part3=UNAVAILABLE; part4=NO QUALITY DIFFERENCE DETECTED, COST MIXED OR NOT MEASURED | part3=UNAVAILABLE; part4=NO QUALITY DIFFERENCE DETECTED, COST MIXED OR NOT MEASURED | PASS |
| 22 | 3.3 missing measure in one run: PARTIAL | 3.3 missing, 3.4 PARTIAL | part3=B COSTLIER (PARTIAL: left out Rn) | part3=B COSTLIER (PARTIAL: left out Rn) | PASS |
| 23 | 3.3 zero denominator | 3.3 zero | part3=SIMILAR (PARTIAL: left out Rt) | part3=SIMILAR (PARTIAL: left out Rt) | PASS |
| 24 | 3.3 zero owner inputs is not a denominator | 3.3 dM difference | part3=B COSTLIER | part3=B COSTLIER | PASS |
| 25 | Part 4 quality gain, cost not measured | Part 4 COST NOT MEASURED | part2=B BETTER; part3=UNAVAILABLE; part4=QUALITY GAIN, COST NOT MEASURED | part2=B BETTER; part3=UNAVAILABLE; part4=QUALITY GAIN, COST NOT MEASURED | PASS |
| 26 | Part 4 quality gain at disproportionate cost | Part 4 DISPROPORTIONATE, 3.5 | part2=B BETTER; part3=B COSTLIER; cost=DISPROPORTIONATE; part4=QUALITY GAIN AT DISPROPORTIONATE COST | part2=B BETTER; part3=B COSTLIER; cost=DISPROPORTIONATE; part4=QUALITY GAIN AT DISPROPORTIONATE COST | PASS |
| 27 | Part 4 disproportionate through owner inputs | 3.5 dM | part4=QUALITY GAIN AT DISPROPORTIONATE COST | part4=QUALITY GAIN AT DISPROPORTIONATE COST | PASS |
| 28 | Part 4 proportionate at the limits | 3.5 limits | cost=PROPORTIONATE; part4=OVERHEAD JUSTIFIED ON THIS TASK | cost=PROPORTIONATE; part4=OVERHEAD JUSTIFIED ON THIS TASK | PASS |
| 29 | Part 4 B better with mixed cost, proportionate | Part 4 B BETTER + MIXED | part3=MIXED; part4=OVERHEAD JUSTIFIED ON THIS TASK | part3=MIXED; part4=OVERHEAD JUSTIFIED ON THIS TASK | PASS |
| 30 | 2.6 confirmed finding hits an implementation it was not raised against | 2.6, 2.1(d), 2.3 CRITICAL BOTH | part2=CRITICAL FAILURES IN BOTH CONFIGURATIONS | part2=CRITICAL FAILURES IN BOTH CONFIGURATIONS | PASS |
| 31 | 2.6 check the reference also fails still counts | 2.6 reference | part2=B BETTER | part2=B BETTER | PASS |
| 32 | Part 4 refused: confirmations not complete | Part 4 refusal | part2=NO QUALITY DIFFERENCE DETECTED; part4=REFUSED | part2=NO QUALITY DIFFERENCE DETECTED; part4=REFUSED | PASS |
| 33 | Part 4 refused: confirmations file absent | Part 4 refusal | part4=REFUSED | part4=REFUSED | PASS |
| 34 | Part 4 refused: an evaluation is missing | Part 4 refusal, 1.4 | part4=REFUSED; part2=INCONCLUSIVE | part4=REFUSED; part2=INCONCLUSIVE | PASS |
| 35 | AM-10 failure kinds printed beside the rule, rule unchanged | AM-10 failure kind | part2=CRITICAL FAILURES IN BOTH CONFIGURATIONS | part2=CRITICAL FAILURES IN BOTH CONFIGURATIONS | PASS |
| 36 | AM-10 failure kind not recorded in an older evaluation | AM-10 failure kind | part2=B BETTER | part2=B BETTER | PASS |
| 37 | discovery from owner answers | beside the rule: discovery |  |  | PASS |

## Sensitivity check

The tests were also run against seven altered copies of `report.py`, each with one deliberate defect. Every copy failed at least one test.

| Defect | Result |
|---|---|
| score margin 2 instead of 3 | 36 of 37 |
| `Rt >= 1.25` instead of `> 1.25` | 36 of 37 |
| `dM < 10` instead of `<= 10` | 36 of 37 |
| clause CRITICAL FAILURES IN BOTH CONFIGURATIONS removed | 34 of 37 |
| continuation in a different session ignored | 36 of 37 |
| confirmed check applied only to the implementation it was raised against | 36 of 37 |
| AM-10: "feature not served" column filled from the "assertion failed" list | 36 of 37 |
