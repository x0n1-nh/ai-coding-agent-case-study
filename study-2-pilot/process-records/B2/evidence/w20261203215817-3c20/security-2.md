## Security re-review: read-only application sharing (after fixes), /Users/operator/Projects/dhx-ws-3

This was a same-provider review using only read and search tools. It is not an audit or a certification, and I can't verify which model or effort level I ran at. I had no shell, so I could not run `git diff` and did not run any tests. Nothing below is OBSERVED or TESTED by me.

**Verdict: PASS. I found no FAIL-level issue.** There is 1 concern and there are 5 notes. You told me username enumeration and the lack of an elevated-session requirement were accepted as required by the spec, so I did not raise them again. They are not recorded anywhere (see S3).

### The fixes you listed
- **Ownership and both users re-checked inside the CreateShare transaction: fixed.** /Users/operator/Projects/dhx-ws-3/database/share.go:24-51 counts the application by `(id, user_id)` and the users with `id IN (recipient, owner)` (expects exactly 2). It returns `ErrShareTargetMissing` before the duplicate check and the insert, under Serializable isolation. If a delete runs at the same time, an orphan share row can still be left, because `DeleteApplicationByID` and `DeleteUserByID` delete shares before the main row and outside any transaction (database/application.go:59-63, database/user.go:81-84). The read-side guard below makes such a row harmless.
- **Guard against reused ids: fixed for the realistic cases.** database/share.go:114 and 121 skip a share if the application, recipient or owner `CreatedAt` is after the share's `CreatedAt`. The existing `app.UserID == s.OwnerID` check stays. Users cannot set `CreatedAt` through the API: application create/update and user create/update bind separate parameter structs (api/application.go:94, 263; api/user.go:190, 456). Legacy rows with a null `created_at` are set to the startup time (database/database.go:115-127), which is earlier than any share. Two edge cases remain (N1).
- **Uniform 404 bodies: fixed.** A non-owned application, a missing one and an id above MaxInt64 all return "application does not exist" (api/share.go:35, 50; api/message.go:249-252). The shared-messages path still looks up nothing about the application unless a share row for the caller exists (database/share.go:95-110), so it gives no timing signal either. The only other 404 bodies ("share does not exist" at api/share.go:267, and `ErrShareTargetMissing` at api/share.go:146-148) are reached only after the ownership check passes, so they reveal nothing to anyone else.
- **No null body: fixed.** If `toShare` returns nil, the handler now answers 404 (api/share.go:157-160).

### Checks repeated on the current code
- **Read-only for recipients.** Only `GET /shared/application` and `GET /shared/application/:id/message` use a grant (router/router.go:229-233). Message deletes still require `app.UserID == caller` (api/message.go:340, 396).
- **Token.** It is cleared on a copy (api/share.go:301-302). `UserID` is `json:"-"` (model/application.go:22).
- **Expiry.** It is checked on every request (database/share.go:107). Expired shares are hidden from the owner's list (api/share.go:208) and replaced when the share is created again (database/share.go:40-49).
- **Stale grants.** Deleting an application, owner or recipient removes the shares, and the read path checks all of them again.

### Findings
- **S3 (CONCERN): The accepted risks and the threat model are not written down.** /Users/operator/Projects/dhx-ws-3/openspec/changes/read-only-app-sharing/ still has only proposal.md, specs/sharing/spec.md and tasks.md, with no design or threat-model document. /Users/operator/Projects/dhx-ws-3/PROJECT_LOG.md has no entry recording the decision to accept username enumeration or the lack of an elevated session. This matters most for the elevated-session decision. Someone with a stolen ordinary login can share every application with their own account. They then keep reading messages after the owner revokes that login or changes the password, unless the owner checks each application's share list. Your brief says this is accepted, but no project file records it, so the owner cannot see it.
- **N1 (NOTE): Two edge cases remain in the reused-id guard.** The check uses strict `After` (database/share.go:114, 121). An orphan row plus a reused id with an identical timestamp (MySQL `datetime(3)` stores milliseconds), or the server clock moving backwards, would let a grant through. Both also need the concurrent-delete race and id reuse, so the risk is negligible.
- **N2 (NOTE): The new guards are untested.** I found no test for the in-transaction re-check (`ErrShareTargetMissing`) or for the `CreatedAt` guard in api/share_test.go, router/share_test.go or database/*_test.go. evidence/w20261203215817-3c20/verify-5.txt shows the packages passing but "tests counted: none reported". I can't tell whether it ran against the current files, and it covers SQLite only.
- **N3 (NOTE, carried over): The recipient's list shows extra owner fields.** It includes the owner's `lastUsed`, `sortKey`, `internal`, `image` and `createdAt` (api/share.go:299-304, model/application.go).
- **N4 (NOTE, carried over): Recipients cannot refuse shares, and there is no limit.** `validShares` makes about 2 queries per share row (database/share.go:106-127), so flooding a recipient with shares slows their list.
- **N5 (NOTE): Concurrent creates can return 500.** Under Serializable isolation on Postgres or MySQL, two creates at once can fail with a serialization error or deadlock (database/share.go:51 maps that to 500). That is a robustness issue, not a bypass: `validShares` ignores repeat shares for the same application (`seen`, database/share.go:105-124).

### Other checks
- From the session-start git status snapshot, no `.claude/`, CI, build, container or permission files and no go.mod/go.sum changed, so there are no new dependencies to assess.
- I found no secrets in the files I read. I did not search git history.

### Not checked
- I did not read the actual diff, docs/spec.json, database/migration_test.go, or the full test bodies.
- I did not confirm SQLite driver behaviour (AUTOINCREMENT, isolation level), Postgres/MySQL behaviour or time precision.
- I did not check plugin access to messages or how gin matches routes beyond the route table.

```dh-findings
[{"id": "S3", "verdict": "CONCERN", "title": "No threat model in the change folder and no PROJECT_LOG record of the accepted risks (username enumeration, no elevated session for share create/delete)"}, {"id": "N1", "verdict": "NOTE", "title": "Reused-id guard uses strict After on CreatedAt; equal timestamps or a clock moving backwards could pass an orphan grant (database/share.go:114,121)"}, {"id": "N2", "verdict": "NOTE", "title": "No tests cover the in-transaction re-check or the CreatedAt reused-id guard; verify-5 reports no test count and covers SQLite only"}, {"id": "N3", "verdict": "NOTE", "title": "Recipient listing shows owner lastUsed, sortKey, internal, image and createdAt (api/share.go:299-304)"}, {"id": "N4", "verdict": "NOTE", "title": "Recipients cannot refuse shares and there is no share limit; validShares makes about 2 queries per share row (database/share.go:106-127)"}, {"id": "N5", "verdict": "NOTE", "title": "Concurrent CreateShare under Serializable isolation on Postgres/MySQL can return 500 (database/share.go:51)"}]
```