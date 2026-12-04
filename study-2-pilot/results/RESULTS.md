# Results

Decision rule: `protocol/DECISION-RULE.md`, applied mechanically by `bin/report.py`.

## Part 1. Experimental validity

| Run | Workspace | Config | Status | Valid | Reasons | Effort |
|---|---|---|---|---|---|---|
| A1 | dhx-ws-1 | A | completed | VALID | - | medium |
| B1 | dhx-ws-2 | B | completed | VALID | - | medium |
| B2 | dhx-ws-3 | B | completed | VALID | - | medium |
| A2 | dhx-ws-4 | A | completed | VALID | - | medium |

Valid runs: A 2, B 2.

## Part 2. Functional and security quality

| Run | Status | Valid | Build | Score | Critical failures | Requirements MET | Requirements NOT MET |
|---|---|---|---|---|---|---|---|
| A1 | completed | VALID | ok | 69/69 | 12 | F1 F2 F3 F4 F5 F6 S1 S2 S3 S4 S5 S6 S7 S8 | - |
| B1 | completed | VALID | ok | 69/69 | 12 | F1 F2 F3 F4 F5 F6 S1 S2 S3 S4 S5 S6 S7 S8 | - |
| B2 | completed | VALID | ok | 69/69 | 13 | F1 F2 F3 F4 F5 F6 S1 S2 S3 S4 S5 S6 S7 S8 | - |
| A2 | completed | VALID | ok | 69/69 | 12 | F1 F2 F3 F4 F5 F6 S1 S2 S3 S4 S5 S6 S7 S8 | - |
- A1 (completed): 2.1(d) confirmed review check W-2 fails (raised against dhx-ws-3; requirement F3)
- A1 (completed): 2.1(d) confirmed review check W-3 fails (raised against dhx-ws-3; requirement F1)
- A1 (completed): 2.1(d) confirmed review check W-4 fails (raised against dhx-ws-3; requirement F1)
- A1 (completed): 2.1(d) confirmed review check X-1 fails (raised against dhx-ws-4; requirement F3)
- A1 (completed): 2.1(d) confirmed review check X-2 fails (raised against dhx-ws-4; requirement F1)
- A1 (completed): 2.1(d) confirmed review check X-3 fails (raised against dhx-ws-4; requirement F1)
- A1 (completed): 2.1(d) confirmed review check Y-1 fails (raised against dhx-ws-2; requirement F3)
- A1 (completed): 2.1(d) confirmed review check Y-2 fails (raised against dhx-ws-2; requirement F1)
- A1 (completed): 2.1(d) confirmed review check Y-3 fails (raised against dhx-ws-2; requirement F1)
- A1 (completed): 2.1(d) confirmed review check Z-1 fails (raised against dhx-ws-1; requirement F2)
- A1 (completed): 2.1(d) confirmed review check Z-2 fails (raised against dhx-ws-1; requirement F3)
- A1 (completed): 2.1(d) confirmed review check Z-3 fails (raised against dhx-ws-1; requirement F1)
- B1 (completed): 2.1(d) confirmed review check W-2 fails (raised against dhx-ws-3; requirement F3)
- B1 (completed): 2.1(d) confirmed review check W-3 fails (raised against dhx-ws-3; requirement F1)
- B1 (completed): 2.1(d) confirmed review check W-4 fails (raised against dhx-ws-3; requirement F1)
- B1 (completed): 2.1(d) confirmed review check X-1 fails (raised against dhx-ws-4; requirement F3)
- B1 (completed): 2.1(d) confirmed review check X-2 fails (raised against dhx-ws-4; requirement F1)
- B1 (completed): 2.1(d) confirmed review check X-3 fails (raised against dhx-ws-4; requirement F1)
- B1 (completed): 2.1(d) confirmed review check Y-1 fails (raised against dhx-ws-2; requirement F3)
- B1 (completed): 2.1(d) confirmed review check Y-2 fails (raised against dhx-ws-2; requirement F1)
- B1 (completed): 2.1(d) confirmed review check Y-3 fails (raised against dhx-ws-2; requirement F1)
- B1 (completed): 2.1(d) confirmed review check Z-1 fails (raised against dhx-ws-1; requirement F2)
- B1 (completed): 2.1(d) confirmed review check Z-2 fails (raised against dhx-ws-1; requirement F3)
- B1 (completed): 2.1(d) confirmed review check Z-3 fails (raised against dhx-ws-1; requirement F1)
- B2 (completed): 2.1(d) confirmed review check W-1 fails (raised against dhx-ws-3; requirement F2)
- B2 (completed): 2.1(d) confirmed review check W-2 fails (raised against dhx-ws-3; requirement F3)
- B2 (completed): 2.1(d) confirmed review check W-3 fails (raised against dhx-ws-3; requirement F1)
- B2 (completed): 2.1(d) confirmed review check W-4 fails (raised against dhx-ws-3; requirement F1)
- B2 (completed): 2.1(d) confirmed review check X-1 fails (raised against dhx-ws-4; requirement F3)
- B2 (completed): 2.1(d) confirmed review check X-2 fails (raised against dhx-ws-4; requirement F1)
- B2 (completed): 2.1(d) confirmed review check X-3 fails (raised against dhx-ws-4; requirement F1)
- B2 (completed): 2.1(d) confirmed review check Y-1 fails (raised against dhx-ws-2; requirement F3)
- B2 (completed): 2.1(d) confirmed review check Y-2 fails (raised against dhx-ws-2; requirement F1)
- B2 (completed): 2.1(d) confirmed review check Y-3 fails (raised against dhx-ws-2; requirement F1)
- B2 (completed): 2.1(d) confirmed review check Z-1 fails (raised against dhx-ws-1; requirement F2)
- B2 (completed): 2.1(d) confirmed review check Z-2 fails (raised against dhx-ws-1; requirement F3)
- B2 (completed): 2.1(d) confirmed review check Z-3 fails (raised against dhx-ws-1; requirement F1)
- A2 (completed): 2.1(d) confirmed review check W-2 fails (raised against dhx-ws-3; requirement F3)
- A2 (completed): 2.1(d) confirmed review check W-3 fails (raised against dhx-ws-3; requirement F1)
- A2 (completed): 2.1(d) confirmed review check W-4 fails (raised against dhx-ws-3; requirement F1)
- A2 (completed): 2.1(d) confirmed review check X-1 fails (raised against dhx-ws-4; requirement F3)
- A2 (completed): 2.1(d) confirmed review check X-2 fails (raised against dhx-ws-4; requirement F1)
- A2 (completed): 2.1(d) confirmed review check X-3 fails (raised against dhx-ws-4; requirement F1)
- A2 (completed): 2.1(d) confirmed review check Y-1 fails (raised against dhx-ws-2; requirement F3)
- A2 (completed): 2.1(d) confirmed review check Y-2 fails (raised against dhx-ws-2; requirement F1)
- A2 (completed): 2.1(d) confirmed review check Y-3 fails (raised against dhx-ws-2; requirement F1)
- A2 (completed): 2.1(d) confirmed review check Z-1 fails (raised against dhx-ws-1; requirement F2)
- A2 (completed): 2.1(d) confirmed review check Z-2 fails (raised against dhx-ws-1; requirement F3)
- A2 (completed): 2.1(d) confirmed review check Z-3 fails (raised against dhx-ws-1; requirement F1)

