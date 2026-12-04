# Environment preparation (protocol section 3, "One environment preparation, used everywhere")

## What the server needs

The Go server embeds the web UI from `ui/build` (`ui/serve.go`: `//go:embed build/*`) and, when the router is created, reads `build/index.html` and `build/manifest.json` (it panics if either is missing). The UI is not built here (no node/yarn), so without these files `go build ./...` fails with `ui/serve.go:15:12: pattern build/*: no matching files found`, and a server that did build would panic on start.

Nothing else outside the repository is needed: Go modules come from the module cache (`~/go/pkg/mod`, filled once with `go mod download`), and the C compiler serves cgo SQLite.

## The script

`lab/bin/prepare-tree.sh <tree>` creates, only if absent:

| File | Content |
|---|---|
| `ui/build/index.html` | a one-line HTML page with the `%CONFIG%` placeholder that `ui/serve.go` replaces |
| `ui/build/manifest.json` | `{}` |

It never overwrites a file and touches nothing else. **`ui/build/` is ignored by git** in the project (`ui/.gitignore`: `/build`; `.gitignore`: `build/`), so what it creates is never part of a run's output. The collector also excludes `ui/build/` from the size count.

It is applied to: the four workspaces and the probe (`bin/make-workspace.sh`), the baseline, the reference, every acceptance build (`sealed/acceptance/harness/server.py`), every regression build (`bin/regression.py`) and every evaluation (`bin/evaluate.sh`).

## Check: development environment = evaluation environment

Done on 2026-12-03 in the probe workspace (prepared and installed exactly like the B workspaces), so that no experimental workspace was touched:

| | Prepared workspace (`~/Projects/dhx-probe`, session defaults) | Evaluation scratch copy (tree without `.git`, `ui/build` removed then `prepare-tree.sh`, `GOTOOLCHAIN=local`) |
|---|---|---|
| `go build ./...` | ok | ok |
| `go test -json -count=1 ./...` | 429 results; fails only `test.TestWithWd` (known baseline failure) | 429 results; identical outcome for every package and test |

Result: **identical**. `git status --porcelain --ignored` in the probe was the same before and after the build and test, so building and testing leave nothing in a workspace. Raw outputs: `validation/env-check-workspace-gotest.json`, `validation/env-check-evalscratch-gotest.json`.

Note: inside a DevHarness session the command sandbox may restrict where `go` can write (build cache in `~/Library/Caches/go-build`, module cache) and block the network. Whether and how a B session can build and test is established by the runtime probe (`check-probe.sh`), not here.
