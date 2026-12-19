"""Read private intake boundaries. Missing installed policy must never release a hold."""
import json
import os
from pathlib import Path


def settings(state: Path) -> dict[str, str]:
    path = state / 'scope.json'
    if not path.exists() and not path.is_symlink() and Path(__file__).parent.name != 'scripts':
        return {}
    info = path.stat()
    if (path.resolve() != path.absolute() or not path.is_file() or info.st_nlink != 1
            or info.st_uid != os.getuid() or info.st_mode & 0o777 != 0o600):
        raise ValueError('unsafe scope')
    data = json.loads(path.read_text())
    if not isinstance(data, dict) or not all(isinstance(v, str) for v in data.values()):
        raise ValueError('invalid scope')
    return data
