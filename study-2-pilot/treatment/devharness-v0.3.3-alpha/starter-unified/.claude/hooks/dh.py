#!/usr/bin/env python3
"""DevHarness gate engine: helper CLI and hook entrypoints.

CLI:   dh.py start|status|verify|baseline|accept|expect|save-report|decide|wait|
             note|reclassify|complete|override
Hooks: dh.py hook session-start|stop|subagent-stop   (JSON on stdin)

Gate records come from commands this file runs itself, or from receipts that the
SubagentStop hook writes from harness data. No CLI command creates a receipt.
Receipts are protected by the project's permission rules and sandbox settings,
not by this file. Deliberate forgery of state through the shell is not prevented.

The profile's settings take one call out of the sandbox: `verify` with no further
argument, by its installed path. That call runs only the command pinned in
OWNER-KICKOFF.md. Every other call, and so every command named by the caller, stays
inside whatever protection the session has.

Python 3.9, standard library only. No network and no model call of its own. Runs git
in the project; `verify` and `baseline` run the pinned or declared command, and
`verify --command` / `accept --run` run the command the caller names.
"""
import argparse
import contextlib
import datetime
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import signal
import stat
import subprocess
import sys
import tempfile
import time

try:
    import fcntl
except ImportError:  # pragma: no cover - not available on native Windows
    fcntl = None

ROOT = Path(__file__).resolve().parents[2]
PROG = 'python3 .claude/hooks/dh.py'
GATE_ERROR = 'DevHarness gate ERROR: completion not verified'

GATES = ('baseline', 'verification', 'scope', 'acceptance', 'review', 'design', 'security')
# `baseline` is added for these paths when the owner's kickoff pins a verify command.
BASELINE_PATHS = ('bounded', 'architectural')
PATH_GATES = {
    'small': ('verification', 'scope'),
    'bounded': ('verification', 'scope', 'acceptance', 'review'),
    'architectural': tuple(g for g in GATES if g != 'baseline'),
}
RISKS = ('security', 'dependency', 'irreversible', 'owner')
CRITICAL, SECURITY = 'dh-critical-review', 'dh-security-review'
REVIEW_AGENTS = (CRITICAL, SECURITY)
KIND_AGENTS = {'code': (CRITICAL,), 'design': (CRITICAL,), 'security': (SECURITY,),
               'recheck': (CRITICAL, SECURITY)}
VERDICTS = ('FAIL', 'CONCERN', 'NOTE')
MAX_RECHECKS = 2
HOOK_SECONDS = 50
MAX_BLOCKS = 3                 # stop hook blocks in a row, whatever their reasons
REVIEW_WINDOW_SECONDS = 3600   # after this a missing receipt no longer counts as a review in progress
MODEL_RANK = {'haiku': 1, 'sonnet': 2, 'opus': 3, 'fable': 4}
REQUIRED_MODELS = {'code': 'opus', 'recheck': 'opus', 'security': 'opus', 'design': 'strategic'}

# The one sandbox exclusion. A fixed interpreter and the installed path of this file: a
# relative path would run whatever `.claude/hooks/dh.py` lies below the shell's current
# folder, and `python3` could resolve to a file the session can write.
PINNED_PYTHON = '/usr/bin/python3'
SAFE_PATH = re.compile(r'[A-Za-z0-9._/+@-]+')

KICKOFF = 'OWNER-KICKOFF.md'
KICKOFF_FIELDS = ('strategic_model', 'verify_command', 'verify_limits', 'web_calls', 'review_launches')
REQUIRED_FIELDS = ('strategic_model', 'verify_command', 'web_calls', 'review_launches')
FIELD_MARK = re.compile(r'(?<![\w`./-])(%s|reason)[ \t]*:' % '|'.join(KICKOFF_FIELDS))
FIELD_BOUNDARY = re.compile(r'^[ \t]*(?:[-*+] +)?(?:\*\*)?(?:%s|reason)[ \t]*:|^[ \t]*#{1,6} '
                            % '|'.join(KICKOFF_FIELDS))
# Values that must not be cut by a line break: a shortened one means something else.
WHOLE_FIELDS = ('verify_command', 'verify_limits')
FIELD_PLAIN = {
    'strategic_model': 'which AI model reviews the design', 'verify_command': 'the test command',
    'verify_limits': 'which checks cannot run on this computer', 'web_calls': 'the limit on web research',
    'review_launches': 'the limit on reviews',
}
# Changes to these are planning, not the product, so a baseline may follow them.
PLANNING_FILES = (KICKOFF, 'OWNER-KICKOFF.draft.md')
PLANNING_PREFIXES = ('openspec/',)

# Never part of the content fingerprint.
EXCLUDED_PREFIXES = ('evidence/', '.devharness/', '.claude/worktrees/')
EXCLUDED_FILES = ('STATUS.md', 'PROJECT_LOG.md',
                  # written by Claude Code or by the compaction hook, not by the work
                  '.claude/compaction.log', '.claude/settings.local.json')
# DevHarness templates: never part of the product.
TEMPLATE_FILES = ('OWNER-KICKOFF.template.md',)
# Installed profile files are left out of the fingerprint while they are exactly as the
# install manifest records them, so that an upgrade is not a change to the product. The
# session can rewrite the manifest, so it is believed only for these paths, which the
# settings keep the session from writing.
PROFILE_FILES = ('CLAUDE.md', '.claude/settings.json', '.claude/dh-config.json')
PROFILE_FOLDERS = ('.claude/hooks/', '.claude/agents/', '.claude/skills/')
TASKS_FILE = re.compile(r'^openspec/changes/(?:archive/)?[^/]+/tasks\.md$')
# Tool caches: ignored only while untracked.
CACHE_PARTS = ('__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache')
CACHE_SUFFIXES = ('.pyc', '.pyo', '.DS_Store')

DEFAULT_CONFIG = {
    'small_limits': {'max_files': 3, 'max_lines': 150},
    'risk_path_patterns': [
        r'(^|/)(package(-lock)?\.json|npm-shrinkwrap\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lockb?)$',
        r'(^|/)(requirements[^/]*\.(txt|in)|constraints[^/]*\.txt|pyproject\.toml|setup\.(py|cfg)|Pipfile(\.lock)?|poetry\.lock|uv\.lock|environment\.ya?ml)$',
        r'(^|/)(Cargo\.(toml|lock)|go\.(mod|sum)|Gemfile(\.lock)?|[^/]*\.gemspec|composer\.(json|lock)|pom\.xml)$',
        r'(^|/)(build\.gradle(\.kts)?|settings\.gradle(\.kts)?|gradle\.lockfile|Package\.(swift|resolved)|Podfile(\.lock)?|[^/]*\.csproj|packages\.lock\.json|mix\.(exs|lock)|pubspec\.(yaml|lock)|deno\.(json|lock))$',
        r'(auth|crypt|secret|token|password|credential|permission|sandbox)',
        r'(^|/)\.env[^/]*($|/)',
        r'(^|/)(\.github/(workflows|actions)|\.circleci|\.buildkite)/',
        r'(^|/)(\.gitlab-ci\.yml|azure-pipelines\.yml|bitbucket-pipelines\.yml|Jenkinsfile)$',
        r'(^|/)((Dockerfile|Containerfile)[^/]*|[^/]*\.dockerfile|(docker-)?compose[^/]*\.ya?ml|\.dockerignore)$',
        r'(^|/)\.devcontainer/',
        r'(^|/)\.claude/',
    ],
    'test_count_regex': None,
    'required_models': REQUIRED_MODELS,
    'design_sections': ['Context', 'Goals / Non-Goals', 'Decisions', 'Risks / Trade-offs'],
    'threat_sections': ['Assets', 'Trust boundaries', 'Threats and mitigations', 'Residual risks'],
}


class DhError(Exception):
    """A refusal or a failure that must stop the command."""


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def pinned_verify_call(root, home=None):
    """The exact text of the one call the profile excludes from the sandbox, or None if
    the installed path cannot be written as an exact pattern (it holds `*` or a quote)."""
    script = '%s/.claude/hooks/dh.py' % root
    home = str(home if home is not None else Path.home().resolve())
    rest = script[len(home) + 1:] if len(home) > 1 and script.startswith(home + '/') else None
    if rest and SAFE_PATH.fullmatch(rest):
        part = '~/' + rest  # no user name in a file that travels with the project
    elif SAFE_PATH.fullmatch(script):
        part = script
    elif not set(script) & set('*?[]\'"\\\n\r$`'):
        part = shlex.quote(script)
    else:
        return None
    return '%s -I -B %s verify' % (PINNED_PYTHON, part)


