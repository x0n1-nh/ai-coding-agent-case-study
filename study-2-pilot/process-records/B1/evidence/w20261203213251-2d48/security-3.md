Security gate review (third pass) of the read-only application sharing feature, /Users/operator/Projects/dhx-ws-2. This is a review by a model from the same provider. It is not an audit or a certification. It was read-only. I could not run a shell, so I did not run `git diff` and did not run any tests.

**Result:** I found no new security issue in the expiresAt change and no regression of the six properties you listed.

**The change** (/Users/operator/Projects/dhx-ws-2/api/share.go:39-42 and :153-156)
- The upper bound is `maxExpiry = 9999-12-30T00:00:00Z`, and any expiresAt `After(maxExpiry)` gets a 400. The check runs before any database read or write, right after the "must be in the future" check at :149, so a rejected request changes nothing.
- The bound compares points in time, not wall-clock text, so offsets cannot get around it. Go's JSON time parsing allows a four-digit year with an offset up to ±23:59. `9999-12-31T23:59:59-23:59` is after the bound and is refused.
- The exact boundary value is accepted. MySQL with `loc=Local` at +14h turns it into 9999-12-30T14:00, which stays below year 10000. Sub-second rounding cannot cross the year either, because anything after the bound is already refused. Dates in year 0000 or 0001, with any offset, fall into the "past" check. I found no input that reaches a 5xx through expiresAt.
- The value stored is `params.ExpiresAt.UTC()` (:170-173). The value returned is `share.ExpiresAt.UTC()` (:87-91). Neither can now reach year 10000, so the earlier problems (a JSON encoding failure after the share was saved, and sqlite reading the date back as zero) are covered.
- Tests at /Users/operator/Projects/dhx-ws-2/router/share_test.go:132-137 cover an east-of-UTC offset, 23:30Z, 12:00Z and 00:00:01Z past the bound (all 400), and 9998-01-01 (200). The shares created there are deleted at :144-150, so they do not affect later assertions. Per the evidence file verify-7.txt (lines 73-76) these tests passed. I did not run them myself.

**The six properties, re-checked against the current code**
- **Only the owner can manage shares; an administrator who is not the owner gets 404.** `ownedApplication` (api/share.go:61-80) compares `app.UserID` with the caller and never checks the admin flag. All three management handlers call it first. Tests: share_test.go:114-115 and 138-143.
- **No token reaches recipients.** `GetSharedApplications` clears `app.Token` (api/share.go:331). The `Share` type has no token field (model/share.go:20-38). The message endpoint returns messages only.
- **Read-only.** Recipients get only two GET routes (router/router.go:229-233). Every route that changes an application still goes through the existing owner-checked handlers. All routes sit under `RequireClient`.
- **The same 404 for missing and unshared applications.** api/share.go:385-402 sends both through `errAppNotFound`. An id too large to exist also gets that 404 without a database query.
- **Revocation and expiry take effect at once.** `HasValidShare` checks the share, the application, the owner and the recipient on every request (database/share.go:69-100). The deletion cascades are in place: database/application.go:63, inside the transaction, and database/user.go:81.
- **No 5xx on input.** Ids are parsed with range handling (api/share.go:48-57), `since` is clamped (:403-407), and expiresAt is bounded as above.

**Other checks**
- I saw no new dependency: go.mod is not in the git status.
- No build, CI, container, permission or `.claude/` file is modified. Only `.devharness/state.json` and receipts changed, and those are written by dh.
- I saw no secret in the changed files. Error text is generic and does not include tokens.

**Not checked or unresolved**
- I could not confirm from a diff that api/share.go and its test are the only changes since the second security review. I relied on PROJECT_LOG.md lines 10-11, the earlier evidence and the current file contents.
- The behaviour with a real MySQL or Postgres server is UNVERIFIED. The boundary argument rests on reading the code and on the earlier review's quotes from the driver source.
- The change folder has no threat model (only proposal.md, tasks.md and the spec). So I could not compare one with the code. If this work is on the architectural path, the design gate expects one.
- I did not re-review whether the existing live message stream could push shared-application messages to recipients. That code is unchanged and was in scope of the earlier reviews.
- The paging helper (`withPaging`) and the swagger file (docs/spec.json) are unchanged since the earlier reviews and were not looked at again.

```dh-findings
[{"id": "S1", "verdict": "NOTE", "title": "No threat model in openspec/changes/application-sharing; code could not be compared with one"}]
```