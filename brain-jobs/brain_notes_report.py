#!/usr/bin/env python3
"""Read-only change reporter for an explicitly configured Markdown source."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from datetime import datetime
from zoneinfo import ZoneInfo

HOME = Path.home()
ZONE = ZoneInfo(os.environ.get('BRAIN_TZ') or 'Asia/Karachi')
STATE = Path(os.environ.get('BRAIN_JOB_STATE', Path(os.environ.get('HERMES_HOME') or HOME / '.hermes') / 'state/brain'))
BRAIN = Path(os.environ.get('WIKI_PATH', HOME / 'brain'))


def snapshot(root, include=''):
    allowed = set(include.split(',')) if include else set()
    if any(not name or name.startswith('.') or Path(name).name != name for name in allowed):
        raise ValueError('invalid include list')
    def noerror(exc):
        raise exc

    result = {}
    paths = []
    for folder, dirs, files in os.walk(root, onerror=noerror):
        if allowed and Path(folder) == root:
            dirs[:] = [d for d in dirs if d in allowed]
            files = [f for f in files if f in allowed]
        dirs[:] = [d for d in dirs if not d.startswith('.') and d.lower() not in {'node_modules', 'archive', 'private', 'templates', 'assets'} and not (Path(folder)/d).is_symlink()]
        paths.extend(Path(folder)/name for name in files if name.endswith('.md') and not name.startswith('.'))
    for path in paths:
        s = path.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_size > 512_000:
            continue
        rel = path.relative_to(root).as_posix()
        if any(not ch.isprintable() for ch in rel) or any(word in rel.lower() for word in ('credential','password','secret','token','private')):
            continue
        data = path.read_bytes()
        after = path.stat()
        if (s.st_mtime_ns, s.st_size) != (after.st_mtime_ns, after.st_size):
            raise ValueError('source changed during scan; try again')
        result[rel] = hashlib.sha256(data).hexdigest()
    if not result:
        raise ValueError('no eligible notes; baseline left unchanged')
    return result


def main():
    from brain_scope import settings
    scope = settings(STATE)
    override = scope.get('BRAIN_NOTES_PATH') or os.environ.get('BRAIN_NOTES_PATH')
    include = scope.get('BRAIN_NOTES_INCLUDE') or os.environ.get('BRAIN_NOTES_INCLUDE','')
    if not override:
        raise ValueError('set BRAIN_NOTES_PATH to an approved Markdown directory')
    root = Path(override).expanduser().resolve()
    if root == Path(root.anchor) or root == HOME.resolve() or root == BRAIN.resolve():
        raise ValueError('select a dedicated notes directory, not the filesystem, home directory, or Brain vault')
    mount = scope.get('BRAIN_NOTES_MOUNT') or os.environ.get('BRAIN_NOTES_MOUNT')
    required_mount = Path(mount).expanduser().resolve() if mount else None
    if required_mount is not None and (not os.path.ismount(required_mount) or not root.is_relative_to(required_mount)):
        raise ValueError('Notes mount unavailable or source outside it; last successful scan retained')
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (STATE / 'notes.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        stamp = STATE / 'notes-snapshot.json'
        old = json.loads(stamp.read_text()) if stamp.exists() else None
        if old and (old.get('source') != str(root) or old.get('include', '') != include):
            old = None  # A different source needs its own baseline, not a list of the old source's paths.
        now = datetime.now(ZONE)
        current = snapshot(root, include)
        start = old['at'] if old else None
        if old:
            changes = [(kind, path) for path in sorted(current.keys() | old['files'].keys())
                       if current.get(path) != old['files'].get(path)
                       for kind in ['Added' if path not in old['files'] else 'No longer present within scanned scope' if path not in current else 'Content changed']]
            if changes:
                fingerprint = hashlib.sha256(json.dumps([old['files'], current], sort_keys=True).encode()).hexdigest()[:12]
                name = f"{datetime.fromisoformat(start).strftime('%Y-%m-%d-%H%M%S')}-notes-vault-{fingerprint}.md"
                inbox = BRAIN / 'inbox'
                seen = (inbox / name).is_file() or any((BRAIN/'raw').glob(f'*/*/{name}'))
                if not seen:
                    at = now.isoformat(timespec='seconds')
                    body = ''.join(f'- {kind}: {json.dumps(path, ensure_ascii=False)}\n' for kind,path in changes[:100])
                    if len(changes) > 100:
                        body += f'- {len(changes)-100} other changes omitted.\n'
                    text = (f'---\ncreated: {at}\ncontributor: notes-vault\nkind: notes-vault-changes\n'
                            f'coverage_start: {start}\ncoverage_end: {at}\n---\n'
                            f'# Notes source changes observed {now.date()}\n\n'
                            'Read-only comparison of successful SHA-256 snapshots in the approved Markdown directory. '
                            'Paths are relative to that directory. This is when changes were observed, not when they were made. '
                            'Original content was not copied. No task completion, project status, or elapsed focus time is evidenced.\n\n' + body)
                    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=inbox, prefix='.', delete=False) as tmp:
                        temp = Path(tmp.name)
                        tmp.write(text)
                    try:
                        os.link(temp, inbox / name)
                    finally:
                        temp.unlink(missing_ok=True)
        temp = stamp.with_suffix('.tmp')
        temp.write_text(json.dumps({'include': include, 'source': str(root), 'at': now.isoformat(timespec='seconds'), 'files': current}, sort_keys=True))
        temp.replace(stamp)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError) as exc:
        print('Brain notes report failed: ' + (str(exc) if isinstance(exc, ValueError) else type(exc).__name__))
        sys.exit(1)
