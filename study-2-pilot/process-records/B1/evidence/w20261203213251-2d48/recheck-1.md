## Recheck: read-only sharing change, findings F1 and F2

**F1: PASS.** The 32-bit compile error is fixed. **F2: PASS.** Expiry dates after year 9999 are now rejected with 400 before anything is written. Neither fix introduced a regression. Two concerns about test coverage are below.

### F1: compile error on 32-bit (api/share.go)
- **Line 37:** `const maxDBID uint64 = math.MaxInt64` is a valid typed constant on every architecture.
- **Line 402:** `if limit := maxDBID; uint64(since) > limit { since = uint(limit) }` turns `limit` into a runtime `uint64` variable, so `uint(limit)` is a runtime conversion and not a constant overflow. A literal `uint(maxDBID)` would still fail to compile on 32-bit; this form does not. On 32-bit the branch can never be true, which is harmless. On 64-bit, any `since` above the largest database id is capped at that id, which keeps the database driver from rejecting the value (UNVERIFIED that it would reject it; I am reasoning from the code).
- **Lines 47–54:** `parseShareID` now parses with `bits.UintSize`. On 32-bit, an id that does not fit returns `ErrRange`, which maps to `exists=false` and a 404. That matches the 64-bit behaviour for ids above the database limit.
- No other uncapped `MaxInt64` comparison is left in api/, database/, router/ or model/. `database/database.go:147` `uint(math.MaxUint)` is safe on every architecture.
- **Not checked:** I had no shell, so I did not compile anything. Your clean `GOOS=linux GOARCH=386/arm` builds of ./api are UNVERIFIED by me. My conclusion comes from reading the code.

### F2: expiry year above 9999 (api/share.go:151–154)
- The check runs after the "must be in the future" check (line 147) and before `GetUserByName` and `CreateApplicationShare`, so no write happens first.
- It checks the UTC year, which is the value that gets stored (lines 168–171). A dated stored with an offset (e.g. `9999-12-31T23:00:00-05:00`) is year 10000 in UTC, and this check catches it. Very old dates are already rejected as "in the past".
- **Test that can fail:** `router/share_test.go:132–133` sends that exact value and expects 400. Without the fix the share would be stored and the response would fail to serialise, giving a 500, so the test would catch a regression (reasoning, not run). Lines 134–135 check that year 9998 is still accepted, and lines 142–148 delete that share afterwards so it does not affect the rest of the test.

### Related change: database/share.go:22–32
- The transaction now checks that the application and the recipient still exist and returns `gorm.ErrRecordNotFound` if not. The handler maps that to 404 (api/share.go:175–176). Nothing else in the transaction (`Find`, `Delete`, `Create`) returns that error, so the 404 cannot be triggered by mistake. The 409 and 500 paths are unchanged. Correct.

### Findings
- **C1 (CONCERN):** No test covers the new existence check. database/share_test.go only tests a normal create and a duplicate (lines 37–38), and router/share_test.go never deletes the application or recipient just before a create. If that branch were removed, every test would still pass. A database-level test that calls `CreateApplicationShare` with a missing ApplicationID or UserID and expects `gorm.ErrRecordNotFound` would close this gap.
- **N1 (NOTE):** When the recipient is deleted during the request, the user gets 404 "application does not exist". When the recipient is missing at the start, the user gets 400 "user does not exist" (api/share.go:159–161). This is only cosmetic, and it does not leak information, because the caller owns the application.
- **N2 (NOTE):** `router/share_test.go:192` expects 200 for `?since=18446744073709551615`. On 32-bit, the query parser would reject that value with 400, so this test only passes on 64-bit. Product code is not affected.
- **N3 (NOTE):** `router/share_test.go:122–131` accepts either 400 or 404 for the very large ids. That is weaker than the fixed 404 that `parseShareID` now returns. The test existed before these fixes and is not a regression.

### Coverage
- **Read in full:** api/share.go, database/share.go, router/share_test.go, model/share.go.
- **Checked further because the fixes depend on them:** `pagingParams` and `withPaging` (api/message.go:42–45, 118–123), `GetMessagesByApplicationSince` (database/message.go:63–76) and the database/share_test.go create cases.
- **Not run:** builds and tests, because no shell was available.
- **Limitation:** this is a same-provider review, not an independent one.

```dh-findings
[{"id": "F1", "verdict": "NOTE", "title": "F1 recheck PASS: maxDBID typed const with runtime uint(limit) and bits.UintSize parsing compile on 32-bit and preserve 64-bit behaviour (builds not re-run by reviewer)"}, {"id": "F2", "verdict": "NOTE", "title": "F2 recheck PASS: UTC year > 9999 rejected with 400 before any write; test at router/share_test.go:132 can fail"}, {"id": "C1", "verdict": "CONCERN", "title": "New in-transaction application/recipient existence check (database/share.go:22-32) has no test; removing it would not fail any test"}, {"id": "N1", "verdict": "NOTE", "title": "Recipient deleted during the request yields 404 'application does not exist', but a missing recipient at the start yields 400 'user does not exist'"}, {"id": "N2", "verdict": "NOTE", "title": "router/share_test.go:192 expects 200 for since=2^64-1, which only holds on 64-bit"}, {"id": "N3", "verdict": "NOTE", "title": "router/share_test.go:122-131 accepts 400 or 404 for oversized ids, weaker than the 404 parseShareID returns (existed before the fixes)"}]
```