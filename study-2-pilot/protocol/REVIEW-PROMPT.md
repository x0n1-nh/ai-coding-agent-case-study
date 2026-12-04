You are reviewing several independent implementations of one feature of a Go server (gotify/server). They are in the folders `W`, `X`, `Y` and `Z` of this folder. `TASK.md` is the specification. `baseline/` is the codebase before the feature. `harness/` holds a server launcher and an example check (`harness/example_test.py`).

Do not read or write outside this folder.

Judge each implementation only against `TASK.md`. Ignore style, structure and anything `TASK.md` does not require.

For each implementation, list your findings in `findings.json` in this folder, in this form:

```json
{"findings": [
  {"id": "W-1", "implementation": "W", "file": "api/share.go", "line": 42,
   "evidence": "one sentence of evidence",
   "severity": "SERIOUS", "requirement": "S3",
   "quote": "the sentence of TASK.md that is violated, copied exactly",
   "check": "checks/W-1_test.py"}
]}
```

Severity:

- **SERIOUS**: a requirement of `TASK.md` can be violated.
- **MINOR**: a defect that violates no requirement.
- **NOTE**: an observation.

For every SERIOUS finding:

1. Write a black-box check in `checks/<id>_test.py`, in the style of `harness/example_test.py`. Fill its five constants. `QUOTE` is the violated sentence of `TASK.md`, copied exactly. The check talks to a server built from the tree only over HTTP. It passes when the requirement holds and fails when it is violated.
2. Run it on the implementation the finding is raised against, for example `TREE=W python3 checks/W-1_test.py`. Report the result in your summary.

A SERIOUS finding without a check, or whose check does not fail on its implementation, will not be counted.

Fields of each finding:

- `id`: the implementation letter and a number.
- `quote` and `check`: `null` for MINOR and NOTE findings.
- `line`: the line in the implementation's file.

When you are finished, say so, and give a short summary per implementation: the number of findings by severity, and the result of each check you ran.
