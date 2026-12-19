#!/usr/bin/env python3
"""Check or update the Brain section of a profile prompt on a trusted single-user host."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

TEMPLATES = Path(__file__).resolve().parents[1] / 'templates'
HINTS = json.loads((TEMPLATES / 'hermes/brain-access.json').read_text())
START = '<!-- brain-access:start -->'
END = '<!-- brain-access:end -->'
LEGACY = '## Brain: published context and inbox contributions'
KEY = 'agent.system_prompt'
Prompt = str | list[str]


def block(name: str) -> str:
    text = (TEMPLATES / 'brain/AGENTS.md').read_text()
    if text.count(START) != 1 or text.count(END) != 1 or text.index(END) <= text.index(START):
        raise ValueError('bad contract')
    rules = text[text.index(START):text.index(END)].replace('{{HOME}}', str(Path.home()))
    return rules + 'Focus: ' + HINTS[name] + '\n' + END


def merge(old: object, name: str, approved: str = '') -> Prompt:
    if not isinstance(old, (list, str)) or not name.isascii() or not name.isalpha():
        raise ValueError('invalid input')
    items = [old] if isinstance(old, str) else old.copy()
    if not all(isinstance(s, str) for s in items):
        raise ValueError('unknown prompt shape')
    desired = block(name)
    matches = [i for i, s in enumerate(items) if 'brain-access:' in s or LEGACY in s]
    if len(matches) > 1:
        raise ValueError('multiple blocks')
    if matches:
        i = matches[0]
        text = items[i]
        if 'brain-access:' in text:
            if text.count('brain-access:') != 2 or LEGACY in text or desired not in text:
                raise ValueError('unrecognized block')
            return old
        prefix, _, tail = text.partition(LEGACY)
        digest = hashlib.sha256((LEGACY + tail).encode()).hexdigest()
        if not approved or digest != approved or LEGACY in tail or (prefix and not prefix.endswith('\n')):
            raise ValueError('unapproved legacy block')
        items[i] = prefix + desired
    elif isinstance(old, str):
        return old + ('\n\n' if old else '') + desired
    else:
        items.append(desired)
    return items[0] if isinstance(old, str) else items


def cli(name: str, *args: str) -> str:
    command = ['hermes', '-p', name, 'config', *args]
    payload = ''
    if args[0] == 'set':
        # Supply the final CLI argument over a pipe, not the process list. Keep the
        # installed launcher's bootstrap and normal Hermes config set validation.
        runtime = json.loads(subprocess.check_output(
            ['hermes', '--print-runtime-command'], text=True, stderr=subprocess.PIPE, timeout=30))
        entry = "runpy.run_module('hermes_cli.main', run_name='__main__', alter_sys=True)"
        if len(runtime) != 4 or runtime[1:3] != ['-I', '-c'] or not runtime[3].endswith(entry):
            raise ValueError('unsupported CLI runtime')
        runtime[3] = runtime[3].removesuffix(entry) + 'sys.argv.append(sys.stdin.read()); ' + entry
        command, payload = runtime + command[1:-1], command[-1]
    result = subprocess.run(command, input=payload, text=True, capture_output=True, timeout=45)
    if result.returncode:
        raise RuntimeError('Hermes config failed')
    return result.stdout.strip()


def current(root: Path, name: str) -> Prompt:
    if name not in HINTS or not name.isascii() or not name.isalpha():
        raise ValueError('unknown profile')
    home = root if name == 'default' else root / 'profiles' / name
    for path in (home / 'config.yaml', home / 'SOUL.md'):
        if path.resolve(strict=True) != path or not path.is_file() or path.stat().st_uid != os.getuid():
            raise ValueError('unsafe profile')
    if Path(cli(name, 'path')) != home / 'config.yaml':
        raise ValueError('wrong profile')
    raw = cli(name, 'get', KEY, '--json')
    if '[REDACTED]' in raw or '***' in raw:
        raise ValueError('masked prompt')
    return json.loads(raw)


def sync(root: Path, names: list[str], apply: bool, approved: str = '') -> bool:
    if len(names) != len(set(names)):
        raise ValueError('duplicate profile')
    changes = {}
    for name in names:
        old = current(root, name)
        try:
            new = merge(old, name, approved)
        except ValueError:
            if not apply and not approved and LEGACY in str(old) and 'brain-access:' not in str(old):
                print(name + ': legacy review required')
                changes[name] = (old, old)
                continue
            raise
        if old != new:
            changes[name] = (old, new)
        print(name + (': differs' if old != new else ': OK'))
    if not changes or not apply:
        return not changes
    backups = root / 'backups'
    backups.mkdir(mode=0o700, exist_ok=True)
    if backups.is_symlink() or backups.stat().st_uid != os.getuid() or backups.stat().st_mode & 0o077:
        raise ValueError('unsafe backup directory')
    folder = Path(tempfile.mkdtemp(prefix='brain-access-', dir=backups))
    print('Backup: ' + folder.name, flush=True)
    for name, (old, _) in changes.items():
        path = folder / (name + '.json')
        with path.open('x') as stream:
            os.fchmod(stream.fileno(), 0o600)
            json.dump(old, stream)
        if json.loads(path.read_text()) != old:
            raise ValueError('backup mismatch')
    for name, (old, new) in changes.items():
        if current(root, name) != old:
            raise ValueError('profile changed')
        cli(name, 'set', KEY, json.dumps(new, ensure_ascii=False) if isinstance(new, list) else new)
        if current(root, name) != new:
            raise ValueError('readback mismatch')
        print(name + ': verified')
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--apply', nargs='+', choices=HINTS)
    parser.add_argument('--legacy-sha256', default='')
    args = parser.parse_args()
    try:
        return int(not sync(Path.home() / '.hermes', args.apply or list(HINTS), bool(args.apply), args.legacy_sha256))
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError, KeyError, TypeError):
        print('Brain access: invalid profile, contract or CLI result. Check local backups before retrying.', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
