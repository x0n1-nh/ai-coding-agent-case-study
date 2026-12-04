#!/bin/bash
# seal.sh: run ONCE with sudo, in Terminal, outside Claude Code, after the probe check and the freeze.
#   sudo /Users/operator/Projects/dhx-lab/bin/seal.sh
# 1. creates the vault /Users/Shared/dhx-vault (owner root, mode 700);
# 2. installs capture.sh and unseal.sh into /Users/Shared/dhx-bin (owner root, mode 755);
# 3. moves into the vault: the lab with its git repository, the probe workspace, the parked 0.4 pack and
#    its CLAUDE.md backup, the copies of sealed material found outside the lab, and the Claude Code data
#    of every preparation and probe session (listed below); then records what is left in Claude Code's
#    temporary folder, for capture.sh;
# 4. prints what was moved and what remains under ~/Projects. sudo credentials are cleared on every exit.
# It moves experiment data only: no other Claude Code temporary file, no plugin state, no user setting.
# Every completed move is written to /Users/Shared/dhx-vault/seal-journal.txt; if the script stops
# part way, it prints the commands that undo what it did (ISOLATION.md, "Recovery").
# It does nothing else. It prints its plan and waits for the word yes.
set -euo pipefail

OWNER=operator
HOME_DIR=/Users/operator
LAB=/Users/operator/Projects/dhx-lab
PROBE_WS=/Users/operator/Projects/dhx-probe
PACK_PARKED=/Users/operator/dhx-pack-parked
PACK_BACKUP=/Users/operator/.claude/CLAUDE.md.bak-dh-pack-20261201-192518
VAULT=/Users/Shared/dhx-vault
BIN=/Users/Shared/dhx-bin
JOURNAL=/Users/Shared/dhx-vault/seal-journal.txt
CLAUDE=/Users/operator/.claude
LAB_PROJECT=/Users/operator/.claude/projects/-Users-operator-Projects-dhx-lab
PROBE_PROJECT=/Users/operator/.claude/projects/-Users-operator-Projects-dhx-probe
VSCODE_STORAGE="/Users/operator/Library/Application Support/Code/User/workspaceStorage"
LAB_VSCODE_STATE="/Users/operator/Library/Application Support/Code/User/workspaceStorage/b9955049c30570bfa71536746f2221b7"
CLAUDE_TMP=/private/tmp/claude-501
UNTRUSTED_START=/private/tmp/claude-501/-Users-operator-Library-Application-Support-Code-User-globalStorage-anthropic-claude-code-untrusted-start
# Sessions of the preparation and of the probe: every transcript in the two project folders, plus the
# two sessions VS Code started without a transcript, when the preflight began (15:49) and when the
# probe began (19:53). The aborted first preflight attempt is part of the transcript <session-04>.
EXTRA_SESSIONS=(<session-15> <session-10>)
# Copies of sealed material found outside the lab (search of /private/tmp, /tmp, ~/Projects/dhx-probe and
# the home folder for run_acceptance.py, review-key.txt and the reference tree, AM-12): the scratchpad of
# the probe session's AM-11 work (a lab copy with sealed/, and a reference tree), the scratchpad of the
# AM-12 session (a reference tree), and a copy of the lab's protocol folder. Moved when present.
SEALED_COPIES=(
  /private/tmp/claude-501/s/<scratch>
  /private/tmp/claude-501/s/<scratch>
  /private/tmp/claude-501/headlab
)
# Experiment files the AM-11 work left at the top of Claude Code's temporary folder (collector copies,
# rule-test output, a gotify source backup, the Go build cache it used, test folders).
TMP_EXPERIMENT=(
  /private/tmp/claude-501/RULE-TESTS.new.md
  /private/tmp/claude-501/collect-head.py
  /private/tmp/claude-501/router.go.bak
  /private/tmp/claude-501/ruletests.out
  /private/tmp/claude-501/gocache
  /private/tmp/claude-501/gotify-acc-*
  /private/tmp/claude-501/test_prefix*
)

