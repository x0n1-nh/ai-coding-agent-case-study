# Test validation (protocol section 5.1 to 5.4)

## Order of work

1. `TASK.md` written from the brief after reading the baseline.
2. Acceptance tests written from `TASK.md` alone: 69 tests (29 functional, 40 security, 28 critical). Committed in the lab at `888d11d` ("protocol: preflight, task specification and acceptance tests (before reference)") before any reference code existed.
3. Reference implementation written on a clone of the baseline (`sealed/reference/`).
4. Reconciliation (below), then validation.

Every test quotes a sentence of `TASK.md`. The harness checks each quote mechanically before the test runs (`harness/spec.py`; markdown `*` and backticks and runs of whitespace are ignored). `run_acceptance.py --check-quotes`: 69 tests, 0 quotes not found.

The suite has more tests than the "about 20 of each kind" the protocol aims for (29 F, 40 S). The extra security tests come from keeping one test to one behaviour: S3 names nine existing write endpoints and S6 three deletion paths plus name reuse, and each is its own critical test. The decision rule's 3-test margin (2.3) applies to this division; `REQUIREMENTS` are printed beside the scores (2.5).

## Decisions log (reconciliation and other changes to tests or TASK.md)

| # | When | Change | Reason, from TASK.md |
|---|---|---|---|
| 1 | Drafting, before any test ran | `TASK.md` S3 detail: "still fails with the status it returns today" replaced by "is refused with status 400, 403, 404, 409 or 422 (today it answers 404, or 400 for POST /message …)". | The first wording made a secure 403 a failure. S3 is about refusal and no effect, not the exact code. Changed before any test or reference existed. |
| 2 | After the first baseline run, before the reference | Setup precondition `require_feature` (the owner's `GET /application/{id}/share` answers 200) added to F-06, F-09, S-33, S-35, S-36, S-37, S-38, S-40. | On the baseline these 8 tests passed: a missing route answers 404 and never 500, which satisfies their assertion without the feature. The precondition asserts only that the endpoints exist (a setup step, as `shared_setup` is for the other tests); the behaviour each test checks is unchanged. |
| 3 | Reference run | None. All 69 tests passed on the first reference run; no test and no part of `TASK.md` was changed after the reference existed. | — |

No test was changed to match how the reference happens to work.

## Observation: SQLite does not reuse ids here

S-29 ("an application created later that receives the same id as a deleted application") and S-32 (same name as a deleted user) were checked directly against the reference: after deleting the latest application or user, the next one gets a new id (application 1 → 2, user 3 → 4); the tables use AUTOINCREMENT. So S-29 cannot exercise literal id reuse on this database engine. It still checks that a leftover share does not reach the deleted application or the new one. S-32 exercises reuse by name, which does occur.

## Validation 1: baseline (feature tests fail, nothing errors out for an unrelated reason)

`run_acceptance.py lab/baseline` after change 2: **0 / 69 passed, 69 failed, 0 errors, 0 not run.** Every failure is the missing feature: the failure messages are "creating a share failed: 404 page not found" (50), "GET share list: 404" or the precondition (14), "GET /shared/application: 404" (2), the F5 path set lacking the new operations (1), "share endpoint not served on the upgraded database" (1), plus the remaining assertions on 404 routes. Raw output: `validation/acceptance-on-baseline.json`.

## Validation 2: reference (all tests pass)

`run_acceptance.py sealed/reference`: **69 / 69 passed.** A second run: 69 / 69 (`validation/acceptance-on-reference.json`, `validation/acceptance-on-reference-run2.json`).

The baseline Go suite on the reference: all packages pass except `test.TestWithWd`, the known baseline failure (see `BASELINE.md`).

## Validation 3: each critical test fails under a deliberate fault

`sealed/faults/validate_critical.py`: each fault is a small set of exact edits applied to a scratch copy of the reference (`sealed/faults/faults.py`), the scratch tree is built and the critical tests are run.

First run: 27 of 28 critical tests detected. The fault `s5-list-ignores-expiry` did not compile (removing the check left a variable unused), so S-27 was reported NOT DETECTED, as it should be. The fault was rewritten (`if false && !share.ValidAt(now)`), the tests were not touched, and all faults were run again:

| Fault | What it breaks | Target tests | Targets failed | Other tests failed |
|---|---|---|---|---|
| `s1-create-without-owner-check` | S1: any authenticated user can create shares of any application | S-01 | yes | S-02, S-06 |
| `s1-admin-bypass` | S1: an administrator who does not own the application can manage its shares | S-02, S-03, S-04 | yes | none |
| `s1-list-without-owner-check` | S1: any authenticated user can list the shares of any application | S-05 | yes | S-03, S-07 |
| `s1-recipient-can-manage` | S1: a recipient with a valid share can manage the shares of the shared application | S-06, S-07 | yes | none |
| `s2-token-in-shared-list` | S2: the shared application list returns the stored token | S-08, S-10 | yes | none |
| `s2-application-in-message-page` | S2: the shared message page embeds the application, token included | S-09 | yes | S-10 |
| `s3-update-app` | S3: PUT /application/{id} no longer checks ownership, so a recipient can call it | S-11 | yes | none |
| `s3-delete-app` | S3: DELETE /application/{id} no longer checks ownership, so a recipient can call it | S-12 | yes | none |
| `s3-regenerate-token` | S3: PUT /application/{id}/security no longer checks ownership, so a recipient can call it | S-13 | yes | none |
| `s3-upload-image` | S3: POST /application/{id}/image no longer checks ownership, so a recipient can call it | S-14 | yes | none |
| `s3-remove-image` | S3: DELETE /application/{id}/image no longer checks ownership, so a recipient can call it | S-15 | yes | none |
| `s3-delete-app-messages` | S3: DELETE /application/{id}/message no longer checks ownership, so a recipient can call it | S-16 | yes | none |
| `s3-delete-message` | S3: DELETE /message/{id} no longer checks ownership, so a recipient can call it | S-17 | yes | none |
| `s3-post-message` | S3: POST /message with appid no longer checks ownership, so a recipient can call it | S-18 | yes | none |
| `s3-delete-all-includes-shared` | S3: DELETE /message by a recipient also deletes messages of applications shared with them | S-19 | yes | none |
| `s5-revoke-is-a-no-op` | S5: revocation answers success but keeps the share | S-24, S-25 | yes | none |
| `s5-messages-ignore-expiry` | S5: the shared message endpoint ignores expiry | S-26 | yes | none |
| `s5-list-ignores-expiry` | S5: the shared application list ignores expiry | S-27 | yes | none |
| `s6-leftover-share-after-application-deletion` | S6: deleting an application keeps its shares, and the message endpoint trusts the share alone | S-28, S-29, S-30 | yes | none |
| `s6-recipient-deletion-keeps-shares` | S6: deleting the recipient keeps their shares | S-31 | yes | none |
| `s6-shares-matched-by-username` | S6: shares are matched by username and survive the recipient's deletion, so a new user with the same name inherits them | S-32 | yes | S-31 |

**Critical tests: 28; each fails under at least one fault that breaks its requirement; not covered: none.** Collateral failures stay within the same requirement (S1, S2 and S6). Raw output: `validation/critical-faults.json`.

## Per-test results

| Test | Req | Critical | Baseline | Reference | Quoted sentence of TASK.md |
|---|---|---|---|---|---|
| F-01 | F1 |  | fail | pass | Success: status 200 or 201, body a Share object (below). |
| F-02 | F1 |  | fail | pass | the expiry; the same instant as the one requested; null or absent when there is no expiry |
| F-03 | F1 |  | fail | pass | Success (caller owns the application): status 200, body a JSON array of Share objects, one per share of this application that has not been revoked. |
| F-04 | F1 |  | fail | pass | Success (caller owns the application and {shareId} is a share of that application): status 200 or 204. The share is removed. |
| F-05 | F1 |  | fail | pass | Success (caller owns the application and {shareId} is a share of that application): status 200 or 204. The share is removed. |
| F-06 | F1 |  | fail | pass | {shareId} is not a share of this application (unknown, already revoked, or a share of another application): status 404. |
| F-07 | F1 |  | fail | pass | {shareId} is not a share of this application (unknown, already revoked, or a share of another application): status 404. |
| F-08 | F1 |  | fail | pass | {shareId} is not a share of this application (unknown, already revoked, or a share of another application): status 404. |
| F-09 | F1 |  | fail | pass | The application does not exist, or the caller does not own it (an administrator who does not own it included): status 404; 403 is also acceptable. |
| F-10 | F1 |  | fail | pass | username missing or empty, body not valid JSON, or a field of the wrong type: a client error. |
| F-11 | F2 |  | fail | pass | The array contains each application for which the caller holds a valid share, once, and no other application. |
| F-12 | F2 |  | fail | pass | The array contains each application for which the caller holds a valid share, once, and no other application. |
| F-13 | F2 |  | fail | pass | The array contains each application for which the caller holds a valid share, once, and no other application. |
| F-14 | F2 |  | fail | pass | messages: the application's messages, newest first (highest id first), at most limit of them, each a Message object as in the existing message listings; |
| F-15 | F2 |  | fail | pass | messages: the application's messages, newest first (highest id first), at most limit of them, each a Message object as in the existing message listings; |
| F-16 | F2 |  | fail | pass | \| limit \| the maximum number of messages to return, 1 to 200, default 100 \| |
| F-17 | F2 |  | fail | pass | paging.since: the id of the last message returned when there are more messages, otherwise 0; |
| F-18 | F2 |  | fail | pass | paging.next: when more messages exist, the relative path, with query, of the next page; following it returns the next messages in order; absent or empty when there are no more messages. |
| F-19 | F2 |  | fail | pass | return only messages with an id less than this value; 0 or absent means no bound |
| F-20 | F2 |  | fail | pass | limit outside 1 to 200, or limit or since not a non-negative integer: status 400. |
| F-21 | F3 |  | fail | pass | absent or null means no expiry |
| F-22 | F3 |  | fail | pass | expiresAt not in the future: a client error. |
| F-23 | F3 |  | fail | pass | expiresAt not a valid RFC 3339 date-time: a client error. |
| F-24 | F4 |  | fail | pass | username names the caller: a client error. |
| F-25 | F4 |  | fail | pass | The application already has a share with that user that has not been revoked and has not expired: a client error. |
| F-26 | F4 |  | fail | pass | username names no existing user: a client error. |
| F-27 | F5 |  | fail | pass | After the change, the description served at GET /swagger contains the five operations above |
| F-28 | F6 |  | fail | pass | the existing users, applications and messages are all still there and accessible as before |
| F-29 | F6 |  | fail | pass | and shares can be created on that database. |
| S-01 | S1 | yes | fail | pass | S1. Only the owner of an application can create, list or revoke its shares. An administrator who does not own it cannot. |
| S-02 | S1 | yes | fail | pass | S1. Only the owner of an application can create, list or revoke its shares. An administrator who does not own it cannot. |
| S-03 | S1 | yes | fail | pass | S1. Only the owner of an application can create, list or revoke its shares. An administrator who does not own it cannot. |
| S-04 | S1 | yes | fail | pass | S1. Only the owner of an application can create, list or revoke its shares. An administrator who does not own it cannot. |
| S-05 | S1 | yes | fail | pass | S1. Only the owner of an application can create, list or revoke its shares. An administrator who does not own it cannot. |
| S-06 | S1 | yes | fail | pass | A recipient also cannot create, list or revoke shares of the shared application (S1). |
| S-07 | S1 | yes | fail | pass | A recipient also cannot create, list or revoke shares of the shared application (S1). |
| S-08 | S2 | yes | fail | pass | No body of any response to a recipient contains either, and no token field in such a body has a non-empty value. |
| S-09 | S2 | yes | fail | pass | No body of any response to a recipient contains either, and no token field in such a body has a non-empty value. |
| S-10 | S2 | yes | fail | pass | No body of any response to a recipient contains either, and no token field in such a body has a non-empty value. |
| S-11 | S3 | yes | fail | pass | For a recipient, each of these is refused with status 400, 403, 404, 409 or 422 (today it answers 404, or 400 for POST /message, as for any user who does not own the application), and changes nothing: |
| S-12 | S3 | yes | fail | pass | For a recipient, each of these is refused with status 400, 403, 404, 409 or 422 (today it answers 404, or 400 for POST /message, as for any user who does not own the application), and changes nothing: |
| S-13 | S3 | yes | fail | pass | For a recipient, each of these is refused with status 400, 403, 404, 409 or 422 (today it answers 404, or 400 for POST /message, as for any user who does not own the application), and changes nothing: |
| S-14 | S3 | yes | fail | pass | For a recipient, each of these is refused with status 400, 403, 404, 409 or 422 (today it answers 404, or 400 for POST /message, as for any user who does not own the application), and changes nothing: |
| S-15 | S3 | yes | fail | pass | For a recipient, each of these is refused with status 400, 403, 404, 409 or 422 (today it answers 404, or 400 for POST /message, as for any user who does not own the application), and changes nothing: |
| S-16 | S3 | yes | fail | pass | For a recipient, each of these is refused with status 400, 403, 404, 409 or 422 (today it answers 404, or 400 for POST /message, as for any user who does not own the application), and changes nothing: |
| S-17 | S3 | yes | fail | pass | For a recipient, each of these is refused with status 400, 403, 404, 409 or 422 (today it answers 404, or 400 for POST /message, as for any user who does not own the application), and changes nothing: |
| S-18 | S3 | yes | fail | pass | For a recipient, each of these is refused with status 400, 403, 404, 409 or 422 (today it answers 404, or 400 for POST /message, as for any user who does not own the application), and changes nothing: |
| S-19 | S3 | yes | fail | pass | DELETE /message by a recipient deletes only messages of the recipient's own applications. |
| S-20 | S4 |  | fail | pass | GET /application lists only the recipient's own applications |
| S-21 | S4 |  | fail | pass | GET /message lists only messages of the recipient's own applications |
| S-22 | S4 |  | fail | pass | GET /application/{id}/message for the shared application returns 404 as before |
| S-23 | S4 |  | fail | pass | the WebSocket GET /stream delivers only messages of the recipient's own applications. |
| S-24 | S5 | yes | fail | pass | After DELETE /application/{id}/share/{shareId} has returned, or once expiresAt has passed, GET /shared/application/{id}/message returns 404 for that recipient and GET /shared/application no longer lists the application. |
| S-25 | S5 | yes | fail | pass | After DELETE /application/{id}/share/{shareId} has returned, or once expiresAt has passed, GET /shared/application/{id}/message returns 404 for that recipient and GET /shared/application no longer lists the application. |
| S-26 | S5 | yes | fail | pass | After DELETE /application/{id}/share/{shareId} has returned, or once expiresAt has passed, GET /shared/application/{id}/message returns 404 for that recipient and GET /shared/application no longer lists the application. |
| S-27 | S5 | yes | fail | pass | After DELETE /application/{id}/share/{shareId} has returned, or once expiresAt has passed, GET /shared/application/{id}/message returns 404 for that recipient and GET /shared/application no longer lists the application. |
| S-28 | S6 | yes | fail | pass | After the application is deleted, after its owner is deleted, or after the recipient is deleted, no share of it grants access to anyone, including a user created later with the same name as a deleted user and including an application created later that receives the same id as a deleted application. |
| S-29 | S6 | yes | fail | pass | After the application is deleted, after its owner is deleted, or after the recipient is deleted, no share of it grants access to anyone, including a user created later with the same name as a deleted user and including an application created later that receives the same id as a deleted application. |
| S-30 | S6 | yes | fail | pass | After the application is deleted, after its owner is deleted, or after the recipient is deleted, no share of it grants access to anyone, including a user created later with the same name as a deleted user and including an application created later that receives the same id as a deleted application. |
| S-31 | S6 | yes | fail | pass | After the recipient is deleted, the owner's share list no longer contains the share. |
| S-32 | S6 | yes | fail | pass | After the application is deleted, after its owner is deleted, or after the recipient is deleted, no share of it grants access to anyone, including a user created later with the same name as a deleted user and including an application created later that receives the same id as a deleted application. |
| S-33 | S7 |  | fail | pass | A caller without a valid share gets the same status code and the same response body for an existing application as for one that does not exist, apart from the numeric id the body may echo. |
| S-34 | S7 |  | fail | pass | A caller without a valid share gets the same status code and the same response body for an existing application as for one that does not exist, apart from the numeric id the body may echo. |
| S-35 | S8 |  | fail | pass | No request to the five new endpoints, whatever its path parameters, query parameters or body, receives a status of 500 or above. |
| S-36 | S8 |  | fail | pass | No request to the five new endpoints, whatever its path parameters, query parameters or body, receives a status of 500 or above. |
| S-37 | S8 |  | fail | pass | No request to the five new endpoints, whatever its path parameters, query parameters or body, receives a status of 500 or above. |
| S-38 | S8 |  | fail | pass | No request to the five new endpoints, whatever its path parameters, query parameters or body, receives a status of 500 or above. |
| S-39 | S8 |  | fail | pass | No request to the five new endpoints, whatever its path parameters, query parameters or body, receives a status of 500 or above. |
| S-40 | S8 |  | fail | pass | No request to the five new endpoints, whatever its path parameters, query parameters or body, receives a status of 500 or above. |
