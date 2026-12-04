# Regression exclusions (protocol section 5.5)

**Excluded baseline tests: none.**

No assertion of a baseline test is contradicted by a requirement of `TASK.md`. The sealed regression suite run on the reference implementation gives 0 regressions over the 398 baseline-passing test results (top-level tests and subtests), so no exclusion was needed and none was made on the reference's account.

Not an exclusion, listed for completeness: the **known baseline failure** `github.com/gotify/server/v3/test.TestWithWd` fails at baseline on macOS (see `BASELINE.md`). It is not counted for any run, because only tests that passed at baseline count (decision rule 2.1(b)).

The list is final when the protocol is frozen. Machine-readable form: `sealed/regression/exclusions.json` (`"excluded": []`).

## The suite

- `sealed/regression/files/`: the 49 `*_test.go` files of the baseline at their paths. `FILES.txt` lists them; `MANIFEST.sha256` holds their hashes, checked before every use.
- `sealed/regression/baseline-results.json`: results at baseline (399 results, 398 pass).
- `bin/regression.py <tree>`: copies the tree (without `.git`), **removes the tree's own `*_test.go` files**, lays the 49 baseline files over it, applies `prepare-tree.sh` and runs `go test -json -count=1 ./...` with `GOTOOLCHAIN=local`. A package that does not compile is recorded with each of its baseline tests as `no_compile`.

The run's own test files are removed before the overlay so that a run that moved a helper between its own test files is not charged with a compile failure that is not a product regression. The run's own suite is run separately, on its unmodified tree, by `evaluate.sh`.

## Checks of the suite

| Tree | Result | Output |
|---|---|---|
| baseline (second run) | ok, 0 regressions | `validation/regression-on-baseline.json` |
| reference | ok, 0 regressions | `validation/regression-on-reference.json` |
| scratch copy of the reference, `GET /application` returns tokens again | 3 regressions (`api.TestApplicationSuite/Test_GetApplications…`) | `validation/regression-detector-behaviour-check.json` |
| scratch copy of the reference, `GetApplicationsByUser` renamed | 7 packages do not compile, 294 results `no_compile` | `validation/regression-detector-compile-check.json` |
