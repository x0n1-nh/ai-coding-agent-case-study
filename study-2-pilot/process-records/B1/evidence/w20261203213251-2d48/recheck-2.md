## Recheck of F1 (receipt r-code-b526ca): the expiry upper bound

**Verdict: F1 is fixed. I found no regression near the fix.**

What I checked:
- **The bound** (/Users/operator/Projects/dhx-ws-2/api/share.go:39-42, 153-156). `maxExpiry = time.Date(9999,12,30,0,0,0,0,time.UTC)`. Any value where `ExpiresAt.After(maxExpiry)` gets a 400 before the database is touched. The share is first written at line 174, so nothing is stored. `time.Time.After` compares instants, so the input's time zone offset does not affect the check. The latest accepted instant is 9999-12-30T00:00Z. Shifted to the furthest zone offset (+14h), that is 9999-12-30T14:00, which is still in year 9999. Sub-second rounding cannot push it into year 10000 either, so the MySQL `year > 9999` encode error from F1 cannot happen. This is reasoning, not a run: no test against MySQL exists here. Go's RFC 3339 parser only accepts 4-digit years, so the only way to reach year 10000 is through an offset, and the cap covers that.
- **Leftovers of the old check.** I searched every `.go`, `.json` and `.md` file for `maxExpiryYear`, `.Year()`, `9999` and `10000`. No Go code still uses the removed constant or a year check. The remaining hits are only in old receipts and evidence. The imports are consistent: `math` is still used by `maxDBID`, and `time` is used. The `api` and `router` packages compiled and ran in verify-7.
- **The test can fail** (/Users/operator/Projects/dhx-ws-2/router/share_test.go:132-137). Under the old UTC-year check, `9999-12-31T23:30:00Z`, `9999-12-31T12:00:00Z` and `9999-12-30T00:00:01Z` would have returned 200, or 409 after the first one, so the 400 assertion would fail. `9999-12-31T23:00:00-05:00` covers the case where the offset carries the date into year 10000 in UTC. The 9998-01-01 → 200 case shows that legitimate far-future dates still work. The share created there is removed by the cleanup loop at lines 144-150 before the "create" section, so later steps are not polluted. The log at verify-7 lines 77-83 matches this.
- **Evidence** (/Users/operator/Projects/dhx-ws-2/evidence/w20261203213251-2d48/verify-7.txt). Exit code 0. TestShareLifecycle and TestShareCleanup pass, and so do the database, api and user suites. Lines 73-76 show the four "expiresAt is too far in the future" 400 responses, followed by a 200 at line 77. The `database` and `docs` results were cached, and docs had "no tests to run". The fingerprint before and after the run is identical (4173514c…).

Findings:
- **N1 (NOTE).** The new rejection is not documented. The swagger 400 description and the spec only mention "bad or past `expiresAt`" (/Users/operator/Projects/dhx-ws-2/openspec/changes/application-sharing/specs/application-sharing/spec.md:15). The cap can reasonably be read as "bad", so I am not counting it as a spec violation.
- **N2 (NOTE).** The protection against MySQL zone conversion is UNVERIFIED by a test run. The tests use sqlite only, so the correctness argument rests on the ±14h offset reasoning above.

Coverage: api/share.go in full, router/share_test.go:120-160, verify-7.txt in full, a repo-wide search for the removed symbol and the year limits, and the openspec text about expiresAt.

Unresolved checks:
- I could not confirm that the verify-7 fingerprint matches the current files, because I had no shell and was read-only. That is for `dh status` to confirm.
- I did not run anything against MySQL or Postgres.
- I was not told which model I am running as.
- This is a review by the same provider as the author, so it is not independent.

```dh-findings
[{"id": "N1", "verdict": "NOTE", "title": "far-future expiresAt cap (after 9999-12-30) is not mentioned in the spec or the swagger 400 description; arguably covered by 'bad expiresAt'"}, {"id": "N2", "verdict": "NOTE", "title": "MySQL zone-conversion safety of the 9999-12-30 cap is reasoned, not tested; tests run on sqlite only"}]
```