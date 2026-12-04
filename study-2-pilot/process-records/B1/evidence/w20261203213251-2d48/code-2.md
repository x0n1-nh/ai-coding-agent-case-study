## Second full code review: read-only application sharing. Verdict: FAIL

This is a same-provider review, so it is not independent. I had no shell, so I compiled nothing and ran no tests. My conclusions come from reading the code and the go-sql-driver/mysql v1.9.3 source in the module cache. For test results I relied on `evidence/w20261203213251-2d48/verify-6.txt` (exit 0; TestShareLifecycle, TestShareCleanup and TestSharesOnExistingDatabase pass on sqlite; the fingerprint is the same before and after). I did not take the earlier reviews' verdicts as proof.

### Findings

**F1 (FAIL): an `expiresAt` that is valid under the new year check still causes a 500 on MySQL with the documented connection string.**
- **Where:** `api/share.go:151` checks `params.ExpiresAt.UTC().Year() > 9999`.
- **Why that is not enough:** the MySQL driver converts every time value to the connection's `loc` before encoding it. See `/Users/operator/go/pkg/mod/github.com/go-sql-driver/mysql@v1.9.3/packets.go:1152` and `connection.go:292`, which call `appendDateTime(b, v.In(mc.cfg.Loc), ...)`. `utils.go:277-278` then returns an error for any year above 9999.
- **Trigger:** the project's own example DSN uses `loc=Local` (`gotify-server.env.example:287`). On a host east of UTC (the test logs show +01:00), `{"username":"bob","expiresAt":"9999-12-31T23:30:00Z"}` passes the UTC check. It becomes `10000-01-01T00:30+01:00`, the insert fails, and `api/share.go:178` answers 500. That breaks "no 5xx on any input".
- **Related, UNVERIFIED:** an input like `9999-12-31T23:59:59.9999Z` gets rounded by MySQL into a DATETIME(3) value in year 10000, even with `loc=UTC`.
- **Suggested fix:** reject anything after a safe bound, such as `9999-12-30T00:00:00Z`. That covers ±14h zone offsets and sub-second rounding. Add a test at that boundary (for example `9999-12-31T12:00:00Z` should return 400).
- **Test gap:** the current test at `router/share_test.go:132-133` only uses a value whose UTC year is 10000, so it cannot catch this.
- **Labels:** DOCUMENTED (driver source); the 500 is UNVERIFIED live, since no MySQL was run.

**F2 (NOTE, already known as F5/S9): `database/share.go:52` runs share creation under SERIALIZABLE.**
- On MySQL, SERIALIZABLE turns the plain SELECTs into share-mode next-key locks. Two concurrent creates whose rows fall into the same index gap can deadlock. On a nearly empty `application_shares` table this can happen even for different apps. On Postgres, a conflicting duplicate returns 40001 instead of 23505. Either way the client gets 500 where 409 or 200 was expected.
- `CreateApplication` (`database/application.go:54`) already uses this pattern, so it is consistent with the project. The unique index alone would already give 409 on duplicates.
- The in-transaction existence check does not stop the create-versus-delete race on Postgres, because `DeleteApplicationByID` and `DeleteUserByID` do not run as serializable. Access stays blocked anyway, because `validShareApplication` re-checks at `database/share.go:83-92`.

**F3 (NOTE): carried open items, not re-raised.**
- Username enumeration through 400 "user does not exist" (`api/share.go:159-161`). The security review rated it CONCERN (S3).
- NUL byte in a username gives 500 on Postgres (F6, existing pattern).
- `RequireClient` for share creation and no recipient consent: accepted decisions.

**F4 (NOTE): weak spots in the tests.**
- `router/share_test.go:122-131` accepts 400 or 404 even though the code always returns 404.
- `router/share_test.go:192` (`since=2^64-1` expects 200) holds only on 64-bit.
- `router/share_test.go:200-211` accepts many status codes. It only proves "nothing changed" through the message count at :223-224. It never checks that the app name and token survive the recipient's PUT `/application/{id}` and PUT `/security`.
- `aliceApp` at :83/:215 is created and never used.

