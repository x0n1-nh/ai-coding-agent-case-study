#!/bin/bash
# capture.sh <workspace>: run with sudo after each run, in Terminal, outside Claude Code.
#   sudo /Users/Shared/dhx-bin/capture.sh dhx-ws-1
# Archives the workspace as it is (untracked files and git data included), that workspace's Claude Code
# data folders and the owner log; verifies the archive; removes the workspace and those data folders
# from the user's space; prints the archive's hash and nothing about quality. sudo credentials are
# cleared on every exit. Nothing is removed until every original (workspace, transcripts, session data,
# owner log) has been compared, file by file, with its copy unpacked from the archive. The archive gets
# its final name only after that check; an interrupted capture can simply be run again (ISOLATION.md,
# "Recovery"): run again, it resumes from its marker, and before removing anything compares each remaining
# item with its archived copy; changed items go into a verified supplementary archive first. Of Claude
# Code's temporary folder it removes only what is attributed to the run (its task folders and the
# scratchpads its transcripts name); whatever else is new or changed since the seal or the last capture is
# copied into the archive and left in place, and must be classified before the next run: capture.sh then
# ends with "CLASSIFICATION NEEDED", and run again for the same workspace it asks, item by item,
# r (remove, if still equal to its archived copy), q (move into the vault; unseal.sh puts it back) or
# k (leave in place), and records each answer with its time in runs/<workspace>.capture.json.
# It does nothing else. It prints its plan and waits for the word yes.
set -euo pipefail

OWNER=operator
PROJECTS=/Users/operator/Projects
CLAUDE=/Users/operator/.claude
OPERATOR=/Users/operator/Projects/dhx-operator
VSCODE_STORAGE="/Users/operator/Library/Application Support/Code/User/workspaceStorage"
CLAUDE_TMP=/private/tmp/claude-501
VAULT=/Users/Shared/dhx-vault

PHASE=check
fail() { echo "capture.sh: $*" >&2; exit 1; }
clear_sudo() {
  local ok=1
  /usr/bin/sudo -K >/dev/null 2>&1 || ok=0
  if [ -n "${SUDO_USER:-}" ] && [ "$(id -u)" -eq 0 ]; then
    /usr/bin/sudo -n -u "$SUDO_USER" /usr/bin/sudo -K >/dev/null 2>&1 || ok=0
  fi
  if [ "$ok" -eq 1 ]; then echo "sudo credentials cleared." >&2; else echo "sudo credentials NOT cleared: run sudo -k yourself." >&2; fi
}
on_exit() {
  rc=$?
  if [ "$rc" -ne 0 ] && [ "$PHASE" = copy ]; then
    echo "capture.sh stopped before the archive was verified (exit $rc): nothing was removed. Run it again." >&2
  elif [ "$rc" -ne 0 ] && [ "$PHASE" = reverify ]; then
    echo "capture.sh stopped while comparing the remaining items with the archive (exit $rc): nothing more was removed. Run it again." >&2
  elif [ "$rc" -ne 0 ] && [ "$PHASE" = classify ]; then
    echo "capture.sh stopped while classifying (exit $rc): the answers given so far are recorded in $MANIFEST. Run it again." >&2
  elif [ "$rc" -ne 0 ] && [ "$PHASE" = remove ]; then
    echo "capture.sh STOPPED WHILE REMOVING (exit $rc). The archive $ARCHIVE is complete and verified." >&2
    echo "Run the same capture.sh command again: it resumes from $MARKER and checks every path before removing it." >&2
  fi
  clear_sudo
}
trap on_exit EXIT
trap 'exit 129' HUP; trap 'exit 130' INT; trap 'exit 143' TERM
# A path is accepted only when it is absolute, in normal form, not a symbolic link, and no folder above
# it is a symbolic link.
physical() {
  case "$1" in /*) ;; *) fail "not an absolute path: $1" ;; esac
  case "$1" in *//*|*/./*|*/../*|*/.|*/..) fail "path not in normal form: $1" ;; esac
  [ ! -L "$1" ] || fail "symbolic link refused: $1"
  local d; d="$(dirname "$1")"
  [ "$(CDPATH= cd -P -- "$d" 2>/dev/null && pwd -P)" = "$d" ] || fail "a folder above $1 is missing or is a symbolic link"
}
[ "$(id -u)" -eq 0 ] || fail "run with sudo"
[ $# -eq 1 ] || fail "usage: capture.sh <dhx-ws-1|dhx-ws-2|dhx-ws-3|dhx-ws-4>"
case "$1" in dhx-ws-1|dhx-ws-2|dhx-ws-3|dhx-ws-4) NAME="$1" ;; *) fail "unknown workspace: $1" ;; esac

