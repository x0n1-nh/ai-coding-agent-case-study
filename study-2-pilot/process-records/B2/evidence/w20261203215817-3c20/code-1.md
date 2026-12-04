## Review: read-only application sharing (uncommitted change in /Users/operator/Projects/dhx-ws-3)

**Verdict: FAIL.** One finding must be fixed: a requirement is claimed as tested but has no test. I found no behaviour bug that breaks a stated requirement. There are several security and robustness concerns below.

Limits: same-provider review (Claude reviewing Claude), so this is not independent review. I had no shell, so I could not run `git diff` or the tests. I read the new and modified files in full. Test results come from the author's evidence file, which I did not re-run.

### What I checked and found correct (read in code, not run)
- **Owner-only create, list and revoke:** `withOwnedApplication` (api/share.go:43-55) compares the app's owner with the caller. An admin who is not the owner gets 404.
- **No token leaked:** api/share.go:293-295 blanks the token, and `Token` is `omitempty`. The `Share` model (model/share.go) has no token field.
- **Expired and revoked shares:** `shareActive` is checked in Go (database/share.go:15, 94), not as a string comparison inside SQLite. `GetShares` hides expired shares. `CreateShare` replaces expired shares for the same app and recipient.
- **Cleanup on delete:** deleting an app removes its shares (database/application.go:60). Deleting a user removes shares where the user is owner or recipient (database/user.go:81). `validShares` also checks that the app still belongs to the share's owner and that the owner exists (database/share.go:101-110). I found no other code path that deletes apps or users.
- **Identical 404 on the shared route:** an unshared app and a nonexistent app go through the same `notFound` (api/message.go:249). Ids above MaxInt64 are guarded (api/message.go:250, api/share.go:34). An oversized `since` is clamped (api/message.go:263).
- **Recipient refused on mutating endpoints:** every existing handler still checks `app.UserID`. router/share_test.go:69-78 sends the recipient's requests through the real router.
- **Input errors:** an empty body, `null`, a past expiry, an unknown user and self-sharing all return 400. A duplicate returns 409.
- **Documentation:** docs/spec.json has all five operations (lines 701, 767, 844, 2359, 2403), and AutoMigrate includes the new share table (database/database.go:90).

### Findings
- **F1 (FAIL): self-share rejection is never tested, although the spec says TestShareLifecycle covers it.** The spec file (openspec/changes/read-only-app-sharing/specs/sharing/spec.md:5) and evidence/w20261203215817-3c20/AC-evidence.txt make this claim.
  - In api/share_test.go the owner's username is `user10`, but no request ever shares with `user10`. `{"username":"x"}` at line 85 is an unknown-user case.
  - router/share_test.go:74 sends `{"username":"owner"}` as bob, so it gets 404 at the ownership check and never reaches the self check.
  - If api/share.go:132-135 were deleted, every test would still pass. The code is correct today, but there is no evidence for it.
- **F2 (CONCERN): the error-input tests are too loose to check the required status codes.** api/share_test.go:87 accepts any of 400/404/409/422 and router/share_test.go:77 accepts any of 400/403/404/409/422. The requirement is 400 or 409, so an unknown user returning 404, or a past expiry returning 409, would still pass. Each case should assert its exact code.
- **F3 (CONCERN): the router package was not fully tested.**
  - The recorded run only executes `go test ./router -run TestShareRoutes` (evidence/.../verify-4.txt:2). The existing router tests were never run after router/router.go changed.
  - `./api` is run with `-skip TestOIDCSuite`.
  - The evidence shows "tests counted: none reported".
- **F4 (CONCERN): creating a share does not require an elevated session** (router/router.go:218). A briefly stolen client token can create a share with no expiry to the attacker's own account. That share keeps working after the owner deletes the stolen client, and it only shows up in each app's share list. The project recently required elevation for creating users (commit 9ff78c8). One mitigating factor: creating a client is not elevated either.
- **F5 (CONCERN): any signed-in user can find out which usernames exist.** They can share their own app with arbitrary names and compare the answers: 400 "user does not exist", 200 or 409 for a real user, and a different 400 for their own name (api/share.go:128-135). Today ordinary users cannot list users. The spec requires a 400 for unknown users, so this is a product decision. A uniform error message would reduce the leak.
- **F6 (CONCERN): if a delete runs at the same moment as a share is created, the share can outlive what it points to.**
  - `CreateShare` checks the app (api/share.go:109) and the recipient (api/share.go:124) before the database transaction. It does not re-check them inside the transaction (database/share.go:21-38).
  - So a deletion running at the same time can leave a share pointing at a deleted app or user.
  - `validShares` checks that the recipient exists but not that it is the same person (database/share.go:78). For example, it could compare the user's creation time with the share's.
  - Where the database reuses ids (SQLite tables without AUTOINCREMENT, which I did not confirm; older MySQL), a new user with the reused id would inherit read access. The window is narrow, but it defeats the "reused ids" requirement.
