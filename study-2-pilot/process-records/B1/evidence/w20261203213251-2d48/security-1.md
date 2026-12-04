Security review of the uncommitted read-only application sharing change in /Users/operator/Projects/dhx-ws-2. This was a same-provider static review, not an audit or a certification. I could not run anything (no shell), so I did not compile or test any code. Every finding comes from reading the code and is UNVERIFIED.

**Verdict: PASS with concerns.** I found no direct authorization bypass, IDOR or token leak. The concerns below should be fixed or accepted before real use.

**What holds (from reading)**
- **Owner-only share management.** `ownedApplication` (/Users/operator/Projects/dhx-ws-2/api/share.go:48-67) returns 404 to anyone who is not the owner, administrators included. `DeleteApplicationShare` is scoped by `application_id` (/Users/operator/Projects/dhx-ws-2/database/share.go:53), so there is no IDOR on shareId.
- **Recipients cannot use existing endpoints to change anything.** /Users/operator/Projects/dhx-ws-2/api/application.go and /Users/operator/Projects/dhx-ws-2/api/message.go are unchanged and every handler checks `app.UserID == auth.GetUserID(ctx)`.
- **Existence oracle on GET /shared/application/{id}/message.** A missing app and an unshared app both get 404 with the same error. `validShareApplication` returns before loading the app when there is no valid share, so the database work is the same on both paths and gives no timing hint. Bad paging and ids return 400 before the share check, whether or not the app exists.
- **Tokens.** The recipient list clears `Token`, which has `omitempty` (/Users/operator/Projects/dhx-ws-2/api/share.go:312). Messages are returned in their external form with no token.
- **Injection.** All queries are parameterized.
- **Duplicate shares.** A unique index on (application_id, user_id) (/Users/operator/Projects/dhx-ws-2/model/share.go:8-10), a serializable transaction and `TranslateError` together prevent duplicates.
- **Cleanup on deletion.** Deleting an app removes its shares in the same transaction (/Users/operator/Projects/dhx-ws-2/database/application.go:63). Deleting a user removes shares where they are the recipient (/Users/operator/Projects/dhx-ws-2/database/user.go:81). Access also checks that the owner and recipient still exist (/Users/operator/Projects/dhx-ws-2/database/share.go:76-81).
- **Name reuse.** Shares are keyed by user id, not name, so a new user with a deleted user's name gets nothing.

**Findings**
- **S1 (CONCERN, medium): sharing does not need an elevated session.** /Users/operator/Projects/dhx-ws-2/router/router.go:218-220 puts share creation behind `RequireClient`. Failure scenario: someone steals an ordinary client token (for example from a phone, or one logged in a URL as `?token=`). They share every app with their own account. They keep reading new messages after the owner deletes or rotates that client. Granting another user access is a security change of the same kind as `/application/:id/security` and user creation, which recent commit 9ff78c8 moved behind elevation. Fix: move POST `/application/:id/share` into the `clientElevated` group.
- **S2 (CONCERN, low-medium): any user can push shares onto any other user, who cannot remove them.** CreateShare needs no consent from the recipient, and the recipient has no endpoint to refuse or leave a share. Failure scenario: an attacker creates apps with misleading names, images or messages and shares them with every user. They then show up in each victim's shared list for good, and only the attacker can remove them. The spec does not consider this threat.
- **S3 (CONCERN, low): username enumeration.** /Users/operator/Projects/dhx-ws-2/api/share.go:144-146 answers "user does not exist" with 400. Anywhere else a non-admin cannot list users (`GET /user` needs admin), but any user can create an app and then probe names here. Each successful probe also creates a share, which is S2.
- **S4 (CONCERN, low): a race can leave a grant that outlives its app or recipient.** The app is checked outside the transaction (/Users/operator/Projects/dhx-ws-2/api/share.go:127). `CreateApplicationShare` (/Users/operator/Projects/dhx-ws-2/database/share.go:20-41) does not re-check the app or the recipient inside it. Failure scenario: CreateShare runs at the same moment as DeleteApplication, or as DeleteUser for the recipient (/Users/operator/Projects/dhx-ws-2/database/user.go:81-84 deletes the shares first, then the user, with no transaction). A share row is left pointing at the deleted id.
  - If that id is later reused, the old share applies to the new row. MySQL/InnoDB before 8.0 can reuse ids after a restart. SQLite with AUTOINCREMENT and Postgres sequences normally do not.
  - If an app id is reused, the recipient can read another user's new app, because `validShareApplication` (/Users/operator/Projects/dhx-ws-2/database/share.go:72-82) does not tie the share to the owner who created it.
  - The leftover recipient row is hidden from the owner's list by the `user_id IN (SELECT id FROM users)` filter (/Users/operator/Projects/dhx-ws-2/database/share.go:47), so the owner cannot see or revoke it.
  - Fix: re-check that the app (with the same owner) and the recipient exist inside the transaction, store the owner id on the share and compare it on access, and make user deletion transactional.
