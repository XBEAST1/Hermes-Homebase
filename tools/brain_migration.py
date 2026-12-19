"""Stage approved reference rules and private rollback copies. Never write to the vault."""
import json
import os
from pathlib import Path
import re
import tempfile

def read(path: Path, *, private: bool = False) -> bytes:
    if path.resolve(strict=True) != path or not path.is_file() or path.stat().st_size > 16000000:
        raise ValueError('unsafe file')
    with open(path, 'rb', opener=lambda p, flags: os.open(p, flags | os.O_NOFOLLOW)) as stream:
        info = os.fstat(stream.fileno())
        if info.st_uid != os.getuid() or info.st_nlink != 1 or (private and info.st_mode & 0o777 != 0o600):
            raise ValueError('unsafe owner or mode')
        return stream.read()


def private_dir(path: Path) -> None:
    if (path.resolve(strict=True) != path or not path.is_dir() or path.stat().st_uid != os.getuid()
            or path.stat().st_mode & 0o077):
        raise ValueError('unsafe private directory')


def save(path: Path, data: bytes) -> None:
    with path.open('xb') as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(data)
    if read(path, private=True) != data:
        raise ValueError('backup mismatch')


def snapshot(home: Path) -> Path:
    root = home / 'brain'
    backups = home / '.hermes/backups'
    private_dir(backups)
    if root.resolve(strict=True) != root:
        raise ValueError('linked root')
    paths = [root / name for name in ('AGENTS.md','SCHEMA.md','me.md','index.md')]
    for folder in ('entities','concepts','queries','comparisons'):
        directory = root / folder
        if directory.is_symlink():
            raise ValueError('linked folder')
        paths.extend(p for p in directory.glob('*.md') if not p.name.startswith('.'))
    out = Path(tempfile.mkdtemp(dir=backups, prefix='brain-migration-'))
    for path in paths:
        target = out / path.relative_to(root)
        target.parent.mkdir(mode=0o700, exist_ok=True)
        save(target, read(path))
    return out


TEMPLATES = Path(__file__).resolve().parents[1] / 'templates/brain'

def main() -> None:
    if not TEMPLATES.is_dir():
        raise ValueError('stage from the reviewed checkout only')
    home = Path.home()
    h = home / '.hermes'
    state = h / 'state/brain'
    private_dir(state)
    if (state / 'pending-ingest.json').exists():
        raise ValueError('pending intake')
    out = snapshot(home)
    print('Verified snapshot:', out.name)
    stage = state / 'migration-v2'
    stage.mkdir(mode=0o700)
    values = json.loads(read(h / 'brain-values.json', private=True))
    for name in ('AGENTS.md', 'SCHEMA.md'):
        data = re.sub(rb'{{([A-Z_]+)}}', lambda m: values[m[1].decode().lower()].encode(), read(TEMPLATES / name))
        save(stage / name, data)
    save(stage / 'approved', b'v2\n')


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['--snapshot']:
        print('Verified snapshot:', snapshot(Path.home()).name)
    elif sys.argv[1:] == ['--stage']:
        main()
    else:
        raise SystemExit('Choose --stage or --snapshot')
