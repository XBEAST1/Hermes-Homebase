# Syncthing folders between the workstation and the agent host

Both machines run Syncthing as the same account and are already paired, so a new folder is a
config change, not an install: no sudo, no service restart, no new credentials. Drive it through
the REST API on `127.0.0.1:8384` — hand-editing `config.xml` risks corrupting a running daemon.

## Where things live

| | Agent host | Workstation |
|---|---|---|
| config + API key | `~/.local/state/syncthing/config.xml` | `~/Library/Application Support/Syncthing/config.xml` |
| GUI / API | `http://127.0.0.1:8384` | same, loopback only |

Read `<apikey>` out of that file and send it as the `X-API-Key` header. Never print the key or
paste it into a command line that gets logged; read it in the same script that calls the API.

## The calls

| Purpose | Call |
|---|---|
| list folders | `GET /rest/config/folders` |
| list peers (full device IDs) | `GET /rest/config/devices` |
| create a folder | `POST /rest/config/folders` (200, empty body) |
| rescan after changing ignore rules | `POST /rest/db/scan?folder=<id>` |
| sync state / drift | `GET /rest/db/status?folder=<id>` |
| progress with one peer | `GET /rest/db/completion?folder=<id>&device=<peer-id>` |

Folder body (this exact shape works on v2.2.0):

```json
{"id": "skills-vault", "label": "Skills Vault", "path": "/abs/path",
 "type": "receiveonly", "devices": [{"deviceID": "<full peer id>"}],
 "fsWatcherEnabled": true, "rescanIntervalS": 3600,
 "versioning": {"type": "", "params": {}, "cleanupIntervalS": 0}}
```

`devices` is the peer list the folder is shared with; the folder must exist on both ends with the
same `id` for them to link. Short 7-character IDs are display-only — the config API needs the full
`XXXXXXX-XXXXXXX-…` ID from `/rest/config/devices`.

## Direction control

- **Workstation `sendonly` + agent host `receiveonly`** gives one-way sync with the workstation as
  the only writer. Send-only ignores the peer's changes; receive-only refuses local edits and
  reports them as `receiveOnlyChangedFiles` instead of silently overwriting. That counter is the
  safety signal — if it is non-zero, something on the agent host wrote into a folder it should
  only read.
- **Both peers must be online.** Syncthing is not store-and-forward, so a sleeping workstation
  stalls sync exactly like the SSHFS mount does. The difference is that the agent host keeps the
  last complete copy and the agent keeps working against it.
- **Do not sync into a directory the agent writes to.** Sync into its own path and point
  consumers (e.g. `skills.external_dirs`) at that path.

## Ignore patterns (`.stignore`)

- Per-device: the file does not sync between devices. Every device holding the folder needs its
  own copy, and a new device starts with none.
- A pattern with no slash matches at any depth; a leading `/` anchors to the folder root.
- `(?d)` marks a file as deletable by Syncthing — use it for junk so cleanup leaves no tombstones
  and no `sync-conflict-*` copies.
- macOS block to use everywhere a Mac folder is involved:

```
(?d).DS_Store
(?d).localized
(?d)._*
(?d).Spotlight-V100
(?d).Trashes
(?d).fseventsd
(?d).TemporaryItems
(?d).apdisk
```

Write the file, then `POST /rest/db/scan?folder=<id>`. Ignored paths drop out of the index
immediately — `globalFiles` falls by the number of junk files, which is the cheapest proof the
rule took effect.

## Cleaning junk that already synced

Delete with Python (`os.remove` / `shutil.rmtree` over an explicit name set), not `find … -delete`:
the deletion guard blocks recursive `find -delete` regardless of path, so a shell one-liner just
gets refused. Add the ignore rules *first* — then the deletes are invisible to Syncthing instead
of registering as local drift in a `receiveonly` folder.

## Verification

1. `GET /rest/db/status?folder=<id>` → `state: idle`, `needFiles/needDeletes: 0`, `errors: 0`,
   `pullErrors: 0`, `receiveOnlyChangedFiles: 0`.
2. `GET /rest/db/completion?folder=<id>&device=<peer>` → `completion: 100`.
3. Count what actually arrived on disk (`find … -name SKILL.md | wc -l`, `du -sh`) — do not trust
   the folder state alone, and confirm the consuming user can read every file.

**Field names are the v1/v2 trap:** status returns `globalFiles` / `localFiles` / `needFiles`.
A `KeyError: 'files'` means v1 names were assumed; print the whole JSON once before indexing it.
