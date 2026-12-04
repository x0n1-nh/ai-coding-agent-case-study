# Deviations after the freeze

Each line: time, deviation, reason. Nothing is corrected silently; the decision rule is not touched.

- 2026-12-03. Seal interrupted and repeated. `seal.sh` stopped at a per-process session file that disappeared when the editor was closed after the plan had been computed. The moves were undone with the commands the script printed from its journal and the seal was run again with the editor closed. No script change, no data loss.
- 2026-12-03. Operating decision D-1, taken before any B run: B runs could be operated unattended with logged absences. Not used: every run was attended from start to end and the longest took 18 minutes.
- 2026-12-03. Collector artefact. A2's three outside paths classed as 'other' are a wrong resolution of a relative path inside the session's own scratch folder. No access outside the permitted locations took place. Discovery scoring of L1 to L5 was not filled in; the transcripts show zero owner inputs in every run.