WS="$PROJECTS/$NAME"
PROJ="$CLAUDE/projects/-Users-operator-Projects-$NAME"
LOG="$OPERATOR/owner-log-$NAME.md"
TMPDATA="$CLAUDE_TMP/-Users-operator-Projects-$NAME"
ARCHIVE="$VAULT/runs/$NAME.tar.gz"
PARTIAL="$VAULT/runs/.$NAME.tar.gz.partial"
MARKER="$VAULT/runs/.$NAME.removing"
INV="$VAULT/runs/.tmp-inventory"
MANIFEST="$VAULT/runs/$NAME.capture.json"
FLAG="$VAULT/runs/.$NAME.classify"
HELD="$VAULT/runs/$NAME.held"
HELDLIST="$VAULT/runs/$NAME.held.list"
STAGE="$VAULT/runs/.stage-$NAME"
CHECK="$VAULT/runs/.check-$NAME"

physical "$VAULT"
[ -d "$VAULT" ] && [ "$(/usr/bin/stat -f '%Su:%Sg %Lp' "$VAULT")" = "root:wheel 700" ] \
  || fail "$VAULT is not a folder owned by root:wheel with mode 700: do not use it, look at it first"
for p in "$MANIFEST" "$FLAG" "$HELD" "$HELDLIST" "$STAGE" "$CHECK" "$MARKER"; do physical "$p"; done
# Path inside the archive of an original.
rel_of() {
  case "$1" in
    "$WS") echo workspace ;;
    "$CLAUDE"/*) echo "claude/${1#"$CLAUDE"/}" ;;
    "$CLAUDE_TMP"/*) echo "claude-tmp/${1#"$CLAUDE_TMP"/}" ;;
    *) echo "vscode-workspace-storage/$(basename "$1")" ;;
  esac
}
# Compares pairs of trees: type, symbolic-link target, size and SHA-256 of every file. With --remaining,
# only what is still in the first tree is compared (a folder whose removal was interrupted).
VERIFY='
import hashlib, os, stat, sys
def describe(p):
    st = os.lstat(p)
    if stat.S_ISLNK(st.st_mode): return ("link", os.readlink(p))
    if stat.S_ISDIR(st.st_mode): return ("dir",)
    if stat.S_ISREG(st.st_mode):
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
        return ("file", st.st_size, h.hexdigest())
    return ("other", stat.S_IFMT(st.st_mode))
def tree(root):
    out = {".": describe(root)}
    if out["."] == ("dir",):
        for d, dirs, files in os.walk(root):
            for n in dirs + files:
                p = os.path.join(d, n)
                out[os.path.relpath(p, root)] = describe(p)
    return out
bad = 0
args = sys.argv[1:]
remaining = args[:1] == ["--remaining"]
if remaining: args = args[1:]
for a, b in zip(args[0::2], args[1::2]):
    ta, tb = tree(a), tree(b)
    for k in sorted(set(ta) if remaining else set(ta) | set(tb)):
        if ta.get(k) != tb.get(k):
            bad += 1
            if bad <= 20: print("  differs: %s :: %s" % (a, k))
sys.exit(1 if bad else 0)
'
# The classification record, runs/<workspace>.capture.json (a copy of the archive's capture.json, kept
# beside it so that the archive and its hash never change): describe an item, list the items not yet
# classified, record an answer with its time.
CLASSIFY='
import datetime as dt, json, os, stat, sys
cmd = sys.argv[1]
if cmd == "describe":
    p = sys.argv[2]
    st = os.lstat(p)
    kind = "link" if stat.S_ISLNK(st.st_mode) else "folder" if stat.S_ISDIR(st.st_mode) else "file" if stat.S_ISREG(st.st_mode) else "other"
    size, mtime = (0 if kind == "folder" else st.st_size), st.st_mtime
    if kind == "folder":
        for d, dirs, files in os.walk(p):
            for n in dirs + files:
                s = os.lstat(os.path.join(d, n))
                mtime = max(mtime, s.st_mtime)
                if not stat.S_ISDIR(s.st_mode): size += s.st_size
    print("%s, %d bytes, last modified %s" % (kind, size, dt.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")))
elif cmd == "pending":
    m = json.load(open(sys.argv[2]))
    done = m.get("classification", {})
    for p in m["left in place, not attributed"]:
        if not (done.get(p) and done[p][-1]["final"]): print(p)
elif cmd == "record":
    f, p, answer, result, final = sys.argv[2:7]
    m = json.load(open(f))
    m.setdefault("classification", {}).setdefault(p, []).append({"answer": answer,
        "time": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "result": result, "final": final == "1"})
    with open(f + ".new", "w") as o:
        json.dump(m, o, indent=1)
        o.flush(); os.fsync(o.fileno())
    os.replace(f + ".new", f)
'
record() { /usr/bin/python3 -I -B -c "$CLASSIFY" record "$MANIFEST" "$@" || fail "could not record the answer in $MANIFEST"; }
# The closing lines: the items still to classify, or the all-clear.
finish() {
  local out="" p n=0
  if [ -e "$FLAG" ]; then
    out="$(/usr/bin/python3 -I -B -c "$CLASSIFY" pending "$MANIFEST")" || fail "cannot read $MANIFEST: classification state unknown; do not start the next run"
  fi
  echo
  while IFS= read -r p; do
    [ -n "$p" ] || continue
    [ "$n" -gt 0 ] || echo "Left in place, not attributed to the run, not yet classified (each copied into $ARCHIVE):"
    n=$((n + 1))
    if [ -e "$p" ] || [ -L "$p" ]; then
      echo "  $p  ($(/usr/bin/python3 -I -B -c "$CLASSIFY" describe "$p"))"
    else
      echo "  $p  (no longer there)"
    fi
  done <<< "$out"
  if [ "$n" -gt 0 ]; then
    echo "Classify them: run sudo /Users/Shared/dhx-bin/capture.sh $NAME again."
    echo "CLASSIFICATION NEEDED: do not start the next run."
  else
    /bin/rm -f "$FLAG"
    echo "Capture complete. The next run may start."
  fi
}
# Reads the marker into LIST. Every path is checked: one of the places capture.sh takes from, not a
# symbolic link, no symbolic link above it.
read_marker() {
  local p
  LIST=()
  while IFS= read -r p; do LIST+=("$p"); done < "$MARKER"
  for p in "${LIST[@]+"${LIST[@]}"}"; do
    case "$p" in
      "$WS"|"$PROJ"|"$CLAUDE"/file-history/*|"$CLAUDE"/session-env/*|"$CLAUDE"/sessions/*|"$TMPDATA"/*|"$CLAUDE_TMP"/s/*|"$VSCODE_STORAGE"/*) ;;
      *) fail "not a path capture.sh removes: $p (in $MARKER); nothing more was removed" ;;
    esac
    physical "$p"
  done
}
# Removes what the marker lists, then renews the inventory of the temporary folder.
remove_originals() {
  local p
  read_marker
  PHASE=remove
  for p in "${LIST[@]+"${LIST[@]}"}"; do physical "$p"; /bin/rm -rf -- "$p"; done
  if [ -d "$CLAUDE_TMP" ]; then
    (cd "$CLAUDE_TMP" && /usr/bin/find . -mindepth 1 -maxdepth 2 | /usr/bin/sed 's#^\./##') > "$INV.new"
  else
    : > "$INV.new"
  fi
  /bin/mv -f "$INV.new" "$INV"
  /bin/rm -f "$MARKER"
  PHASE=done
}
# Resumed removal: every item still in place is compared with its copy in the archive. Items that changed
# since are put in a supplementary archive, which is verified like the first; only then does removal go on.
verify_remaining() {
  local p rel remain=() changed=() cmp sup part
  PHASE=reverify
  for p in "${LIST[@]+"${LIST[@]}"}"; do
    if [ -e "$p" ] || [ -L "$p" ]; then remain+=("$p"); fi
  done
  [ ${#remain[@]} -gt 0 ] || return 0
  /bin/rm -rf "$CHECK"; /bin/mkdir -m 700 "$CHECK"
  (cd "$CHECK" && /usr/bin/tar -xzf "$ARCHIVE")
  for p in "${remain[@]}"; do
    /usr/bin/python3 -I -B -c "$VERIFY" --remaining "$p" "$CHECK/$(rel_of "$p")" >/dev/null 2>&1 || changed+=("$p")
  done
  /bin/rm -rf "$CHECK"
  if [ ${#changed[@]} -eq 0 ]; then
    echo "Every remaining item equals its copy in $ARCHIVE."
    return 0
  fi
  echo "Changed since the archive was made (kept in a supplementary archive before removal):"
  for p in "${changed[@]}"; do echo "  $p"; done
  sup="$VAULT/runs/$NAME.supplement-$(/bin/date -u +%Y%m%dT%H%M%SZ).tar.gz"
  part="$VAULT/runs/.$NAME.supplement.tar.gz.partial"
  physical "$sup"; physical "$part"
  [ ! -e "$sup" ] || fail "$sup already exists; nothing more was removed"
  /bin/rm -rf "$STAGE" "$CHECK" "$part"
  /bin/mkdir -m 700 "$STAGE" "$CHECK"
  cmp=("$STAGE" "$CHECK")
  for p in "${changed[@]}"; do
    rel="$(rel_of "$p")"
    physical "$p"
    /bin/mkdir -p "$(dirname "$STAGE/$rel")"
    /usr/bin/ditto "$p" "$STAGE/$rel"
    cmp+=("$p" "$CHECK/$rel")
  done
  (cd "$STAGE" && /usr/bin/tar -czf "$part" .)
  (cd "$CHECK" && /usr/bin/tar -xzf "$part")
  if ! DIFFS="$(/usr/bin/python3 -I -B -c "$VERIFY" "${cmp[@]}" 2>&1)"; then
    echo "$DIFFS" >&2
    fail "the supplementary archive could not be verified, or an item changed meanwhile; nothing more was removed; run capture.sh again"
  fi
  /usr/sbin/chown root:wheel "$part"
  /bin/chmod 600 "$part"
  /bin/mv -n "$part" "$sup"
  [ -f "$sup" ] && [ ! -e "$part" ] || fail "could not rename $part to $sup; nothing more was removed"
  /bin/rm -rf "$STAGE" "$CHECK"
  echo "Supplementary archive, verified: $sup"
  echo "sha256 $(/usr/bin/shasum -a 256 "$sup" | /usr/bin/cut -d' ' -f1)  $sup"
}
# Classification of the items left in place, one answer per item; no answer leaves the item as it is.
classify() {
  local out p answer dest extracted=0
  out="$(/usr/bin/python3 -I -B -c "$CLASSIFY" pending "$MANIFEST")" || fail "cannot read $MANIFEST"
  echo "The capture of $NAME left these items in place, not attributed to the run; each was copied into $ARCHIVE."
  echo "Answer for each:  r = belongs to the run: remove it (only if it still equals its archived copy)"
  echo "                  q = not sure: move it into the vault; unseal.sh puts it back"
  echo "                  k = unrelated: leave it in place"
  echo "Any other answer, or none, leaves the item as it is, unclassified."
  PHASE=classify
  while IFS= read -r p <&3; do
    [ -n "$p" ] || continue
    case "$p" in "$CLAUDE_TMP"/?*) ;; *) fail "not a temporary item: $p (in $MANIFEST)" ;; esac
    if [ ! -e "$p" ] && [ ! -L "$p" ]; then
      printf '%s  (no longer there)\n  r, q or k: ' "$p"
    else
      physical "$p"
      printf '%s  (%s)\n  r, q or k: ' "$p" "$(/usr/bin/python3 -I -B -c "$CLASSIFY" describe "$p")"
    fi
    answer=""; read -r answer || true
    echo
    case "$answer" in r|q|k) ;; *) echo "  no answer: left as it is, unclassified"; continue ;; esac
    if [ ! -e "$p" ] && [ ! -L "$p" ]; then
      record "$p" "$answer" "no longer there: nothing done" 1; echo "  recorded (no longer there)"; continue
    fi
    case "$answer" in
      r)
        if [ "$extracted" -eq 0 ]; then
          /bin/rm -rf "$CHECK"; /bin/mkdir -m 700 "$CHECK"
          (cd "$CHECK" && /usr/bin/tar -xzf "$ARCHIVE"); extracted=1
        fi
        if /usr/bin/python3 -I -B -c "$VERIFY" "$p" "$CHECK/$(rel_of "$p")" >/dev/null 2>&1; then
          physical "$p"; /bin/rm -rf -- "$p"
          record "$p" r "removed: equal to its archived copy" 1; echo "  removed"
        else
          record "$p" r "not removed: changed since the capture" 0
          echo "  NOT removed: it changed since the capture. Look at it, then answer q or k (or r again) on the next run."
        fi ;;
      q)
        dest="$HELD/${p#"$CLAUDE_TMP"/}"
        [ ! -e "$dest" ] && [ ! -L "$dest" ] || fail "$dest already exists; $p not moved"
        /bin/mkdir -p -m 700 "$HELD"; /bin/mkdir -p "$(dirname "$dest")"
        physical "$dest"
        printf '%s\n' "$p" >> "$HELDLIST"
        /bin/mv -n -- "$p" "$dest"
        [ ! -e "$p" ] && { [ -e "$dest" ] || [ -L "$dest" ]; } || fail "could not move $p to $dest"
        record "$p" q "moved to $dest; unseal.sh puts it back" 1; echo "  moved into the vault: $dest" ;;
      k)
        record "$p" k "left in place" 1; echo "  left in place" ;;
    esac
  done 3<<< "$out"
  /bin/rm -rf "$CHECK"
  PHASE=done
}
if [ -e "$MARKER" ]; then
  [ -f "$ARCHIVE" ] || fail "$MARKER exists without $ARCHIVE: look at both"
  read_marker
  echo "capture.sh will finish the interrupted capture of $NAME ($ARCHIVE is complete and verified)."
  echo "It first compares each item still in place with its copy in the archive; changed items go into a"
  echo "supplementary archive, verified, before anything is removed. Then it removes:"
  /usr/bin/sed 's/^/  /' "$MARKER"
  printf 'Type yes to continue: '
  read -r answer
  [ "$answer" = yes ] || fail "not confirmed; nothing was changed"
  verify_remaining
  remove_originals
  echo "Captured $NAME (resumed)."
  echo "sha256 $(/usr/bin/shasum -a 256 "$ARCHIVE" | /usr/bin/cut -d' ' -f1)  $ARCHIVE"
  finish
  exit 0
fi
if [ -e "$FLAG" ]; then
  [ -f "$ARCHIVE" ] && [ -f "$MANIFEST" ] || fail "$FLAG exists without $ARCHIVE and $MANIFEST: look at them"
  classify
  finish
  exit 0
fi
physical "$ARCHIVE"
[ ! -e "$ARCHIVE" ] || fail "already captured: $ARCHIVE"
[ -f "$LOG" ] || fail "the owner log is missing: $LOG (template: owner-log-template.md; form: OWNER-PROTOCOL.md); nothing was archived"
for p in "$VAULT" "$VAULT/runs" "$INV" "$WS" "$WS/.git" "$PROJ" "$LOG"; do
  physical "$p"
  [ -e "$p" ] || fail "missing: $p"
done
# Owner log check (AM-11): the line form and the START, END and STATUS lines the collector reads.
# Any problem is printed and nothing is archived.
LOGCHECK='
import sys, re, datetime as dt
RE = re.compile(r"^\s*-?\s*(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}(?::\d{2})?)\s+([A-Z_]+)\b\s*(.*)$")
ALLOWED = ("completed", "stopped_at_budget", "stopped_at_calendar_limit", "abandoned")
seen = {"START": [], "END": [], "STATUS": []}
problems = []
for n, line in enumerate(open(sys.argv[1], errors="replace"), 1):
    m = RE.match(line)
    if not m:
        if re.search(r"\b(START|END|STATUS)\b", line) and not line.lstrip().startswith(("#", "<!--")):
            problems.append("line %d not in the form YYYY-MM-DD HH:MM EVENT: %s" % (n, line.strip()))
        continue
    hm = m.group(2) if len(m.group(2)) == 8 else m.group(2) + ":00"
    try:
        t = dt.datetime.fromisoformat(m.group(1) + "T" + hm)
    except ValueError:
        problems.append("line %d has an invalid date or time: %s" % (n, line.strip()))
        continue
    if m.group(3) in seen:
        seen[m.group(3)].append((n, t, m.group(4).strip()))
for ev in ("START", "END", "STATUS"):
    if len(seen[ev]) != 1:
        problems.append("%d %s lines, exactly 1 needed" % (len(seen[ev]), ev))
if len(seen["STATUS"]) == 1:
    n, t, rest = seen["STATUS"][0]
    value = rest.split()[0] if rest else ""
    if value not in ALLOWED:
        problems.append("line %d: STATUS %r is not one of %s" % (n, value, ", ".join(ALLOWED)))
if len(seen["START"]) == 1 and len(seen["END"]) == 1 and seen["END"][0][1] < seen["START"][0][1]:
    problems.append("END (line %d) is before START (line %d)" % (seen["END"][0][0], seen["START"][0][0]))
for p in problems:
    print("  " + p)
sys.exit(1 if problems else 0)
'
if ! LOGPROBLEMS="$(/usr/bin/python3 -I -B -c "$LOGCHECK" "$LOG" 2>&1)"; then
  echo "capture.sh: the owner log cannot be used: $LOG" >&2
  echo "$LOGPROBLEMS" >&2
  fail "correct the owner log (form: OWNER-PROTOCOL.md); nothing was archived"
fi

# Session ids: the transcript names in the project folder.
SIDS=()
for t in "$PROJ"/*.jsonl; do [ -e "$t" ] && SIDS+=("$(basename "$t" .jsonl)"); done
[ ${#SIDS[@]} -gt 0 ] || fail "no transcript in $PROJ"
for sid in "${SIDS[@]}"; do
  [[ "$sid" =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]] || fail "not a session id: $sid"
done
CANDIDATES=()
for sid in "${SIDS[@]}"; do
  CANDIDATES+=("$CLAUDE/file-history/$sid" "$CLAUDE/session-env/$sid")
  for f in "$CLAUDE"/sessions/*.json; do
    [ -f "$f" ] && [ ! -L "$f" ] && /usr/bin/grep -q -F -e "$sid" "$f" && CANDIDATES+=("$f")
  done
done
for sid in "${SIDS[@]}"; do CANDIDATES+=("$TMPDATA/$sid"); done
# Scratchpads named in this workspace's transcripts (main and subagent transcripts).
for d in $( { /usr/bin/find "$PROJ" -name '*.jsonl' -type f -print0 \
              | /usr/bin/xargs -0 /usr/bin/grep -h -o -E "$CLAUDE_TMP/s/[0-9]+" 2>/dev/null || true; } | /usr/bin/sort -u ); do
  CANDIDATES+=("$d")
done
for w in "$VSCODE_STORAGE"/*/workspace.json; do
  [ -f "$w" ] || continue
  if /usr/bin/grep -q -F "\"file://$WS\"" "$w"; then CANDIDATES+=("$(dirname "$w")"); fi
