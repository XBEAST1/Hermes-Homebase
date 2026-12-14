#!/usr/bin/env python3
"""Assign Homebase avatars when profiles appear and preserve later selections."""
import argparse
import fcntl
import hashlib
import json
import os
import tempfile
import time
from pathlib import Path

HERMES = Path(os.environ.get("HERMES_ROOT", Path.home() / ".hermes"))
AVATARS = HERMES / "avatars"
STATE = AVATARS / "assigned.json"
ROSTER = {
    "default": "01-teal.png",
    "coder": "02-blue.png",
    "business": "05-sepia.png",
    "researcher": "04-purple.png",
    "writer": "03-amber.png",
    "ops": "06-slate.png",
    "reviewer": "07-grey.png",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def profiles():
    """(name, home) for default and every profile directory, oldest first."""
    found = [("default", HERMES, 0.0)]
    root = HERMES / "profiles"
    if root.is_dir():
        for d in root.iterdir():
            if d.is_dir() and ((d / "config.yaml").exists() or (d / "profile.yaml").exists()):
                found.append((d.name, d, d.stat().st_mtime))
    found.sort(key=lambda p: (p[0] != "default", p[2], p[0]))
    return [(name, home) for name, home, _ in found]


def replace_contents(path, contents):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temporary = Path(tmp.name)
        try:
            tmp.write(contents)
            tmp.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def assign(apply_roster=False):
    pictures = {p.name: p for p in sorted(AVATARS.glob("*.png")) if p.is_file()}
    current = profiles()
    if apply_roster:
        missing = sorted(ROSTER[name] for name, _ in current if name in ROSTER and ROSTER[name] not in pictures)
        if missing:
            raise SystemExit("Missing Homebase avatars: " + ", ".join(missing))
    if not pictures:
        return
    by_digest = {digest(p): name for name, p in pictures.items()}
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    names = {name for name, _ in current}
    state = {name: pic for name, pic in state.items() if name in names}

    for name, home in current:
        avatar = home / "assets" / "avatar.png"
        current_picture = by_digest.get(digest(avatar)) if avatar.is_file() else None
        preferred = ROSTER.get(name)
        if apply_roster and preferred:
            picture = preferred
        elif current_picture:
            state[name] = current_picture
            continue
        elif name in state:
            # This profile already received an avatar and can have a custom replacement.
            continue
        else:
            reserved = set(ROSTER.values()) | set(state.values())
            picture = preferred if preferred in pictures else next(
                (p for p in pictures if p not in reserved), None
            )
            if picture is None:
                continue

        avatar.parent.mkdir(parents=True, exist_ok=True)
        if current_picture != picture:
            replace_contents(avatar, pictures[picture].read_bytes())
            print(f"{name}: {picture}")
        state[name] = picture

    replace_contents(STATE, (json.dumps(state, indent=2) + "\n").encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wait", default="0", help="comma-separated delays before assignment passes")
    parser.add_argument("--apply-roster", action="store_true", help="restore the chosen avatars for the seven Homebase profiles")
    args = parser.parse_args()
    if not AVATARS.is_dir():
        if args.apply_roster:
            parser.error(f"avatar directory does not exist: {AVATARS}")
        return
    for wait in args.wait.split(","):
        time.sleep(float(wait))
        with (AVATARS / ".assignment.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            assign(args.apply_roster)


if __name__ == "__main__":
    main()