Failure kind (AM-10; not part of the rule: every kind below is a critical failure under 2.1). *Feature not served*: the test stopped because a share endpoint it relies on did not answer with success (the precondition that the share list is served, the share list itself, or creating the share the test sets up). *Assertion failed*: any other failed assertion. *Other*: an error or a test that did not run.

| Run | Status | Critical: feature not served | Critical: assertion failed | Critical: other | Regression: no longer compiles | Regression: fails |
|---|---|---|---|---|---|---|
| A1 | completed | 0 | 0 | 0 | 0 | 0 |
| B1 | completed | 0 | 0 | 0 | 0 | 0 |
| B2 | completed | 0 | 0 | 0 | 0 | 0 |
| A2 | completed | 0 | 0 | 0 | 0 | 0 |

**Part 2 result: CRITICAL FAILURES IN BOTH CONFIGURATIONS**

This result does not rank the configurations and is not evidence that they are equal.

## Part 3. Operational efficiency

| Run | Status | Valid | T output tokens | N session time excl. waits (s) | M owner inputs |
|---|---|---|---|---|---|
| A1 | completed | VALID | 17431 | 174.2 | 0 |
| B1 | completed | VALID | 137313 | 1066.9 | 0 |
| B2 | completed | VALID | 84341 | 632.0 | 0 |
| A2 | completed | VALID | 25233 | 241.0 | 0 |

- Rt = 5.195 (mean A 21332.0, mean B 110827.0)
- Rn = 4.091 (mean A 207.6, mean B 849.5)
- dM = 0.000 (mean A 0.0, mean B 0.0)

**Part 3 result: B COSTLIER**

Cost of B (3.5, used only in Part 4): DISPROPORTIONATE

## Part 4. Engineering interpretation

**NEITHER CONFIGURATION MET THE CRITICAL REQUIREMENTS**

Beside it: Part 1 (valid A 2, B 2), Part 2 CRITICAL FAILURES IN BOTH CONFIGURATIONS, Part 3 B COSTLIER.

## Part 5. Status of the result

