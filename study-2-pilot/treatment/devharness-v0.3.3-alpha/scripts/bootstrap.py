#!/usr/bin/env python3
"""Copy a project-local profile without overwriting files. No network or global setup.

Profiles: unified (default), core, legacy (`full` is an alias of legacy). Only the
unified profile writes an install manifest and may run `git init` in the project root.
For that profile only: `--adopt-existing` moves a project's own CLAUDE.md aside,
`--upgrade` replaces unmodified profile files and then has the new helper rewrite the
state and receipts (see docs/UPGRADING.md), the settings get the one sandbox
exclusion with this installation's path, and the starting fingerprint is recorded by
running the helper that was just installed.
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import stat
import subprocess
import sys
import tempfile

STARTER = Path(__file__).resolve().parents[1] / 'starter'
CORE = STARTER.parent / 'starter-core'
UNIFIED = STARTER.parent / 'starter-unified'
PROFILES = ('unified', 'core', 'legacy', 'full')
MANIFEST = Path('.devharness/INSTALL-MANIFEST.json')
BACKUPS = Path('.devharness/backup')
VERSION = '0.3.3-alpha'
HELPER = Path('.claude/hooks/dh.py')
PINNED_PLACEHOLDER = '__DH_PINNED_VERIFY_CALL__'
KERNEL = Path('CLAUDE.md')
STATUS = Path('STATUS.md')
GUIDE = 'PROJECT-GUIDE.md'
# Never written by an upgrade, whatever a manifest says.
UPGRADE_NEVER = ('OWNER-KICKOFF.md', 'OWNER-KICKOFF.draft.md', 'STATUS.md', 'PROJECT_LOG.md',
                 '.devharness/state.json', MANIFEST.as_posix())
UPGRADE_NEVER_PREFIXES = ('.devharness/receipts/', '.devharness/backup/', 'evidence/')
CORE_SETTINGS = Path('.claude/settings.json')
SETTINGS_FILES = (CORE_SETTINGS, Path('.claude/settings.local.json'))


def checked(path):
    # Refuse symlinks in the supplied path, including existing parent directories.
    for part in [*reversed(path.parents), path]:
        if part.is_symlink():
            raise ValueError(f'symlink not allowed: {part.name}')
    return path


def git_env():
    return {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}


def is_repository_root(target):
    """True only if the target is the top level of its own repository (not one in a parent)."""
    if not target.is_dir():
        return False
    result = subprocess.run(['git', '-C', str(target), 'rev-parse', '--show-toplevel'],
                            capture_output=True, text=True, env=git_env(), timeout=60)
    top = result.stdout.rstrip('\n')
    return result.returncode == 0 and bool(top) and os.path.samefile(top, str(target))


def read_manifest(target):
    path = checked(target / MANIFEST)
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        return {row['path']: row['sha256'] for row in data['files']}
    except (ValueError, KeyError, TypeError) as exc:
        raise ValueError('existing install manifest is unreadable: reconcile manually') from exc


def write_replacing(path, data):
    """Write through a new file and rename it over the destination."""
    fd, name = tempfile.mkstemp(prefix='.dh-', dir=str(path.parent))
    try:
        with os.fdopen(fd, 'wb') as out:
            out.write(data)
        os.chmod(name, 0o644)
        os.replace(name, str(path))
    finally:
        if os.path.exists(name):
            os.unlink(name)


def refuse_unsafe_target(target):
    distribution = STARTER.parent
    if (target == Path.home().resolve() or target == Path(target.anchor)
            or target == distribution or distribution in target.parents
            or target in distribution.parents):
        raise ValueError('choose a dedicated project directory')
    # Avoid known user/runtime configuration trees.
    home = Path.home().resolve()
    protected = [home / p for p in ('.claude', '.claude-lifeos', '.claude-devharness', '.claude.json', '.config', '.ssh', '.aws')]
    for key in ('CLAUDE_CONFIG_DIR', 'LIFEOS_CONFIG_DIR'):
        if os.environ.get(key, '').strip():
            protected.append(Path(os.environ[key]).expanduser().resolve())
    if any(target == p or p in target.parents or target in p.parents for p in protected):
        raise ValueError('target overlaps a protected runtime/configuration tree')


def pinned_call(target):
    """The exclusion pattern for this installation, as the shipped helper computes it."""
    module = runpy.run_path(str(UNIFIED / HELPER))
    if not os.access(module['PINNED_PYTHON'], os.X_OK):
        return None
    return module['pinned_verify_call'](str(target))


def profile_bytes(source, rel, target, call):
    """The bytes to install. Only the unified settings differ from the shipped file."""
    data = source.read_bytes()
    if source == UNIFIED / CORE_SETTINGS:
        entry = '[\n      %s\n    ]' % json.dumps(call) if call else '[]'
        shipped = '[\n      "%s"\n    ]' % PINNED_PLACEHOLDER
        text = data.decode('utf-8')
        if shipped not in text:
            raise ValueError('the shipped settings lack the exclusion placeholder')
        data = text.replace(shipped, entry).encode('utf-8')
    return data


def guide_destination(target):
    """docs/PROJECT-GUIDE.md under the project's own docs folder, else PROJECT-GUIDE.md."""
    folders = sorted(n for n in os.listdir(target) if n.lower() == 'docs'
                     and (target / n).is_dir() and not (target / n).is_symlink())
    rel = Path(folders[0]) / GUIDE if folders else Path(GUIDE)
    if os.path.lexists(target / rel):
        raise ValueError('%s already exists and is never overwritten: rename it first' % rel)
    return rel


