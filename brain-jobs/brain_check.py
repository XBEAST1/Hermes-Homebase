#!/usr/bin/env python3
"""Offline lint of published Markdown only. Never follow links from content."""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re
import sys

LABELS = {'verified', 'owner-confirmed', 'reported', 'proposed', 'superseded', 'uncertain', 'contested'}


def read(path: Path) -> str:
    if path.resolve(strict=True) != path or not path.is_file() or path.stat().st_size > 2000000:
        raise ValueError('unsafe page')
    return path.read_text()


def check(root: Path) -> Counter:
    issues = Counter()
    schema = read(root / 'SCHEMA.md').split('## Tag taxonomy', 1)[1].split('\n## ', 1)[0]
    allowed = set(re.findall(r'`([\w-]+)`', schema))
    pages = {'me': read(root / 'me.md'), 'index': read(root / 'index.md')}
    for folder in ('entities', 'concepts', 'queries', 'comparisons'):
        path = root / folder
        if path.is_symlink():
            raise ValueError('linked folder')
        for file in path.glob('*.md'):
            if file.name.startswith('.'):
                continue
            if not re.fullmatch('[a-z0-9]+(-[a-z0-9]+)*', file.stem):
                issues['filename'] += 1
            pages[folder + '/' + file.stem] = read(file)
    names = Counter(k.split('/')[-1] for k in pages)
    indexed, incoming = set(), set()
    count = re.search(r'Knowledge pages:\s*(\d+)', pages['index'])
    if not count or int(count[1]) != len(pages)-1:
        issues['count'] += 1
    for key, text in pages.items():
        body = re.sub(r'```.*?```|`[^`\n]+`', '', text, flags=re.S)
        for link in re.findall(r'\[\[([^\]\n]+)\]\]', body):
            target = re.split('[|#]', link)[0].strip().removesuffix('.md')
            if not target and link.startswith('#'):
                continue
            if '/' not in target and names[target] == 1:
                target = next(k for k in pages if k.split('/')[-1] == target)
            elif '/' not in target or target not in pages:
                issues['link'] += 1
                continue
            if key != target:
                (indexed if key == 'index' else incoming).add(target)
        headings = re.findall(r'^#{2,6} (.+)$', body, re.M)
        if len(headings) != len(set(headings)):
            issues['heading'] += 1
        if key == 'index':
            for row in text.splitlines():
                if '[[' in row and re.search(r'\b(v?\d+|gpt|sensenova|claude|gemini)\b', row, re.I):
                    issues['volatile'] += 1
            continue
        meta = text.split('\n---', 1)[0] if text.startswith('---\n') else ''
        fields = dict(re.findall(r'^(\w+):[ \t]*(.*)$', meta, re.M))
        if not {'title','type','created','updated','tags','sources'} <= fields.keys():
            issues['fields'] += 1
        tags = set(re.findall(r'[\w-]+', fields.get('tags','')))
        if not tags or tags - allowed:
            issues['tag'] += 1
        try:
            updated = date.fromisoformat(fields.get('updated', ''))
            date.fromisoformat(fields.get('created', ''))
            if {'project','active'} <= tags and (date.today()-updated).days > 60:
                issues['stale'] += 1
        except ValueError:
            issues['date'] += 1
        if key.startswith('entities/') or fields.get('type') in ('entity','tool'):
            if not headings or headings[0] != 'Current state' or 'History' not in headings:
                issues['current'] += 1
                continue
            section = text.split('## Current state',1)[1].split('\n## ',1)[0]
            verified = re.search(r'^Verified: (\d{4}-\d\d-\d\d) via \S', section, re.M)
            try:
                if not verified or date.fromisoformat(verified[1]) > date.today():
                    issues['verification'] += 1
            except ValueError:
                issues['verification'] += 1
            bullets = re.findall(r'^\s*[-*] (.*)$', section, re.M)
            if not bullets or any(row.split(' ',1)[0] not in {'['+label+']' for label in LABELS} for row in bullets):
                issues['label'] += 1
    for key in pages.keys() - {'index'}:
        if key not in indexed:
            issues['index'] += 1
        if key not in incoming and key != 'me':
            issues['orphan'] += 1
    return issues


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--strict', action='store_true', help='Also fail on advisory stale and orphan findings')
    args = parser.parse_args()
    try:
        result = check(args.root.absolute())
        print(json.dumps({'issues': result, 'count': sum(result.values())}) if args.json else
              'Brain checks: ' + ', '.join(f'{key}={n}' for key,n in sorted(result.items())))
        sys.exit(int(bool(result if args.strict else result.keys() - {'stale','orphan'})))
    except (OSError, ValueError, IndexError, RuntimeError):
        print('Cannot validate published pages safely.', file=sys.stderr)
        sys.exit(2)