def scrub(value):
    """State and receipts travel with the project: no project path and no home folder."""
    if isinstance(value, str):
        for prefix, short in ((str(ROOT), '.'), (str(Path.home()), '~'), (str(Path.home().resolve()), '~')):
            if len(prefix) > 1:
                value = re.sub(re.escape(prefix) + r'(?![\w.-])', lambda m: short, value)
        return value
    if isinstance(value, dict):
        return {scrub(k): scrub(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [scrub(v) for v in value]
    return value


def short_id(value):
    return str(value)[:8] if value else value


# ---------------------------------------------------------------- safe file access

def safe_path(rel):
    """A project path none of whose existing parts is a symlink (hooks are not sandboxed)."""
    path = ROOT
    for part in Path(rel).parts:
        if part in ('..', '/'):
            raise DhError('path leaves the project: %s' % rel)
        path = path / part
        if path.is_symlink():
            raise DhError('symlink refused: %s' % rel)
    return path


def read_bytes(path, limit=20_000_000):
    info = os.lstat(path)
    if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
        raise DhError('not a readable regular file: %s' % os.path.basename(str(path)))
    with open(path, 'rb') as handle:
        return handle.read()


def create_file(rel, data):
    """Create a new file; never follow a link, never overwrite."""
    path = safe_path(rel)
    path.parent.mkdir(parents=True, exist_ok=True)
    safe_path(rel)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0)
    fd = os.open(str(path), flags, 0o644)
    with os.fdopen(fd, 'wb') as handle:
        handle.write(data)


def create_numbered(folder, stem, suffix, data):
    for number in range(1, 1000):
        rel = '%s/%s-%d%s' % (folder, stem, number, suffix)
        try:
            create_file(rel, data)
            return rel, number
        except FileExistsError:
            continue
    raise DhError('too many files named ' + stem)


def log_line(text):
    """Append one line to PROJECT_LOG.md."""
    path = safe_path('PROJECT_LOG.md')
    flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    fd = os.open(str(path), flags, 0o644)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise DhError('PROJECT_LOG.md is not a plain file')
        clean = ' '.join(text.split())
        os.write(fd, ('- %s dh: %s [recorded by dh.py]\n' % (now(), clean)).encode('utf-8'))
    finally:
        os.close(fd)


def load_config():
    config = dict(DEFAULT_CONFIG)
    path = safe_path('.claude/dh-config.json')
    if path.exists():
        data = json.loads(read_bytes(path).decode('utf-8'))
        if not isinstance(data, dict):
            raise DhError('dh-config.json is not an object')
        config.update(data)
    return config


@contextlib.contextmanager
def locked():
    folder = safe_path('.devharness')
    folder.mkdir(exist_ok=True)
    path = safe_path('.devharness/lock')
    flags = os.O_RDWR | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    fd = os.open(str(path), flags, 0o644)
    try:
        if fcntl:
            deadline = time.monotonic() + 30
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError:
                    if time.monotonic() > deadline:
                        raise DhError('state is locked by another process')
                    time.sleep(0.05)
        yield
    finally:
        os.close(fd)


def load_state():
    path = safe_path('.devharness/state.json')
    if not path.exists():
        return {'schema': 1, 'baseline': None, 'work': None, 'history': [], 'notes': []}
    state = json.loads(read_bytes(path).decode('utf-8'))
    if not isinstance(state, dict) or state.get('schema') != 1:
        raise DhError('state.json is not a schema 1 state')
    for key, empty in (('baseline', None), ('work', None), ('history', []), ('notes', [])):
        state.setdefault(key, empty)
    return state


def save_state(state):
    folder = safe_path('.devharness')
    folder.mkdir(exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.state-', dir=str(folder))
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as handle:
            json.dump(scrub(state), handle, indent=1, sort_keys=True)
            handle.write('\n')
        os.replace(name, str(folder / 'state.json'))
    finally:
        if os.path.exists(name):
            os.unlink(name)


# ---------------------------------------------------------------- git and content

def git(*args, env=None, check=True):
    command = ['git', '-c', 'core.fsmonitor=false', '-c', 'core.hooksPath=/dev/null',
               '-c', 'core.quotepath=false', '-C', str(ROOT)] + list(args)
    result = subprocess.run(command, capture_output=True, env=env, timeout=120)
    if check and result.returncode != 0:
        raise DhError('git %s failed: %s' % (args[0], result.stderr.decode('utf-8', 'replace')[:300]))
    return result.stdout


def require_repository():
    top = git('rev-parse', '--show-toplevel').decode('utf-8', 'surrogateescape').rstrip('\n')
    if not top or not os.path.samefile(top, str(ROOT)):
        raise DhError('the project root must be the top level of its own git repository')


def is_excluded(rel):
    return (rel.startswith(EXCLUDED_PREFIXES) or rel in EXCLUDED_FILES or rel in TEMPLATE_FILES
            or bool(TASKS_FILE.match(rel)))


def is_profile_path(rel):
    return rel in PROFILE_FILES or rel.startswith(PROFILE_FOLDERS)


def is_cache(rel):
    return rel.endswith(CACHE_SUFFIXES) or any(part in CACHE_PARTS for part in rel.split('/'))


def listed_files():
    """Tracked and untracked, non-ignored paths."""
    def split(data):
        return [p.decode('utf-8', 'surrogateescape') for p in data.split(b'\0') if p]
    tracked = split(git('ls-files', '-z', '--cached'))
    others = split(git('ls-files', '-z', '--others', '--exclude-standard'))
    seen = set(tracked)
    return sorted(seen | {p for p in others if p not in seen and not is_cache(p)})


def content_hash(path):
    info = os.lstat(path)
    if stat.S_ISLNK(info.st_mode):
        return 'link:' + sha256(os.fsencode(os.readlink(path)))
    if not stat.S_ISREG(info.st_mode):
        return 'special'
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def file_hashes(legacy=False):
    """{path: content hash} over everything the fingerprint covers. `legacy` is the
    definition up to 0.3.2, which covered the profile too; only an upgrade needs it."""
    require_repository()
    result = {}
    base = os.fsencode(str(ROOT))
    for rel in listed_files():
        rel = rel.rstrip('/')
        if is_excluded(rel) and not (legacy and rel in TEMPLATE_FILES):
            continue
        full = os.path.join(base, os.fsencode(rel))
        try:
            if os.path.isdir(full) and not os.path.islink(full):  # submodule or nested repository
                for folder, names, files in os.walk(full):
                    names[:] = [n for n in names if n != b'.git' and os.fsdecode(n) not in CACHE_PARTS]
                    for name in files:
                        item = os.path.join(folder, name)
                        inner = os.fsdecode(os.path.relpath(item, base))
                        if name != b'.git' and not is_cache(inner):
                            result[inner] = content_hash(item)
            else:
                result[rel] = content_hash(full)
        except FileNotFoundError:
            continue  # deleted in the working tree
    if not legacy:
        for rel, installed in installed_files().items():
            if result.get(rel) == installed:
                del result[rel]  # exactly as installed
            elif not os.path.lexists(os.path.join(base, os.fsencode(rel))):
                result[rel] = 'missing'  # or removing a profile file would look like keeping it
    return result


def digest_of(pairs):
    digest = hashlib.sha256()
    for rel, value in sorted(pairs.items()):
        digest.update(os.fsencode(rel) + b'\0' + value.encode('ascii') + b'\n')
    return digest.hexdigest()


def fingerprint():
    return digest_of(file_hashes())


def snapshot_tree(ref):
    """Write the working tree (non-ignored files) as a git tree, kept alive by a ref."""
    require_repository()
    with tempfile.TemporaryDirectory() as holder:
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(holder, 'index'))
        git('-c', 'advice.addEmbeddedRepo=false', 'add', '-A', '--ignore-errors', '.', env=env, check=False)
        tree = git('write-tree', env=env).decode('ascii').strip()
    git('update-ref', ref, tree)
    return tree


def tree_changes(start, end):
    """[(status, path, changed_lines or None)] between two trees, renames shown as delete + add."""
    def fields(data):
        return [p.decode('utf-8', 'surrogateescape') for p in data.split(b'\0') if p]
    names = fields(git('diff-tree', '-r', '-z', '--no-renames', '--name-status', start, end))
    status = {names[i + 1]: names[i][0] for i in range(0, len(names) - 1, 2)}
    lines = {}
    for entry in fields(git('diff-tree', '-r', '-z', '--no-renames', '--numstat', start, end)):
        added, deleted, path = entry.split('\t', 2)
        lines[path] = None if added == '-' else int(added) + int(deleted)
    return [(status[p], p, lines.get(p)) for p in sorted(status)]


def has_tree(tree):
    result = subprocess.run(['git', '-C', str(ROOT), 'cat-file', '-e', str(tree) + '^{tree}'],
                            capture_output=True, timeout=60)
    return result.returncode == 0


def as_installed(rel, installed):
    """True if `rel` is a profile file whose content is what the manifest records."""
    if rel not in installed:
        return False
    try:
        return content_hash(str(safe_path(rel))) == installed[rel]
    except (DhError, OSError):
        return False


def without_installed(changes):
    """Tree changes less the profile files that are as installed, as after an upgrade."""
    installed = installed_files()
    return [c for c in changes if c[0] == 'D' or not as_installed(c[1], installed)]


def changes_since(tree):
    return without_installed(tree_changes(tree, snapshot_tree('refs/devharness/current')))


def product_changed(changes):
    return any(not is_excluded(p) and not is_planning(p) and not is_cache(p) for _, p, _ in changes)


def work_changes(work):
    """Changes since the work started, or None if the start snapshot is not in this repository."""
    if not has_tree(work['start_tree']):
        return None
    return changes_since(work['start_tree'])


def head_exists():
    return subprocess.run(['git', '-C', str(ROOT), 'rev-parse', '-q', '--verify', 'HEAD^{commit}'],
                          capture_output=True, timeout=60).returncode == 0


def installed_files():
    """Profile files exactly as installed. Only paths the session cannot edit are trusted
    from the manifest, which it can."""
    try:
        rows = json.loads(read_bytes(safe_path('.devharness/INSTALL-MANIFEST.json')).decode('utf-8'))['files']
        return {r['path']: r['sha256'] for r in rows if is_profile_path(r['path'])}
    except (DhError, OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def git_changes():
    """With no snapshot to compare with: tracked modifications and untracked, non-ignored
    files according to git, outside DevHarness bookkeeping."""
    require_repository()
    fields = [f.decode('utf-8', 'surrogateescape') for f in
              git('--no-optional-locks', 'status', '--porcelain', '-z', '--no-renames',
                  '--untracked-files=all').split(b'\0') if f]
    installed = installed_files()
    found = []
    for entry in fields:
        code, rel = entry[:2], entry[3:].rstrip('/')
        if is_excluded(rel) or rel == KICKOFF or (code == '??' and is_cache(rel)):
            continue
        if as_installed(rel, installed):
            continue
        found.append(rel)
    return sorted(found)


def tree_without(tree, paths):
    """`tree` with `paths` put back as HEAD has them, so that changes made before any
    snapshot existed still count toward the work that follows."""
    with tempfile.TemporaryDirectory() as holder:
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(holder, 'index'))
        git('read-tree', tree, env=env)
        for rel in paths:
            entry = git('ls-tree', '-z', 'HEAD', '--', ':(literal)' + rel).split(b'\0')[0]
            if entry:
                mode, _, blob = entry.split(b'\t', 1)[0].decode('ascii').split()
                git('update-index', '--add', '--cacheinfo', '%s,%s,%s' % (mode, blob, rel), env=env)
            else:
                git('update-index', '--force-remove', '--', rel, env=env)
        return git('write-tree', env=env).decode('ascii').strip()


def is_planning(rel):
    return rel in PLANNING_FILES or rel.startswith(PLANNING_PREFIXES)


def product_digest(hashes):
    return digest_of({p: v for p, v in hashes.items() if not is_planning(p)})


def risk_paths(paths, config):
    patterns = [re.compile(p, re.I) for p in config['risk_path_patterns']]
    return sorted(p for p in paths if any(r.search(p) for r in patterns))


def risk_digest(hashes, config):
    return digest_of({p: hashes[p] for p in risk_paths(hashes, config)})


# ---------------------------------------------------------------- change folders

def change_dir(name):
    """Relative path of the active change folder, or of its latest archive."""
    if not name or '/' in name or name in ('.', '..', 'archive'):
        return None
    active = 'openspec/changes/' + name
    if safe_path(active).is_dir():
        return active
    archive = safe_path('openspec/changes/archive')
    if archive.is_dir():
        pattern = re.compile(r'^\d{4}-\d\d-\d\d-' + re.escape(name) + r'$')
        found = sorted(p.name for p in archive.iterdir() if p.is_dir() and pattern.match(p.name))
        if found:
            return 'openspec/changes/archive/' + found[-1]
    return None


def read_text(rel):
    path = safe_path(rel)
    if not path.is_file():
        return None
    return read_bytes(path).decode('utf-8', 'replace')


def without_comments(text):
    return re.sub(r'<!--.*?-->', '', text, flags=re.S)


def acceptance_ids(folder):
    ids = set()
    specs = safe_path(folder + '/specs')
    if specs.is_dir():
        for path in sorted(specs.rglob('spec.md')):
            text = read_text(path.relative_to(ROOT).as_posix())
            ids.update(re.findall(r'\bAC-\d+\b', without_comments(text or '')))
    return sorted(ids, key=lambda i: int(i[3:]))


def unchecked_tasks(text):
    boxes = re.findall(r'^\s*(?:[-*+]|\d+\.)\s+\[([^\]\n]{0,3})\](?!\()(.*)$', without_comments(text), re.M)
    return len(boxes), [rest.strip() for mark, rest in boxes if mark.strip().lower() != 'x']


def missing_sections(text, required):
    """Required headings that are absent or hold no content of their own."""
    sections, current = {}, None
    # A table's header row is part of the template, not content.
    text = re.sub(r'^[ \t]*\|.*\n(?=[ \t]*\|[ \t:|-]*-[ \t:|-]*$)', '', without_comments(text), flags=re.M)
    for line in text.splitlines():
        match = re.match(r'^(#{1,6})\s+(.*?)\s*$', line)
        if match and len(match.group(1)) <= 2:
            current = match.group(2).lower()
            sections.setdefault(current, [])
        elif current is not None and not match:
            sections[current].append(line)
    bad = []
    for name in required:
        body = []
        for line in sections.get(name.lower(), []):
            item = line.strip()
            if not item or re.fullmatch(r'\*\*[^*]+:\*\*', item) or re.fullmatch(r'[|\s:-]+', item):
                continue
            item = re.sub(r'^[-*+]\s*|^\d+\.\s*', '', item).strip()
            if not item or re.fullmatch(r'(?i)(tbd|todo|n/?a|\.\.\.|<[^>]*>)[.:]?', item):
                continue
            body.append(item)
        if len(' '.join(body)) < 15:
            bad.append(name)
    return bad


def design_digest(name):
    folder = change_dir(name)
    if not folder:
        return None
    parts = {}
    for filename in ('design.md', 'threat-model.md'):
        text = read_text(folder + '/' + filename)
        if text is not None:
            parts[filename] = sha256(text.encode('utf-8', 'surrogateescape'))
    return digest_of(parts) if parts else None


def declared_removals(work):
    declared = list(work.get('removes', []))
    folder = change_dir(work.get('change'))
    if folder:
        text = without_comments(read_text(folder + '/proposal.md') or '')
        section = re.search(r'^## Removes\s*$(.*?)(?=^## |\Z)', text, re.M | re.S)
        if section:
            declared += re.findall(r'^\s*[-*]\s+`([^`]+)`', section.group(1), re.M)
    return [d for d in declared if d.strip('./')]


def is_declared(path, declared):
    return any(path == d or (d.endswith('/') and path.startswith(d)) for d in declared)


def kickoff_text():
    """The owner's saved kickoff, or None. The name must match exactly and the file must
    have no second name: a differently cased or hard-linked file is not the protected one."""
    if KICKOFF not in os.listdir(str(ROOT)):
        return None
    path = safe_path(KICKOFF)
    if not path.is_file():
        return None
    if os.lstat(path).st_nlink != 1:
        raise DhError('OWNER-KICKOFF.md has a second name (hard link); it is not trusted')
    return read_bytes(path).decode('utf-8', 'replace')


def field_occurrences(text):
    """{field: [(value, cut)]}. A value ends at the next known field or at the end of the
    line, wherever the field stands, so a collapsed or reordered file is still read."""
    lines = without_comments(text).splitlines()
    found = {}
    for number, line in enumerate(lines):
        marks = list(FIELD_MARK.finditer(line))
        for index, mark in enumerate(marks):
            last = index + 1 == len(marks)
            end = len(line) if last else marks[index + 1].start()
            value = line[mark.end():end].strip()
            if line[:mark.start()].rstrip().endswith('**'):
                # Bold markers around the name or the pair; any other `*` is part of the value.
                value = value[2:] if value.startswith('**') else value[:-2] if value.endswith('**') else value
                value = value.strip()
            if len(value) > 1 and value[0] == value[-1] == '`':
                value = value[1:-1].strip()
            following = next((later for later in lines[number + 1:] if later.strip()), '')
            cut = last and bool(following) and not FIELD_BOUNDARY.match(following)
            found.setdefault(mark.group(1), []).append((value, cut))
    return found


def read_field(name, occurrences):
    """(state, value): state is ok, none, missing or unreadable; for unreadable the value says why."""
    if not occurrences:
        return 'missing', None
    if len({v for v, _ in occurrences}) > 1:
        return 'unreadable', 'it appears more than once with different values'
    value, cut = occurrences[0]
    cut = any(c for _, c in occurrences)
    if not value:
        return 'unreadable', 'nothing follows it on its line'
    if value.startswith('<'):
        return 'unreadable', 'it still holds the template placeholder'
    if name in WHOLE_FIELDS and cut:
        return 'unreadable', 'the next line may be the rest of it (a line break was added)'
    if value.lower() == 'none':
        return 'none', None
    if name in ('web_calls', 'review_launches'):
        number = re.match(r'(\d{1,4})(?!\d)', value)
        return ('ok', number.group(1)) if number else ('unreadable', 'it is not a number')
    if name == 'strategic_model':
        return ('ok', value) if model_family(value) else ('unreadable', 'it does not name one known model')
    if name == 'verify_command':
        if re.search(r'(&&|\||\\|\s--?)$', value):
            return 'unreadable', 'it ends in the middle of a command'
        try:
            shlex.split(value)
        except ValueError:
            return 'unreadable', 'its quotation marks are not closed'
    return 'ok', value


def kickoff_fields():
    """Every known field as read, or None if there is no saved kickoff."""
    text = kickoff_text()
    if text is None:
        return None
    found = field_occurrences(text)
    return {name: read_field(name, found.get(name)) for name in KICKOFF_FIELDS}


def kickoff_problems(fields=None):
    """Names of the fields that cannot be read: a required one that is absent or
    unreadable, or an optional one that is there and unreadable."""
    fields = kickoff_fields() if fields is None else fields
    if fields is None:
        return []
    return [n for n in KICKOFF_FIELDS
            if fields[n][0] == 'unreadable' or (fields[n][0] == 'missing' and n in REQUIRED_FIELDS)]


def kickoff_notice():
    """Plain words for the owner line when the saved kickoff cannot be read in full."""
    try:
        bad = kickoff_problems()
    except Exception:
        return 'Your saved kickoff file could not be read. Ask the assistant to check it.'
    if not bad:
        return None
    return ('Part of your saved kickoff file could not be read: %s. The assistant should write a corrected, '
            'complete draft for you to save again.' % ', '.join(FIELD_PLAIN[n] for n in bad))


def kickoff_report(fields):
    """The lines `dh status` shows: every field as read."""
    if fields is None:
        return ['Kickoff: no OWNER-KICKOFF.md']
    words = {'ok': '%s', 'none': 'none', 'missing': 'NOT FOUND', 'unreadable': 'NOT READABLE: %s'}
    lines = ['Kickoff fields as read:']
    for name in KICKOFF_FIELDS:
        state, value = fields[name]
        word = words[state]
        lines.append('  %-16s %s' % (name, word % value if '%s' in word else word))
    bad = kickoff_problems(fields)
    if bad:
        lines.append('  FIX: write a corrected, complete OWNER-KICKOFF.draft.md, each field on its own line '
                     'followed by its reason line, and ask the owner to save it again (%s).' % ', '.join(bad))
    return lines


def kickoff_value(key):
    fields = kickoff_fields()
    if fields is None:
        return None
    state, value = fields[key]
    return value if state == 'ok' else None


def pinned():
    """(state, command, limits). state: ok (pinned), none (nothing pinned), unreadable."""
    fields = kickoff_fields()
    if fields is None:
        return 'none', None, None
    state, command = fields['verify_command']
    limit_state, limits = fields['verify_limits']
    if state in ('missing', 'unreadable') or limit_state == 'unreadable':
        return 'unreadable', None, None
    if state == 'none':
        return 'none', None, None
    return 'ok', command, limits if limit_state == 'ok' else None


def plain_limits(text):
    """The owner's stated limit as one short line for the completion statement."""
    return ' '.join(str(text).split())[:300].rstrip(' .')


def note_pin(work):
    """Log a change of the pinned command; records made under another one stop counting."""
    state, command, _ = pinned()
    if state == 'unreadable' or not work:
        return False
    command = scrub(command)
    old = work.get('pin')
    if command == old:
        return False
    had = bool(old or work.get('verifications'))
    for record in work.get('verifications', []):
        record['retired'] = True
    work['pin'] = command
    if command:
        work['verify_cmd'] = command
    if had:
        event = 'pinned verify command changed in OWNER-KICKOFF.md from `%s` to `%s`; earlier verification ' \
                'records no longer count' % (old or 'none', command or 'none')
        work['events'].append(event)
        log_line('%s: %s' % (work['id'], scrub(event)))
    return True


# ---------------------------------------------------------------- verification

def plain(output):
    """Output without terminal colour and cursor codes."""
    return re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]', '', output)


def count_tests(output, config):
    """Number of tests the command reports as run (skips excluded), or None."""
    output = plain(output)
    custom = config.get('test_count_regex')
    if custom:
        found = re.findall(custom, output, re.M)
        return sum(int(f) for f in found) if found else None
    ran = re.findall(r'^Ran (\d+) tests? in ', output, re.M)
    if ran:
        skipped = re.findall(r'^(?:OK|FAILED) \(.*?\bskipped=(\d+)', output, re.M)
        return max(0, sum(map(int, ran)) - sum(map(int, skipped)))
    summaries = re.findall(r'^(?:=+ )?((?:\d+ [a-z]+(?:, )?)+|no tests ran) in [\d.]+s', output, re.M)
    if summaries:
        return sum(int(n) for line in summaries for n in re.findall(r'(\d+) (?:passed|failed|xpassed|xfailed)', line))
    for pattern in (r'^\s*Tests:?\s+(?:\d+ \w+[,|]\s*)*?(\d+) passed',
                    r'^test result: \w+\. (\d+) passed',
                    r'^(?:#|ℹ) pass (\d+)\s*$',
                    r'^\s*(\d+) passing\b',
                    r'^test gate: (\d+) tests run'):
        found = re.findall(pattern, output, re.M)
        if found:
            return sum(map(int, found))
    return None


FAILURE_REPORTS = (
    r'^FAILED \(.*?\b(?:failures|errors|unexpected successes)=[1-9]',             # unittest
    r'^(?:=+ )?(?:\d+ [a-z]+, )*[1-9]\d* (?:failed|errors?)\b[^\n]* in [\d.]+s',    # pytest
    r'^\s*(?:Tests|Test Suites|Test Files):?\s[^\n]*?\b[1-9]\d* failed',            # jest, vitest
    r'^test result: FAILED',                                                         # cargo
    r'^(?:#|\u2139) fail [1-9]',                                                    # node test, TAP
    r'^\s*[1-9]\d* failing\b',                                                       # mocha
    r'^(?:--- FAIL:|FAIL\t)',                                                        # go
    r'^\d+% tests passed, [1-9]\d* tests failed',                                     # ctest
)


