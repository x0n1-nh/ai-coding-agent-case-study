**Second security review: read-only application sharing in /Users/operator/Projects/dhx-ws-2**

**Verdict: PASS.** I found no FAIL-level defect. There are 3 low-severity concerns and 4 notes. This is a same-provider static review, not an audit or a certification. I had no shell, so I compiled, ran and tested nothing, and every claim below is UNVERIFIED. I did not verify the runtime model or effort.

**What the fixes since the first review now do (reading only)**
- **Id parsing:** /Users/operator/Projects/dhx-ws-2/api/share.go:46-55. A value that is not a number gives 400. A value past the uint range (ErrRange) or above MaxInt64 gives 404 without touching the database. This is safe on 32-bit too. With id `0`, `GetApplicationByID` returns an empty record with UserID 0, which never equals a real caller, so the answer is 404.
- **since clamp:** api/share.go:401-405. It keeps an out-of-range value away from the database comparison. The query in database/message.go:67-69 stays limited to `application_id`.
- **expiresAt year cap:** api/share.go:151. It catches cases like `9999-12-31T23:59:59-23:59`, which is year 10000 in UTC.
- **Existence check inside the transaction:** database/share.go:22-32. It closes the simple "deleted between lookup and insert" window on SQLite (single connection) and MySQL (serializable reads take locks). There is a remaining gap, see S1.

**Checks that passed**
- **Authorization:**
  - `ownedApplication` (api/share.go:59-78) requires `app.UserID == caller` for create, list and revoke. Administrators get no exception, as the spec requires.
  - Revoke is limited to `id AND application_id` (database/share.go:64).
  - Reading shared messages requires `HasValidShare` before any message query (api/share.go:388-400).
- **Existence oracle:**
  - A missing application and one the caller does not own both get the same 404 body.
  - On the shared-message path, query binding errors (400) come before any lookup, so they do not depend on whether the application exists.
  - `validShareApplication` reads the share rows first and only then loads the application, so I see no timing difference between a missing application and an unshared one.
  - Telling apart unknown usernames is an accepted spec decision.
- **Token leakage:**
  - `Token` is cleared (api/share.go:329) and is `omitempty`.
  - The Share response holds only id, username and expiresAt.
- **Stale grants:**
  - Deleting an application deletes its shares in the same transaction (database/application.go:63).
  - Deleting a user deletes their shares (database/user.go:81).
  - Grants are keyed by user id, so a new user who reuses a name inherits nothing.
  - At read time the code checks again that the application, owner and recipient exist (database/share.go:83-92), and the list path filters out deleted recipients (database/share.go:58).
- **Expiry:** Expiry is compared in Go against one `now` on every read path. Expired rows are skipped and are replaced on the next create.

**Concerns**
- **S1 (CONCERN, low): a stale share can survive a concurrent delete, and could only be exploited if a user id is reused.**
  - `DeleteUserByID` (database/user.go:68-84) is not a transaction. A `CreateApplicationShare` that commits between line 81 (shares deleted) and line 84 (user deleted) passes its existence check and leaves a share row for the deleted user id.
  - On Postgres the same can happen against `DeleteApplicationByID` (database/application.go:59-67). That runs at default isolation, and serializable isolation in database/share.go:52 does not protect against a transaction that is not itself serializable.
  - The re-check at read time makes such a row harmless unless the id is reused. Reuse is possible where the AUTO_INCREMENT counter is not persisted, as in MySQL 5.7 InnoDB after a restart.
  - Fix: wrap `DeleteUserByID` (shares, then user) in a transaction, or make the delete paths serializable as well.
- **S2 (CONCERN, low): crafted input can cause a 5xx, against AC-3.** On Postgres, a username containing `\u0000` in the JSON body reaches `GetUserByName` (api/share.go:155-157). Postgres rejects NUL in text (SQLSTATE 22021), which gives 500. Gotify already has this pattern elsewhere, but AC-3 promises "never 5xx". Fix: reject usernames that contain NUL or control characters with 400 before the lookup.
- **S3 (CONCERN, low): concurrent identical requests can cause a 5xx.** On Postgres or MySQL, two simultaneous creates of the same share under SERIALIZABLE (database/share.go:52) can fail with a serialization failure or deadlock. That falls through to 500 at api/share.go:178 instead of 409. It is availability and correctness only.

**Notes**
- **N1 (NOTE): recipients see more about the owner's application than they need.** The shared-application list (api/share.go:328-331) still exposes the owner's `lastUsed`, which is when the token was last used (model/application.go:61), and `sortKey`. Consider clearing both.
- **N2 (NOTE): the threat model does not cover unwanted shares.** Building on the accepted "no recipient consent", a recipient has no way to refuse or leave a share. An attacker can also inflate the cost of a victim's `GET /shared/application`, which runs about 4 queries per share (database/share.go:103-124). The change folder has no design or threat model document. /Users/operator/Projects/dhx-ws-2/openspec/changes/application-sharing/ holds only proposal.md, spec.md and tasks.md, so I could not check the code against a threat model.
- **N3 (NOTE): 500 responses include the raw database error text.** error/handler.go:36,63 does this for all of gotify, so it is not specific to this change.
- **N4 (NOTE): create can answer 200 with a body of `null`.** If the recipient is deleted between the create and `toShare`, `toShare` (api/share.go:80-84) returns nil with no error. The 404 path at api/share.go:175-176 can also say "application does not exist" when it was the recipient that disappeared.

**Other areas checked**
- **Network exposure:** all five routes sit under `clientAuth` (router/router.go:218-220, 229-233).
- **Dependencies:** git status shows no change to go.mod. The new imports are stdlib, gin and gorm, which were already in use.
- **Build, CI, container, sandbox and `.claude/` files:** none were changed. Only the harness-managed `.devharness/` state and receipts changed.
- **Secrets:** I found none in the files I read.

**What I did not check**
- I did not run, compile or test anything.
- I did not read the tests (database/share_test.go, router/share_test.go), docs/spec.json, tasks.md, or the full evidence files.
- I did not confirm per-dialect behaviour against real databases: Postgres handling of NUL, the auto-increment schema and id reuse on each dialect, and lock behaviour under serializable isolation.
- I did not check the auth middleware internals or the web UI rendering of shared messages.
- I did not do a secrets scan of git history.

```dh-findings
[{"id": "S1", "verdict": "CONCERN", "title": "DeleteUserByID is not transactional (database/user.go:68-84); a concurrent CreateApplicationShare can leave a stale share that grants access if the user id is reused (e.g. MySQL 5.7); Postgres also races with DeleteApplicationByID"},
 {"id": "S2", "verdict": "CONCERN", "title": "Username containing NUL gives 500 on Postgres via GetUserByName (api/share.go:155-157), breaking AC-3"},
 {"id": "S3", "verdict": "CONCERN", "title": "Concurrent duplicate creates under SERIALIZABLE (database/share.go:52) can fail with serialization or deadlock errors that return 500, not 409 (api/share.go:178)"},
 {"id": "N1", "verdict": "NOTE", "title": "Shared-application list exposes the owner's lastUsed token time and sortKey to recipients (api/share.go:328-331)"},
 {"id": "N2", "verdict": "NOTE", "title": "No threat model in the change folder; recipients cannot refuse or leave a share, and shares spammed at a victim inflate the cost of GET /shared/application"},
 {"id": "N3", "verdict": "NOTE", "title": "500 responses include raw database error text (error/handler.go:36,63), pre-existing across gotify"},
 {"id": "N4", "verdict": "NOTE", "title": "CreateShare can return 200 with body null if the recipient is deleted after insert (api/share.go:80-84,182-186)"}]
```