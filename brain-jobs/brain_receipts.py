#!/usr/bin/env python3
"""Claim approved intake, then archive identical bytes and record provenance. No model calls."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from datetime import date, datetime
from zoneinfo import ZoneInfo

HOME = Path.home()
BRAIN = Path(os.environ.get('WIKI_PATH', HOME / 'brain')).resolve()
STATE = Path(os.environ.get('BRAIN_JOB_STATE', Path(os.environ.get('HERMES_HOME') or HOME / '.hermes') / 'state/brain'))
INBOX = BRAIN / 'inbox'
LEDGER = BRAIN / '_meta/ingestion'
PENDING = STATE / 'pending-ingest.json'
ZONE = ZoneInfo(os.environ.get('BRAIN_TZ') or 'Asia/Karachi')
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_. -]{0,180}\.md')


def today():
    return datetime.now(ZONE)


def digest(p):
    if p.is_symlink() or not p.is_file():
        raise ValueError('not a regular source file')
    return hashlib.sha256(p.read_bytes()).hexdigest()


def emit(v):
    print(json.dumps(v, ensure_ascii=False))


def write(p, data, exclusive=False):
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=p.parent, prefix='.', delete=False) as f:
        temp = Path(f.name)
        f.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
        f.flush()
        os.fsync(f.fileno())
    try:
        if exclusive:
            os.link(temp, p)
        else:
            temp.replace(p)
    finally:
        temp.unlink(missing_ok=True)


def pending():
    return json.loads(PENDING.read_text()) if PENDING.exists() else None


def valid(name):
    return bool(NAME.fullmatch(name)) and '.sync-conflict-' not in name


def exclusions():
    from brain_scope import settings
    values = settings(STATE)
    held = set(filter(None, (values.get('BRAIN_HOLD_INBOX','') + ',' + os.getenv('BRAIN_HOLD_INBOX','')).split(',')))
    if not all(valid(name) for name in held):
        raise ValueError('invalid hold list')
    blocked = set()
    for path in BRAIN.glob('log*.md'):
        if not re.fullmatch(r'log(-\d{4})?\.md', path.name):
            continue
        if path.is_symlink() or not path.is_file():
            raise ValueError('unsafe log')
        for row in path.read_text().splitlines():
            if row.startswith('## [') and '] blocked | ' in row:
                blocked.add(row.split('] blocked | ',1)[1].strip())
    return held, blocked


def get_source(name):
    held, blocked = exclusions()
    if name in held or name in blocked:
        raise ValueError('source excluded from intake')
    if not valid(name):
        raise ValueError('unsupported inbox filename')
    return INBOX / name


def claim(name, expected):
    if pending():
        raise ValueError('pending intake exists; do not edit pages until reconciled')
    src = get_source(name)
    sha = digest(src)
    if sha != expected:
        raise ValueError('source changed after review; leave it in the inbox')
    if (LEDGER / f'{sha}.json').exists():
        raise ValueError('duplicate: verified receipt already exists; do not ingest')
    text = src.read_text(encoding='utf-8')
    meta = dict(re.findall(r'^(contributor|coverage|coverage_start|coverage_end|created|kind): ([^\n\r]{1,200})$', text.split('---', 2)[1], re.M)) if text.startswith('---\n') and len(text.split('---', 2)) == 3 else {}
    try:
        observed_date = date.fromisoformat(name[:10])
    except ValueError:
        observed_date = today().date()
    if name.endswith(('-self-report.md','-history-report.md','-memory-snapshot.md')):
        directory = BRAIN / 'raw/self-reports'
    elif name.endswith('-notes-report.md'):
        directory = BRAIN / 'raw/notes'
    else:
        directory = BRAIN / 'raw' / f'{observed_date:%Y/%m}'
    target = directory / name
    i = 2
    while target.exists() or target.is_symlink():
        target = directory / f'{src.stem}-{i}.md'
        i += 1
    entry = {'inbox_name': name, 'archived_path': str(target.relative_to(BRAIN)), 'sha256': sha,
             'source_created': meta.get('created'), 'reported_date': meta.get('coverage'),
             'coverage_start': meta.get('coverage_start'), 'coverage_end': meta.get('coverage_end'),
             'contributor': meta.get('contributor', 'not declared'), 'kind': meta.get('kind'),
             'evidence_limit': 'Exact bytes from approved inbox source; receipt is not verification of its claims.'}
    write(PENDING, entry, exclusive=True)
    emit(entry)


def finish(name):
    entry = pending()
    if not entry or entry['inbox_name'] != name:
        raise ValueError('no matching claim')
    src = get_source(name)
    target = BRAIN / entry['archived_path']
    log = (BRAIN / 'log.md').read_text(encoding='utf-8')
    blocks = re.split(r'(?m)^## ', log)
    if not any(b.splitlines() and b.splitlines()[0].endswith(f' ingest | {name}') and f"- Source: {entry['archived_path']}" in b.splitlines() for b in blocks):
        raise ValueError('missing log entry with exact source path; pending retained')
    if not target.resolve().is_relative_to(BRAIN / 'raw'):
        raise ValueError('invalid archive path')
    sha = entry['sha256']
    if src.exists() and digest(src) != sha:
        raise ValueError('source changed while processing; pending retained')
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        data = src.read_bytes()
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError('source changed while copying; pending retained')
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix='.', delete=False) as f:
            temporary = Path(f.name)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
    if digest(target) != sha:
        raise ValueError('archive hash mismatch; pending retained')
    receipt = LEDGER / f'{sha}.json'
    if receipt.exists():
        old = json.loads(receipt.read_text())
        if old.get('sha256') != sha or old.get('archived_path') != entry['archived_path']:
            raise ValueError('conflicting receipt; pending retained')
    else:
        entry['ingested_at'] = today().isoformat(timespec='seconds')
        write(receipt, entry, exclusive=True)
    src.unlink(missing_ok=True)
    PENDING.unlink()
    emit({'verified': entry['archived_path'], 'receipt': str(receipt.relative_to(BRAIN)), 'sha256': sha})


def scan():
    items = []
    held, blocked = exclusions()
    excluded = {'held': [], 'blocked': []}
    if INBOX.is_symlink():
        raise ValueError('unsafe inbox')
    for src in sorted(INBOX.iterdir()):
        if src.name in held or src.name in blocked:
            if valid(src.name):
                excluded['held' if src.name in held else 'blocked'].append(src.name)
            continue
        if not valid(src.name) or src.is_symlink() or not src.is_file() or src.stat().st_mtime > today().timestamp()-120:
            continue
        sha = digest(src)
        items.append({'name': src.name, 'sha256': sha, 'status': 'duplicate' if (LEDGER / f'{sha}.json').is_file() else 'ready'})
    emit({'pending': pending(), 'inbox': items, **excluded})


def verify():
    failed = []
    checked = 0
    for p in sorted(LEDGER.glob('*.json')):
        checked += 1
        try:
            v = json.loads(p.read_text())
            a = BRAIN / v['archived_path']
            if (not a.resolve().is_relative_to(BRAIN / 'raw') or p.stem != v['sha256'] or digest(a) != v['sha256']):
                failed.append(p.name)
        except (ValueError, OSError, KeyError):
            failed.append(p.name)
    emit({'checked': checked, 'drift': failed, 'pending': pending() is not None})
    return bool(failed)


def main():
    args = argparse.ArgumentParser()
    sub = args.add_subparsers(dest='action', required=True)
    sub.add_parser('scan')
    sub.add_parser('verify')
    sub.add_parser('claim').add_argument('name')
    sub.choices['claim'].add_argument('sha256')
    sub.add_parser('finish').add_argument('name')
    a = args.parse_args()
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (STATE/'receipts.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if a.action == 'claim': claim(a.name, a.sha256)
        if a.action == 'finish': finish(a.name)
        if a.action == 'scan': scan()
        if a.action == 'verify': return verify()
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError) as exc:
        print(f'Brain intake: {exc}', file=sys.stderr)
        sys.exit(1)