def reported_failures(output):
    """The first line in which a known test runner reports a failure, or None. An exit
    code can be masked (`| tail`, `|| true`); the runner's own report still counts."""
    output = plain(output)
    for pattern in FAILURE_REPORTS:
        match = re.search(pattern, output, re.M)
        if match:
            end = output.find('\n', match.end())
            return output[match.start():end if end >= 0 else len(output)].strip()[:160]
    return None


def run_command(command, timeout):
    try:
        result = subprocess.run(['/bin/sh', '-c', command], cwd=str(ROOT), stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=timeout)
        return result.returncode, result.stdout
    except subprocess.TimeoutExpired as exc:
        return 124, (exc.output or b'') + b'\n[dh: command timed out]\n'


# ---------------------------------------------------------------- receipts

def load_receipts(work):
    """Receipts of this work and of the unfinished work it replaced."""
    work_ids = [work['id']] + work.get('previous', [])
    folder = safe_path('.devharness/receipts')
    receipts = []
    if folder.is_dir():
        for path in sorted(folder.glob('*.json')):
            if path.is_symlink():
                continue
            try:
                data = json.loads(read_bytes(path).decode('utf-8'))
            except (OSError, ValueError, DhError):
                continue
            if (isinstance(data, dict) and data.get('work_id') in work_ids and isinstance(data.get('seq'), int)
                    and isinstance(data.get('receipt_id'), str) and data.get('agent_type') in REVIEW_AGENTS):
                if data.get('kind') in KIND_AGENTS and data['agent_type'] not in KIND_AGENTS[data['kind']]:
                    data['kind'] = 'unspecified'
                receipts.append(data)
    return sorted(receipts, key=lambda r: r['seq'])


def findings_of(receipt, work):
    """The findings list that counts for a receipt, or None if its report satisfies nothing."""
    if receipt.get('report_source') != 'session':
        return receipt.get('findings')
    saved = work.get('reports', {}).get(receipt['receipt_id'])
    if not saved:
        return None
    path = safe_path(saved['path'])
    if not path.is_file() or sha256(read_bytes(path)) != saved['sha256']:
        return None
    return parse_findings(read_bytes(path).decode('utf-8', 'replace'))


def parse_findings(text):
    """The last fenced `dh-findings` block as a validated list, or None."""
    blocks = re.findall(r'^```[ \t]*dh-findings[ \t]*\n(.*?)^```[ \t]*$', text or '', re.M | re.S)
    if not blocks:
        return None
    try:
        data = json.loads(blocks[-1])
    except (ValueError, RecursionError):
        return None
    if not isinstance(data, list):
        return None
    result, seen = [], set()
    for item in data:
        if not isinstance(item, dict):
            return None
        ident, verdict, title = item.get('id'), item.get('verdict'), item.get('title')
        if not (isinstance(ident, str) and ident.strip() and verdict in VERDICTS
                and isinstance(title, str) and title.strip()) or ident in seen:
            return None
        seen.add(ident)
        result.append({'id': ident, 'verdict': verdict, 'title': title})
    return result


def model_family(name):
    """haiku, sonnet, opus or fable from a model name or id; None if not exactly one."""
    if not isinstance(name, str):
        return None
    found = set(re.findall(r'(?<![a-z])(haiku|sonnet|opus|fable)(?![a-z])', name.lower()))
    return found.pop() if len(found) == 1 else None


def required_model(kind, config):
    """The model family a receipt of `kind` needs, or None if the requirement is not recognised."""
    table = config.get('required_models')
    value = table.get(kind) if isinstance(table, dict) else None
    if value is None:
        value = REQUIRED_MODELS.get(kind)
    if value != 'strategic':
        return model_family(value)
    # Specification section 9: Opus stands in when the strategic model is unavailable, so
    # Opus is the floor. A choice that cannot be read satisfies nothing.
    return 'opus' if strategic_choice()[0] else None


def strategic_choice():
    """(readable, family chosen for the design review). Opus when nothing was chosen."""
    fields = kickoff_fields()
    if fields is None or fields['strategic_model'][0] in ('missing', 'none'):
        return True, 'opus'
    state, value = fields['strategic_model']
    if state != 'ok':
        return False, None
    return True, max(model_family(value), 'opus', key=MODEL_RANK.get)


def substitution(receipt):
    """(chosen, used) if a design review ran on a model below the chosen strategic one."""
    if receipt.get('kind') != 'design':
        return None
    readable, chosen = strategic_choice()
    names = receipt.get('models') or [receipt.get('model')]
    families = [model_family(n) for n in names]
    if not readable or None in families:
        return None
    used = min(families, key=MODEL_RANK.get)
    if MODEL_RANK['opus'] <= MODEL_RANK[used] < MODEL_RANK[chosen]:
        return chosen, used
    return None


SUBSTITUTION_PLAIN = ('The design was reviewed by the standard strong AI model, not by the stronger one '
                      'chosen for this project, which was not used.')


def model_problem(receipt, config):
    """Why the receipt's recorded model does not satisfy its kind, or None."""
    kind = receipt.get('kind')
    if kind not in KIND_AGENTS:
        return None  # an unexpected receipt satisfies nothing anyway
    need = required_model(kind, config)
    if need is None:
        return 'the required model for a %s receipt is not recognised (dh-config.json, OWNER-KICKOFF.md)' % kind
    names = receipt.get('models') or [receipt.get('model')]
    families = [model_family(n) for n in names]
    if None in families:
        return '%s: recorded model UNKNOWN; a %s receipt requires %s or stronger' % (receipt['receipt_id'], kind, need)
    if min(MODEL_RANK[f] for f in families) < MODEL_RANK[need]:
        return '%s: recorded model %s is lighter than %s, required for a %s receipt' % (
            receipt['receipt_id'], ', '.join(names), need, kind)
    return None


def unchanged_during_review(receipt):
    return (receipt.get('launch_fingerprint') == receipt.get('fingerprint')
            and receipt.get('launch_design_digest') == receipt.get('design_digest'))


def fixed_fails(receipts, work, before=None):
    """FAIL findings decided `fix`, in receipts older than `before`."""
    found = []
    for receipt in receipts:
        if before is not None and receipt['seq'] >= before:
            continue
        for item in findings_of(receipt, work) or []:
            record = work.get('decisions', {}).get(receipt['receipt_id'] + ':' + item['id'])
            if item['verdict'] == 'FAIL' and record and record['decision'] == 'fix':
                found.append(receipt['receipt_id'] + ':' + item['id'])
    return found


def files_between(base, via):
    old, new = base.get('files'), via.get('files')
    if old is None or new is None:
        return None
    if base.get('stale_upgrade') or via.get('stale_upgrade'):
        # The upgrade took the profile out of the older list. The other list can still hold
        # a profile file the owner changed, so neither is compared on the profile. What was
        # taken out is read from the receipt: the session can rewrite the manifest.
        out = set(base.get('left_out') or []) | set(via.get('left_out') or [])
        old, new = [{rel: value for rel, value in files.items() if not is_excluded(rel) and rel not in out}
                    for files in (old, new)]
    return sum(old.get(p) != new.get(p) for p in set(old) | set(new))


def shows_change(failed, recheck):
    """False if the file lists show, or cannot rule out, that the recheck saw the content
    that failed. Without lists the fingerprints decide, unless an upgrade came between."""
    between = files_between(failed, recheck)
    return between != 0 and not (between is None and failed.get('stale_upgrade'))


def extensions(kind, base, rechecks, receipts, work):
    """The rechecks that extend `base`. Each one must follow a FAIL decided `fix` that was
    raised on content the review already covered: in the base, in an earlier extension, or
    by another expected review of the same files. A FAIL from other content does not count."""
    key = 'design_digest' if kind == 'design' else 'fingerprint'
    fixed = set(fixed_fails(receipts, work))
    covered, result = {base.get(key)}, []
    for recheck in [r for r in rechecks if r['seq'] > base['seq']]:
        for source in receipts:
            if source['seq'] >= recheck['seq'] or source['kind'] == 'unspecified' or source.get(key) not in covered:
                continue
            if kind == 'design' and source['kind'] not in ('design', 'recheck'):
                continue
            if kind != 'design' and source['kind'] == 'design':
                continue
            if any(source['receipt_id'] + ':' + f['id'] in fixed for f in findings_of(source, work) or []):
                covered.add(recheck.get(key))
                result.append(recheck)
                break
    return result


def current_receipt(kind, receipts, work, current, config):
    """(base, via) for a valid receipt of `kind` that is current, else None."""
    valid = [r for r in receipts if findings_of(r, work) is not None and unchanged_during_review(r)
             and not model_problem(r, config)]
    rechecks = [r for r in valid if r['kind'] == 'recheck']
    for base in reversed([r for r in valid if r['kind'] == kind]):
        if kind == 'design':
            if base.get('change') != work.get('change'):
                continue
            if base.get('design_digest') == current['design']:
                return base, base
            later = [r for r in extensions(kind, base, rechecks, receipts, work)
                     if r.get('change') == work.get('change') and r.get('design_digest') == current['design']]
        else:
            if base.get('fingerprint') == current['fingerprint']:
                return base, base
            later = [r for r in extensions(kind, base, rechecks, receipts, work)
                     if r.get('fingerprint') == current['fingerprint']]
            if kind == 'security':  # a code recheck cannot vouch for changed risk files
                later = [r for r in later if r['agent_type'] == SECURITY
                         or r.get('risk_digest') == base.get('risk_digest')]
        if later:
            return base, later[-1]
    return None


def undecided(receipts, work, config):
    """Finding problems that block completion, as {gate: [text]}."""
    problems = {}
    decisions = work.get('decisions', {})
    for receipt in receipts:
        findings = findings_of(receipt, work)
        if findings is None:
            continue
        gate = {SECURITY: 'security'}.get(receipt['agent_type'], 'review')
        if receipt['kind'] == 'design':
            gate = 'design'
        for item in findings:
            record = decisions.get(receipt['receipt_id'] + ':' + item['id'])
            label = '%s %s (%s)' % (receipt['receipt_id'], item['id'], item['verdict'])
            fail = item['verdict'] == 'FAIL'
            if record is None:
                if fail or receipt['kind'] != 'unspecified':
                    problems.setdefault(gate, []).append('undecided finding ' + label)
            elif fail and record['decision'] == 'defer':
                problems.setdefault(gate, []).append('deferred FAIL ' + label)
            elif fail and record['decision'] == 'fix':
                key = 'design_digest' if receipt['kind'] == 'design' else 'fingerprint'
                rechecked = [r for r in receipts if r['kind'] == 'recheck' and r['seq'] > receipt['seq']
                             and findings_of(r, work) is not None and unchanged_during_review(r)
                             and not model_problem(r, config) and r.get(key) != receipt.get(key)
                             and (key != 'fingerprint' or shows_change(receipt, r))]
                if not rechecked:
                    light = [model_problem(r, config) for r in receipts
                             if r['kind'] == 'recheck' and r['seq'] > receipt['seq']]
                    why = ''.join(' (a recheck does not count: %s)' % text for text in light[-1:] if text)
                    problems.setdefault(gate, []).append(
                        'FAIL marked fix without a recheck of changed content: ' + label + why)
    return problems


# ---------------------------------------------------------------- gate evaluation

def verification_gate(work, current, config):
    pin_state, command, _ = pinned()
    if pin_state == 'unreadable':
        return False, 'the pinned command in OWNER-KICKOFF.md cannot be read (see the kickoff fields)'
    records = work.get('verifications', [])
    if not records:
        return False, 'no verification recorded; run `dh verify`'
    last = records[-1]
    if last.get('stale_upgrade'):
        return False, 'verification is stale: ' + last['stale_upgrade']
    if last.get('retired'):
        return False, 'the pinned command changed in the kickoff; earlier verification records no longer count'
    if pin_state == 'ok':
        if not last.get('pinned') or last['command'] != scrub(command):
            return False, 'latest verification is unpinned: it did not run the command pinned in the ' \
                          'kickoff; run the pinned verify call alone'
    elif last.get('pinned'):
        return False, 'the latest verification ran a command the kickoff no longer pins'
    elif last['command'] != work.get('verify_cmd'):
        return False, 'latest verification ran another command than the declared one'
    if last['exit_code'] != 0:
        return False, 'latest verification failed (exit %s)' % last['exit_code']
    if last.get('failures'):
        return False, 'latest verification output reports failed tests, whatever the exit code: ' + last['failures']
    tests = last['tests']
    if tests == 0:
        return False, 'latest verification ran zero tests'
    if tests is None and not last.get('no_count_reason'):
        return False, 'no test count and no recorded reason (--no-count-reason)'
    if last['fingerprint_before'] != last['fingerprint_after']:
        return False, 'the files changed while the verification ran'
    if last.get('profile_changed'):
        return False, 'the files changed while the verification ran: an installed DevHarness file among them'
    if last['fingerprint_after'] != current['fingerprint']:
        return False, 'verification is stale: files changed since it ran'
    path = safe_path(last['output'])
    if not path.is_file() or sha256(read_bytes(path)) != last['output_sha256']:
        return False, 'the stored verification output is missing or was altered'
    count = '%d tests' % tests if tests is not None else 'no test count: ' + last['no_count_reason']
    return True, '%s, `%s`%s' % (count, last['command'], ' (pinned)' if last.get('pinned') else '')


def record_passed(record, work):
    counted = record['tests'] is not None or record.get('no_count_reason') or work.get('no_count_reason')
    return bool(record['exit_code'] == 0 and not record.get('failures') and record['tests'] != 0 and counted
                and not record.get('profile_changed')
                and record['fingerprint_before'] == record['fingerprint_after'])


def why_no_baseline(work):
    """Why no baseline can be taken any more, without claiming more than is recorded."""
    if 'pristine' not in work:
        return ('this work was started by an older version that kept no record of the files at its start; run '
                'bootstrap.py --upgrade from the new release, which compares them with the start snapshot')
    if work['pristine'] is None:
        return work.get('no_baseline_why') or ('product files had already changed when this work started, so no '
                                               'baseline could precede the first change')
    return 'product files have changed since the work started'


def baseline_gate(work, hashes):
    """A passing run of the pinned command, taken before the first product change."""
    pin_state, command, _ = pinned()
    if pin_state != 'ok':
        return False, 'no readable pinned command, so no baseline can be compared'
    clean = [b for b in work.get('baselines', []) if b['clean']]
    untouched = work.get('pristine') is not None and product_digest(hashes) == work['pristine']
    if not clean:
        if untouched:
            return False, 'no baseline yet: run the pinned verify call alone before the first change'
        if work.get('pristine') is not None:
            return False, 'no baseline was recorded before product files changed'
        return False, 'no baseline was recorded and none can be: ' + why_no_baseline(work)
    last = clean[-1]
    if last['exit_code'] == 0 and last['tests'] is None and not record_passed(last, work):
        return False, 'the baseline has no test count and no recorded reason (dh reclassify --no-count-reason)'
    if not record_passed(last, work):
        return False, 'the baseline FAILED (exit %s, %s tests, output %s): building must not start' % (
            last['exit_code'], last['tests'], last['output'])
    if untouched and last['command'] != scrub(command):
        return False, 'the pinned command changed before building started: take a new baseline'
    path = safe_path(last['output'])
    if not path.is_file() or sha256(read_bytes(path)) != last['output_sha256']:
        return False, 'the stored baseline output is missing or was altered'
    return True, 'passed before the first change (exit 0, %s tests), `%s`' % (
        'no count of' if last['tests'] is None else last['tests'], last['command'])


def baseline_failed(work):
    clean = [b for b in work.get('baselines', []) if b['clean']]
    return bool(clean) and not record_passed(clean[-1], work)