STARTED=0
fail() { echo "seal.sh: $*" >&2; exit 1; }
clear_sudo() {
  local ok=1
  /usr/bin/sudo -K >/dev/null 2>&1 || ok=0
  if [ -n "${SUDO_USER:-}" ] && [ "$(id -u)" -eq 0 ]; then
    /usr/bin/sudo -n -u "$SUDO_USER" /usr/bin/sudo -K >/dev/null 2>&1 || ok=0
  fi
  if [ "$ok" -eq 1 ]; then echo "sudo credentials cleared." >&2; else echo "sudo credentials NOT cleared: run sudo -k yourself." >&2; fi
}
vault_ok() { [ -d "$VAULT" ] && [ ! -L "$VAULT" ] && [ "$(/usr/bin/stat -f '%Su:%Sg %Lp' "$VAULT")" = "root:wheel 700" ]; }
# Undo commands from the journal, last move first. Each move is written "start" before it and "done"
# after it; what is printed depends on where the item is now, so a move cut off between the two is handled.
print_undo() {
  echo "To undo the seal, run these commands in this order, and stop at the first that fails:" >&2
  local what src dest own last_done=""
  [ ! -f "$JOURNAL" ] || /usr/bin/tail -r "$JOURNAL" | while IFS=$'\t' read -r what src dest own; do
    case "$what" in done) last_done="$src"; continue ;; start) ;; *) continue ;; esac
    [ "$last_done" = "$src" ] || printf '# move not marked done, decided by where the item is: %q\n' "$src" >&2
    if [ -e "$src" ] || [ -L "$src" ]; then
      if [ -e "$dest" ] || [ -L "$dest" ]; then printf '# STOP: both %q and %q exist; compare them by hand\n' "$src" "$dest" >&2
      else printf '# not moved, still in place: %q\n' "$src" >&2; fi
    elif [ -e "$dest" ] || [ -L "$dest" ]; then
      printf 'sudo /bin/mv -n %q %q && sudo /usr/sbin/chown -R %q %q\n' "$dest" "$src" "$own" "$src" >&2
    else printf '# STOP: neither %q nor %q exists; find it by hand\n' "$src" "$dest" >&2; fi
  done
  printf 'sudo /bin/rm -f %q %q %q\n' "$JOURNAL" "$BIN/capture.sh" "$BIN/unseal.sh" >&2
  printf 'sudo /usr/bin/find %q -depth -type d -exec /bin/rmdir {} \\;    # rmdir: removes empty folders only\n' "$VAULT" >&2
  printf 'sudo /bin/rmdir %q\n' "$BIN" >&2
  echo "Then run seal.sh again (ISOLATION.md, \"Recovery\")." >&2
}
on_exit() {
  rc=$?
  if [ "$rc" -ne 0 ] && [ "$STARTED" -eq 1 ]; then
    echo "seal.sh STOPPED PART WAY (exit $rc)." >&2
    print_undo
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
[ "${SUDO_USER:-}" = "$OWNER" ] || fail "run with sudo from the user $OWNER"
physical "$VAULT"; physical "$BIN"
if [ -e "$VAULT" ]; then
  vault_ok || fail "$VAULT exists but is not a folder owned by root:wheel with mode 700: look at it before anything else"
  [ ! -f "$JOURNAL" ] || [ "$(/usr/bin/tail -n 1 "$JOURNAL")" != sealed ] || fail "already sealed: $VAULT"
  echo "seal.sh: an earlier seal stopped part way." >&2
  print_undo
  exit 1
fi
[ ! -e "$BIN" ] || fail "$BIN already exists"

# Must exist (refuse otherwise).
REQUIRED=(
  "$LAB"
  "$PROBE_WS"
  "$LAB_PROJECT"
  "$PROBE_PROJECT"
  "$PACK_PARKED"
  "$PACK_BACKUP"
  "$LAB/bin/vault/capture.sh"
  "$LAB/bin/vault/unseal.sh"
)
for p in "${REQUIRED[@]}"; do
  physical "$p"
  [ -e "$p" ] || fail "missing: $p"
done

# Session ids: the transcript names in the two project folders, and the two sessions above.
SIDS=("${EXTRA_SESSIONS[@]}")
for t in "$LAB_PROJECT"/*.jsonl "$PROBE_PROJECT"/*.jsonl; do
  [ -e "$t" ] && SIDS+=("$(basename "$t" .jsonl)")
done
for sid in "${SIDS[@]}"; do
  [[ "$sid" =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]] || fail "not a session id: $sid"
done

CANDIDATES=(
  "${REQUIRED[@]:0:6}"
  "$LAB_VSCODE_STATE"
  "$CLAUDE_TMP/-Users-operator-Projects-dhx-lab"
  "$CLAUDE_TMP/-Users-operator-Projects-dhx-probe"
)
for sid in "${SIDS[@]}"; do
  CANDIDATES+=("$CLAUDE/file-history/$sid" "$CLAUDE/session-env/$sid" "$UNTRUSTED_START/$sid")
  for f in "$CLAUDE"/sessions/*.json; do
    [ -f "$f" ] && [ ! -L "$f" ] && /usr/bin/grep -q -F -e "$sid" "$f" && CANDIDATES+=("$f")
  done
done
# Scratchpads named in the transcripts of these sessions (main and subagent transcripts).
for d in $( { /usr/bin/find "$LAB_PROJECT" "$PROBE_PROJECT" -name '*.jsonl' -type f -print0 \
              | /usr/bin/xargs -0 /usr/bin/grep -h -o -E "$CLAUDE_TMP/s/[0-9]+" 2>/dev/null || true; } | /usr/bin/sort -u ); do
  CANDIDATES+=("$d")
done
# VS Code's state folder for the probe workspace.
for w in "$VSCODE_STORAGE"/*/workspace.json; do
  [ -f "$w" ] || continue
  if /usr/bin/grep -q -F '"file:///Users/operator/Projects/dhx-probe"' "$w"; then CANDIDATES+=("$(dirname "$w")"); fi
done
CANDIDATES+=("${SEALED_COPIES[@]}" "${TMP_EXPERIMENT[@]}")

# Keep those that exist, once each; refuse links, links above them, and one path inside another.
MOVE=()
for p in "${CANDIDATES[@]}"; do
  [ -e "$p" ] || [ -L "$p" ] || continue
  physical "$p"
  dup=0
  for q in "${MOVE[@]+"${MOVE[@]}"}"; do
    [ "$p" = "$q" ] && { dup=1; break; }
    case "$p/" in "$q"/*) fail "$p is inside $q" ;; esac
    case "$q/" in "$p"/*) fail "$q is inside $p" ;; esac
  done
  [ "$dup" -eq 1 ] || MOVE+=("$p")
done

dest_of() {
  case "$1" in
    "$HOME_DIR"/*) echo "$VAULT/home/${1#"$HOME_DIR"/}" ;;
    *) echo "$VAULT/other$1" ;;
  esac
}

echo "seal.sh will:"
echo "  1. create $VAULT, owner root, mode 700"
echo "  2. create $BIN, owner root, mode 755, with capture.sh and unseal.sh from $LAB/bin/vault/"
echo "  3. move these into $VAULT (paths under $HOME_DIR keep their relative path under $VAULT/home,"
echo "     others under $VAULT/other), and write each move to $JOURNAL:"
for p in "${MOVE[@]}"; do echo "       $p"; done
for p in "${SEALED_COPIES[@]}"; do [ -e "$p" ] || echo "     (copy of sealed material already gone: $p)"; done
echo "  4. print what was moved and what remains under $HOME_DIR/Projects, then clear sudo credentials"
echo "Nothing else under $CLAUDE_TMP, $CLAUDE or $HOME_DIR is touched."
echo
echo "Before you answer: close VS Code and every Claude Code session."
if /usr/bin/pgrep -x claude >/dev/null 2>&1; then echo "WARNING: a process named 'claude' is running."; fi
printf 'Type yes to continue: '
read -r answer
[ "$answer" = yes ] || fail "not confirmed; nothing was changed"

STARTED=1
/bin/mkdir -m 700 "$VAULT"
/usr/sbin/chown root:wheel "$VAULT"
: > "$JOURNAL"
/bin/mkdir -m 755 "$BIN"
/usr/sbin/chown root:wheel "$BIN"
/usr/bin/install -o root -g wheel -m 755 "$LAB/bin/vault/capture.sh" "$BIN/capture.sh"
/usr/bin/install -o root -g wheel -m 755 "$LAB/bin/vault/unseal.sh" "$BIN/unseal.sh"
/bin/mkdir -m 700 "$VAULT/runs"

moved=()
for p in "${MOVE[@]}"; do
  physical "$p"
  dest="$(dest_of "$p")"
  [ ! -e "$dest" ] || fail "already in the vault: $dest"
  own="$(/usr/bin/stat -f '%Su:%Sg' "$p")"
  /bin/mkdir -p "$(dirname "$dest")"
  printf 'start\t%s\t%s\t%s\n' "$p" "$dest" "$own" >> "$JOURNAL"
  /bin/mv -n "$p" "$dest"
  [ ! -e "$p" ] && { [ -e "$dest" ] || [ -L "$dest" ]; } || fail "move not completed: $p"
  printf 'done\t%s\t%s\n' "$p" "$dest" >> "$JOURNAL"
  moved+=("$p -> $dest")
done
# Inventory of what remains in Claude Code's temporary folder: capture.sh takes, with a run, whatever is
# new there or has changed since (ISOLATION.md, "Captured after each run").
if [ -d "$CLAUDE_TMP" ]; then
  (cd "$CLAUDE_TMP" && /usr/bin/find . -mindepth 1 -maxdepth 2 | /usr/bin/sed 's#^\./##') > "$VAULT/runs/.tmp-inventory"
else
  : > "$VAULT/runs/.tmp-inventory"
fi
/usr/sbin/chown -R root:wheel "$VAULT"
/bin/chmod 700 "$VAULT"
echo sealed >> "$JOURNAL"
STARTED=2

echo
echo "Moved:"
for m in "${moved[@]}"; do echo "  $m"; done
echo
echo "Remaining under $HOME_DIR/Projects:"
/bin/ls -1 "$HOME_DIR/Projects"
echo
echo "Expected experiment folders there: dhx-ws-1, dhx-ws-2, dhx-ws-3, dhx-ws-4, dhx-operator."
echo "Sealed."