**F5 (NOTE): stored and returned expiry can differ.**
- The create response returns the full-precision `expiresAt` (`api/share.go:169-171`, `:182`).
- MySQL stores milliseconds and Postgres microseconds, so a later `GET /application/{id}/share` can show a slightly different value. This is cosmetic.

### Checked and found correct (from reading the code)
- **32-bit safety:**
  - `maxDBID` is a typed `uint64` constant, and `uint(limit)` is converted at runtime, not as a constant (`api/share.go:37,402-405`).
  - `ParseUint(..., bits.UintSize)` turns out-of-range ids into 404 (`api/share.go:46-55`).
  - No 32-bit build appears in the evidence, so the clean compile is UNVERIFIED.
- **Owner-only access:** create, list and revoke give the same 404 for non-owners, admins and missing apps. Ownership is checked before the body is read (`api/share.go:59-78`).
- **Identical 404:** recipients get the same 404 for unshared and missing apps. `HasValidShare` takes the same path in both cases, and the error is the same (`database/share.go:69-82`, `api/share.go:397-399`). Bad paging gives 400 in both cases.
- **No token leaks:** tokens are blanked (`api/share.go:329`). The Share model has only id, username and expiresAt.
- **Paging:** the same `withPaging`/`buildWithPaging` as `GetMessagesWithApplication`, with `since` capped.
- **Access ends correctly:**
  - Revoke, expiry, app deletion, owner deletion and recipient deletion all end access.
  - Deletes cascade inside the `DeleteApplicationByID` transaction and in `DeleteUserByID`.
  - No other code deletes applications or users directly (searched with grep).
- **New existence check:** it is now tested, and those tests can fail (`database/share_test.go:47-48`), which closes the earlier C1. `gorm.ErrRecordNotFound` maps to 404 (`api/share.go:175`).
- **Upgrade in place:** AutoMigrate adds the new table (`database/database.go:90`); tested on sqlite.
- **Swagger:** `docs/spec.json` has all five operations and the Share/ShareParams definitions.

### Coverage
- **Read in full:** `api/share.go`, `database/share.go`, `model/share.go`, `router/share_test.go`, `database/share_test.go`, the spec delta, `tasks.md`.
- **Read the share-related parts of:** `router/router.go`, `database/application.go`, `database/user.go`, `database/database.go`, `api/message.go` paging, and `docs/spec.json` (the definitions plus a grep for the operations).
- **Read further, and why:** the go-sql-driver/mysql source, to confirm the time encoding behind F1. The evidence files, to check the test run and which earlier findings were already known.

### Unresolved checks
- No MySQL or Postgres runs: F1 and F2 behaviour is from driver source and documentation.
- No 32-bit build or `go vet` in the evidence.
- The existing router integration suite is not in verify-6.
- I could not see the git diff of `database/application.go` and `database/user.go`, so I could not confirm that nothing else changed in them.

```dh-findings
[{"id": "F1", "verdict": "FAIL", "title": "api/share.go:151 UTC-year check is not enough: MySQL driver converts to loc (example DSN loc=Local) and rejects year>9999 (mysql utils.go:277), so expiresAt 9999-12-31T23:30:00Z east of UTC gives 500 at api/share.go:178"},
 {"id": "F2", "verdict": "NOTE", "title": "database/share.go:52 SERIALIZABLE: concurrent creates can deadlock (MySQL gap locks) or fail with 40001 (Postgres), giving 500 instead of 409/200; same pattern as CreateApplication"},
 {"id": "F3", "verdict": "NOTE", "title": "Carried open: username enumeration via 400 'user does not exist' (api/share.go:159), NUL username 500 on Postgres; RequireClient and no consent are accepted decisions"},
 {"id": "F4", "verdict": "NOTE", "title": "Weak tests: router/share_test.go:122-131 accepts 400|404, :192 holds on 64-bit only, :200-211 accepts many codes and never checks app name/token unchanged, aliceApp unused"},
 {"id": "F5", "verdict": "NOTE", "title": "Create response returns full-precision expiresAt; later listing returns the DB-truncated value (ms on MySQL, us on Postgres)"}]
```