def scope_gate(work, changes, config):
    problems = []
    declared = declared_removals(work)
    present = None
    name = work.get('change')
    for status, path, _ in changes:
        if status != 'D' or path.startswith(('.devharness/', '.claude/worktrees/', 'evidence/%s/' % work['id'])) \
                or path == '.claude/compaction.log' or is_cache(path) or is_declared(path, declared):
            continue
        prefix = 'openspec/changes/%s/' % name
        if name and path.startswith(prefix):  # moved to the dated archive
            if present is None:
                present = {p for s, p, _ in changes if s == 'A'}
            moved = re.compile(r'^openspec/changes/archive/\d{4}-\d\d-\d\d-%s/%s$'
                               % (re.escape(name), re.escape(path[len(prefix):])))
            if any(moved.match(p) for p in present):
                continue
        problems.append('undeclared deletion: ' + path)
    if work['path'] == 'small':
        limits = config['small_limits']
        counted = [c for c in changes if not is_excluded(c[1]) and not is_cache(c[1])]
        total = sum(c[2] or 0 for c in counted)
        if len(counted) > limits['max_files']:
            problems.append('small path: %d changed files, limit %d' % (len(counted), limits['max_files']))
        if any(c[2] is None for c in counted):
            problems.append('small path: a binary change has no line count')
        if total > limits['max_lines']:
            problems.append('small path: %d changed lines, limit %d' % (total, limits['max_lines']))
        for path in risk_paths([c[1] for c in counted], config):
            problems.append('small path: risk path touched: ' + path)
    if problems:
        return False, '; '.join(problems[:6]) + ('; +%d more' % (len(problems) - 6) if len(problems) > 6 else '')
    detail = 'deletions declared' + (', small limits hold' if work['path'] == 'small' else '')
    ignore = [p for _, p, _ in changes if p.split('/')[-1] in ('.gitignore', '.gitattributes')]
    if ignore:
        detail += ', ignore rules changed: ' + ', '.join(ignore[:3])
    return True, detail


def acceptance_gate(work, current, config):
    folder = change_dir(work.get('change'))
    if not folder:
        return False, 'no change folder under openspec/changes/ (declare it with --change)'
    ids = acceptance_ids(folder)
    if not ids:
        return False, 'the change specifications hold no AC-n id'
    problems = []
    accepts = work.get('accepts', {})
    for ident in ids:
        record = accepts.get(ident)
        if not record:
            problems.append(ident + ' has no accept record')
            continue
        path = safe_path(record['evidence'])
        if not path.is_file() or path.stat().st_size == 0:
            problems.append(ident + ': evidence file is missing or empty')
        elif sha256(read_bytes(path)) != record['sha256']:
            problems.append(ident + ': evidence changed after `dh accept`')
        elif record['fingerprint'] != current['fingerprint']:
            problems.append(ident + ': evidence is stale (%s)' % record.get('stale_upgrade', 'files changed since'))
    for ident in sorted(set(accepts) - set(ids)):
        problems.append('unmatched accept record: %s is not in the specifications' % ident)
    tasks = read_text(folder + '/tasks.md')
    total, open_tasks = unchecked_tasks(tasks or '')
    if not total:
        problems.append('tasks.md is missing or has no task')
    elif open_tasks:
        problems.append('%d unchecked task(s) in tasks.md' % len(open_tasks))
    if problems:
        return False, '; '.join(problems[:6])
    methods = []
    for ident in ids:
        record = accepts[ident]
        methods.append('%s by %s `%s`' % (ident, 'command' if record.get('method') == 'dh-run' else 'file',
                                          (record.get('command') or record['evidence'])[:60]))
    shown = ', '.join(methods[:6]) + (', +%d more' % (len(methods) - 6) if len(methods) > 6 else '')
    return True, '%d criteria (%s), %d tasks done' % (len(ids), shown, total)


def receipt_gate(kind, receipts, work, current, config):
    found = current_receipt(kind, receipts, work, current, config)
    if not found:
        have = [r for r in receipts if r['kind'] == kind]
        if not have:
            return False, 'no %s receipt (run `dh expect %s`, then launch the reviewer)' % (kind, kind)
        if all(findings_of(r, work) is None for r in have):
            return False, 'the %s report has no valid dh-findings block' % kind
        light = [model_problem(r, config) for r in receipts
                 if r['kind'] in (kind, 'recheck') and findings_of(r, work) is not None]
        light = [text for text in light if text]
        if light:
            return False, 'the %s review does not count: %s' % (kind, light[-1])
        marked = [r['stale_upgrade'] for r in have if r.get('stale_upgrade') and kind != 'design']
        return False, 'the %s receipt is not current for these files%s' % (
            kind, ': ' + marked[-1] if marked else '')
    base, via = found
    detail = base['receipt_id']
    if via is not base:
        changed = files_between(base, via)
        detail += ' + %s (recheck of FAIL fixes; %s file(s) changed since the review)' % (
            via['receipt_id'], 'UNKNOWN' if changed is None else changed)
    detail += ', model %s' % (via.get('model') or 'UNKNOWN')
    for record in {base['receipt_id']: base, via['receipt_id']: via}.values():
        if record.get('report_source') == 'session':
            checked = work.get('reports', {}).get(record['receipt_id'], {}).get('matches_transcript')
            detail += ', report_source: session (%s)' % (
                'findings match the reviewer transcript' if checked else 'findings NOT seen by the hook or transcript')
    return True, detail


def design_gate(work, receipts, current, config):
    folder = change_dir(work.get('change'))
    if not folder:
        return False, 'no change folder declared'
    for filename, key in (('design.md', 'design_sections'), ('threat-model.md', 'threat_sections')):
        text = read_text(folder + '/' + filename)
        if text is None:
            return False, filename + ' is missing'
        bad = missing_sections(text, config[key])
        if bad:
            return False, '%s: empty or missing section(s): %s' % (filename, ', '.join(bad))
    return receipt_gate('design', receipts, work, current, config)


def dependency_table(work):
    text = without_comments(read_text('evidence/%s/dependencies.md' % work['id']) or '')
    rows = []
    header = None
    for line in text.splitlines():
        if not line.strip().startswith('|'):
            header = None
            continue
        cells = [c.strip().strip('`') for c in line.strip().strip('|').split('|')]
        if header is None:
            lowered = [c.lower() for c in cells]
            header = lowered if lowered[:1] == ['name'] else False
        elif header and not all(re.fullmatch(r'[:\s-]*', c) for c in cells):
            rows.append(cells)
    return rows


def dependency_problems(work):
    rows = dependency_table(work)
    where = 'evidence/%s/dependencies.md' % work['id']
    if not rows:
        return 'dependency table missing: %s (name, pinned version, source, license, reason)' % where
    for row in rows:
        if len(row) < 5 or any(c.lower() in ('', 'tbd', 'todo', '?', '...') or c.startswith('<') for c in row[:5]):
            return 'dependency table has an incomplete row: ' + (row[0] if row else '?')
        if row[1].lower() in ('latest', '*', 'any') or row[1][0] in '^~>':
            return 'dependency version is not pinned: ' + row[0]
    named = {row[0].lower() for row in rows}
    missing = [d for d in work.get('dependencies', []) if d.lower() not in named]
    if missing:
        return 'dependency table has no row for: ' + ', '.join(missing)
    return None


def guarded(function, *args):
    """A gate that cannot be evaluated is unmet; the others, and an owner override, still work."""
    try:
        return function(*args)
    except Exception as exc:
        return False, 'gate could not be evaluated: %s: %s' % (type(exc).__name__, str(exc)[:200])


def review_gates(gate, work, receipts, current, config, touched):
    risk = set(work.get('risk', []))
    if gate == 'review':
        if 'review' not in PATH_GATES[work['path']] and not (work['path'] == 'small' and risk):
            return True, 'findings only'
        return receipt_gate('code', receipts, work, current, config)
    if gate == 'design':
        if 'design' not in PATH_GATES[work['path']]:
            return True, 'findings only'
        return design_gate(work, receipts, current, config)
    if not ('security' in PATH_GATES[work['path']] or risk & {'security', 'dependency'} or touched or touched is None):
        return True, 'findings only'
    ok, detail = receipt_gate('security', receipts, work, current, config)
    if ok and 'dependency' in risk:
        problem = dependency_problems(work)
        if problem:
            return False, problem
    if ok and touched:
        detail += ', %d risk path(s)' % len(touched)
    return ok, detail


def evaluate(work):
    """{gate: {'required', 'ok', 'detail', 'overridden'}} for the work item, computed now."""
    config = load_config()
    hashes = file_hashes()
    current = {'fingerprint': digest_of(hashes), 'design': None}
    try:
        current['design'] = design_digest(work.get('change'))
    except DhError:
        pass  # the design gate stays unmet
    changes = work_changes(work)
    receipts = load_receipts(work)
    findings = undecided(receipts, work, config)
    risk = set(work.get('risk', []))
    # None: unknown what was touched, so the security gate is required.
    touched = None if changes is None else risk_paths(
        [p for _, p, _ in changes if not is_excluded(p) and not is_cache(p)], config)

    required = set(PATH_GATES[work['path']])
    if work['path'] in BASELINE_PATHS and pinned()[0] == 'ok':
        required.add('baseline')
    if work['path'] == 'small' and risk:
        required.add('review')
    if risk & {'security', 'dependency'} or touched or touched is None:
        required.add('security')
    required.update(findings)  # a FAIL nobody decided blocks on every path

    result = {}
    for gate in GATES:
        if gate not in required:
            continue
        if gate == 'baseline':
            ok, detail = guarded(baseline_gate, work, hashes)
        elif gate == 'verification':
            ok, detail = guarded(verification_gate, work, current, config)
        elif gate == 'scope':
            if changes is None:
                ok, detail = False, 'the start snapshot of this work is not in this repository; deletions are unknown'
            else:
                ok, detail = guarded(scope_gate, work, changes, config)
        elif gate == 'acceptance':
            ok, detail = guarded(acceptance_gate, work, current, config)
        else:
            ok, detail = guarded(review_gates, gate, work, receipts, current, config, touched)
        if findings.get(gate):
            ok, detail = False, '; '.join(findings[gate][:4])
        override = work.get('overrides', {}).get(gate)
        result[gate] = {'ok': ok, 'detail': detail, 'overridden': override['reason'] if override else None}
    # An override of a gate that is not required is still shown.
    for gate, override in work.get('overrides', {}).items():
        result.setdefault(gate, {'ok': True, 'detail': 'not required', 'overridden': override['reason']})
    return result, current


def missing_gates(result):
    return [g for g in GATES if g in result and not result[g]['ok'] and not result[g]['overridden']]


def override_text(work, state):
    parts = ['OVERRIDDEN %s (%s)' % (g, o['reason']) for g, o in sorted(work.get('overrides', {}).items())]
    earlier = sum(len(h.get('overrides', {})) for h in state.get('history', []))
    if earlier:
        parts.append('%d override(s) on earlier work (see state.json)' % earlier)
    return '; '.join(parts)


# ---------------------------------------------------------------- owner-facing lines
# What the owner reads is plain language and states the practical consequence. No text
# typed by the agent or the owner goes into it, so it cannot carry a path, a command or
# an identifier. The technical detail is in `dh status` and under evidence/.

STATEMENTS = {
    'reviewed': 'Verified and independently reviewed (by a separate AI reviewer, not by a person). '
                'This lowers the risk of defects but does not prove there are none.',
    'tests': 'Works in automated tests. No qualifying separate review stands behind this, so problems '
             'the tests do not check may remain.',
    'unshown': 'Not shown to work in automated tests. Do not rely on it until it has been tested.',
}
MISSING_PLAIN = {
    'baseline': 'a successful test run recorded before building started',
    'verification': 'a passing automated test run of the current version',
    'scope': 'a check that nothing was removed or changed beyond what was declared',
    'acceptance': 'proof that every agreed success criterion is met',
    'review': 'an independent review of the current version',
    'design': 'a review of the design',
    'security': 'a security review of the current version',
}
SKIPPED_PLAIN = {
    'baseline': 'the test run before building started',
    'verification': 'the automated test run', 'scope': 'the check on removed or extra changes',
    'acceptance': 'the proof of the success criteria', 'review': 'the independent review',
    'design': 'the design review', 'security': 'the security review',
}
RISK_PLAIN = {
    'security': 'the work touches security-sensitive parts',
    'dependency': 'the work adds a component made by someone else',
    'irreversible': 'the work includes an action that cannot be undone',
    'owner': 'the work includes something marked as risky for this project',
}
EVENT_PLAIN = (
    (r'^verify command declared after start', 'The test to run was chosen after the work began.'),
    (r'^verify command (changed|differs)', 'The way the work is tested differs from what was first declared; '
                                           'ask why before relying on the test result.'),
    (r'^report of .* saved by the session', 'A review report was passed on by the assistant instead of being '
                                            'captured automatically.'),
    (r'^reclassified', 'The level of checking was changed while the work was under way.'),
    (r'^replaces unfinished work', 'This work took over from earlier unfinished work.'),
)
SITUATIONS = {
    'blocked': 'The work is NOT complete. The assistant has been asked to finish it or to say why it is stopping.',
    'stopped': 'The work is NOT complete and the assistant has stopped. Do not treat it as done; ask it to continue.',
    'review': 'A review is in progress. The work is NOT complete; wait for the result before relying on it.',
    'waiting': 'The work is paused and NOT complete. Do not use it as finished; ask the assistant what it is '
               'waiting for if its last message does not say.',
    'owner': 'The work is paused and NOT complete, and it needs your decision: the limit on repeat reviews was '
             'reached. Nothing more happens until you decide whether to accept the missing checks.',
}


REJECTED_FAIL = 'The assistant set aside a serious reviewer concern without fixing it; ask why.'


def event_notes(work):
    # From the decisions, which follow the work when it is replaced; events do not.
    found = [REJECTED_FAIL] if any(d['verdict'] == 'FAIL' and d['decision'] == 'reject'
                                   for d in work.get('decisions', {}).values()) else []
    for pattern, text in EVENT_PLAIN:
        if any(re.search(pattern, event) for event in work.get('events', [])) and text not in found:
            found.append(text)
    return found


def model_notes(work, receipts, current, config, missing):
    """Plain reason when a review does not count because of the model that did it, and
    any accepted substitution for the strategic model."""
    notes = []
    design = [r for r in receipts if r.get('kind') == 'design' and findings_of(r, work) is not None
              and unchanged_during_review(r) and not model_problem(r, config)]
    if design and substitution(design[-1]):
        notes.append(SUBSTITUTION_PLAIN)
    for receipt in receipts:
        kind = receipt.get('kind')
        if findings_of(receipt, work) is None or not model_problem(receipt, config):
            continue
        if kind == 'recheck':
            if not set(missing) & {'review', 'design', 'security'}:
                continue
        elif current_receipt(kind, receipts, work, current, config):
            continue  # another review of this kind counts
        names = receipt.get('models') or [receipt.get('model')]
        if None in [model_family(n) for n in names]:
            text = 'A review does not count: the AI model that did it could not be identified.'
        else:
            text = 'A review does not count: it was done by a weaker AI model than this project requires.'
        if text not in notes:
            notes.append(text)
    return notes


def unfixed_security(receipts, work, config):
    """True if a security reviewer's finding was not shown to be fixed."""
    for receipt in receipts:
        if receipt['agent_type'] != SECURITY:
            continue
        for item in findings_of(receipt, work) or []:
            record = work.get('decisions', {}).get(receipt['receipt_id'] + ':' + item['id'])
            if not record or record['decision'] != 'fix':
                return True
            if not any(r['agent_type'] == SECURITY and r['seq'] > receipt['seq'] and r['kind'] != 'unspecified'
                       and findings_of(r, work) is not None and unchanged_during_review(r)
                       and not model_problem(r, config) and r.get('fingerprint') != receipt.get('fingerprint')
                       for r in receipts):
                return True
    return False


SET_ASIDE = 'a serious review finding was set aside'


def serious_set_aside(receipts, work):
    """A FAIL from a code or security review that was rejected instead of fixed."""
    kinds = {r['receipt_id']: r.get('kind') for r in receipts}
    return any(d['verdict'] == 'FAIL' and d['decision'] == 'reject'
               and kinds.get(key.rsplit(':', 1)[0]) != 'design'
               for key, d in work.get('decisions', {}).items())


def limits_sentence(limits):
    return 'Some checks cannot run on this computer: %s.' % limits


def earlier_overrides(state):
    return sum(len(h.get('overrides', {})) for h in state.get('history', []))


def earlier_text(state):
    if not earlier_overrides(state):
        return None
    return ('Required checks were skipped on earlier work, so that part needs expert review before real use.')


