# Isolation scripts: for reference only

**Do not run these scripts as they are.** They run as root through `sudo`, and they move and delete files and folders in a user's home folder, in `/Users/Shared` and in the system temporary folder. Every path in them is specific to the machine the pilot ran on (user `operator` here, after sanitization), to the lab layout (`~/Projects/dhx-lab`), and to session data that no longer exists. Run on another machine they would at best fail, and at worst move or remove files that are not part of any experiment.

They are published so that the isolation can be checked, not reused.

| Script | When it ran | What it did |
|---|---|---|
| `seal.sh` | Once, after the freeze, before the first run | Created a root-owned vault folder (mode 700), installed `capture.sh` and `unseal.sh` in a root-owned folder, and moved into the vault the lab, the probe workspace, the Claude Code data of the preparation and probe sessions, and the copies of sealed material found outside the lab. Journals each move and prints undo commands if it stops part way |
| `capture.sh` | After each run | Archived the workspace, that run's Claude Code data and its owner log into the vault, verified the archive file by file, then removed the originals from the user's space. Temporary items it could not attribute to the run were archived, left in place and classified by the operator before the next run |
| `unseal.sh` | Once, after the fourth capture | Restored the lab with the four captured runs, put the parked items back, gave everything back to the user and removed the vault |

The design, what root ownership enforces and what stayed procedural are described in `../../protocol/ISOLATION.md`. The review corrections made before the seal are in amendment AM-12 (`../../protocol/AMENDMENTS.md`) and in `../../protocol/validation/AM-12-review.diff` and `AM-12-review-2.diff`. The interruption of the first seal is deviation 1 in `../../protocol/DEVIATIONS.md`.

To reuse the idea elsewhere, write new scripts for that machine, test them on a scratch layout first, and read every path they touch.