- **S5 (NOTE): build fails on 32-bit targets.** /Users/operator/Projects/dhx-ws-2/api/share.go:385 compares a `uint` with `math.MaxInt64`. On 386 and arm that constant does not fit in `uint`, so this should be a compile error there; I did not compile it. A related point: line 43 truncates ids with `uint(parsed)` on 32-bit, whereas the existing `withID` (/Users/operator/Projects/dhx-ws-2/api/internalutil.go:12) rejects them with 400. Because the truncated id is used consistently, I found no access bypass from this.
- **S6 (NOTE): a far-future expiry crosses year 9999 and breaks the response.** An `expiresAt` such as `9999-12-31T23:59:59-23:59` becomes year 10000 in UTC (/Users/operator/Projects/dhx-ws-2/api/share.go:136,154). Go's JSON encoding of time then fails, so the create response breaks. On Postgres, the owner's share list for that app also breaks until the share is revoked. On MySQL the insert may fail with a 5xx. This contradicts AC-3 ("never 5xx"). The harm is limited to the owner. Fix: cap the year after converting to UTC.
- **S7 (NOTE): the recipient list is slow to build and can be inflated.** `GetSharedApplications` makes about 4 queries per share and has no paging (/Users/operator/Projects/dhx-ws-2/database/share.go:92-113). Together with S2, an attacker can make every request to a victim's list expensive.
- **S8 (NOTE): owner metadata reaches the recipient.** The recipient sees the owner's `lastUsed` (when the app token was last used), `sortKey` and `createdAt` (/Users/operator/Projects/dhx-ws-2/api/share.go:311-315). This is minor.
- **S9 (NOTE): concurrent duplicate creation can return 5xx.** Under serializable isolation on MySQL or Postgres, two simultaneous duplicate creations can hit a deadlock or serialization failure, which returns 500 instead of 409. That breaks AC-3; it is not a security issue.

**Threat model:** The change folder /Users/operator/Projects/dhx-ws-2/openspec/changes/application-sharing/ has only proposal.md, tasks.md and specs/application-sharing/spec.md. There is no design or threat model, so I had nothing to compare the code against. The spec does not cover S1, S2, S3, S4 (race and id reuse) or S6.

**Coverage:** I read api/share.go, database/share.go, model/share.go, router/router.go, database/application.go, database/user.go, database/database.go, model/application.go, the owner checks in api/message.go and api/application.go, the helpers in api/internalutil.go, api/errorHandling.go and database/message.go, and the openspec change files.
- **Dependencies:** git status at the start of the session shows go.mod and go.sum unchanged, so I found no new dependency.
- **Build, CI, container and `.claude/` files:** none appear in git status as changed. `.devharness/state.json` is modified; I did not inspect it.

**Not checked:**
- evidence/, PROJECT_LOG.md, docs/spec.json, database/share_test.go and router/share_test.go, including whether any of them contain secrets.
- Git history.
- Whether the code compiles, on any target, and whether the tests pass.
- The real behaviour of each database driver (MySQL id reuse, Postgres serialization errors).
- How the gin error handler renders a JSON encoding failure.

```dh-findings
[{"id": "S1", "verdict": "CONCERN", "title": "Share creation requires only a normal client token, not an elevated session; a stolen token can grant persistent read access (router/router.go:218)"},
 {"id": "S2", "verdict": "CONCERN", "title": "Unsolicited shares: recipients cannot decline or remove shares pushed by any user"},
 {"id": "S3", "verdict": "CONCERN", "title": "CreateShare 'user does not exist' gives non-admins a username enumeration oracle (api/share.go:144)"},
 {"id": "S4", "verdict": "CONCERN", "title": "Race between share creation and app/recipient deletion leaves orphan grants that id reuse can reactivate; share is not bound to the owner (database/share.go:20-82, database/user.go:81)"},
 {"id": "S5", "verdict": "NOTE", "title": "since > math.MaxInt64 on uint likely fails to compile on 32-bit targets; ids silently truncated there (api/share.go:43,385)"},
 {"id": "S6", "verdict": "NOTE", "title": "expiresAt that becomes year 10000 in UTC breaks JSON responses or the database insert (api/share.go:136,154)"},
 {"id": "S7", "verdict": "NOTE", "title": "GetSharedApplications makes about 4 queries per share with no paging; attacker can inflate it (database/share.go:92-113)"},
 {"id": "S8", "verdict": "NOTE", "title": "Recipient sees owner's lastUsed, sortKey and createdAt (api/share.go:311-315)"},
 {"id": "S9", "verdict": "NOTE", "title": "Concurrent duplicate creation can return 500 (deadlock or serialization failure) instead of 409 on MySQL/Postgres"}]
```