def completion_facts(work, gates, current):
    """What the completed work may claim, computed once at completion."""
    config = load_config()
    receipts = load_receipts(work)

    def passed(gate):
        return gate in gates and gates[gate]['ok'] and not gates[gate]['overridden']

    last = (work.get('verifications') or [{}])[-1]
    tested = passed('verification') and isinstance(last.get('tests'), int) and last['tests'] >= 1
    reviewed = False
    if ('review' in PATH_GATES[work['path']] or work.get('risk')) and passed('review'):
        found = current_receipt('code', receipts, work, current, config)
        # A report the session passed on, and nothing could compare, is not an independent result.
        reviewed = bool(found) and all(
            r.get('report_source') != 'session'
            or work.get('reports', {}).get(r['receipt_id'], {}).get('matches_transcript') for r in found)
    expert = [RISK_PLAIN[r] for r in RISKS if r in work.get('risk', [])]
    skipped = [SKIPPED_PLAIN[g] for g in GATES if g in work.get('overrides', {})]
    if skipped:
        expert.append('a required check was skipped (%s)' % ', '.join(skipped))
    if unfixed_security(receipts, work, config):
        expert.append('a security concern raised in review was not shown to be fixed')
    if serious_set_aside(receipts, work):
        expert.append(SET_ASIDE)
    # The limit in force for the run that counts, or declared now: either is disclosed.
    now_limits = pinned()[2]
    limits = last.get('limits') or (plain_limits(now_limits) if now_limits else None)
    return {'statement': 'reviewed' if tested and reviewed else 'tests' if tested else 'unshown',
            'expert': expert, 'notes': model_notes(work, receipts, current, config, []), 'limits': limits}


def completion_line(work, state):
    facts = work['completed'].get('facts') or {'statement': 'unshown', 'expert': [], 'notes': []}
    parts = ['DevHarness: the work is COMPLETE.', STATEMENTS[facts['statement']]]
    if facts.get('limits'):
        parts.append(limits_sentence(facts['limits']))
    if facts['expert']:
        parts.append('Needs expert review before real use: %s.' % '; '.join(facts['expert']))
    parts += facts['notes'] + event_notes(work)
    parts.append(earlier_text(state))
    return ' '.join(filter(None, parts))


def open_line(work, state, situation, reopened=False):
    parts = ['DevHarness: ' + SITUATIONS[situation]]
    if reopened:
        parts.append('It had been finished, but files changed afterwards, so it must be checked again.')
    try:
        result, current = evaluate(work)
        missing = missing_gates(result)
        if missing:
            parts.append('Still missing: %s.' % '; '.join(MISSING_PLAIN[g] for g in missing))
        else:
            parts.append('Every check is met, but the work has not been formally closed.')
        if 'baseline' in missing and baseline_failed(work):
            parts.append('The automated tests already did not pass before any change was made, so building '
                         'should not start until that is settled.')
        parts += model_notes(work, load_receipts(work), current, load_config(), missing)
    except Exception:
        parts.append('What is still missing could not be worked out.')
    skipped = [SKIPPED_PLAIN[g] for g in GATES if g in work.get('overrides', {})]
    if skipped:
        parts.append('Required checks were SKIPPED: %s. Needs expert review before real use.' % ', '.join(skipped))
    parts += event_notes(work)
    parts.append(earlier_text(state))
    return ' '.join(filter(None, parts))


def completion_record(work, line):
    """The technical detail behind the owner line, saved with the evidence."""
    rows = ['# Completion record, %s' % work['id'], '', 'Owner line: ' + line, '',
            'Path: %s. Risk: %s. Reason: %s' % (work['path'], ', '.join(work['risk']) or 'none', work['reason']), '']
    rows += ['- %s %s: %s' % (g, 'OVERRIDDEN (%s)' % r['overridden'] if r['overridden'] else 'PASS', r['detail'])
             for g, r in work['completed']['gates'].items()]
    rows += ['- event: ' + e for e in work.get('events', [])]
    return ('\n'.join(rows) + '\n').encode('utf-8', 'replace')


# ---------------------------------------------------------------- CLI commands

def active_work(state, allow_complete=False):
    work = state.get('work')
    if not work or (work['status'] == 'complete' and not allow_complete):
        raise DhError('no open work; run `dh start`')
    return work


def set_baseline(state, session_id=None):
    state['baseline'] = {'fingerprint': fingerprint(), 'tree': snapshot_tree('refs/devharness/baseline'),
                         'session_id': short_id(session_id), 'at': now()}


def install_baseline():
    """For bootstrap only: record the starting fingerprint of a new installation, so that
    a first stop without a session-start hook still sees changes. Not a CLI command."""
    with locked():
        state = load_state()
        if state.get('baseline') or state.get('work'):
            return False
        set_baseline(state)
        save_state(state)
        return True


def retire(state, status=None):
    work = state.get('work')
    if work:
        keep = {k: work.get(k) for k in ('id', 'path', 'reason', 'risk', 'status', 'overrides',
                                          'decisions', 'events', 'completed', 'started_at')}
        if status:
            keep['status'] = status
        state['history'] = (state.get('history', []) + [keep])[-50:]
        git('update-ref', '-d', 'refs/devharness/start/' + work['id'], check=False)
        state['work'] = None


def cmd_start(args):
    if not args.reason.strip():
        raise DhError('a reason is required')
    with locked():
        state = load_state()
        old = state.get('work')
        resume_waiting(old)
        carried = None
        if old and old['status'] != 'complete':
            if not (args.replace and old['status'] == 'waiting'):
                raise DhError('work %s is %s; complete it, or `dh wait` and then use --replace "<reason>"'
                              % (old['id'], old['status']))
            if waits_for_owner(old) and not owner_released(old):
                raise DhError('work %s is waiting_owner; it can be replaced only after the owner decides '
                              '(`dh override`, on the owner\'s request)' % old['id'])
            carried = old
        require_repository()
        base = state.get('baseline')
        work_id = 'w%s-%s' % (datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d%H%M%S'),
                              secrets.token_hex(2))
        if carried:  # nothing escapes gates by abandoning work
            start_tree = carried['start_tree']
            git('update-ref', 'refs/devharness/start/' + work_id, start_tree)
        elif base and has_tree(base['tree']):  # edits made since the baseline count toward this work
            start_tree = base['tree']
            git('update-ref', 'refs/devharness/start/' + work_id, start_tree)
        else:
            start_tree = snapshot_tree('refs/devharness/start/' + work_id)
            if not base and head_exists():
                earlier = git_changes()
                if earlier:
                    start_tree = tree_without(start_tree, earlier)
                    git('update-ref', 'refs/devharness/start/' + work_id, start_tree)
        hashes = file_hashes()
        if carried:
            pristine, baselines = carried.get('pristine'), list(carried.get('baselines', []))
        else:  # None: product files already changed, so no baseline can precede the first change
            dirty = product_changed(changes_since(start_tree))
            pristine, baselines = None if dirty else product_digest(hashes), []
        pin_state, pin, _ = pinned()
        kickoff_cmd = scrub(pin) if pin_state == 'ok' else None
        work = {
            'id': work_id, 'status': 'open', 'path': args.path, 'reason': args.reason,
            'risk': sorted(set(args.risk or []) | set((carried or {}).get('risk', []))),
            'removes': sorted(set(args.removes or []) | set((carried or {}).get('removes', []))),
            'dependencies': sorted(set(args.dependency or []) | set((carried or {}).get('dependencies', []))),
            'change': args.change, 'verify_cmd': kickoff_cmd or scrub(args.verify_cmd), 'start_tree': start_tree,
            'pin': kickoff_cmd, 'pristine': pristine, 'baselines': baselines,
            'started_at': now(), 'verifications': [], 'accepts': {}, 'expects': {}, 'reports': {},
            'decisions': {}, 'overrides': {}, 'events': [],
        }
        if carried:  # findings, decisions and the recheck count follow the changes
            if 'pristine' not in carried:
                del work['pristine']  # never recorded is not the same as already changed
            if carried.get('no_baseline_why'):
                work['no_baseline_why'] = carried['no_baseline_why']
            work['previous'] = carried.get('previous', []) + [carried['id']]
            work['decisions'] = dict(carried.get('decisions', {}))
            work['reports'] = dict(carried.get('reports', {}))
        if kickoff_cmd and args.verify_cmd and scrub(args.verify_cmd) != kickoff_cmd:
            work['events'].append('verify command differs from OWNER-KICKOFF.md (the pinned one is used)')
        if carried:
            work['events'].append('replaces unfinished work %s (%s)' % (carried['id'], args.replace))
            retire(state, 'abandoned')
        elif old:
            retire(state)
        state['work'] = work
        save_state(state)
        log_line('start %s path=%s risk=%s: %s' % (work_id, args.path, ','.join(work['risk']) or 'none', args.reason))
        for event in work['events']:
            log_line('%s: %s' % (work_id, event))
    print('Started %s (%s). Evidence folder: evidence/%s/' % (work_id, args.path, work_id))
    print('Verify command: %s' % (work['verify_cmd'] or 'NOT DECLARED (pass --command to `dh verify`)'))
    print('Gates for this work: %s' % ', '.join(g for g in GATES if g in evaluate(work)[0]))
    for line in verify_instructions(work):
        print(line)
    if kickoff_problems():
        print('\n'.join(kickoff_report(kickoff_fields())))
    return 0


def verify_instructions(work):
    """How the agent runs verification for this work."""
    state, _, _ = pinned()
    if state == 'unreadable':
        return ['Pinned command: NOT READABLE in OWNER-KICKOFF.md; verification cannot count until it is.']
    if state != 'ok':
        return ['No pinned command: run `dh verify --declared` (or --command); it stays inside the sandbox.']
    call = pinned_verify_call(ROOT)
    lines = ['Pinned verify. Run exactly this, alone in its own call: no chaining, redirect or cd.',
             '  ' + (call or '(this project path cannot be excluded from the sandbox)')]
    if work and work.get('path') in BASELINE_PATHS and work.get('status') != 'complete' \
            and not any(b['clean'] for b in work.get('baselines', [])):
        lines.append('Before the first change, that same call records the baseline.')
    return lines


def cmd_status(args):
    state = load_state()
    if (state.get('work') or {}).get('status') == 'waiting':
        try:
            with locked():
                state = load_state()
                if resume_waiting(state.get('work')):
                    save_state(state)
        except (DhError, OSError):
            pass  # the status is still shown
    print(status_text(state, detail=True))
    return 0


def status_text(state, detail=False):
    work = state.get('work')
    if not work:
        base = state.get('baseline')
        changed = base and fingerprint() != base['fingerprint']
        text = 'DevHarness: no open work%s.' % (', but files changed since the baseline' if changed else '')
        if changed and base.get('stale_upgrade'):
            text += '\n  The baseline cannot be compared: ' + base['stale_upgrade']
        if detail:
            text += ''.join('\n  note %s: %s' % (n['at'], n['why']) for n in state.get('notes', [])[-5:])
            text += '\n' + '\n'.join(kickoff_report(kickoff_fields()) + verify_instructions(None))
            text += last_hook_error()
        return text
    lines = ['DevHarness: work %s, path %s, status %s, risk %s'
             % (work['id'], work['path'], work['status'], ','.join(work['risk']) or 'none'),
             'Reason: ' + work['reason']]
    if work.get('change'):
        lines.append('Change: ' + work['change'])
    if work['status'] == 'complete':
        same = fingerprint() == work['completed']['fingerprint']
        lines.append('Completed; files %s since completion.' % ('unchanged' if same else 'CHANGED'))
        if not same and work['completed'].get('stale_upgrade'):
            lines.append('  The completion record cannot be compared: ' + work['completed']['stale_upgrade'])
        for gate, record in work['completed']['gates'].items():
            lines.append('  %-12s %-10s %s' % (gate, 'OVERRIDDEN' if record['overridden'] else 'ok', record['detail']))
    else:
        if work['status'] == 'waiting':
            lines.append('Waiting: ' + work['waiting']['reason'])
        result, _ = evaluate(work)
        for gate in GATES:
            if gate in result:
                record = result[gate]
                word = 'OVERRIDDEN' if record['overridden'] else ('ok' if record['ok'] else 'MISSING')
                lines.append('  %-12s %-10s %s' % (gate, word, record['detail']))
    if detail:
        receipts = load_receipts(work)
        config = load_config()
        lines += kickoff_report(kickoff_fields()) + verify_instructions(work)
        for record in work.get('baselines', []):
            lines.append('  baseline %s exit %s tests %s %s%s' % (
                record['at'], record['exit_code'], record['tests'], record['output'],
                '' if record['clean'] else ' (taken after product files changed; does not count)'))
        for receipt in receipts:
            findings = findings_of(receipt, work)
            lines.append('  receipt %s kind=%s source=%s model=%s effort=%s findings=%s'
                         % (receipt['receipt_id'], receipt['kind'], receipt.get('report_source'),
                            receipt.get('model') or 'UNKNOWN', receipt.get('effort') or 'UNKNOWN',
                            'none valid' if findings is None else
                            ', '.join('%s:%s' % (f['id'], f['verdict']) for f in findings) or 'empty list'))
            if substitution(receipt):
                lines.append('    substitution: %s stood in for the strategic model %s' % substitution(receipt)[::-1])
            problem = model_problem(receipt, config)
            if problem:
                lines.append('    does not count: ' + problem)
            if receipt.get('stale_upgrade'):
                lines.append('    upgrade: ' + receipt['stale_upgrade'] + (
                    ' for file comparisons; a design review still counts while the design documents are unchanged'
                    if receipt.get('kind') == 'design' else ''))
            if findings is None and receipt.get('report_source') == 'session' \
                    and receipt['receipt_id'] not in work.get('reports', {}):
                lines.append('    report not exposed to the hook: run `dh save-report %s --file <path>`'
                             % receipt['receipt_id'])
        if work.get('expects'):
            lines.append('  announced, no receipt yet: ' + ', '.join(
                sorted(e['kind'] for e in work['expects'].values())))
        lines += ['  event: ' + e for e in work.get('events', [])]
        error = last_hook_error().strip('\n')
        if error:
            lines.append(error)
    extra = override_text(work, state)
    if extra:
        lines.append(extra)
    return '\n'.join(lines)


HOOK_ERRORS = '.devharness/hook-errors.log'


def record_hook_error(name, text):
    """Best effort: the technical detail of a hook error goes to a file, not to the owner line."""
    try:
        text = scrub(text)
        safe_path('.devharness').mkdir(exist_ok=True)
        flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
        fd = os.open(str(safe_path(HOOK_ERRORS)), flags, 0o644)
        try:
            info = os.fstat(fd)
            if stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size < 1_000_000:
                os.write(fd, ('%s hook %s: %s\n' % (now(), name, ' '.join(text.split())[:500])).encode('utf-8', 'replace'))
        finally:
            os.close(fd)
    except Exception:
        pass


def last_hook_error():
    try:
        path = safe_path(HOOK_ERRORS)
        if not path.is_file():
            return ''
        lines = read_bytes(path).decode('utf-8', 'replace').splitlines()
        return '\n  last hook error: ' + lines[-1] if lines else ''
    except Exception:
        return ''


def run_verification(work_id, command, timeout, label):
    """Run `command`, store its output under evidence/, and describe the run."""
    config = load_config()
    # The whole project, profile included: this run may be outside the sandbox, where the
    # manifest can be rewritten together with a profile file.
    whole = file_hashes(legacy=True)
    before = file_hashes()
    code, output = run_command(command, timeout)
    after = file_hashes()
    profile_changed = before == after and file_hashes(legacy=True) != whole
    tests = count_tests(output.decode('utf-8', 'replace'), config)
    failures = reported_failures(output.decode('utf-8', 'replace'))
    header = ('dh %s\ncommand: %s\nexit code: %d\ntests counted: %s\nfingerprint before: %s\n'
              'fingerprint after: %s\ntime: %s\n--- output ---\n'
              % (label, scrub(command), code, 'none reported' if tests is None else tests,
                 digest_of(before), digest_of(after), now())).encode('utf-8')
    rel, _ = create_numbered('evidence/' + work_id, label.split()[0], '.txt', header + output)
    record = {'command': scrub(command), 'exit_code': code, 'tests': tests, 'failures': failures,
              'fingerprint_before': digest_of(before), 'fingerprint_after': digest_of(after),
              'output': rel, 'output_sha256': sha256(header + output), 'at': now()}
    if profile_changed:
        record['profile_changed'] = True
    return record, output, before, after


