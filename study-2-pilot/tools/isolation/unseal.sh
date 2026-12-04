#!/bin/bash
# unseal.sh: run ONCE with sudo, after the fourth capture, in Terminal, outside Claude Code.
#   sudo /Users/Shared/dhx-bin/unseal.sh
# Restores the lab to ~/Projects/dhx-lab with the captured runs unpacked under lab/runs/, puts the
# parked 0.4 pack back in ~/dhx-pack-parked and its CLAUDE.md backup back in ~/.claude, puts the temporary
# items that capture.sh moved into the vault (answer q) back where they were, puts the rest of
# the vault (preparation and probe data, and the four archives, kept unchanged) under
# lab/vault-contents/, gives everything back to the owner's user, removes the vault and the script
# folder. sudo credentials are cleared on every exit. The archives are unpacked inside the vault first,
# so nothing in the owner's space changes if one of them cannot be unpacked. If the script stops part
# way, it prints what is done and what is left (ISOLATION.md, "Recovery").
# It does nothing else. It prints its plan and waits for the word yes.
set -euo pipefail

OWNER=operator
GROUP=staff
LAB=/Users/operator/Projects/dhx-lab
PACK_PARKED=/Users/operator/dhx-pack-parked
PACK_BACKUP=/Users/operator/.claude/CLAUDE.md.bak-dh-pack-20261201-192518
VAULT=/Users/Shared/dhx-vault
BIN=/Users/Shared/dhx-bin
VAULT_LAB=/Users/Shared/dhx-vault/home/Projects/dhx-lab
VAULT_PACK=/Users/Shared/dhx-vault/home/dhx-pack-parked
VAULT_BACKUP=/Users/Shared/dhx-vault/home/.claude/CLAUDE.md.bak-dh-pack-20261201-192518
UNPACK=/Users/Shared/dhx-vault/.unseal-runs
CLAUDE_TMP=/private/tmp/claude-501
RUNS=(dhx-ws-1 dhx-ws-2 dhx-ws-3 dhx-ws-4)

DONE=()
STARTED=0
fail() { echo "unseal.sh: $*" >&2; exit 1; }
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
  if [ "$rc" -ne 0 ] && [ "$STARTED" -eq 1 ]; then
    echo >&2
    echo "unseal.sh STOPPED PART WAY (exit $rc). The archives in $VAULT/runs are untouched." >&2
    echo "Done:" >&2
    for d in "${DONE[@]+"${DONE[@]}"}"; do echo "  $d" >&2; done
    echo "Finish the remaining steps of the plan by hand (ISOLATION.md, \"Recovery\")." >&2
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
for p in "$VAULT" "$BIN" "$VAULT_LAB"; do
  physical "$p"
  [ -e "$p" ] || fail "missing: $p"
done
[ -d "$VAULT" ] && [ "$(/usr/bin/stat -f '%Su:%Sg %Lp' "$VAULT")" = "root:wheel 700" ] \
  || fail "$VAULT is not a folder owned by root:wheel with mode 700: do not use it, look at it first"
physical "$VAULT_LAB/runs"; physical "$VAULT_LAB/vault-contents"
for r in "${RUNS[@]}"; do
  a="$VAULT/runs/$r.tar.gz"
  physical "$a"
  [ -f "$a" ] || fail "run not captured yet: $a"
  [ ! -e "$VAULT/runs/.$r.removing" ] || fail "the capture of $r did not finish removing its originals: run capture.sh $r again"
  [ ! -e "$VAULT/runs/.$r.classify" ] || fail "the items left in place by the capture of $r are not all classified: run capture.sh $r again"
  [ ! -e "$VAULT_LAB/runs/$r" ] || fail "$VAULT_LAB/runs/$r already exists"
done
for p in "$LAB" "$PACK_PARKED" "$PACK_BACKUP" "$UNPACK"; do
  physical "$p"
done
[ ! -e "$LAB" ] || fail "$LAB already exists"
for p in "$VAULT_PACK" "$VAULT_BACKUP"; do physical "$p"; done
[ ! -e "$VAULT_PACK" ] || [ ! -e "$PACK_PARKED" ] || fail "$PACK_PARKED already exists; the vault copy would not be restored"
[ ! -e "$VAULT_BACKUP" ] || [ ! -e "$PACK_BACKUP" ] || fail "$PACK_BACKUP already exists; the vault copy would not be restored"
# Items held by capture.sh (answer q): listed in runs/<run>.held.list, kept in runs/<run>.held/.
HELD_ORIG=(); HELD_PATH=()
for r in "${RUNS[@]}"; do
  list="$VAULT/runs/$r.held.list"
  physical "$list"
  [ -f "$list" ] || continue
  while IFS= read -r orig; do
    [ -n "$orig" ] || continue
    case "$orig" in "$CLAUDE_TMP"/?*) ;; *) fail "not a temporary path: $orig (in $list)" ;; esac
    held="$VAULT/runs/$r.held/${orig#"$CLAUDE_TMP"/}"
    physical "$held"
    if [ -e "$held" ] || [ -L "$held" ]; then HELD_ORIG+=("$orig"); HELD_PATH+=("$held"); fi
  done < "$list"
done

echo "unseal.sh will:"
for r in "${RUNS[@]}"; do
  echo "  1. unpack $VAULT/runs/$r.tar.gz inside the vault  (sha256 $(/usr/bin/shasum -a 256 "$VAULT/runs/$r.tar.gz" | /usr/bin/cut -d' ' -f1))"
