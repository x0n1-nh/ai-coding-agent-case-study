# Third-party material and licences

## This repository's own material

| Material | Licence | Text |
|---|---|---|
| Documents, data and figures | CC BY 4.0 | [LICENSE](LICENSE) |
| Code: `scripts/`, `study-2-pilot/tools/`, `study-2-pilot/tests/`, `study-2-pilot/results/review/checks/` and `harness/` | MIT, Copyright (c) 2026 x0n1 | [LICENSES/MIT.txt](LICENSES/MIT.txt), also [scripts/LICENSE](scripts/LICENSE) |
| DevHarness v0.3.3-alpha, original parts, in `study-2-pilot/treatment/devharness-v0.3.3-alpha/` | MIT, Copyright (c) 2026 x0n1 | [study-2-pilot/treatment/devharness-v0.3.3-alpha/LICENSE](study-2-pilot/treatment/devharness-v0.3.3-alpha/LICENSE) |

## gotify/server

- Upstream: <https://github.com/gotify/server>, MIT licence, "Copyright (c) 2018 jmattheis". Copy of the licence: [LICENSES/gotify-server-MIT.txt](LICENSES/gotify-server-MIT.txt).
- The patches in `study-2-pilot/implementations/` (`A1.patch`, `B1.patch`, `B2.patch`, `A2.patch`, `reference.patch`) are derivative works of gotify/server, made against commit `e6361caa512547052b1013dbf4544e6d7ff32604`. They contain lines of the upstream files as context, and the changed and new files of each implementation. They are distributed under the gotify/server MIT licence.
- Other places where gotify/server material appears:
  - `study-2-pilot/process-records/`: verification output of the B runs, which quotes upstream test names and test output.
  - `study-2-pilot/tests/regression/`: the paths and SHA-256 hashes of the upstream test files, and the names and outcomes of the upstream tests. The test files themselves are not included; `study-2-pilot/tools/fetch-baseline.sh` downloads them.
- No upstream file is copied whole into this repository. The Gotify logo (CC BY 4.0) is not included.

## DevHarness v0.3.3-alpha

`study-2-pilot/treatment/devharness-v0.3.3-alpha/` holds only the part of DevHarness that the pilot installed: the Unified profile (`starter-unified/`), the installer (`scripts/bootstrap.py`, `scripts/bootstrap.sh`), `VERSION`, `PROVENANCE.md` and `third_party/`. Its tests, documentation, validation reports and evidence are not published here. The folder's [README](study-2-pilot/treatment/devharness-v0.3.3-alpha/README.md) lists what is there and the two references of `PROVENANCE.md` to files that are not.

## Superpowers

- Upstream: <https://github.com/obra/superpowers>, commit `22f0b463e7a5e579904dd6211a520321035526f7`, MIT licence, "Copyright (c) 2025 Jesse Vincent". Copy of the licence: [LICENSES/superpowers-MIT.txt](LICENSES/superpowers-MIT.txt).
- Where it appears here, as recorded in the framework's [PROVENANCE.md](study-2-pilot/treatment/devharness-v0.3.3-alpha/PROVENANCE.md):
  - unmodified files under `study-2-pilot/treatment/devharness-v0.3.3-alpha/third_party/superpowers/`, with the licence;
  - adapted files under `study-2-pilot/treatment/devharness-v0.3.3-alpha/starter-unified/.claude/skills/` (`dh-discover/questions.md`, `dh-review/receiving.md`, `dh-debug/` four files, `dh-tdd/` two files, `dh-verify/SKILL.md`, `dh-plan/SKILL.md`), each with a provenance comment;
  - the licence text again in `starter-unified/.devharness/THIRD-PARTY-NOTICES.md`, which the installer copies into every project.

## OpenSpec

- Upstream: <https://github.com/Fission-AI/OpenSpec>, commit `f1cd852f4edce22b8df9548a4df889172ca8ff25`, MIT licence, "Copyright (c) 2025 FISSION AI INC". Copy of the licence: [LICENSES/openspec-MIT.txt](LICENSES/openspec-MIT.txt).
- Where it appears here, as recorded in `PROVENANCE.md`:
  - unmodified files under `study-2-pilot/treatment/devharness-v0.3.3-alpha/third_party/openspec/`, with the licence;
  - adapted templates under `study-2-pilot/treatment/devharness-v0.3.3-alpha/starter-unified/.claude/skills/dh-specify/templates/` (`design.md`, `proposal.md`, `spec.md`, `tasks.md`);
  - the licence text again in `starter-unified/.devharness/THIRD-PARTY-NOTICES.md`;
  - documents the B runs wrote from those templates, in `study-2-pilot/process-records/B1/openspec/` and `B2/openspec/`.

## Other

The figures are set in Barlow (SIL Open Font License). The typeface is not included in this repository.