def report_run(record, output, before, after, ok, detail, what):
    sys.stdout.write(output.decode('utf-8', 'replace')[-4000:])
    print('\n[dh] exit %d, tests %s, output saved: %s' % (
        record['exit_code'], 'none reported' if record['tests'] is None else record['tests'], record['output']))
    if not ok:
        changed = sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))
        if changed:
            print('[dh] changed during the run: ' + ', '.join(changed[:8]))
            print('[dh] if these are generated files, the command or the owner should keep them out of the project; '
                  'an ignore rule removes files from every gate, so never ignore source files.')
        print('[dh] %s NOT satisfied: %s' % (what, detail))
        return 1
    print('[dh] %s satisfied: %s' % (what, detail))
    return 0


def baseline_record(work, record, before, after):
    """`record` as a baseline. It is clean if no product file had changed since the start."""
    pristine = work.get('pristine')
    return dict(record, clean=pristine is not None and product_digest(before) == pristine
                and product_digest(after) == pristine)


def cmd_verify(args):
    # Without --command, this may be the one call that runs outside the sandbox. It then
    # runs the owner's pinned command and nothing taken from state or from the caller.
    outside = not args.command and not args.declared
    if outside:
        for name in [n for n in os.environ if n.startswith('GIT_')]:
            del os.environ[name]
    pin_state, pin, limits = pinned()
    with locked():
        state = load_state()
        work = active_work(state, allow_complete=False)
        changed = note_pin(work)
        if args.command:
            command = args.command
        elif pin_state == 'unreadable':
            raise DhError('the pinned command in OWNER-KICKOFF.md cannot be read (`dh status` shows why). Write '
                          'a corrected, complete OWNER-KICKOFF.draft.md and ask the owner to save it again')
        elif pin_state == 'ok':
            command = pin
        elif args.declared:
            command = work.get('verify_cmd')
            if not command:
                raise DhError('no verify command declared; pass --command "<test command>"')
        else:
            raise DhError('no command is pinned in OWNER-KICKOFF.md, so this call runs nothing. Run `%s verify '
                          '--declared` for the declared command, or --command "<test command>"; both stay '
                          'inside the sandbox' % PROG)
        is_pinned = pin_state == 'ok' and not args.command
        if resume_waiting(work, verifying=True) or changed:
            save_state(state)
        if pin_state == 'none' and scrub(command) != work.get('verify_cmd'):
            if work.get('verify_cmd'):
                event = 'verify command changed from `%s` to `%s`' % (work['verify_cmd'], scrub(command))
            else:
                event = 'verify command declared after start: `%s`' % scrub(command)
            work['verify_cmd'] = scrub(command)
            work['events'].append(event)
            log_line('%s: %s' % (work['id'], scrub(event)))
            save_state(state)
        work_id = work['id']
    record, output, before, after = run_verification(work_id, command, args.timeout, 'verify')
    record['pinned'] = is_pinned
    record['limits'] = plain_limits(limits) if is_pinned and limits else None
    took_baseline = False
    with locked():
        state = load_state()
        work = active_work(state)
        if work['id'] != work_id:
            raise DhError('the open work changed while the command ran')
        record['no_count_reason'] = (args.no_count_reason or work.get('no_count_reason')) \
            if record['tests'] is None else None
        work['verifications'].append(record)
        if is_pinned and work['path'] in BASELINE_PATHS:
            candidate = baseline_record(work, record, before, after)
            passed = any(b['clean'] and record_passed(b, work) and b['command'] == record['command']
                         for b in work.get('baselines', []))
            if candidate['clean'] and not passed:
                work.setdefault('baselines', []).append(candidate)
                took_baseline, passed_now = True, record_passed(candidate, work)
        save_state(state)
        ok, detail = verification_gate(work, {'fingerprint': digest_of(after)}, load_config())
    if pin_state == 'ok' and not is_pinned:
        print('[dh] UNPINNED run: it named its own command, so it satisfies no gate. The pinned verify does.')
    if took_baseline:
        print('[dh] recorded as the baseline (no product file had changed): %s'
              % ('PASSED' if passed_now else 'NOT PASSED. Do not start building.'))
    return report_run(record, output, before, after, ok, detail, 'verification')


def cmd_baseline(args):
    pin_state, pin, _ = pinned()
    with locked():
        state = load_state()
        work = active_work(state)
        if work['path'] not in BASELINE_PATHS:
            raise DhError('a baseline belongs to bounded or architectural work')
        if pin_state != 'ok':
            raise DhError('a baseline runs the command pinned in the owner\'s saved kickoff; none can be read')
        if note_pin(work) or resume_waiting(work, verifying=True):
            save_state(state)
        if work.get('pristine') is None or product_digest(file_hashes()) != work['pristine']:
            raise DhError('this run would not be a baseline: ' + why_no_baseline(work))
        if any(b['clean'] and record_passed(b, work) and b['command'] == scrub(pin)
               for b in work.get('baselines', [])):
            raise DhError('a passing baseline of this command is already recorded; it runs once')
        work_id = work['id']
    print('[dh] note: this call stays inside the sandbox. If the tests need tools the sandbox blocks, run the '
          'pinned verify call alone instead; before the first change it records the baseline.')
    record, output, before, after = run_verification(work_id, pin, args.timeout, 'baseline')
    with locked():
        state = load_state()
        work = active_work(state)
        if work['id'] != work_id:
            raise DhError('the open work changed while the command ran')
        record = baseline_record(work, record, before, after)
        work.setdefault('baselines', []).append(record)
        save_state(state)
        ok, detail = baseline_gate(work, after)
    return report_run(record, output, before, after, ok, detail, 'baseline')


def newest_mtime(hashes):
    newest = 0
    for rel in hashes:
        try:
            newest = max(newest, os.lstat(os.path.join(str(ROOT), rel)).st_mtime_ns)
        except OSError:
            continue
    return newest


def cmd_accept(args):
    with locked():
        work = active_work(load_state())
        folder = change_dir(work.get('change'))
        if not folder:
            raise DhError('no change folder; declare it with `dh start --change` or `dh reclassify --change`')
        if args.id not in acceptance_ids(folder):
            raise DhError('%s is not an acceptance id in %s/specs/' % (args.id, folder))
        work_id = work['id']
    hashes = file_hashes()
    mark = re.compile(r'(?<![\w-])%s(?![\w-])' % re.escape(args.id))
    if args.run:
        code, output = run_command(args.run, args.timeout)
        after = file_hashes()
        data = ('dh accept %s\ncommand: %s\nexit code: %d\nfingerprint: %s\ntime: %s\n--- output ---\n'
                % (args.id, args.run, code, digest_of(after), now())).encode('utf-8') + output
        rel, _ = create_numbered('evidence/' + work_id, 'accept-' + args.id, '.txt', data)
        if code != 0:
            raise DhError('command failed (exit %d); output saved to %s; nothing accepted' % (code, rel))
        if after != hashes:
            raise DhError('the files changed while the command ran; nothing accepted')
        failed = reported_failures(output.decode('utf-8', 'replace'))
        if failed:
            raise DhError('the output reports failed tests (%s); nothing accepted' % failed)
        if not output.strip():
            raise DhError('the command printed nothing; empty output is not evidence (saved to %s)' % rel)
    else:
        rel = os.path.normpath(args.evidence)
        if os.path.isabs(rel) or not rel.startswith('evidence/'):
            raise DhError('evidence must be a project-relative file under evidence/')
        path = safe_path(rel)
        if not path.is_file():
            raise DhError('evidence file not found: ' + rel)
        data = read_bytes(path)
        if not data.strip():
            raise DhError('evidence file is empty: ' + rel)
        if not mark.search(data.decode('utf-8', 'replace')):
            raise DhError('evidence does not name %s; an unrelated file proves nothing' % args.id)
        if os.lstat(path).st_mtime_ns < newest_mtime(hashes):
            raise DhError('evidence is older than the latest file change; produce it again (or use --run)')
    with locked():
        state = load_state()
        work = active_work(state)
        if work['id'] != work_id:
            raise DhError('the open work changed')
        work['accepts'][args.id] = {'evidence': rel, 'sha256': sha256(data),
                                    'fingerprint': digest_of(hashes), 'at': now(),
                                    'method': 'dh-run' if args.run else 'file', 'command': args.run}
        save_state(state)
    print('Accepted %s with %s' % (args.id, rel))
    return 0


def second_review(work, receipts, args, digest):
    """One full review per gate. A second one needs files changed beyond what the first
    (with its recheck) covers, and the reason is logged."""
    config = load_config()
    done = [r for r in receipts if r['kind'] == args.kind and findings_of(r, work) is not None
            and unchanged_during_review(r) and not model_problem(r, config)
            and (args.kind != 'design' or r.get('change') == work.get('change'))]
    if not done:
        return
    if current_receipt(args.kind, receipts, work, {'fingerprint': fingerprint(), 'design': digest}, config):
        raise DhError('the %s gate already has a full review that is current: nothing changed beyond what it '
                      'and its recheck cover. No second review is run' % args.kind)
    if not (args.reason or '').strip():
        raise DhError('the %s gate already had its one full review. A recheck covers the fix of a FAIL. A second '
                      'full review is only for reviewed files that changed beyond that: say what changed with '
                      '--reason' % args.kind)
    event = 'second full %s review: %s' % (args.kind, ' '.join(args.reason.split())[:200])
    work['events'].append(event)
    log_line('%s: %s' % (work['id'], scrub(event)))


def cmd_expect(args):
    with locked():
        state = load_state()
        work = active_work(state)
        if resume_waiting(work):
            save_state(state)
        if waits_for_owner(work) and not owner_released(work):
            raise DhError('work %s is waiting_owner; no further review until the owner decides' % work['id'])
        receipts = load_receipts(work)
        agent = KIND_AGENTS[args.kind][0]
        if args.agent == 'security':
            if args.kind not in ('security', 'recheck'):
                raise DhError('only security and recheck use dh-security-review')
            agent = SECURITY
        if args.kind == 'recheck':
            if not receipts:
                raise DhError('nothing to recheck: no review receipt yet')
            if not fixed_fails(receipts, work):
                raise DhError('a recheck covers only the fix of a FAIL finding decided `fix`; other changes '
                              'need a new review (`dh expect code`, `design` or `security`)')
            if sum(r['kind'] == 'recheck' for r in receipts) >= MAX_RECHECKS:
                reason = 'recheck limit (%d) reached; the owner decides what happens next' % MAX_RECHECKS
                start_waiting(work, reason, 'owner')
                save_state(state)
                log_line('%s waiting_owner: %s' % (work['id'], reason))
                raise DhError(reason + '. Work is now waiting_owner.')
        digest = design_digest(work.get('change'))
        if args.kind == 'design' and not digest:
            raise DhError('design review needs design.md in the change folder')
        if args.kind != 'recheck':
            second_review(work, receipts, args, digest)
        work['expects'][agent] = {'id': secrets.token_hex(4), 'kind': args.kind, 'fingerprint': fingerprint(),
                                  'design_digest': digest, 'change': work.get('change'), 'at': now(),
                                  'ts': time.time()}
        save_state(state)
    model = required_model(args.kind, load_config())
    if model is None:
        print('The required model for a %s receipt is not recognised (dh-config.json, OWNER-KICKOFF.md); '
              'no receipt can satisfy the gate until it is.' % args.kind)
        model = 'opus'
    chosen = strategic_choice()[1] if args.kind == 'design' else None
    print('Expecting a %s receipt from %s. Launch it now with model %s and effort high.'
          % (args.kind, agent, chosen or model))
    if chosen and chosen != 'opus':
        print('If %s is unavailable, or a usage-credit or billing prompt appears: decline it and launch opus. '
              'The substitution is recorded and the owner is told. Nothing lighter than opus counts.' % chosen)
    print('A receipt from a lighter or unidentified model does not satisfy the gate.')
    print('Do not change files until it has finished, or the receipt will not count.')
    return 0


LOCAL_RECEIPTS = '.devharness/receipts/local'


def local_transcript(receipt):
    """The reviewer transcript of a receipt made on this computer. The path is kept apart
    from the receipt, in a protected folder git ignores, because receipts travel."""
    try:
        data = json.loads(read_bytes(safe_path('%s/%s.json' % (LOCAL_RECEIPTS, receipt['receipt_id']))))
        return data['agent_transcript_path']
    except (DhError, OSError, ValueError, KeyError, TypeError):
        return receipt.get('agent_transcript_path')  # a receipt written before 0.3.2


def cmd_save_report(args):
    with locked():
        state = load_state()
        work = active_work(state)
        matches = [r for r in load_receipts(work) if r['receipt_id'] == args.receipt]
        if not matches:
            raise DhError('no such receipt for this work')
        receipt = matches[0]
        if receipt.get('report_source') != 'session':
            raise DhError('the hook captured this report itself; it cannot be replaced')
        if args.receipt in work['reports']:
            raise DhError('a report is already saved for this receipt')
        data = Path(args.file).read_bytes()[:5_000_000]
        submitted = parse_findings(data.decode('utf-8', 'replace'))
        if submitted is None:
            raise DhError('the report has no valid dh-findings block; it satisfies nothing')
        # The transcript is complete by now: if it holds the delivered report, that report wins.
        handback, final, _ = transcript_report(local_transcript(receipt))
        delivered = handback if handback is not None else final if parse_findings(final) is not None else None
        checked = delivered is not None
        if checked and parse_findings(delivered) != submitted:
            raise DhError('the findings differ from the report in the reviewer transcript; save that report unchanged')
        rel, _ = create_numbered('evidence/' + work['id'], receipt['kind'], '.md', data)
        work['reports'][args.receipt] = {'path': rel, 'sha256': sha256(data), 'at': now(),
                                         'matches_transcript': checked}
        work['events'].append('report of %s saved by the session' % args.receipt)
        save_state(state)
        log_line('%s: report of %s saved by the session (report_source: session)' % (work['id'], args.receipt))
    print('Saved %s (report_source: session)' % rel)
    return 0


def cmd_decide(args):
    if not args.reason.strip():
        raise DhError('a reason is required')
    with locked():
        state = load_state()
        work = active_work(state)
        matches = []
        for receipt in load_receipts(work):
            if args.receipt and receipt['receipt_id'] != args.receipt:
                continue
            for item in findings_of(receipt, work) or []:
                if item['id'] == args.finding:
                    matches.append((receipt, item))
        if len(matches) > 1:
            fresh = [m for m in matches if m[0]['receipt_id'] + ':' + args.finding not in work['decisions']]
            matches = fresh if len(fresh) == 1 else matches
        if not matches:
            raise DhError('no finding %s in a receipt of this work' % args.finding)
        if len(matches) > 1:
            raise DhError('finding id is ambiguous; add --receipt (%s)'
                          % ', '.join(m[0]['receipt_id'] for m in matches))
        receipt, item = matches[0]
        key = receipt['receipt_id'] + ':' + item['id']
        previous = work['decisions'].get(key)
        work['decisions'][key] = {'decision': args.decision, 'reason': args.reason,
                                  'verdict': item['verdict'], 'at': now()}
        if item['verdict'] == 'FAIL':
            prefix = 'FAIL %s decided ' % key
            work['events'] = [e for e in work['events'] if not e.startswith(prefix)]
            if args.decision != 'fix':
                work['events'].append(prefix + '%s: %s' % (args.decision, ' '.join(args.reason.split())[:80]))
        save_state(state)
        if item['verdict'] == 'FAIL' or previous:
            log_line('%s decide %s %s=%s: %s' % (work['id'], key, item['verdict'], args.decision, args.reason))
    print('Decided %s (%s): %s' % (key, item['verdict'], args.decision))
    return 0


def waits_for_owner(work):
    return work['status'] == 'waiting' and work.get('waiting', {}).get('by') == 'owner'


def resume_waiting(work, current=None, verifying=False):
    """A session wait ends when the files change or a verification is run. An owner wait does not."""
    if not work or work['status'] != 'waiting' or waits_for_owner(work):
        return False
    if not verifying:
        if (current or fingerprint()) == work['waiting']['fingerprint']:
            return False
    cause = 'a verification was run' if verifying else 'files changed'
    work['status'] = 'open'
    work.pop('waiting', None)
    log_line('%s resumed after wait: %s' % (work['id'], cause))
    return True


