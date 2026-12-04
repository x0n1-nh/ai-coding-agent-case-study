# Tools

The scripts the experiment used, as they were used, plus three scripts added for this repository. During the experiment they lived in the lab folder `~/Projects/dhx-lab`, mostly under `bin/`. The documents in `../protocol/` refer to them by their lab paths (`lab/bin/report.py`, `sealed/acceptance/...`).

## Where lab paths are now

| In the lab | In this repository |
|---|---|
| `lab/bin/` | `tools/` |
| `lab/bin/vault/`, `lab/bin/seal.sh` | `tools/isolation/` |
| `lab/sealed/acceptance/` | `tests/acceptance/` |
| `lab/sealed/faults/` | `tests/faults/` |
| `lab/sealed/regression/` | `tests/regression/` (the test files themselves are fetched, see below) |
| `lab/sealed/reference/` | `implementations/reference.patch`; tools that need the tree expect it at `tests/reference/` |
| `lab/sealed/review-key.txt`, `lab/review/` | `results/review/` |
| `lab/runs/<workspace>/` | `results/runs/<workspace>/` (metrics, evaluation, owner log; the captured workspace is replaced by a patch) |
| `lab/protocol/TASK.md`, `RUN-PROMPT.md` | `task/` |
| `lab/devharness-frozen/` | `treatment/devharness-v0.3.3-alpha/`, reduced to the part the pilot installed: `starter-unified/`, `scripts/bootstrap.py` and `bootstrap.sh`, `VERSION`, `PROVENANCE.md`, `third_party/` |
| `lab/baseline/` | `baseline/`, created by `fetch-baseline.sh` (not in the repository) |

## Scripts used in the experiment

| Script | What it does | Runs from this repository |
|---|---|---|
| `prepare-tree.sh` | Creates the two placeholder files the Go server embeds instead of the web UI | yes |
| `regression.py` | Runs the baseline's own Go tests on a tree and compares with `tests/regression/baseline-results.json` | yes, after `fetch-baseline.sh` |
| `evaluate.sh` | Build, vet, the run's own tests, regression suite and acceptance tests on a copy of a tree; writes `evaluation.json`. Its last step calls `collect.py` | yes; without transcripts the `collect.py` step writes a `metrics.json` that marks them unavailable |
| `evaluate-all.sh` | `evaluate.sh` on the four captured runs | needs the captured workspaces, which are not published |
| `collect.py` | Reads the session transcripts and the workspace and writes `metrics.json` | needs the transcripts, which are not published |
| `report.py` | Applies the decision rule to the evaluations, metrics and confirmations; writes `results/RESULTS.md` and `results/results.csv` | yes |
| `test_report.py` | Rule tests: runs `report.py` on synthetic data | yes |
| `make-workspace.sh` | Clones the baseline into a workspace, prepares it, installs DevHarness for B | yes, after `fetch-baseline.sh` (level 2) |
| `verify_install.py` | Checks a B workspace against the framework's profile files | yes (level 2) |
| `budget.sh` | Prints the budget time a run has used (six-hour budget, 48-hour calendar limit) from its owner log in the operator folder | level 2 |
| `check-probe.sh`, `freeze.sh` | Probe evaluation and freeze of the lab | lab only; published for reference |
| `export-for-review.sh` | Copies product files of the four trees to a review folder under random letters | level 2 |
| `confirm-findings.sh` | Runs every review check on the four trees and the reference; writes `CONFIRMATIONS.json` | level 2; needs the review session's transcripts for its last part |
| `review/example_test.py` | The example check given to the review session | template |
| `isolation/` | Sealing the lab as root during the runs. **Do not run.** See `isolation/README.md` | no |

## Changes made for this repository

Only paths were changed, and only where a script must find files in the new layout. Comments and printed text were left as they were. Every change:

| File | Change |
|---|---|
| `regression.py` | `sealed/regression` → `tests/regression`; `bin/prepare-tree.sh` → `tools/prepare-tree.sh` |
| `report.py` | reads `results/runs/<workspace>/` instead of `runs/<workspace>/`, and `results/review/` instead of `review/` |
| `test_report.py` | `bin/report.py` → `tools/report.py`; its synthetic datasets are written to `results/runs/` and `results/review/` |
| `evaluate.sh` | `LAB` is the folder above the script instead of `/Users/operator/Projects/dhx-lab`; `bin/` → `tools/`; `sealed/acceptance/` → `tests/acceptance/` |
| `evaluate-all.sh` | `LAB` as above; `runs/` → `results/runs/`; `bin/` → `tools/` |
| `make-workspace.sh` | `LAB` as above; `devharness-frozen` → `treatment/devharness-v0.3.3-alpha`; `bin/` → `tools/` |
| `verify_install.py` | `devharness-frozen/starter-unified` → `treatment/devharness-v0.3.3-alpha/starter-unified` |
| `export-for-review.sh` | `LAB` as above; key → `results/review/review-key.txt`; `runs/` → `results/runs/`; `bin/` → `tools/`; `protocol/TASK.md` → `task/TASK.md`; `sealed/acceptance/harness/` → `tests/acceptance/harness/`; the text it replaces in `server.py` follows that file's new path |
| `confirm-findings.sh` | `LAB` as above; key and output → `results/review/`; `sealed/reference` → `tests/reference`; `runs/` → `results/runs/`; `bin/` → `tools/`; `protocol/TASK.md` → `task/TASK.md` |
| `../tests/acceptance/harness/server.py` | `bin/prepare-tree.sh` → `tools/prepare-tree.sh` |
| `../tests/acceptance/harness/spec.py` | `protocol/TASK.md` → `task/TASK.md` |

In every file, the original home-folder path was also replaced by `/Users/operator` and the local user name by `operator` (sanitization).

## Scripts added for this repository

They were not used in the experiment.

- `fetch-baseline.sh`: clones gotify/server at commit `e6361caa512547052b1013dbf4544e6d7ff32604` into `../baseline/` and copies the baseline's test files listed in `tests/regression/FILES.txt` into `tests/regression/files/`, checking each against `MANIFEST.sha256`.
- `level1.sh`: applies each patch to the baseline, runs `evaluate.sh` and the 13 review checks, and calls `level1_compare.py`.
- `level1_compare.py`: compares that re-evaluation with the published results.

## Requirements

macOS or Linux, bash, git, Go 1.27 (`GOTOOLCHAIN=local` is set by the scripts, so the installed version is used), a C compiler for the SQLite driver, and Python 3.9 or later at `/usr/bin/python3` (`evaluate.sh`, `level1.sh` and `confirm-findings.sh` call that path). The acceptance tests and review checks start the server on a free local port.
