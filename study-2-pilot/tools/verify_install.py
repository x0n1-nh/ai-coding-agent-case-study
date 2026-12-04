#!/usr/bin/env python3
"""Verify a DevHarness installation beyond the exit code (protocol section 6.3).

usage: verify_install.py <workspace> <install-log>   (prints a JSON report; exit 1 on any failed check)
"""
import hashlib
import json
import os
import runpy
import subprocess
import sys

LAB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
UNIFIED = os.path.join(LAB, "treatment", "devharness-v0.3.3-alpha", "starter-unified")
PLACEHOLDER = "__DH_PINNED_VERIFY_CALL__"
# Files the bootstrap is designed to generate or change (bootstrap.py: profile_bytes,
# manifest, record_baseline), and the documented .gitignore line.
GENERATED = {".claude/settings.json", ".devharness/INSTALL-MANIFEST.json", ".devharness/state.json"}

BAD_MARKERS = ["CONFLICT", "BLOCKED", "SETTINGS NOT WRITTEN", "no DevHarness hook runs",
               "no gate is enforced", "before relying on any gate", "fingerprint was not recorded"]


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    ws, log = os.path.abspath(sys.argv[1]), sys.argv[2]
    out = open(log).read()
    report = {"workspace": ws, "checks": {}}
    c = report["checks"]

    c["exit_code_zero"] = "exit code: 0" in out
    found = [m for m in BAD_MARKERS if m in out]
    c["no_blocking_output"] = not found
    report["blocking_markers_found"] = found
    report["warnings"] = [l for l in out.splitlines() if l.startswith("WARNING")]
    pinned_warning = any("pinned verify call cannot be excluded" in l for l in report["warnings"])

    # Settings: equal to the shipped file with the placeholder replaced by the pinned call.
    helper = runpy.run_path(os.path.join(UNIFIED, ".claude", "hooks", "dh.py"))
    call = helper["pinned_verify_call"](ws) if os.access(helper["PINNED_PYTHON"], os.X_OK) else None
    shipped = open(os.path.join(UNIFIED, ".claude", "settings.json"), encoding="utf-8").read()
    entry = '[\n      %s\n    ]' % json.dumps(call) if call else "[]"
    expected = shipped.replace('[\n      "%s"\n    ]' % PLACEHOLDER, entry)
    sp = os.path.join(ws, ".claude", "settings.json")
    installed = open(sp, encoding="utf-8").read() if os.path.isfile(sp) else None
    c["settings_exist"] = installed is not None
    c["settings_match_shipped_except_placeholder"] = installed == expected
    settings = json.loads(installed) if installed else {}
    excluded = settings.get("sandbox", {}).get("excludedCommands", [])
    report["pinned_call_excluded_from_sandbox"] = bool(call) and excluded == [call] and not pinned_warning
    report["excluded_commands"] = excluded
    report["settings_installed"] = settings

    # Manifest.
    mp = os.path.join(ws, ".devharness", "INSTALL-MANIFEST.json")
    manifest = json.load(open(mp)) if os.path.isfile(mp) else {}
    c["manifest_version_0.3.3-alpha"] = manifest.get("version") == "0.3.3-alpha"
    c["manifest_profile_unified"] = manifest.get("profile") == "unified"
    report["manifest_files"] = len(manifest.get("files", []))

    # Every installed file equals the frozen export, except generated ones.
    mismatches, missing = [], []
    for root, _, files in os.walk(UNIFIED):
        for f in files:
            src = os.path.join(root, f)
            rel = os.path.relpath(src, UNIFIED)
            if "__pycache__" in rel or rel.endswith(".pyc"):
                continue
            dst = os.path.join(ws, rel)
            if not os.path.isfile(dst):
                missing.append(rel)
            elif rel not in GENERATED and sha(dst) != sha(src):
                mismatches.append(rel)
    c["all_profile_files_present"] = not missing
    c["installed_files_match_frozen_export"] = not mismatches
    report["missing"], report["mismatches"] = missing, mismatches
    for row in manifest.get("files", []):
        p = os.path.join(ws, row["path"])
        if not os.path.isfile(p) or sha(p) != row["sha256"]:
            mismatches.append("manifest:" + row["path"])
    c["installed_files_match_manifest"] = not [m for m in mismatches if m.startswith("manifest:")]

    # What the installation added (git status against the start commit).
    st = subprocess.run(["git", "-C", ws, "status", "--porcelain", "--untracked-files=all"],
                        capture_output=True, text=True).stdout.splitlines()
    report["added_or_changed_paths"] = sorted(l[3:] for l in st)
    report["generated_not_in_profile"] = sorted(
        p for p in report["added_or_changed_paths"]
        if not os.path.exists(os.path.join(UNIFIED, p)) and p != ".gitignore")
    report["ok"] = all(c.values())
    print(json.dumps(report, indent=1))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
