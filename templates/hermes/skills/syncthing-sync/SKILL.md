---
name: syncthing-sync
description: Move files between a workstation and the agent host with Syncthing folders.
category: autonomous-ai-agents
author: Hermes Homebase
---

# Syncthing folders between a workstation and the agent host

Use a Syncthing folder for anything the agent host must have continuously, including while the workstation is asleep. Unlike an on-demand connection, the agent host keeps its own complete copy and the agent keeps working against it when the workstation is gone.

Both ends run Syncthing as the same account and are already paired (phase 05), so a new folder is a config change: no sudo, no service restart, no new credentials. Drive it through the REST API on `127.0.0.1:8384`; never hand-edit `config.xml`.

- **Direction:** workstation `sendonly` + agent host `receiveonly` gives one-way sync with the workstation as the only writer. Don't sync into a directory the agent writes to; receive-only turns every local write into drift.
- **`.stignore` is per-device** and does not travel with the folder, so every device needs its own copy of the patterns.
- **A folder synced this way and then read by Hermes** needs `skills.external_dirs` pointing at it. Load the `hermes-agent` skill and read its skills-across-profiles reference.

Full recipe (create, scan and verify calls, field names, junk patterns, cleanup, the v1/v2 field-name trap): `references/syncthing.md`.

## Remote file access rules

These apply to any channel that reaches another computer's files: a Syncthing folder, a network share, or a mount.

- **Scope to work folders, never the whole home.** A whole-home channel puts the other machine's dotfiles and app data within reach of the agent host, so a compromise of either side reaches the other. Name the folders, and confirm the scope aloud for security-sensitive work.
- **Keep the remote-access credential separate from service credentials.** A key or account used to reach the workstation is that channel's identity and nothing else. Never register it with GitHub or another service: revoking it for that service then breaks the file channel too. The agent host pushes with its own SSH key (`ssh -T git@github.com` identifies the account).
- **Run git where the auth lives.** Prefer `ssh <ws> 'git -C ~/proj …'` so auth material stays on the workstation and its credential helpers still apply; the same command on the agent host reaches for the agent host's identity and fails or commits under the wrong author. Quote the repo path and every argument (an unquoted `"… $*"` re-splits commit messages, and an unquoted path breaks on folders like `My Projects`).
- **A mounted channel needs a systemd user unit that actually retries.** Use `Restart=on-failure` with a short `RestartSec`, `After=network-online.target`/`Wants=network-online.target`, and `StartLimitIntervalSec=0` in `[Unit]` (systemd ignores it in `[Service]`). Make the mount script exit non-zero only when *nothing* mounted, so a boot-time race with Tailscale retries instead of being treated as success, but a partial result stays up. An `ExecStop` must unmount each submount and quote names with spaces (`for m in %h/<root>/*/; do mountpoint -q "$$m" && fusermount3 -u "$$m"; done; true`). Confirm `loginctl show-user <u>` reports `Linger=yes` or the unit will not start at boot on a headless host.

## Pitfalls

- **Both peers must be online for sync to progress.** Syncthing is not store-and-forward, so a sleeping workstation stalls sync. That is the trade-off to state up front: the agent host keeps the last complete copy, but new files wait.
- **Do not sync a `.git` directory.** Two clones of one repo push and pull to each other; one repo synced between two machines produces conflicts in git's own metadata.
- **Verifying by folder state alone is not proof.** Count the files that actually arrived on disk and confirm the consuming user can read them.

## Before reporting done

Before you say this worked, open what you produced and check it against what was asked. If you cannot open it, you did not do it. Report what you actually found, not what you intended.
