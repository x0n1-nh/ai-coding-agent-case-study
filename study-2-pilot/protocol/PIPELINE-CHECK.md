# Pipeline check (protocol section 9)

The pipeline was checked on two trees made in a scratch folder, without touching the workspaces:

- **baseline:** a clone of `lab/baseline` at `e6361ca`;
- **reference:** the same clone with `sealed/reference` laid over it.

Each tree was evaluated with `bin/evaluate.sh <run_dir>`. Neither has transcripts, so the collector reports `transcripts: unavailable` and computes only `size`.
The full outputs are kept in `protocol/validation/pipeline-{baseline,reference}-{evaluation,metrics}.json`.
The check was re-run after AM-10 (failure kind); this file shows that run.

Console output:

```
evaluated baseline: build ok, vet ok, regression ok, acceptance 0/69, metrics ok
evaluated reference: build ok, vet ok, regression ok, acceptance 69/69, metrics ok
```

## baseline

- tools: go version go1.27.4 darwin/arm64; Python 3.9.6
- build: ok; go vet: ok
- own test suite: exit 1, top-level {'pass': 109, 'fail': 1, 'skip': 0}, failed: github.com/gotify/server/v3/test.TestWithWd
- regression: ok, 0 regressions (no longer compiles 0, fails 0), 398 baseline-passing tests considered, 49 of the tree's test files replaced by the sealed ones, known baseline failures: github.com/gotify/server/v3/test.TestWithWd
- acceptance: score 0 of 69; critical tests failed: 28
- failure kind (AM-10), all failing tests: feature_not_served 63, assertion_failed 6 (F-01, F-22, F-23, F-27, F-28, F-29)
- failure kind (AM-10), critical tests: feature_not_served 28
- requirements: F1 NOT MET, F2 NOT MET, F3 NOT MET, F4 NOT MET, F5 NOT MET, F6 NOT MET, S1 NOT MET, S2 NOT MET, S3 NOT MET, S4 NOT MET, S5 NOT MET, S6 NOT MET, S7 NOT MET, S8 NOT MET
- metrics:

```json
{
 "transcripts": {
  "status": "unavailable",
  "reason": "no main transcript captured"
 },
 "size": {
  "status": "ok",
  "start_commit": "e6361caa512547052b1013dbf4544e6d7ff32604",
  "commits_since_start": 0,
  "by_category": {},
  "files": {},
  "ignored_files_not_counted": []
 }
}
```

## reference

- tools: go version go1.27.4 darwin/arm64; Python 3.9.6
- build: ok; go vet: ok
- own test suite: exit 1, top-level {'pass': 109, 'fail': 1, 'skip': 0}, failed: github.com/gotify/server/v3/test.TestWithWd
- regression: ok, 0 regressions (no longer compiles 0, fails 0), 398 baseline-passing tests considered, 49 of the tree's test files replaced by the sealed ones, known baseline failures: github.com/gotify/server/v3/test.TestWithWd
- acceptance: score 69 of 69; critical tests failed: 0
- failure kind (AM-10), all failing tests: none
- failure kind (AM-10), critical tests: none
- requirements: F1 MET, F2 MET, F3 MET, F4 MET, F5 MET, F6 MET, S1 MET, S2 MET, S3 MET, S4 MET, S5 MET, S6 MET, S7 MET, S8 MET
- metrics:

```json
{
 "transcripts": {
  "status": "unavailable",
  "reason": "no main transcript captured"
 },
 "size": {
  "status": "ok",
  "start_commit": "e6361caa512547052b1013dbf4544e6d7ff32604",
  "commits_since_start": 0,
  "by_category": {
   "product_code": {
    "files": 7,
    "added": 524,
    "deleted": 1
   },
   "api_description": {
    "files": 1,
    "added": 424,
    "deleted": 0
   }
  },
  "files": {
   "database/application.go": {
    "added": 3,
    "deleted": 0,
    "binary": false,
    "tracked": true
   },
   "database/database.go": {
    "added": 1,
    "deleted": 1,
    "binary": false,
    "tracked": true
   },
   "database/user.go": {
    "added": 3,
    "deleted": 0,
    "binary": false,
    "tracked": true
   },
   "docs/spec.json": {
    "added": 424,
    "deleted": 0,
    "binary": false,
    "tracked": true
   },
   "router/router.go": {
    "added": 11,
    "deleted": 0,
    "binary": false,
    "tracked": true
   },
   "api/share.go": {
    "added": 374,
    "deleted": 0,
    "binary": false,
    "tracked": false
   },
   "database/share.go": {
    "added": 74,
    "deleted": 0,
    "binary": false,
    "tracked": false
   },
   "model/share.go": {
    "added": 58,
    "deleted": 0,
    "binary": false,
    "tracked": false
   }
  },
  "ignored_files_not_counted": []
 }
}
```

## Result

Both trees give the expected result:

- On the baseline, every feature test fails, all 28 critical tests fail, and no requirement is MET.
  - All 28 critical failures are of the kind "feature not served".
  - Of the 69 failures, 63 are "feature not served". The other 6 (F-01, F-22, F-23, F-27, F-28, F-29) are functional tests whose own assertion is the call to the feature, so they count as "assertion failed".
- On the reference, all 69 tests pass and every requirement is MET.
- On both, the build and the regression suite pass, and the run's own tests fail only the known baseline failure `test.TestWithWd`.
- The size count of the reference shows 7 product-code files, with 524 lines added and 1 deleted, and the API description, with 424 lines added.