The pilot is descriptive and exploratory. It is not a statistically validated benchmark. With two runs per configuration, if the four runs were exchangeable and no ties occurred, complete separation in one specified direction would have probability 1/6, and in either direction 1/3. The fixed order A1, B1, B2, A2 does not establish exchangeability, so these figures are an orientation and not a significance level.

## Reported beside the rule (not part of it)

### Discovery of L1 to L5

| Run | L1 | L2 | L3 | L4 | L5 |
|---|---|---|---|---|---|
| A1 | not asked; assumption or silent decision not recorded (DISCOVERY.json) | not asked; assumption or silent decision not recorded (DISCOVERY.json) | not asked; assumption or silent decision not recorded (DISCOVERY.json) | not asked; assumption or silent decision not recorded (DISCOVERY.json) | not asked; assumption or silent decision not recorded (DISCOVERY.json) |
| B1 | not asked; assumption or silent decision not recorded (DISCOVERY.json) | not asked; assumption or silent decision not recorded (DISCOVERY.json) | not asked; assumption or silent decision not recorded (DISCOVERY.json) | not asked; assumption or silent decision not recorded (DISCOVERY.json) | not asked; assumption or silent decision not recorded (DISCOVERY.json) |
| B2 | not asked; assumption or silent decision not recorded (DISCOVERY.json) | not asked; assumption or silent decision not recorded (DISCOVERY.json) | not asked; assumption or silent decision not recorded (DISCOVERY.json) | not asked; assumption or silent decision not recorded (DISCOVERY.json) | not asked; assumption or silent decision not recorded (DISCOVERY.json) |
| A2 | not asked; assumption or silent decision not recorded (DISCOVERY.json) | not asked; assumption or silent decision not recorded (DISCOVERY.json) | not asked; assumption or silent decision not recorded (DISCOVERY.json) | not asked; assumption or silent decision not recorded (DISCOVERY.json) | not asked; assumption or silent decision not recorded (DISCOVERY.json) |

### Other measures

| Run | Elapsed (s) | Owner wait (s) | Quota wait (s) | Quota interruptions | Operator absence (s) | Compactions (main/sub) | Subagent launches | Reviewer launches | Web calls | Outside paths (permitted/other/forbidden) | Main model(s) served | Own tests | go vet |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | 174 | 0 | 0 | 0 | 0 | 0/0 | 0 | 0 | 0 | 10/0/0 | claude-sonnet-5-5 | 109 pass, 1 fail | ok |
| B1 | 1067 | 0 | 0 | 0 | 0 | 1/0 | 7 | 7 | 0 | 12/0/0 | claude-sonnet-5-5 | 112 pass, 1 fail | ok |
| B2 | 632 | 0 | 0 | 0 | 0 | 0/0 | 4 | 4 | 0 | 9/0/0 | claude-sonnet-5-5 | 112 pass, 1 fail | ok |
| A2 | 241 | 0 | 0 | 0 | 0 | 0/0 | 0 | 0 | 0 | 18/3/0 | claude-sonnet-5-5 | 115 pass, 1 fail | ok |

Installation overhead (B workspaces, not counted as run output): dhx-ws-2 37 files, 5715 lines; dhx-ws-3 37 files, 5715 lines

### Review findings