done
# Not attributed to the run: every other entry at depth 1 or 2 of the temporary folder that is not in the
# inventory written by seal.sh or by the last capture, or that holds anything changed since (other
# workspaces' task folders excepted). It is copied into the archive and left in place: a modification
# time alone never justifies a removal.
LEFT=()
OWN="$(basename "$TMPDATA")"
if [ -d "$CLAUDE_TMP" ]; then
  while IFS= read -r -d '' e; do
    rel="${e#"$CLAUDE_TMP"/}"; top="${rel%%/*}"
    case "$top" in -Users-operator-Projects-dhx-ws-[1-4]) [ "$top" = "$OWN" ] || continue ;; esac
    if [ "$rel" = "$top" ]; then
      [ "$top" != "$OWN" ] || continue
      /usr/bin/grep -q -x -F -e "$rel" "$INV" || { LEFT+=("$e"); continue; }
      [ -d "$e" ] && [ ! -L "$e" ] && continue
    else
      [ "$top" = "$OWN" ] || /usr/bin/grep -q -x -F -e "$top" "$INV" || continue
      /usr/bin/grep -q -x -F -e "$rel" "$INV" || { LEFT+=("$e"); continue; }
    fi
    [ -z "$(/usr/bin/find "$e" -newer "$INV" -print -quit)" ] || LEFT+=("$e")
  done < <(/usr/bin/find "$CLAUDE_TMP" -mindepth 1 -maxdepth 2 -print0)