def pointer_text(guide):
    return ('%s (the project\'s own instructions, formerly CLAUDE.md) and the\n'
            'project\'s earlier workflow documents are project knowledge. If one of them sets out a\n'
            'different way of working, follow DevHarness (CLAUDE.md).\n' % guide.as_posix())


def tracked(target, rel):
    if not is_repository_root(target):
        return False
    result = subprocess.run(['git', '-C', str(target), 'ls-files', '--error-unmatch', '--', str(rel)],
                            capture_output=True, env=git_env(), timeout=60)
    return result.returncode == 0


def move_file(target, old, new):
    """Move without changing content; through git when tracked, so history follows."""
    if os.path.lexists(target / new):
        raise ValueError('%s already exists and is never overwritten' % new)
    if tracked(target, old):
        result = subprocess.run(['git', '-C', str(target), 'mv', '--', str(old), str(new)],
                                capture_output=True, env=git_env(), timeout=60)
        if result.returncode != 0:
            raise ValueError('git mv failed: ' + result.stderr.decode('utf-8', 'replace')[:200])
    else:
        os.rename(target / old, target / new)


def record_baseline(target):
    """Ask the installed helper to record the starting fingerprint."""
    code = 'import runpy, sys; runpy.run_path(sys.argv[1])["install_baseline"]()'
    result = subprocess.run([sys.executable, '-I', '-B', '-c', code, str(target / HELPER)],
                            capture_output=True, text=True, env=git_env(), timeout=300)
    if result.returncode != 0:
        print('WARNING: the starting fingerprint was not recorded (%s). Until it is, the stop hook compares '
              'against git.' % (result.stderr.strip().splitlines() or ['unknown error'])[-1][:200])


def helper_call(helper, target, function, argument=None):
    """Call one upgrade function of `helper` (a dh.py) on the project in `target`."""
    code = ('import json, pathlib, runpy, sys\n'
            'module = runpy.run_path(sys.argv[1])\n'
            'function = module[sys.argv[3]]\n'
            'function.__globals__["ROOT"] = pathlib.Path(sys.argv[2])\n'
            'data = json.load(sys.stdin)\n'
            'print(json.dumps(function() if data is None else function(data)))\n')
    result = subprocess.run([sys.executable, '-I', '-B', '-c', code, str(helper), str(target), function],
                            input=json.dumps(argument), capture_output=True, text=True, env=git_env(), timeout=600)
    if result.returncode != 0:
        raise ValueError('the project records could not be checked (%s)'
                         % (result.stderr.strip().splitlines() or ['unknown error'])[-1][:300])
    return json.loads(result.stdout.strip().splitlines()[-1])


def record_files(target):
    """The state and receipt files an upgrade rewrites, and the transcript paths it keeps."""
    folder = checked(target / '.devharness/receipts')
    state = checked(target / '.devharness/state.json')
    receipts = sorted(p for p in folder.glob('*.json') if not p.is_symlink()) if folder.is_dir() else []
    return ([state] if state.is_file() else []), receipts


def local_files(target):
    folder = checked(target / '.devharness/receipts/local')
    return set(folder.iterdir()) if folder.is_dir() else set()


