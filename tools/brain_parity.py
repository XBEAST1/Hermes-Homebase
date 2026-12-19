#!/usr/bin/env python3
"""Compare a trusted Homebase checkout to an installation without printing private data."""
import argparse
from datetime import date
import json
import os
from pathlib import Path
import re
import ast
import stat
import sys
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
JOBS = ROOT / 'brain-jobs'
TEMPLATES = ROOT / 'templates/brain'
SEEDS = ('index.md', 'me.md', 'concepts/work-activity.md')


def read(path: Path, *, private: bool = False, installed: bool = False) -> bytes:
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError('unsafe path')
    with open(path, 'rb', opener=lambda p, flags: os.open(p, flags | os.O_NOFOLLOW)) as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > 16_000_000:
            raise ValueError('invalid input')
        if (installed or private) and (info.st_uid != os.getuid() or info.st_nlink != 1 or info.st_mode & 0o022):
            raise ValueError('unsafe installation input')
        if private and stat.S_IMODE(info.st_mode) != 0o600:
            raise ValueError('unsafe values')
        return stream.read()


def installer_manifest() -> dict[str, tuple]:
    # Read literal declarations only. Never execute the installer during a check.
    declarations = {}
    for node in ast.parse(read(JOBS / 'install.py')).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id in ('JOBS', 'SCRIPTS'):
                if target.id in declarations:
                    raise ValueError('duplicate declaration')
                declarations[target.id] = ast.literal_eval(node.value)
    return declarations


def structure(data: bytes) -> tuple[list[str], list[str]]:
    text = data.decode()
    front, sep, body = text.removeprefix('---\n').partition('\n---\n') if text.startswith('---\n') else ('', '', text)
    return re.findall(r'^([a-z_]+):', front, re.M), re.findall(r'^## (.+)$', body, re.M)


def check(path: Path) -> list[str]:
    values = json.loads(read(path, private=True))
    keys = ('user_name', 'home', 'hostname', 'tz', 'date', 'wiki_path', 'hermes_home')
    if not all(isinstance(values[k], str) and values[k].strip() and values[k].isprintable() for k in keys):
        raise ValueError('invalid values')
    date.fromisoformat(values['date'])
    ZoneInfo(values['tz'])
    home = Path(values['home'])
    h, vault = Path(values['hermes_home']), Path(values['wiki_path'])
    if not home.is_absolute() or home == Path('/') or h != home / '.hermes' or vault != home / 'brain':
        raise ValueError('unexpected installation layout')

    def render(template: Path) -> bytes:
        return re.sub(rb'{{([A-Z_]+)}}', lambda m: values[m[1].decode().lower()].encode(), read(template))

    baseline = json.loads(read(h / 'state/brain/install-args.json', installed=True))
    expected = baseline['jobs']
    registry = json.loads(read(h / 'cron/jobs.json', installed=True))
    rows = registry if isinstance(registry, list) else registry['jobs']
    installed = {}
    for row in rows:
        name = row['name']
        if name.startswith('brain-'):
            if name in installed:
                raise ValueError('duplicate registration')
            installed[name] = row
    manifest = installer_manifest()
    known = {job[0] for job in manifest['JOBS']}
    required = known - {'brain-notes-vault-report', 'brain-daily-digest'}
    if not required <= expected.keys() <= known or any(type(v) is not bool for v in expected.values()):
        raise ValueError('invalid baseline')
    drift = []
    if baseline['timezone'] != values['tz']:
        drift.append('install.timezone')
    if installed.keys() != expected.keys():
        drift.append('jobs.names')
    for name, expr, script, prompt in manifest['JOBS']:
        if name not in installed or name not in expected:
            continue
        job = installed[name]
        fields = {'enabled': expected[name], 'timezone': values['tz'], 'no_agent': bool(script)}
        for key, value in fields.items():
            if type(job.get(key)) is not type(value) or job[key] != value:
                drift.append(f'{name}.{key}')
        if job['schedule']['expr'] != expr:
            drift.append(f'{name}.schedule')
        if (job.get('script') or None) != script:
            drift.append(f'{name}.script')
        wanted = render(JOBS / 'prompts' / prompt).decode().rstrip() if prompt else ''
        actual = job.get('prompt')
        if actual is None:
            actual = ''
        if (actual.rstrip() if prompt else actual) != wanted:
            drift.append(f'{name}.prompt')
    for name in manifest['SCRIPTS']:
        if read(JOBS / name) != read(h / 'scripts' / name, installed=True):
            drift.append('scripts/' + name)
    if read(ROOT / 'tools/brain_migration.py') != read(h / 'scripts/brain_migration.py', installed=True):
        drift.append('scripts/brain_migration.py')
    for name in ('AGENTS.md', 'SCHEMA.md'):
        if render(TEMPLATES / name) != read(vault / name):
            drift.append(name)
    for name in SEEDS:
        fields, headings = structure(read(TEMPLATES / name))
        actual, sections = structure(read(vault / name))
        if not set(fields).issubset(actual) or not set(headings).issubset(sections):
            drift.append('structure/' + name)
    return drift


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--values', type=Path, default=Path.home() / '.hermes/brain-values.json')
    args = parser.parse_args()
    try:
        differences = check(args.values.absolute())
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError, SyntaxError, OverflowError):
        print('Brain parity: missing, unsafe or invalid input. Check private values and installation files.', file=sys.stderr)
        return 2
    for field in differences:
        print(field)
    return int(bool(differences))


if __name__ == '__main__':
    sys.exit(main())