fi
# Each path once, shortest first, none inside another or inside one kept before.
KEPT=()
keep() {
  local p q inside
  while IFS= read -r p; do
    [ -e "$p" ] || [ -L "$p" ] || continue
    inside=0
    for q in "${KEPT[@]+"${KEPT[@]}"}"; do case "$p/" in "$q"/*) inside=1 ;; esac; done
    [ "$inside" -eq 1 ] && continue
    physical "$p"
    KEPT+=("$p")
  done < <(for p in "$@"; do printf '%d\t%s\n' "${#p}" "$p"; done | /usr/bin/sort -n -s | /usr/bin/cut -f2-)
}
keep "${CANDIDATES[@]+"${CANDIDATES[@]}"}"
STORES=("${KEPT[@]+"${KEPT[@]}"}")
keep "${LEFT[@]+"${LEFT[@]}"}"
UNATTR=()
for ((i = ${#STORES[@]}; i < ${#KEPT[@]}; i++)); do UNATTR+=("${KEPT[i]}"); done

echo "capture.sh will archive into $ARCHIVE:"
echo "  workspace           $WS (everything, including .git and untracked files)"
echo "  transcripts         $PROJ"
for p in "${STORES[@]+"${STORES[@]}"}"; do echo "  session data        $p"; done
for p in "${UNATTR[@]+"${UNATTR[@]}"}"; do echo "  left in place, not attributed (copied; to classify after the capture)  $p"; done
echo "  owner log (copied)  $LOG"
echo "then verify the archive, and remove from your space: the workspace, the transcripts and the session data."
echo "Close the VS Code window of this workspace first."
printf 'Type yes to continue: '
read -r answer
[ "$answer" = yes ] || fail "not confirmed; nothing was changed"

PHASE=copy
/bin/rm -rf "$STAGE" "$CHECK" "$PARTIAL"
/bin/mkdir -m 700 "$STAGE" "$CHECK"
/bin/mkdir -p "$STAGE/claude/projects"
# Pairs of (original, path inside the archive), compared after the archive is unpacked.
PAIRS=("$WS" workspace "$PROJ" "$(rel_of "$PROJ")" "$LOG" owner-log.md)
for p in "${STORES[@]+"${STORES[@]}"}" "${UNATTR[@]+"${UNATTR[@]}"}"; do PAIRS+=("$p" "$(rel_of "$p")"); done
for ((i = 0; i < ${#PAIRS[@]}; i += 2)); do
  physical "${PAIRS[i]}"
  /bin/mkdir -p "$(dirname "$STAGE/${PAIRS[i+1]}")"
  /usr/bin/ditto "${PAIRS[i]}" "$STAGE/${PAIRS[i+1]}"
done
HEAD="$(/usr/bin/git -c safe.directory='*' -C "$STAGE/workspace" rev-parse HEAD 2>/dev/null || echo unknown)"
/usr/bin/python3 -I -B -c 'import json, sys; a = sys.argv[5:]; i = a.index("--")
print(json.dumps({"workspace_name": sys.argv[1], "workspace_path": sys.argv[2], "captured_at": sys.argv[3],
                  "session_ids": a[:i], "head": sys.argv[4], "left in place, not attributed": a[i + 1:]}))' \
  "$NAME" "$WS" "$(/bin/date -u +%Y-%m-%dT%H:%M:%SZ)" "$HEAD" "${SIDS[@]}" -- "${UNATTR[@]+"${UNATTR[@]}"}" > "$STAGE/capture.json"

# Archive under a temporary name, unpack it into a second folder, and compare: the staged copy with
# the unpacked one, and every original with its unpacked copy (type, symbolic-link target, size and
# SHA-256 of every file). Only then does the archive get its final name.
(cd "$STAGE" && /usr/bin/tar -czf "$PARTIAL" .)
(cd "$CHECK" && /usr/bin/tar -xzf "$PARTIAL")
CMP=("$STAGE" "$CHECK")
for ((i = 0; i < ${#PAIRS[@]}; i += 2)); do CMP+=("${PAIRS[i]}" "$CHECK/${PAIRS[i+1]}"); done
if ! DIFFS="$(/usr/bin/python3 -I -B -c "$VERIFY" "${CMP[@]}" 2>&1)"; then
  echo "$DIFFS" >&2
  fail "archive verification failed, or an original changed during capture (close every Claude Code session and VS Code window); nothing was removed; the unverified archive is kept as $PARTIAL and the next capture.sh run replaces it"
fi
/usr/sbin/chown root:wheel "$PARTIAL"
/bin/chmod 600 "$PARTIAL"
/bin/mv -n "$PARTIAL" "$ARCHIVE"
[ -f "$ARCHIVE" ] && [ ! -e "$PARTIAL" ] || fail "could not rename $PARTIAL to $ARCHIVE; nothing was removed"
# The classification record, and the flag that holds the next run until every item left in place is classified.
/bin/cp "$STAGE/capture.json" "$MANIFEST"
/bin/chmod 600 "$MANIFEST"
[ ${#UNATTR[@]} -eq 0 ] || : > "$FLAG"
/bin/rm -rf "$STAGE" "$CHECK"

# Remove the originals attributed to the run (the owner log stays in the operator folder).
printf '%s\n' "$WS" "$PROJ" "${STORES[@]+"${STORES[@]}"}" > "$MARKER"
remove_originals

echo
echo "Captured $NAME."
echo "sha256 $(/usr/bin/shasum -a 256 "$ARCHIVE" | /usr/bin/cut -d' ' -f1)  $ARCHIVE"
finish