def review_in_progress(work, current):
    """An announced review whose receipt has not arrived and could still count."""
    for expect in work.get('expects', {}).values():
        if expect.get('orphaned') or expect.get('fingerprint') != current:
            continue
        if not 0 <= time.time() - expect.get('ts', 0) <= REVIEW_WINDOW_SECONDS:
            continue
        try:
            if expect.get('design_digest') != design_digest(work.get('change')):
                continue
        except DhError:
            continue
        return True
    return False


def owner_released(work):
    """The owner decided after the wait began: an override recorded since then."""
    since = work.get('waiting', {}).get('seq', 0)
    return any(o.get('seq', 0) > since for o in work.get('overrides', {}).values())


def start_waiting(work, reason, by):
    work['status'] = 'waiting'
    work['waiting'] = {'reason': reason, 'by': by, 'fingerprint': fingerprint(), 'at': now(), 'seq': time.time_ns()}


def cmd_wait(args):
    if not args.reason.strip():
        raise DhError('a reason is required')
    with locked():
        state = load_state()
        work = active_work(state)
        if waits_for_owner(work):
            raise DhError('work %s already waits for the owner: %s' % (work['id'], work['waiting']['reason']))
        start_waiting(work, args.reason, 'session')
        save_state(state)
        log_line('%s waiting: %s' % (work['id'], args.reason))
    print('Work %s is waiting. It is NOT complete. A later file change or `dh verify` returns it to open.'
          % work['id'])
    return 0


def cmd_note(args):
    if not args.why.strip():
        raise DhError('a reason is required')
    with locked():
        state = load_state()
        work = state.get('work')
        if work:
            if work['status'] != 'complete':
                raise DhError('work is open; a note cannot replace its gates')
            raise DhError('the last work is complete and changes to it reopen it; `dh start` new work instead')
        set_baseline(state, (state.get('baseline') or {}).get('session_id'))
        state['notes'] = (state.get('notes', []) + [{'why': args.why, 'at': now(), 'shown': False}])[-50:]
        save_state(state)
        log_line('note (changes recorded as not work): ' + args.why)
    print('Noted. The owner is shown this note at the next stop.')
    return 0


def cmd_reclassify(args):
    if not args.reason.strip():
        raise DhError('a reason is required')
    with locked():
        state = load_state()
        work = active_work(state)
        events = []
        if args.path and args.path != work['path']:
            events.append('reclassified from %s to %s' % (work['path'], args.path))
            work['path'] = args.path
        added = sorted(set(args.risk or []) - set(work['risk']))
        if added:
            work['risk'] = sorted(set(work['risk']) | set(added))
            events.append('risk added: ' + ','.join(added))
        if args.change and args.change != work.get('change'):
            events.append('change set to ' + args.change)
            work['change'] = args.change
        new_deps = sorted(set(args.dependency or []) - set(work['dependencies']))
        if new_deps:
            work['dependencies'] += new_deps
            events.append('dependency declared: ' + ','.join(new_deps))
        if args.no_count_reason and args.no_count_reason != work.get('no_count_reason'):
            work['no_count_reason'] = args.no_count_reason
            events.append('declared why the verify command reports no test count')
        if not events:
            raise DhError('nothing to change (risk flags can be added, not removed)')
        work['events'] += ['%s (%s)' % (e, args.reason) for e in events]
        save_state(state)
        for event in events:
            log_line('%s: %s: %s' % (work['id'], event, args.reason))
    print('\n'.join(events))
    return 0


def cmd_override(args):
    if not args.reason.strip():
        raise DhError('a reason is required')
    with locked():
        state = load_state()
        work = active_work(state)
        work['overrides'][args.gate] = {'reason': args.reason, 'at': now(), 'seq': time.time_ns()}
        save_state(state)
        log_line('%s OVERRIDE of gate %s: %s' % (work['id'], args.gate, args.reason))
    print('Gate %s is overridden for %s. Every stop line will say so.' % (args.gate, work['id']))
    return 0


def cmd_complete(args):
    with locked():
        state = load_state()
        work = active_work(state)
        if note_pin(work) | resume_waiting(work):
            save_state(state)
        if waits_for_owner(work) and not owner_released(work):
            raise DhError('work %s is waiting_owner: %s. Only the owner decides what happens next'
                          % (work['id'], work['waiting']['reason']))
        result, current = evaluate(work)
        missing = missing_gates(result)
        for gate in GATES:
            if gate in result:
                record = result[gate]
                word = 'OVERRIDDEN' if record['overridden'] else ('PASS' if record['ok'] else 'REFUSED')
                print('%-12s %-10s %s' % (gate, word, record['detail']))
        if missing:
            rechecks = sum(r['kind'] == 'recheck' for r in load_receipts(work))
            if rechecks >= MAX_RECHECKS and set(missing) & {'review', 'design', 'security'}:
                reason = 'recheck limit reached and a review gate is unmet'
                start_waiting(work, reason, 'owner')
                save_state(state)
                log_line('%s waiting_owner: %s' % (work['id'], reason))
                print('Work is now waiting_owner.')
            print('NOT COMPLETE: ' + ', '.join(missing))
            return 1
        if fingerprint() != current['fingerprint']:
            raise DhError('files changed while the gates were checked')
        facts = completion_facts(work, result, current)
        work['status'] = 'complete'
        work['completions'] = work.get('completions', 0) + 1
        work['completed'] = {'fingerprint': current['fingerprint'], 'gates': result, 'facts': facts, 'at': now()}
        work.pop('waiting', None)
        set_baseline(state, (state.get('baseline') or {}).get('session_id'))
        save_state(state)
        log_line('complete %s: %s' % (work['id'], ', '.join(
            '%s=%s' % (g, 'OVERRIDDEN' if r['overridden'] else 'PASS') for g, r in result.items())))
    line = completion_line(work, state)
    record, _ = create_numbered('evidence/' + work['id'], 'completion', '.md', completion_record(work, line))
    print('[dh] technical record: %s (and `dh status`)' % record)
    print('Owner summary, repeat it to the owner as it stands:')
    print(line)
    return 0


# ---------------------------------------------------------------- upgrade (bootstrap only)
# Not CLI commands. bootstrap.py calls the first before it replaces any file and the
# second after. An upgrade changes only profile files, so a record whose fingerprint is
# that of the files just before it describes the files just after it. Nothing else is
# ever recalculated into a current value.

STALE_UPGRADE = ('it was recorded before the profile upgrade for files that differ from those present at the '
                 'upgrade, so it cannot be recalculated and does not count as current')
UNKNOWN_RUN = ('it was recorded by an older version that did not record whether it ran the pinned command; run '
               'the pinned verify call again')


def upgrade_snapshot():
    """Digests of the files as they are now, under the earlier definition and this one."""
    config = load_config()
    versions = (file_hashes(legacy=True), file_hashes())
    return {'files': [digest_of(h) for h in versions], 'risk': [risk_digest(h, config) for h in versions],
            'product': [product_digest(h) for h in versions], 'hashes': versions[1]}


def same_product(recorded, now_hashes, installed):
    """True if a receipt's per-file hashes show the product files as they are now."""
    if not isinstance(recorded, dict):
        return False
    for rel in set(recorded) | set(now_hashes):
        if is_excluded(rel) or (rel in installed and rel not in now_hashes):
            continue  # not part of the product; a profile file absent now is as installed
        if recorded.get(rel) != (now_hashes[rel][:16] if rel in now_hashes else None):
            return False
    return True


def translate(record, key, mapping):
    """Give `record` its value under this definition. False if that cannot be known."""
    value = record.get(key)
    if value in mapping:
        record[key] = mapping[value]
        return True
    return value in mapping.values()


def translate_pair(record, mapping):
    """A run's two fingerprints: equal ones stay equal, different ones stay different."""
    before, after = record.get('fingerprint_before'), record.get('fingerprint_after')
    known = translate(record, 'fingerprint_after', mapping)
    if before == after:
        record['fingerprint_before'] = record['fingerprint_after']
    elif mapping.get(before, before) != record['fingerprint_after']:
        translate(record, 'fingerprint_before', mapping)
    return known


def mark_stale(record, known, text=STALE_UPGRADE):
    if not known:
        record.setdefault('stale_upgrade', text)


def receipt_paths():
    folder = safe_path('.devharness/receipts')
    return sorted(folder.glob('*.json')) if folder.is_dir() else []


def keep_local(receipt_id, transcript):
    """Keep a transcript path on this computer only: in the protected folder git ignores."""
    if not re.fullmatch(r'r-[A-Za-z0-9_-]{1,80}', str(receipt_id)):
        return
    for rel, data in (('%s/.gitignore' % LOCAL_RECEIPTS, '*\n'),
                      ('%s/%s.json' % (LOCAL_RECEIPTS, receipt_id),
                       json.dumps({'agent_transcript_path': transcript}) + '\n')):
        try:
            create_file(rel, data.encode('utf-8'))
        except FileExistsError:
            pass


def rewrite_file(path, data):
    fd, name = tempfile.mkstemp(prefix='.receipt-', dir=str(path.parent))
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(data)
        os.chmod(name, 0o644)
        os.replace(name, str(path))
    finally:
        if os.path.exists(name):
            os.unlink(name)


def upgrade_work(work, before, mapping, hashes):
    """The open or completed work: its records, and whether a baseline can still be taken."""
    pin_state, pin, _ = pinned()
    records = work.get('verifications', [])
    if pin_state != 'none' and 'pin' not in work:  # started before commands could be pinned
        for record in records:
            if 'pinned' not in record:
                record.update(retired=True, stale_upgrade=UNKNOWN_RUN)
        if pin_state == 'ok':
            work['pin'] = work['verify_cmd'] = scrub(pin)
    for record in records:
        mark_stale(record, translate_pair(record, mapping))
    for record in work.get('baselines', []):
        translate_pair(record, mapping)  # a record of the past; it is not compared with the files now
    for record in work.get('accepts', {}).values():
        mark_stale(record, translate(record, 'fingerprint', mapping))
    for record in work.get('expects', {}).values():
        translate(record, 'fingerprint', mapping)
    if work.get('waiting'):
        translate(work['waiting'], 'fingerprint', mapping)
    if work.get('completed'):
        mark_stale(work['completed'], translate(work['completed'], 'fingerprint', mapping))
    if work.get('status') == 'complete':
        return
    # Can a baseline still precede the first change? Proven by the digest recorded at the
    # start, or else by comparing the start snapshot with the files now.
    why = None
    if before and work.get('pristine') in before['product']:
        pristine = product_digest(hashes)
    elif not has_tree(work['start_tree']):
        pristine, why = None, ('the snapshot of the files at the start of this work is not in this repository, so '
                               'it cannot be shown that nothing had changed')
    elif product_changed(changes_since(work['start_tree'])):
        pristine, why = None, ('at the upgrade, product files differed from those at the start of this work, and no '
                               'baseline had been recorded')
    elif any(line.startswith(b'160000 ') for line in git('ls-tree', '-r', work['start_tree']).split(b'\n')):
        pristine, why = None, ('the project holds a nested repository, whose contents the start snapshot does not '
                               'record, so it cannot be shown that nothing had changed')
    else:
        pristine = product_digest(hashes)
    work['pristine'] = pristine
    work.pop('no_baseline_why', None)
    if why:
        work['no_baseline_why'] = why


def upgrade_records(before=None):
    """Rewrite receipts and state so that they hold no project or home path and only
    8-character identifiers. With `before` (see upgrade_snapshot), also give each record
    its fingerprint under this definition, or mark it as one that cannot be recalculated.
    Returns (files rewritten, records marked, receipts that could not be read)."""
    with locked():
        state_path = safe_path('.devharness/state.json')
        state = load_state() if state_path.exists() else None
        found, unreadable = [], []
        for path in receipt_paths():
            try:
                if path.is_symlink() or os.lstat(path).st_nlink != 1:
                    raise DhError('not a plain file')
                raw = read_bytes(path)
                data = json.loads(raw.decode('utf-8'))
                if not isinstance(data, dict):
                    raise DhError('not a receipt')
            except (OSError, ValueError, DhError):
                unreadable.append(path.name)
                continue
            found.append((path, raw, data))
        mapping, risk_map, hashes = {}, {}, {}
        if before:
            hashes, config, installed = file_hashes(), load_config(), installed_files()
            # The whole recalculation rests on this: nothing but the profile differs.
            moved = sorted(p for p in set(hashes) | set(before['hashes'])
                           if hashes.get(p) != before['hashes'].get(p) and not is_profile_path(p))
            if moved:
                raise DhError('files changed while the upgrade ran (%s); close every session and run it again'
                              % ', '.join(moved[:3]))
            current, risk = digest_of(hashes), risk_digest(hashes, config)
            mapping = {value: current for value in before['files']}
            risk_map = {value: risk for value in before['risk']}
            for _, _, data in found:  # a receipt lists its files, so more of them can be recalculated
                if (isinstance(data.get('fingerprint'), str) and not data.get('stale_upgrade')
                        and same_product(data.get('files'), hashes, installed)):
                    mapping[data.get('fingerprint')] = current
                    if isinstance(data.get('risk_digest'), str):
                        risk_map[data['risk_digest']] = risk
        written = marked = 0
        for path, raw, data in found:
            transcript = data.pop('agent_transcript_path', None)
            if isinstance(transcript, str):
                keep_local(data.get('receipt_id'), transcript)
            for key in ('session_id', 'agent_id'):
                if key in data:
                    data[key] = short_id(data[key])
            if before:
                old = data.get('fingerprint')
                unchanged = data.get('launch_fingerprint') == old
                known = translate(data, 'fingerprint', mapping)
                if unchanged:
                    data['launch_fingerprint'] = data['fingerprint']
                elif mapping.get(data.get('launch_fingerprint')) != data['fingerprint']:
                    translate(data, 'launch_fingerprint', mapping)
                translate(data, 'risk_digest', risk_map)
                if isinstance(data.get('files'), dict):
                    # File lists stay comparable across the upgrade: the profile leaves them.
                    data['files'] = ({rel: value[:16] for rel, value in hashes.items()} if known else
                                     {rel: value for rel, value in data['files'].items()
                                      if not is_excluded(rel) and rel not in installed})
                if not known:
                    data['left_out'] = sorted(set(data.get('left_out') or []) | set(installed))
                    if not data.get('stale_upgrade'):
                        mark_stale(data, known)
                        marked += 1
            data = scrub(data)
            new = (json.dumps(data, indent=1, sort_keys=True) + '\n').encode('utf-8')
            if new != raw:
                rewrite_file(path, new)
                written += 1
        if state is not None:
            raw = read_bytes(state_path)
            base, work = state.get('baseline'), state.get('work')
            if base:
                base['session_id'] = short_id(base.get('session_id'))
                if before:
                    mark_stale(base, translate(base, 'fingerprint', mapping))
            if work and before:
                upgrade_work(work, before, mapping, hashes)
                marked += sum(bool(r.get('stale_upgrade')) for r in
                              work.get('verifications', []) + list(work.get('accepts', {}).values()))
            save_state(state)
            written += read_bytes(state_path) != raw
    return written, marked, unreadable


# ---------------------------------------------------------------- hooks

def emit(payload):
    sys.stdout.write(json.dumps(payload) + '\n')


def hook_session_start(data):
    session = data.get('session_id') if isinstance(data.get('session_id'), str) else None
    source = data.get('source')
    warnings = []
    with locked():
        state = load_state()
        work = state.get('work')
        if work and source in ('startup', 'resume'):
            for expect in work.get('expects', {}).values():
                expect['orphaned'] = True  # a reviewer of an earlier session is not running any more
        if work:
            if work['status'] != 'complete':
                note_pin(work)
            resume_waiting(work)
        if work and work['status'] == 'complete' and source in ('startup', 'clear') \
                and fingerprint() == work['completed']['fingerprint']:
            retire(state)
            work = None
        if not work or work['status'] == 'complete':
            base = state.get('baseline')
            # A compaction or resume must not forget unrecorded edits of the same session.
            keep = base and source in ('compact', 'resume') and short_id(base.get('session_id')) == short_id(session)
            if not keep:
                if base and not work and fingerprint() != base['fingerprint']:
                    warnings.append('Files changed since the last baseline with no work recorded.')
                set_baseline(state, session)
        save_state(state)
    lines = ['[DevHarness status, computed by the SessionStart hook]', status_text(state)]
    lines += warnings
    lines.append('OWNER-KICKOFF.md: ' + ('present' if safe_path('OWNER-KICKOFF.md').is_file() else 'ABSENT'))
    bad = kickoff_problems()
    if bad:
        lines.append('KICKOFF NOT FULLY READ (%s): run `dh status`, write a corrected complete draft.' % ', '.join(bad))
    status = read_text('STATUS.md')
    lines.append('STATUS.md:' if status is not None else 'STATUS.md: ABSENT')
    text = '\n'.join(lines)
    if status is not None:
        text += '\n' + status
    if len(text) > 1500:
        text = text[:1450].rstrip() + '\n[cut: read STATUS.md and run `dh status`]'
    sys.stdout.write(text + '\n')


