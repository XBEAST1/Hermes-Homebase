#!/usr/bin/env python3
"""Check Homebase identities. Replace only explicitly selected profiles after backup."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import tempfile

TEMPLATES = Path(__file__).resolve().parents[1] / "templates/hermes"
ROLES = json.loads((TEMPLATES / "roles.json").read_text(encoding="utf-8"))


def hermes(*args):
    # Pin default: a sticky specialist can otherwise receive Default's description.
    return subprocess.check_output(["hermes", "-p", "default", *args], text=True,
                                   stdin=subprocess.DEVNULL).rstrip("\n")


def describe(name, value=None):
    if value is None:
        return hermes("profile", "describe", name)
    return hermes("profile", "describe", name, "--text", value)


def snapshot(home):
    files = {}
    for filename in ("SOUL.md", "profile.yaml"):
        path = home / filename
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(f"Not a regular file: {path}")
        files[filename] = path.read_bytes() if path.exists() else None
    return files


def sync(root, names, *, apply):
    changes = {}
    for name in names:
        if name not in ROLES or not name.isascii() or not name.isalpha():
            raise ValueError("Unknown profile")
        home = root if name == "default" else root / "profiles" / name
        config = home / "config.yaml"
        if home.resolve() != home or config.is_symlink() or not config.is_file():
            raise ValueError(f"Missing or linked profile: {home}")
        expected = (TEMPLATES / "soul" / f"{name}.md").read_bytes()
        if not expected.strip() or not ROLES[name].strip():
            raise ValueError(f"Empty template or description: {name}")
        current = snapshot(home)
        fields = []
        if current["SOUL.md"] != expected:
            fields.append("SOUL.md")
        if describe(name) != ROLES[name]:
            fields.append("description")
        if fields:
            changes[name] = (home, current, expected, fields)
        print(f"{name}: " + ("differs: " + ", ".join(fields) if fields else "OK"))
    if not changes or not apply:
        return not changes

    backups = root / "backups"
    if backups.is_symlink():
        raise ValueError("Refusing a linked backup directory")
    backups.mkdir(mode=0o700, exist_ok=True)
    prefix = datetime.now().strftime("profile-prompts-%Y%m%d-%H%M%S-")
    backup = Path(tempfile.mkdtemp(prefix=prefix, dir=backups))
    print(f"Backup: {backup}", flush=True)
    for name, (_, current, _, _) in changes.items():
        saved = backup / name
        saved.mkdir(mode=0o700)
        for filename, data in current.items():
            if data is not None:
                (saved / filename).write_bytes(data)
        if snapshot(saved) != current:
            raise OSError(f"Backup verification failed: {name}")

    for name, (home, current, expected, fields) in changes.items():
        if home.resolve() != home or snapshot(home) != current:
            raise ValueError(f"Profile changed during review: {name}")
        if "SOUL.md" in fields:
            with tempfile.NamedTemporaryFile(dir=home, delete=False) as tmp:
                tmp.write(expected)
            os.replace(tmp.name, home / "SOUL.md")
        if "description" in fields:
            describe(name, ROLES[name])
    return sync(root, changes, apply=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--apply", nargs="+", choices=ROLES, help="replace only these approved profiles")
    args = parser.parse_args()
    try:
        root = Path.home() / ".hermes"
        # Starting Hermes can seed a missing SOUL.md, even for a config read.
        if root.is_symlink() or any((root / f).is_symlink() or not (root / f).is_file()
                                    for f in ("config.yaml", "SOUL.md")):
            parser.error("Check the default home, config.yaml and SOUL.md before running Hermes")
        root = root.resolve()
        if Path(hermes("config", "path")).resolve() != root / "config.yaml":
            parser.error("Run as the server owner with the standard default Hermes home")
        ok = sync(root, args.apply or ROLES, apply=bool(args.apply))
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