def upgrade(target, dry_run=False):
    """Replace only profile files that are exactly as installed, then bring state and
    receipts up to this version. Returns the number of profile files changed. Either all of
    it happens or none of it."""
    target = checked(Path(os.path.abspath(os.path.expanduser(str(target)))))
    refuse_unsafe_target(target)
    manifest_path = checked(target / MANIFEST)
    if not manifest_path.is_file():
        raise ValueError('no install manifest: nothing can be upgraded safely')
    known = read_manifest(target)
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if manifest.get('profile') != 'unified':
        raise ValueError('only an installation of the unified profile can be upgraded')
    shipped = {}
    for source in sorted(UNIFIED.rglob('*')):
        rel = source.relative_to(UNIFIED)
        if source.is_symlink():
            raise ValueError('symlink in starter')
        if source.is_file() and '__pycache__' not in rel.parts and source.suffix != '.pyc':
            shipped[rel.as_posix()] = source
    say = (lambda verb: ('WOULD ' + verb)) if dry_run else (lambda verb: verb)
    helper = HELPER.as_posix()
    helper_dest = checked(target / HELPER)
    # The exclusion is only safe with this version's helper, which runs nothing but the
    # pinned command from that call.
    # The same conditions under which the loop below leaves a file alone: not a plain file,
    # a second name, or changed since it was installed.
    helper_new = helper_dest.is_file() and helper_dest.stat().st_nlink == 1 and (
        helper_dest.read_bytes() == shipped[helper].read_bytes()
        or hashlib.sha256(helper_dest.read_bytes()).hexdigest() == known.get(helper))
    call = pinned_call(target)
    writes, left, rows = [], [], dict(known)
    for name in sorted(set(shipped) | set(known)):
        if name in UPGRADE_NEVER or name.startswith(UPGRADE_NEVER_PREFIXES):
            continue
        if name not in shipped:
            left.append((name, 'no longer part of the profile'))
            continue
        dest = checked(target / name)
        data = profile_bytes(shipped[name], Path(name), target, call)
        digest = hashlib.sha256(data).hexdigest()
        if name not in known:
            if name == CORE_SETTINGS.as_posix():
                # Settings are replaced, never created: an install may have left them out on purpose.
                left.append((name, 'not installed by DevHarness; without it no gate runs' if not os.path.lexists(dest)
                             else 'not installed by DevHarness'))
            elif os.path.lexists(dest):
                left.append((name, 'not installed by DevHarness'))
            else:
                writes.append(('ADD', name, dest, data))
                rows[name] = digest
            continue
        if not dest.is_file() or dest.stat().st_nlink != 1:
            left.append((name, 'missing or not a plain file'))
            continue
        current = hashlib.sha256(dest.read_bytes()).hexdigest()
        if current == digest:
            rows[name] = digest
        elif current != known[name]:
            left.append((name, 'modified since it was installed'))
        elif name == CORE_SETTINGS.as_posix() and not helper_new:
            left.append((name, 'the helper is kept as it is, so the settings are too'))
        else:
            writes.append(('REPLACE', name, dest, data))
            rows[name] = digest
    for verb, name, _, _ in writes:
        print('%s %s' % (say(verb), name))
    for name, why in left:
        print('%s %s (%s)' % (say('LEAVE'), name, why))
    if any(name in (helper, CORE_SETTINGS.as_posix(), KERNEL.as_posix()) for name, _ in left):
        print('WARNING: the helper, the settings or the kernel was left alone. The installation is mixed: '
              'compare these files with the new profile before relying on any gate.')
    if call is None:
        print('WARNING: the pinned verify call cannot be excluded from the sandbox for this path or computer.')
    old_manifest = manifest_path.read_bytes()
    old_version = manifest.get('version')
    manifest['files'] = [{'path': n, 'sha256': rows[n]} for n in sorted(rows)]

    def manifest_bytes(version):
        return (json.dumps(dict(manifest, version=version), indent=1) + '\n').encode('utf-8')

    # The new version is recorded only once the records are done. If they are skipped, or
    # the process is killed on the way, the next run does them.
    version = VERSION if helper_new else old_version
    new_manifest = manifest_bytes(version)
    # Records are compared anew only when the profile changes, so that running this twice
    # changes nothing the second time.
    changing = bool(writes) or old_version != VERSION
    states, receipts = record_files(target)
    records = states + receipts
    if records and not helper_new:
        print('WARNING: the helper is kept as it is, so the state and receipts were not checked or rewritten.')
        records = []
    if new_manifest == old_manifest and not writes and dry_run:
        print('Nothing to upgrade.')
        return 0
    if dry_run:
        print('WOULD WRITE %s' % MANIFEST)
        if records:
            print('WOULD CHECK .devharness/state.json and %d receipt(s): shorten paths and identifiers%s'
                  % (len(receipts), ', and recalculate fingerprints (open work stays open)' if changing else ''))
        return len(writes)
    originals, created = [], []
    saved = {path: path.read_bytes() for path in records if path.is_file() and path.stat().st_nlink == 1}
    kept_before = local_files(target)
    try:
        before = helper_call(shipped[helper], target, 'upgrade_snapshot') if records and changing else None
        for _, _, dest, data in writes:
            checked(dest)
            if dest.exists():
                originals.append((dest, dest.read_bytes()))
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                created.append(dest)
            write_replacing(dest, data)
        interim = manifest_bytes(old_version) if records else new_manifest
        originals.append((manifest_path, old_manifest))
        if interim != old_manifest:
            write_replacing(manifest_path, interim)
        rewritten, marked, unreadable = (helper_call(target / HELPER, target, 'upgrade_records', before)
                                         if records else (0, 0, []))
        if new_manifest != interim:
            write_replacing(manifest_path, new_manifest)
    except BaseException as exc:
        for dest, data in originals + list(saved.items()):
            if not dest.is_file() or dest.read_bytes() != data:
                write_replacing(dest, data)
        for dest in created + sorted(local_files(target) - kept_before):
            dest.unlink(missing_ok=True)
        if not isinstance(exc, Exception):
            raise  # an interrupt: everything is restored, then it goes on
        raise ValueError('upgrade stopped and nothing was changed: %s' % exc) from exc
    if new_manifest == old_manifest and not writes and not rewritten:
        print('Nothing to upgrade.')
        return 0
    if new_manifest != old_manifest:
        print('WRITE %s' % MANIFEST)
    if rewritten:
        print('REWROTE %d state or receipt file(s)' % rewritten)
    if marked:
        print('NOTE: %d record(s) could not be recalculated because the files differ from when they were made. '
              'They do not count; `dh status` says why.' % marked)
    for name in unreadable:
        print('WARNING: receipt %s could not be read and was left as it is; check it before committing.' % name)
    return len(writes)


