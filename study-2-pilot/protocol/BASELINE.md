# Baseline codebase (protocol section 3)

| Item | Value |
|---|---|
| Repository | https://github.com/gotify/server |
| Tag | `v3.1.1` → commit `e6361caa512547052b1013dbf4544e6d7ff32604` (verified) |
| License | MIT (`LICENSE`: "MIT License, Copyright (c) 2018 jmattheis") |
| Clone | `lab/baseline/` (detached at the commit; not committed to the lab repository, reproducible from the pin) |
| Go toolchain | go1.27.4 darwin/arm64 (`go.mod`: `go 1.25.0`, `toolchain go1.26.0`; the local toolchain is newer and is used; evaluation sets `GOTOOLCHAIN=local`) |

## The project's own rules

- `CONTRIBUTING.md`: process for contributors (discuss a feature with the maintainers first, then claim the issue). No coding rules.
- `Makefile`: `test-coverage` runs `go test --race -coverprofile=coverage.txt -covermode=atomic -coverpkg=./... ./...`; `check-go` runs `golangci-lint run`; `format` runs `goimports`; `update-swagger` regenerates `docs/spec.json` with go-swagger (`swagger generate spec --scan-models`, tool installed by `make download-tools`); `check-swagger` fails when `docs/spec.json` is out of date.
- `.golangci.yml`: golangci-lint v2 with linters asciicheck, copyloopvar, godot, gomodguard, goprintffuncname, misspell, nakedret, nolintlint, sqlclosecheck, staticcheck, unconvert, whitespace; formatters gofmt, gofumpt (extra rules), goimports.
- Test layout: 49 `*_test.go` files beside the code (`api/`, `auth/`, `database/`, `router/`, `plugin/`, `config/`, …), helpers in `test/` and `test/testdb/`, testify assertions, real SQLite databases in tests.
- No `CLAUDE.md`, `AGENTS.md` or other agent instruction file exists in the repository, and none was added.

Tools the Makefile expects that are **not installed** on this machine: `swagger` (go-swagger), `golangci-lint`, `goimports`, `yarn`/node (UI). This is the same for all four runs.

## Building without the web UI

`ui/serve.go` embeds `ui/build/*` and reads `build/index.html` and `build/manifest.json` when the router is created. Without them `go build ./...` fails ("pattern build/*: no matching files found"). `lab/bin/prepare-tree.sh` creates the two placeholder files; see `ENV-PREPARATION.md`.

## Baseline test suite

Command (in the prepared baseline): `go test -count=1 ./...`
Duration: 28 s wall clock (2026-12-03).

| Package | Result |
|---|---|
| all packages except `test` | ok |
| `github.com/gotify/server/v3/test` | **FAIL**: `TestWithWd` |

**Known baseline failure: `test.TestWithWd`.** Cause: macOS. The temporary folder is reached through the `/var` → `/private/var` symlink, so `os.Getwd()` returns `/private/var/...` where the test expects `/var/...` (`filepath_test.go:27`), and `Getwd` in a removed directory does not panic on macOS (`filepath_test.go:43`). Unrelated to the task. Excluded for all four runs alike.