done
echo "  2. move $VAULT_LAB back to $LAB, and the unpacked runs into $LAB/runs/"
[ -e "$VAULT_PACK" ] && echo "  3. move $VAULT_PACK back to $PACK_PARKED"
[ -e "$VAULT_BACKUP" ] && echo "  3. move $VAULT_BACKUP back to $PACK_BACKUP"
for ((i = 0; i < ${#HELD_ORIG[@]}; i++)); do echo "  3. put ${HELD_ORIG[i]} back (held by capture.sh, answer q)"; done
echo "  4. move the rest of the vault (preparation and probe data, the archives) into $LAB/vault-contents/"
echo "  5. give everything under $LAB, and the restored pack and backup, to $OWNER:$GROUP"
echo "  6. remove the empty $VAULT and $BIN, then clear sudo credentials"
printf 'Type yes to continue: '
read -r answer
[ "$answer" = yes ] || fail "not confirmed; nothing was changed"

# 1. Inside the vault only.
/bin/rm -rf "$UNPACK"
/bin/mkdir -m 700 "$UNPACK"
for r in "${RUNS[@]}"; do
  /bin/mkdir "$UNPACK/$r"
  (cd "$UNPACK/$r" && /usr/bin/tar -xzf "$VAULT/runs/$r.tar.gz")
done

# 2. From here on the owner's space changes.
STARTED=1
physical "$LAB"; [ ! -e "$LAB" ] || fail "$LAB already exists"
/bin/mv -n "$VAULT_LAB" "$LAB"
DONE+=("lab moved back to $LAB")
physical "$LAB/runs"
/bin/mkdir -p "$LAB/runs"
for r in "${RUNS[@]}"; do
  [ ! -e "$LAB/runs/$r" ] || fail "$LAB/runs/$r already exists"
  /bin/mv -n "$UNPACK/$r" "$LAB/runs/$r"
  DONE+=("$r unpacked into $LAB/runs/$r")
done
/bin/rmdir "$UNPACK"

# 3. The parked pack and its backup go back where they were.
if [ -e "$VAULT_PACK" ]; then
  physical "$PACK_PARKED"; [ ! -e "$PACK_PARKED" ] || fail "$PACK_PARKED already exists"
  /bin/mv -n "$VAULT_PACK" "$PACK_PARKED"
  /usr/sbin/chown -R "$OWNER:$GROUP" "$PACK_PARKED"
  DONE+=("pack restored to $PACK_PARKED")
fi
if [ -e "$VAULT_BACKUP" ]; then
  physical "$PACK_BACKUP"; [ ! -e "$PACK_BACKUP" ] || fail "$PACK_BACKUP already exists"
  /bin/mv -n "$VAULT_BACKUP" "$PACK_BACKUP"
  /usr/sbin/chown "$OWNER:$GROUP" "$PACK_BACKUP"
  DONE+=("backup restored to $PACK_BACKUP")
fi

# Held items go back to their places, owner and modes unchanged. One whose place is taken, or whose folder
# is gone, stays in the vault's runs folder, which moves into the lab below.
NOT_BACK=()
for ((i = 0; i < ${#HELD_ORIG[@]}; i++)); do
  orig="${HELD_ORIG[i]}"; parent="$(dirname "$orig")"
  if [ -e "$orig" ] || [ -L "$orig" ] || [ "$(CDPATH= cd -P -- "$parent" 2>/dev/null && pwd -P)" != "$parent" ]; then
    NOT_BACK+=("$orig")
    continue
  fi
  physical "$orig"; physical "${HELD_PATH[i]}"
  /bin/mv -n "${HELD_PATH[i]}" "$orig"
  DONE+=("$orig put back from ${HELD_PATH[i]}")
done

# 4. Everything else in the vault, archives included, is kept under the lab.
physical "$LAB/vault-contents"
/bin/mkdir -p "$LAB/vault-contents"
for p in "$VAULT"/* "$VAULT"/.[!.]*; do
  [ -e "$p" ] || [ -L "$p" ] || continue
  [ ! -e "$LAB/vault-contents/$(basename "$p")" ] || fail "$LAB/vault-contents/$(basename "$p") already exists"
  /bin/mv -n "$p" "$LAB/vault-contents/"
  DONE+=("$p moved into $LAB/vault-contents/")
done

# 5, 6.
/usr/sbin/chown -R "$OWNER:$GROUP" "$LAB"
/bin/chmod -R u+rwX "$LAB"
DONE+=("$LAB given to $OWNER:$GROUP")
/bin/rmdir "$VAULT" || fail "$VAULT is not empty"
/bin/rm -f "$BIN/capture.sh" "$BIN/unseal.sh"
/bin/rmdir "$BIN" || fail "$BIN is not empty"
STARTED=2

echo
echo "Unsealed: $LAB, with runs in $LAB/runs and the vault's other contents, archives included, in $LAB/vault-contents."
[ -e "$PACK_PARKED" ] && echo "The parked 0.4 pack is back in $PACK_PARKED, as it was: restore it to user scope yourself when you wish."
[ -e "$PACK_BACKUP" ] && echo "The CLAUDE.md backup is back in $PACK_BACKUP."
[ ${#HELD_ORIG[@]} -eq 0 ] || echo "Temporary items held by capture.sh put back: $(( ${#HELD_ORIG[@]} - ${#NOT_BACK[@]} )) of ${#HELD_ORIG[@]}."
for p in "${NOT_BACK[@]+"${NOT_BACK[@]}"}"; do
  echo "  NOT put back (its place is taken or its folder is gone): $p; it is under $LAB/vault-contents/runs/<run>.held/"
done
echo "Unsealed."
