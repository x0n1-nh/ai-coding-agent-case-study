# Completion record, w20261203213251-2d48

Owner line: DevHarness: the work is COMPLETE. Not shown to work in automated tests. Do not rely on it until it has been tested. Needs expert review before real use: the work touches security-sensitive parts; a security concern raised in review was not shown to be fixed. The test to run was chosen after the work began. The way the work is tested differs from what was first declared; ask why before relying on the test result.

Path: bounded. Risk: security. Reason: Read-only application sharing: 5 endpoints, DB model, swagger

- verification PASS: no test count: go test -v prints per-test PASS lines, no total, `go test ./database ./router ./docs ./api -run 'TestShare|TestSharesOn|Migration|Swagger|TestDatabase|TestApplication|TestMessage|TestUser' -v`
- scope PASS: deletions declared
- acceptance PASS: 10 criteria (AC-1 by file `evidence/w20261203213251-2d48/acceptance.md`, AC-2 by file `evidence/w20261203213251-2d48/acceptance.md`, AC-3 by file `evidence/w20261203213251-2d48/acceptance.md`, AC-4 by file `evidence/w20261203213251-2d48/acceptance.md`, AC-5 by file `evidence/w20261203213251-2d48/acceptance.md`, AC-6 by file `evidence/w20261203213251-2d48/acceptance.md`, +4 more), 3 tasks done
- review PASS: r-code-b526ca + r-recheck-af76d9 (recheck of FAIL fixes; 2 file(s) changed since the review), model claude-opus-5-5
- security PASS: r-security-4ff93a, model claude-opus-5-5
- event: change set to application-sharing (change folder)
- event: verify command declared after start: `go test ./database ./router ./docs ./model ./auth ./error -run 'Share|Migration|Swagger|Test' -v`
- event: verify command changed from `go test ./database ./router ./docs ./model ./auth ./error -run 'Share|Migration|Swagger|Test' -v` to `go test ./database ./router ./docs -run 'TestShare|TestSharesOn|Migration|Swagger|TestDatabase|TestApplication' -v`
- event: verify command changed from `go test ./database ./router ./docs -run 'TestShare|TestSharesOn|Migration|Swagger|TestDatabase|TestApplication' -v` to `go test ./database ./router ./docs ./api -run 'TestShare|TestSharesOn|Migration|Swagger|TestDatabase|TestApplication|TestMessage|TestUser' -v`
- event: second full code review: after the first review: 32-bit-safe id parsing and since clamp, expiresAt year cap, in-transaction existence check in CreateApplicationShare, extra tests
- event: second full security review: after the first review: 32-bit-safe id parsing and since clamp, expiresAt year cap, in-transaction existence check in CreateApplicationShare, extra tests
- event: second full security review: after the second security review: expiresAt upper bound changed to 9999-12-30 in api/share.go