def bootstrap(target, dry_run=False, profile='unified', force=False, adopt=False):
    if profile not in PROFILES:
        raise ValueError('unknown profile')
    if profile == 'full':
        print('NOTE: profile "full" is an alias of "legacy".')
        profile = 'legacy'
    starter = {'unified': UNIFIED, 'core': CORE, 'legacy': STARTER}[profile]
    target = checked(Path(os.path.abspath(os.path.expanduser(str(target)))))
    refuse_unsafe_target(target)
    if target.exists() and not target.is_dir():
        raise ValueError('target is not a directory')
    if (target / '.framework').exists() and not (target / '.framework/VERSION').is_file():
        raise ValueError('existing or legacy framework: reconcile manually')
    unified = profile == 'unified'
    call = pinned_call(target) if unified else None
    if adopt and not unified:
        raise ValueError('--adopt-existing belongs to the unified profile')
    guide = None  # where an existing CLAUDE.md goes
    if unified and not force:
        settings = target / CORE_SETTINGS
        if os.path.lexists(settings) and not (
                not settings.is_symlink() and settings.is_file() and settings.read_bytes()
                == profile_bytes(starter / CORE_SETTINGS, CORE_SETTINGS, target, call)):
            raise ValueError('.claude/settings.json already exists, so the DevHarness gates would not run. '
                             'Nothing was installed and settings are never merged. Move that file away after '
                             'reading it, or install into a project without one. (For a DevHarness '
                             'installation use --upgrade.)')
        kernel = checked(target / KERNEL)
        if os.path.lexists(kernel) and not (kernel.is_file()
                                            and kernel.read_bytes() == (starter / KERNEL).read_bytes()):
            if KERNEL.as_posix() in read_manifest(target):
                raise ValueError('DevHarness is already installed here: use --upgrade')
            if adopt:
                if not kernel.is_file() or kernel.stat().st_nlink != 1:
                    raise ValueError('conflicting file: CLAUDE.md')
                guide = guide_destination(target)
                status = checked(target / STATUS)
                if os.path.lexists(status) and not (status.is_file() and status.stat().st_nlink == 1):
                    raise ValueError('conflicting file: STATUS.md')
    changes = []
    conflicts = []
    replaced = []
    present_files = []
    merge_settings = None
    for source in sorted(starter.rglob('*')):
        if source.is_symlink():
            raise ValueError('symlink in starter')
        rel = source.relative_to(starter)
        if '__pycache__' in rel.parts or source.suffix == '.pyc':
            continue
        if source.is_dir():
            continue
        info = source.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError('invalid starter file: '+str(rel))
        if profile != 'legacy' and rel == CORE_SETTINGS and not force:
            # Never create, change or replace settings beside an existing settings file.
            present = [p for p in SETTINGS_FILES if os.path.lexists(target / p)]
            if present:
                installed = target / rel
                shipped = profile_bytes(source, rel, target, call) if unified else source.read_bytes()
                if not (present == [CORE_SETTINGS] and not installed.is_symlink() and installed.is_file()
                        and installed.read_bytes() == shipped):
                    merge_settings = (present, shipped.decode('utf-8'))
                continue
        dest = checked(target / rel)
        data = profile_bytes(source, rel, target, call) if unified else source.read_bytes()
        for parent in dest.parents:
            if parent.exists() and not parent.is_dir():
                raise ValueError(f'parent is not a directory: {parent.name}')
        if guide is not None and rel == KERNEL:
            changes.append((source, dest, rel))  # written after the project's own file has moved
        elif dest.exists():
            if not dest.is_file() or dest.stat().st_nlink != 1:
                raise ValueError(f'conflicting file: {rel}')
            if dest.read_bytes() != data:
                if force:
                    replaced.append((source, dest, rel))
                else:
                    conflicts.append(rel)
            else:
                present_files.append((source, rel))
        else:
            changes.append((source, dest, rel))
    if conflicts:
        if dry_run:
            for rel in conflicts:
                print('CONFLICT ' + str(rel))
        advice = ''
        if unified and KERNEL in conflicts:
            advice = ('. This project has its own CLAUDE.md: to keep it as project knowledge and install '
                      'DevHarness, run the same command again with --adopt-existing.')
        raise ValueError('conflicting file: ' + ', '.join(map(str, conflicts)) + advice)
    needs_git = profile == 'unified' and not is_repository_root(target)
    if guide is not None:
        print(('WOULD MOVE ' if dry_run else 'MOVE ') + '%s -> %s (unchanged)' % (KERNEL, guide))
        print(('WOULD ADD' if dry_run else 'ADD') + ' a pointer to it in %s' % STATUS)
    for _, _, rel in changes:
        print(('WOULD CREATE ' if dry_run else 'CREATE ') + str(rel))
    for _, _, rel in replaced:
        print(('WOULD OVERWRITE ' if dry_run else 'OVERWRITE ') + str(rel))
    if needs_git:
        print(('WOULD RUN' if dry_run else 'RUN') + ' git init in the project root (it is not the top level of a repository)')
    backups = []  # (original destination, backup path relative to the target)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    for _, dest, rel in replaced:
        copy = BACKUPS / stamp / rel
        checked(target / copy)
        backups.append((dest, copy))
        print(('WOULD BACK UP ' if dry_run else 'BACK UP ') + '%s -> %s' % (rel, copy))
    manifest_bytes = None
    if profile == 'unified':
        known = read_manifest(target)
        installed = {rel.as_posix(): source for source, _, rel in changes + replaced}
        preexisting = []
        for source, rel in present_files:
            if rel.as_posix() in known:
                installed[rel.as_posix()] = source
            else:
                preexisting.append(rel.as_posix())
        rows = [{'path': name, 'sha256': hashlib.sha256(
                    profile_bytes(source, Path(name), target, call)).hexdigest()}
                for name, source in sorted(installed.items())]
        manifest_bytes = (json.dumps({'schema': 1, 'profile': profile, 'version': VERSION, 'files': rows,
                                      'present_before_install': sorted(preexisting),
                                      'overwritten_by_force': sorted(rel.as_posix() for _, _, rel in replaced),
                                      'backups': {d.relative_to(target).as_posix(): c.as_posix() for d, c in backups}},
                                     indent=1) + '\n').encode('utf-8')
        manifest_path = checked(target / MANIFEST)
        if manifest_path.exists() and (not manifest_path.is_file() or manifest_path.stat().st_nlink != 1):
            raise ValueError(f'conflicting file: {MANIFEST}')
        if manifest_path.exists() and not changes and not replaced:
            manifest_bytes = None
        else:
            print(('WOULD WRITE ' if dry_run else 'WRITE ') + str(MANIFEST))
    if merge_settings:
        present, text = merge_settings
        print('SETTINGS NOT WRITTEN: found ' + ', '.join(map(str, present)) + '.')
        print('After review, merge these keys into .claude/settings.json by hand:')
        print(text, end='')
        if profile == 'unified':
            print('WARNING: until these keys are merged, no DevHarness hook runs and no gate is enforced.')
    if dry_run:
        return len(changes)
    created = []
    created_dirs = []
    originals = []
    git_created = False

    moved = False

    def make_parents(path):
        missing = [p for p in path.parents if not p.exists()]
        for p in reversed(missing):
            p.mkdir()
            created_dirs.append(p)

    try:
        if guide is not None:
            move_file(target, KERNEL, guide)
            moved = True
        for source, dest, rel in changes:
            checked(dest)
            make_parents(dest)
            with dest.open('xb') as out:
                created.append(dest)
                out.write(profile_bytes(source, rel, target, call) if unified else source.read_bytes())
        if guide is not None:
            status = checked(target / STATUS)
            if status.exists():
                before = status.read_bytes()
                originals.append((status, before))
                write_replacing(status, before.rstrip(b'\n') + b'\n\n' + pointer_text(guide).encode('utf-8'))
            else:
                with status.open('xb') as out:
                    created.append(status)
                    out.write(('# Status\n\n' + pointer_text(guide)).encode('utf-8'))
        for dest, copy in backups:
            checked(dest)
            saved = checked(target / copy)
            make_parents(saved)
            with saved.open('xb') as out:
                created.append(saved)
                out.write(dest.read_bytes())
        for source, dest, _ in replaced:
            checked(dest)
            originals.append((dest, dest.read_bytes()))
            write_replacing(dest, profile_bytes(source, dest.relative_to(target), target, call)
                            if unified else source.read_bytes())
        if manifest_bytes is not None:
            dest = checked(target / MANIFEST)
            make_parents(dest)
            if dest.exists():
                originals.append((dest, dest.read_bytes()))
            else:
                created.append(dest)
            write_replacing(dest, manifest_bytes)
        if needs_git:
            missing = [p for p in [target, *target.parents] if not p.exists()]
            for p in reversed(missing):
                p.mkdir()
                created_dirs.append(p)
            git_created = not (target / '.git').exists()
            result = subprocess.run(['git', 'init', '-q', str(target)], capture_output=True,
                                    env=git_env(), timeout=60)
            if result.returncode != 0 or not is_repository_root(target):
                raise ValueError('git init failed in the project root')
    except Exception:
        for p, data in originals:
            write_replacing(p, data)
        for p in reversed(created):
            p.unlink(missing_ok=True)
        if moved:
            move_file(target, guide, KERNEL)
        if git_created:
            shutil.rmtree(target / '.git', ignore_errors=True)
        for p in reversed(created_dirs):
            try:
                p.rmdir()
            except OSError:
                pass
        raise
    if unified and not merge_settings:
        if call is None:
            print('WARNING: the pinned verify call cannot be excluded from the sandbox for this path or computer; '
                  'a test command that needs blocked tools cannot run.')
        record_baseline(target)
    if profile == 'unified' and changes:
        print('Add .claude/compaction.log to .gitignore before committing: it records session ids.')
    return len(changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--profile', choices=list(PROFILES), default='unified')
    parser.add_argument('--force', action='store_true', help='overwrite existing files that differ')
    parser.add_argument('--adopt-existing', action='store_true',
                        help="move the project's own CLAUDE.md to PROJECT-GUIDE.md and install the kernel")
    parser.add_argument('--upgrade', action='store_true',
                        help='replace profile files that are unchanged since they were installed')
    args = parser.parse_args()
    try:
        if args.upgrade:
            if args.force or args.adopt_existing or args.profile != 'unified':
                raise ValueError('--upgrade takes no other option than --dry-run')
            count = upgrade(args.target, args.dry_run)
            print(f'{count} profile files changed; no upstream software installed.')
            return 0
        count = bootstrap(args.target, args.dry_run, args.profile, args.force, args.adopt_existing)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f'BLOCKED: {exc}', file=sys.stderr)
        return 1
    print(f'{count} new files; no upstream software installed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
