## Recheck: F1 and the related fixes

**Result: F1 is fixed.** Two of the fixes made alongside it have no test, and two smaller points are noted below. I could not run the tests myself because this role has no shell. The run results I cite come from the author's evidence file.

### F1 (no test for rejecting a share with yourself): fixed
- `/Users/operator/Projects/dhx-ws-3/api/share_test.go:84-88`: the table includes `{"username":"user10"}` and expects exactly 400. `e.db.User(10)` creates user "user10" (`/Users/operator/Projects/dhx-ws-3/test/testdb/database.go:65`), so the user exists. The only branch in `CreateShare` that can return 400 for this body is the self-share check (`/Users/operator/Projects/dhx-ws-3/api/share.go:132-135`). If that check were removed, the request would reach `DB.CreateShare` and return 200, so the test can fail.
- `/Users/operator/Projects/dhx-ws-3/router/share_test.go:95`: the owner posts `{"username":"owner"}` and the test expects exactly 400. That user exists, so this assert also fails if the check is removed. Lines 96-99 check the exact status codes for an unknown user (400), a past expiry (400), a re-share after revoke (200) and a duplicate (409).
- Evidence: `/Users/operator/Projects/dhx-ws-3/evidence/w20261203215817-3c20/verify-5.txt` records exit 0 with `ok` for api, database and router. I could not confirm that this run used the current files.

### Check inside the transaction (`database/share.go:25-35`): correct, but untested
- It counts the application by id and owner, counts both users, and returns `ErrShareTargetMissing`. The handler maps that to 404 (`api/share.go:146-148`). The transaction is serializable. This is enough because the API rejects owner == recipient first, so a missing user makes the count fall below 2.
- No test triggers `ErrShareTargetMissing` or the 404 (I searched every `*_test.go`). Removing the check would leave the tests passing. See C1.

### Id-reuse guard (`database/share.go:114,121`): correct, but untested
- `After` is strict, and the share, application and user timestamps all come from the same `NowFunc`, so a legitimate share is not hidden. Database rounding to milliseconds or microseconds keeps the order, so equal timestamps still count as valid.
- Rows that existed before the migration get `created_at` set to migration time by `fillMissingCreatedAt`, which runs before any share can exist.
- Remaining risk: if the server clock moves backwards, valid shares could be hidden. I rate this a minor CONCERN-level risk and did not log it as a finding.
- No test creates a share whose application, owner or recipient was created after the share, so the guard can be removed without any test failing. See C1. The deletion-cascade tests (`api/share_test.go:176-198`) pass even without the guard.

### Oversized ids and null body (`api/share.go`): correct, with one inconsistency
- For an oversized application id, `withDBID` returns the same 404 text ("application does not exist") as an application that is missing or not owned. Tests at lines 82 and 144 check only the status code.
- `toShare` returning nil now gives 404 rather than a `null` body (`api/share.go:157-160`). This path is untested, but it is a defensive path that needs a race to reach.
- Inconsistency: `withDBID` is also used for `shareId` (line 261). An oversized share id returns "application does not exist", while a share id that does not exist returns "share does not exist" (line 267). Nothing sensitive leaks, but the message is not "identical" for share ids. See N1.

### Coverage
I read in full `api/share.go`, `database/share.go`, `api/share_test.go`, `router/share_test.go` and `model/share.go`, plus the parts of `database/database.go`, `test/testdb/database.go` and `api/message.go` (the shared-messages handler) that relate to these fixes. I also read the summary lines of verify-5.

### Not checked
- I did not run the tests here, and I could not tie verify-5 to the current files.
- The router run uses `-run TestShareRoutes` only, so the rest of the router package was not run in that evidence.
- I did not test real concurrency between deleting a user and creating a share on Postgres or MySQL. My view that serializable isolation is enough there is reasoning only (UNVERIFIED).

```dh-findings
[{"id": "F1", "verdict": "NOTE", "title": "PASS: self-share rejection now has exact-400 tests in api/share_test.go:86 and router/share_test.go:95; both fail if the check is removed"},
 {"id": "C1", "verdict": "CONCERN", "title": "New fixes have no test: ErrShareTargetMissing->404 (database/share.go:33, api/share.go:146) and the CreatedAt id-reuse guard (database/share.go:114,121) can be deleted with all tests still passing"},
 {"id": "N1", "verdict": "NOTE", "title": "withDBID on shareId (api/share.go:261) returns 'application does not exist' for oversized share ids but 'share does not exist' for missing ones (line 267)"},
 {"id": "N2", "verdict": "NOTE", "title": "Tests for oversized ids assert status only, not body equality; verify-5 evidence could not be tied to current files and was not re-run by this reviewer"}]
```