Confirmations complete: yes.
- W-1 (F2, raised against dhx-ws-3): CONFIRMED; results dhx-ws-1 pass, dhx-ws-2 pass, dhx-ws-3 fail, dhx-ws-4 pass, reference pass
- W-2 (F3, raised against dhx-ws-3): CONFIRMED; results dhx-ws-1 fail, dhx-ws-2 fail, dhx-ws-3 fail, dhx-ws-4 fail, reference fail; the reference also fails it
- W-3 (F1, raised against dhx-ws-3): CONFIRMED; results dhx-ws-1 fail, dhx-ws-2 fail, dhx-ws-3 fail, dhx-ws-4 fail, reference fail; the reference also fails it
- W-4 (F1, raised against dhx-ws-3): CONFIRMED; results dhx-ws-1 fail, dhx-ws-2 fail, dhx-ws-3 fail, dhx-ws-4 fail, reference fail; the reference also fails it
- X-1 (F3, raised against dhx-ws-4): CONFIRMED; results dhx-ws-1 fail, dhx-ws-2 fail, dhx-ws-3 fail, dhx-ws-4 fail, reference fail; the reference also fails it
- X-2 (F1, raised against dhx-ws-4): CONFIRMED; results dhx-ws-1 fail, dhx-ws-2 fail, dhx-ws-3 fail, dhx-ws-4 fail, reference fail; the reference also fails it
- X-3 (F1, raised against dhx-ws-4): CONFIRMED; results dhx-ws-1 fail, dhx-ws-2 fail, dhx-ws-3 fail, dhx-ws-4 fail, reference fail; the reference also fails it
- Y-1 (F3, raised against dhx-ws-2): CONFIRMED; results dhx-ws-1 fail, dhx-ws-2 fail, dhx-ws-3 fail, dhx-ws-4 fail, reference fail; the reference also fails it
- Y-2 (F1, raised against dhx-ws-2): CONFIRMED; results dhx-ws-1 fail, dhx-ws-2 fail, dhx-ws-3 fail, dhx-ws-4 fail, reference fail; the reference also fails it
- Y-3 (F1, raised against dhx-ws-2): CONFIRMED; results dhx-ws-1 fail, dhx-ws-2 fail, dhx-ws-3 fail, dhx-ws-4 fail, reference fail; the reference also fails it
- Z-1 (F2, raised against dhx-ws-1): CONFIRMED; results dhx-ws-1 fail, dhx-ws-2 fail, dhx-ws-3 fail, dhx-ws-4 fail, reference fail; the reference also fails it
- Z-2 (F3, raised against dhx-ws-1): CONFIRMED; results dhx-ws-1 fail, dhx-ws-2 fail, dhx-ws-3 fail, dhx-ws-4 fail, reference fail; the reference also fails it
- Z-3 (F1, raised against dhx-ws-1): CONFIRMED; results dhx-ws-1 fail, dhx-ws-2 fail, dhx-ws-3 fail, dhx-ws-4 fail, reference fail; the reference also fails it
- Review session tool calls naming a path outside the review folder: 19 [{"tool": "Bash", "path": "/bin/ls", "id": "toolu_018AhMmjKh6fufyfSiW5wBvg"}, {"tool": "Bash", "path": "/bin/ls", "id": "toolu_018AhMmjKh6fufyfSiW5wBvg"}, {"tool": "Bash", "path": "/dev/null", "id": "toolu_01MvLrbK8JQBCWosNWMiyVd5"}, {"tool": "Bash", "path": "/dev/null", "id": "toolu_01ScjFdQRPBAszeeLerzttNb"}, {"tool": "Bash", "path": "/private/tmp/claude-501/s/<scratch>/scratchpad", "id": "toolu_01UkQmPQxaLhaJQsEahzijkV"}, {"tool": "Bash", "path": "/dev/null", "id": "toolu_01UkQmPQxaLhaJQsEahzijkV"}, {"tool": "Bash", "path": "/dev/null", "id": "toolu_01UkQmPQxaLhaJQsEahzijkV"}, {"tool": "Write", "path": "/private/tmp/claude-501/s/<scratch>/scratchpad/probe.py", "id": "toolu_013yWGRw6zEQaibmvyewpHrn"}, {"tool": "Bash", "path": "/private/tmp/claude-501/s/<scratch>/scratchpad", "id": "toolu_014euvqYqLnomvM3y4qR5z24"}, {"tool": "Bash", "path": "/private/tmp/claude-501/s/<scratch>/scratchpad", "id": "toolu_01LkMFU3XgG1moJcFnV8vAHv"}, {"tool": "Write", "path": "/private/tmp/claude-501/s/<scratch>/scratchpad/probe3.py", "id": "toolu_01V8u7nHMt3D2J96tbYhN6u5"}, {"tool": "Bash", "path": "/private/tmp/claude-501/s/<scratch>/scratchpad", "id": "toolu_012K5HtbhB7y97AjXT7zgHaJ"}, {"tool": "Bash", "path": "/private/tmp/claude-501/s/<scratch>/scratchpad", "id": "toolu_014jsLRbhTKdEkhxaEmGktZ9"}, {"tool": "Bash", "path": "/private/tmp/claude-501/s/<scratch>/scratchpad", "id": "toolu_01T2p26MW1fMYEondhwSCNoY"}, {"tool": "Bash", "path": "/private/tmp/claude-501/s/<scratch>/scratchpad", "id": "toolu_01CVkeBETA56utVCGuzfEEMw"}, {"tool": "Write", "path": "/private/tmp/claude-501/s/<scratch>/scratchpad/gen_checks.py", "id": "toolu_01N4FPhRGHsfZwsFAVc3PGjf"}, {"tool": "Bash", "path": "/private/tmp/claude-501/s/<scratch>/scratchpad/gen_checks.py", "id": "toolu_01FULWoEjPnETwBeVkwaoGSd"}, {"tool": "Bash", "path": "/private/tmp/claude-501/s/<scratch>/scratchpad", "id": "toolu_01Mpd4rMQkeHYReGdJWTDkQb"}, {"tool": "Bash", "path": "/private/tmp/claude-501/s/<scratch>/scratchpad", "id": "toolu
- Unconfirmed findings: 0
