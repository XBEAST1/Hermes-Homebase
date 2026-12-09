#!/usr/bin/env python3
"""Give every Hermes profile its own avatar from the Hermes Homebase set.

The main (default) agent gets the first picture; each profile created later gets
the next unused one, in creation order. A profile is assigned once: if the user
changes its avatar afterwards, that choice is kept. Deleting a profile frees its
picture; renaming a profile keeps it. Profiles beyond the size of the set keep
Hermes' generated avatar.

Runs from hermes-profile-avatars.path whenever ~/.hermes/profiles changes, and
once at setup. Usage: profile_avatars.py [--wait SECONDS[,SECONDS...]]
With several waits it runs one pass after each, because creating a profile takes a
while and the path unit does not fire again while this script is still running.
"""
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

HERMES = Path(os.environ.get("HERMES_ROOT", Path.home() / ".hermes"))
AVATARS = HERMES / "avatars"
STATE = AVATARS / "assigned.json"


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


def assign():
    pictures = sorted(p for p in AVATARS.glob("*.png") if p.is_file())
    if not pictures:
        return
    by_digest = {digest(p): p.name for p in pictures}
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    current = profiles()
    names = {name for name, _ in current}
    state = {name: pic for name, pic in state.items() if name in names}

    for name, home in current:
        if name in state:
            continue
        avatar = home / "assets" / "avatar.png"
        # A renamed profile, or one set up by hand, already wears a picture from the set.
        if avatar.exists() and digest(avatar) in by_digest:
            state[name] = by_digest[digest(avatar)]
            continue
        used = set(state.values())
        free = [p for p in pictures if p.name not in used]
        if not free:
            continue
        avatar.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(free[0], avatar)
        state[name] = free[0].name
        print(f"{name}: {free[0].name}")

    STATE.write_text(json.dumps(state, indent=2) + "\n")


def main():
    waits = ["0"]
    if "--wait" in sys.argv:
        waits = sys.argv[sys.argv.index("--wait") + 1].split(",")
    for wait in waits:
        time.sleep(float(wait))
        assign()


if __name__ == "__main__":
    main()