def hook_stop(data):
    if not isinstance(data.get('stop_hook_active'), bool):
        raise DhError('Stop input lacks stop_hook_active')
    # False: no stop hook continued this turn, so a new message started it.
    active = data['stop_hook_active']
    block = message = None
    pending = None  # (situation, reopened) for open work
    completions = 0
    with locked():
        state = load_state()
        work = state.get('work')
        if not work:
            base = state.get('baseline')
            earlier = None if base else git_changes()
            if not base and not earlier:
                set_baseline(state, data.get('session_id'))
                message = 'DevHarness: tracking starts now. Nothing has been checked yet.'
            elif earlier or fingerprint() != base['fingerprint']:
                # With no snapshot, none is stored here: that would make the change invisible.
                block = ('DevHarness: files changed with no open work. Run `%s start <small|bounded|architectural> '
                         '--reason "..."`, or `%s note "<why this is not work>"`.' % (PROG, PROG))
                message = ('DevHarness: files changed, but no piece of work records them. Nothing about this '
                           'change has been checked, so do not rely on it.')
            else:
                parts = []
                unshown = [n for n in state['notes'] if not n.get('shown')]
                if unshown:
                    parts.append('The assistant marked some file changes as not part of any work, so nothing about '
                                 'them was checked. Ask it to explain them if you did not expect this.')
                    for note in unshown:
                        note['shown'] = True
                parts.append(earlier_text(state))
                parts = [p for p in parts if p]
                if parts:
                    message = 'DevHarness: ' + ' '.join(parts)
        else:
            if work['status'] != 'complete':
                note_pin(work)
            current = fingerprint()
            reopened = False
            if work['status'] == 'complete' and current != work['completed']['fingerprint']:
                reopened = True
                work['status'] = 'open'
                work['events'].append('reopened: files changed after completion')
                work.pop('completed', None)
                log_line('%s reopened: files changed after completion' % work['id'])
            else:
                resume_waiting(work, current)
            completions = work.get('completions', 0)
            if work['status'] == 'complete':
                message = completion_line(work, state)
            elif work['status'] == 'waiting':
                message = open_line(work, state, 'owner' if waits_for_owner(work) else 'waiting')
                if review_in_progress(work, current):
                    message += ' A review is in progress.'
            elif review_in_progress(work, current):
                message = open_line(work, state, 'review', reopened)
            else:
                block = ('DevHarness: work %s is open and not complete. Complete it with `%s complete`, or record '
                         'why you stop with `%s wait "<reason>"`.' % (work['id'], PROG, PROG))
                pending = reopened

        # At most MAX_BLOCKS in a row, and never twice running for the same reason. The count
        # is saved before anything is emitted, so a state that cannot be saved cannot loop.
        previous = state.get('stop_blocks') if active else None
        if block:
            # A completion in between makes it a different reason.
            key = '%d %s' % (completions, block)
            count = previous['count'] if previous else 0
            if previous and (previous['reason'] == key or count >= MAX_BLOCKS):
                block = None
            else:
                state['stop_blocks'] = {'count': count + 1, 'reason': key}
        if not block:
            state['stop_blocks'] = None  # the stop is allowed
        if pending is not None:
            message = open_line(work, state, 'blocked' if block else 'stopped', pending)
        notice = kickoff_notice()
        if notice:
            message = '%s %s' % (message or 'DevHarness:', notice)
        save_state(state)
    output = {}
    if block:
        # One channel only: Stop feedback. `decision: block` is also shown as a hook error,
        # which delivered the reason a second time with the hook's command line.
        output['hookSpecificOutput'] = {'hookEventName': 'Stop', 'additionalContext': block}
    if message:
        output['systemMessage'] = message
    if output:
        emit(output)


def transcript_report(path):
    """(handback message, final assistant text, models logged) from a subagent transcript."""
    handback = final = None
    models = []
    if not isinstance(path, str):
        return None, None, []
    try:
        info = os.stat(os.path.expanduser(path))
        if not stat.S_ISREG(info.st_mode) or info.st_size > 50_000_000:
            return None, None, []
        with open(os.path.expanduser(path), 'rb') as handle:
            lines = handle.read().splitlines()
    except OSError:
        return None, None, []
    for line in lines:
        try:
            entry = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if not isinstance(entry, dict) or entry.get('type') != 'assistant':
            continue
        message = entry.get('message')
        if not isinstance(message, dict):
            continue
        name = message.get('model')
        if isinstance(name, str) and name and not name.startswith('<') and name[:100] not in models:
            models.append(name[:100])
        content = message.get('content')
        if not isinstance(content, list):
            continue
        texts = []
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get('type') == 'text' and isinstance(block.get('text'), str):
                texts.append(block['text'])
            elif block.get('type') == 'tool_use' and block.get('name') == 'SubagentHandback':
                sent = (block.get('input') or {}).get('message') if isinstance(block.get('input'), dict) else None
                if isinstance(sent, str):
                    handback = sent
        if texts:
            final = '\n'.join(texts)
    return handback, final, models


def choose_report(data):
    """(report text or None, report_source, models)."""
    handback, final, model = transcript_report(data.get('agent_transcript_path'))
    last = data.get('last_assistant_message')
    last = last if isinstance(last, str) and last.strip() else None
    if handback is not None:
        return handback, 'harness-handback', model
    if last and parse_findings(last) is not None:
        return last, 'harness-last-message', model
    if final and parse_findings(final) is not None:
        return final, 'harness-transcript', model
    if last and re.search(r'^```[ \t]*dh-findings', last, re.M):
        return last, 'harness-last-message', model  # exposed, even if the block is malformed
    if data.get('permission_mode') != 'auto' and (last or final):
        return last or final, 'harness-last-message' if last else 'harness-transcript', model
    # The runtime did not expose the delivered report (documented for auto mode hand-back).
    return None, 'session', model


def hook_subagent_stop(data):
    agent_type = data.get('agent_type')
    if not isinstance(agent_type, str):
        raise DhError('SubagentStop input lacks agent_type')
    if agent_type not in REVIEW_AGENTS:
        return
    agent_id = data.get('agent_id')
    if not isinstance(agent_id, str) or not agent_id:
        raise DhError('SubagentStop input lacks agent_id')
    config = load_config()
    with locked():
        state = load_state()
        work = state.get('work')
        if not work or work['status'] == 'complete':
            emit({'systemMessage': 'DevHarness: a review finished while no work was open, so it was not recorded.'})
            return
        expect = work['expects'].pop(agent_type, None)
        kind = expect['kind'] if expect else 'unspecified'
        hashes = file_hashes()
        report, source, models = choose_report(data)
        findings = parse_findings(report) if report is not None else None
        report_path = report_hash = None
        if report is not None:
            body = report.encode('utf-8', 'replace')
            report_path, _ = create_numbered('evidence/' + work['id'], kind, '.md', body)
            report_hash = sha256(body)
        seen_path = None
        if report is None:  # keep the closing text the hook did see
            closing = data.get('last_assistant_message')
            if isinstance(closing, str) and closing.strip():
                seen_path, _ = create_numbered('evidence/' + work['id'], kind + '-hook-seen', '.md',
                                               closing.encode('utf-8', 'replace'))
        receipt_id = 'r-%s-%s' % (kind, secrets.token_hex(3))
        effort = data.get('effort')
        receipt = {
            'schema': 1, 'receipt_id': receipt_id, 'work_id': work['id'], 'kind': kind,
            'agent_type': agent_type, 'agent_id': short_id(agent_id),
            'session_id': short_id(str(data.get('session_id', 'UNKNOWN'))), 'at': now(), 'seq': time.time_ns(),
            'fingerprint': digest_of(hashes),
            'launch_fingerprint': expect['fingerprint'] if expect else None,
            'design_digest': design_digest(work.get('change')),
            'launch_design_digest': expect['design_digest'] if expect else None,
            'risk_digest': risk_digest(hashes, config), 'change': work.get('change'),
            'files': {rel: value[:16] for rel, value in hashes.items()} if len(hashes) <= 20000 else None,
            'expect_id': expect['id'] if expect else None,
            'model': models[-1] if models else None, 'models': models, 'effort': effort.get('level') if isinstance(effort, dict) else None,
            'report_source': source, 'report_path': report_path, 'report_sha256': report_hash,
            'findings': findings,
            'hook_seen_path': seen_path,
        }
        receipt = scrub(receipt)
        create_file('.devharness/receipts/%s-%s.json' % (work['id'], receipt_id),
                    (json.dumps(receipt, indent=1, sort_keys=True) + '\n').encode('utf-8'))
        if isinstance(data.get('agent_transcript_path'), str):
            create_file('%s/%s.json' % (LOCAL_RECEIPTS, receipt_id),
                        (json.dumps({'agent_transcript_path': data['agent_transcript_path']}) + '\n').encode('utf-8'))
        stood_in = substitution(receipt)
        if stood_in and not model_problem(receipt, config):
            event = 'design review %s ran on %s instead of the strategic model %s (substitution)' % (
                receipt_id, stood_in[1], stood_in[0])
            work['events'].append(event)
            log_line('%s: %s' % (work['id'], event))
        save_state(state)
    if kind == 'unspecified':
        note = 'A review ran that was not announced in advance, so it does not count toward the required checks.'
    elif source == 'session':
        note = ('A review finished, but its report could not be read automatically. It does not count until '
                'the assistant saves the report.')
    elif findings is None:
        note = 'A review finished without a readable list of findings, so it does not count.'
    elif model_problem(receipt, config):
        if None in [model_family(n) for n in (models or [None])]:
            note = 'A review does not count: the AI model that did it could not be identified.'
        else:
            note = 'A review does not count: it was done by a weaker AI model than this project requires.'
    else:
        note = 'The result of a review was recorded. This does not by itself mean the work is complete.'
        if stood_in:
            note += ' ' + SUBSTITUTION_PLAIN
    emit({'systemMessage': 'DevHarness: ' + note})


HOOKS = {'session-start': ('SessionStart', hook_session_start), 'stop': ('Stop', hook_stop),
         'subagent-stop': ('SubagentStop', hook_subagent_stop)}


def run_hook(name):
    """Hooks never block on an internal error, and never exit non-zero."""
    if hasattr(signal, 'SIGALRM'):  # report before the runtime's 60 s timeout discards the output
        def expired(signum, frame):
            raise DhError('the hook ran out of time')
        signal.signal(signal.SIGALRM, expired)
        signal.alarm(HOOK_SECONDS)
    try:
        event, handler = HOOKS[name]
        data = json.loads(sys.stdin.buffer.read(5_000_000).decode('utf-8'))
        if not isinstance(data, dict) or data.get('hook_event_name') != event:
            raise DhError('unexpected hook input')
        handler(data)
    except BaseException as exc:  # noqa: B902 - a hook must not raise
        record_hook_error(name, '%s: %s' % (type(exc).__name__, exc))
        if name == 'session-start':  # read by the assistant, not shown as the owner line
            sys.stdout.write('%s (%s)\n' % (GATE_ERROR, type(exc).__name__))
        else:
            emit({'systemMessage': GATE_ERROR + '. Treat the work as unfinished.'})
    finally:
        if hasattr(signal, 'SIGALRM'):
            signal.alarm(0)
    return 0


def parser():
    top = argparse.ArgumentParser(prog='dh', description='DevHarness gate helper.')
    sub = top.add_subparsers(dest='name', required=True)
    p = sub.add_parser('start', help='start a work item')
    p.add_argument('path', choices=list(PATH_GATES))
    p.add_argument('--reason', required=True, help='one line: why this path')
    p.add_argument('--verify-cmd')
    p.add_argument('--risk', action='append', choices=RISKS)
    p.add_argument('--removes', action='append', help='a file, or a folder ending in /, that this work deletes')
    p.add_argument('--change', help='folder name under openspec/changes/')
    p.add_argument('--dependency', action='append', help='name of a new dependency')
    p.add_argument('--replace', help='reason for abandoning waiting work')
    p.set_defaults(handler=cmd_start)
    p = sub.add_parser('status', help='show computed work status')
    p.set_defaults(handler=cmd_status)
    p = sub.add_parser('verify', help='run the declared verify command and store its output')
    which = p.add_mutually_exclusive_group()
    which.add_argument('--command', help='run this command instead (sandboxed; unpinned if the kickoff pins one)')
    which.add_argument('--declared', action='store_true', help='run the declared command, sandboxed')
    p.add_argument('--no-count-reason', help='why the command reports no test count')
    p.add_argument('--timeout', type=int, default=1800)
    p.set_defaults(handler=cmd_verify)
    p = sub.add_parser('baseline', help='run the pinned command once, before the first change')
    p.add_argument('--timeout', type=int, default=1800)
    p.set_defaults(handler=cmd_baseline)
    p = sub.add_parser('accept', help='attach evidence to an acceptance id')
    p.add_argument('id')
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--evidence', help='file under evidence/ that names the id')
    group.add_argument('--run', help='command whose output becomes the evidence')
    p.add_argument('--timeout', type=int, default=1800)
    p.set_defaults(handler=cmd_accept)
    p = sub.add_parser('expect', help='announce the review about to be launched')
    p.add_argument('kind', choices=list(KIND_AGENTS))
    p.add_argument('--agent', choices=['critical', 'security'], default='critical')
    p.add_argument('--reason', help='for a second full review: what changed beyond the recheck')
    p.set_defaults(handler=cmd_expect)
    p = sub.add_parser('save-report', help='save a report the hook could not read')
    p.add_argument('receipt')
    p.add_argument('--file', required=True)
    p.set_defaults(handler=cmd_save_report)
    p = sub.add_parser('decide', help='decide a review finding')
    p.add_argument('finding')
    p.add_argument('decision', choices=['fix', 'reject', 'defer'])
    p.add_argument('--reason', required=True)
    p.add_argument('--receipt')
    p.set_defaults(handler=cmd_decide)
    p = sub.add_parser('wait', help='stop with the work unfinished')
    p.add_argument('reason')
    p.set_defaults(handler=cmd_wait)
    p = sub.add_parser('note', help='record why changed files are not work')
    p.add_argument('why')
    p.set_defaults(handler=cmd_note)
    p = sub.add_parser('reclassify', help='change path, add risk, set the change folder')
    p.add_argument('--path', choices=list(PATH_GATES))
    p.add_argument('--risk', action='append', choices=RISKS)
    p.add_argument('--change')
    p.add_argument('--dependency', action='append')
    p.add_argument('--no-count-reason', help='why the pinned command reports no test count')
    p.add_argument('--reason', required=True)
    p.set_defaults(handler=cmd_reclassify)
    p = sub.add_parser('complete', help='check every gate and close the work')
    p.set_defaults(handler=cmd_complete)
    p = sub.add_parser('override', help='owner only: pass a gate the runtime cannot satisfy')
    p.add_argument('gate', choices=GATES)
    p.add_argument('--reason', required=True)
    p.set_defaults(handler=cmd_override)
    return top


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ['hook']:
        if len(argv) != 2 or argv[1] not in HOOKS:
            print('usage: dh.py hook session-start|stop|subagent-stop', file=sys.stderr)
            return 2
        return run_hook(argv[1])
    args = parser().parse_args(argv)
    try:
        return args.handler(args)
    except DhError as exc:
        print('dh: REFUSED: %s' % exc, file=sys.stderr)
        return 1
    except Exception as exc:  # fail closed: nothing is completed on an internal error
        print('dh: ERROR: %s: %s. %s.' % (type(exc).__name__, exc, GATE_ERROR), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