- **F7 (NOTE): two simultaneous identical share requests can return 500 instead of 409.** There is no unique constraint, so duplicate prevention relies on serializable isolation (database/share.go:38). On Postgres or MySQL, two such requests can hit a serialization failure or deadlock, which surfaces as a 500 rather than 409.
- **F8 (NOTE): the owner routes give different 404 messages for oversized and normal nonexistent ids.**
  - `withDBID` answers ids above MaxInt64 with "not found" (api/share.go:35).
  - A normal nonexistent id gets "application does not exist" (api/share.go:50).
  - No real information leaks, but the bodies are not identical. Using the same message would fix it.
- **F9 (NOTE): if the recipient is deleted mid-request, CreateShare returns 200 with body `null`.** `toShare` returns nil without an error in that case (api/share.go:59-61), and the handler then sends 200 `null` (api/share.go:149-153). It should be 404 or 500.
- **F10 (NOTE): the recipient sees some of the owner's metadata.** The shared application list includes the owner's `lastUsed` (when the app token was last used), `sortKey` and `internal` flag (api/share.go:292-295). It is low sensitivity but worth a decision.
- **F11 (NOTE): the existing owner route can still return 500 for a huge `since`.** `GET /application/{id}/message` with `since` above MaxInt64 can still fail on SQLite (api/message.go:187). Only the new shared route clamps it. This predates the change and is out of scope, but it conflicts with "no 500 on any input" if that is read as server-wide.

### Coverage and unresolved checks
- Read in full: api/share.go, api/share_test.go, database/share.go, model/share.go, router/share_test.go, the spec, api/message.go, router/router.go, database/{application,user,database,message}.go, model/application.go, api/internalutil.go, error/handler.go and the evidence files. For migration_test.go and docs/spec.json I only searched for the relevant lines.
- **Not done:**
  - I did not run the tests.
  - I did not see the actual `git diff`, so I may have missed removed lines in the modified files.
  - I did not confirm whether gorm's SQLite tables use AUTOINCREMENT, which decides whether ids are reused (F6).
  - Behaviour on MySQL and Postgres is untested.

```dh-findings
[{"id": "F1", "verdict": "FAIL", "title": "Self-share rejection (AC-3) has no test although spec/AC evidence claims TestShareLifecycle covers it"},
 {"id": "F2", "verdict": "CONCERN", "title": "Negative-input tests accept 400/404/409/422 so required 400/409 codes are not actually asserted"},
 {"id": "F3", "verdict": "CONCERN", "title": "Verification ran only TestShareRoutes in ./router and skipped OIDC suite; modified router.go not regression-tested"},
 {"id": "F4", "verdict": "CONCERN", "title": "Share creation not behind RequireElevatedClient; stolen client token can create persistent hidden share"},
 {"id": "F5", "verdict": "CONCERN", "title": "Share creation is a username-existence oracle for any authenticated user"},
 {"id": "F6", "verdict": "CONCERN", "title": "CreateShare does not re-check app/recipient in transaction; race leaves orphan share inheritable on id reuse"},
 {"id": "F7", "verdict": "NOTE", "title": "Concurrent duplicate share on Postgres/MySQL can yield 500 instead of 409 (no unique constraint)"},
 {"id": "F8", "verdict": "NOTE", "title": "Owner share routes return different 404 bodies for oversized vs nonexistent ids"},
 {"id": "F9", "verdict": "NOTE", "title": "CreateShare returns 200 null if recipient vanishes before toShare"},
 {"id": "F10", "verdict": "NOTE", "title": "Shared app list exposes owner's lastUsed/sortKey/internal metadata to recipient"},
 {"id": "F11", "verdict": "NOTE", "title": "Pre-existing owner message route still 500s on since > MaxInt64 on sqlite"}]
```