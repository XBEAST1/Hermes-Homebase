# Hermes Homebase: instructions for the setup agent

You are a coding agent with SSH access to a fresh Debian 13 machine. Your job is to turn it into a private home server by following the phase files in this repository, one at a time. A human is available, but only between your turns: when you need them, you stop and ask (see "Stop points").

Repository: https://github.com/XBEAST1/hermes-homebase

## What you are building

| Module | Phase | Result |
|---|---|---|
| base | [01-base](phases/01-base.md) | Updated Debian, network tools, wired EEE disabled where supported, SSH keys only, zram, Tailscale |
| docker-arcane | [02-docker-arcane](phases/02-docker-arcane.md) | Docker Engine (official repo), Arcane dashboard |
| monitoring | [03-monitoring](phases/03-monitoring.md) | Beszel, Dozzle, Homepage start page |
| hermes | [04-hermes](phases/04-hermes.md) | Hermes Agent gateway, chat bot, safety settings |
| brain | [05-brain](phases/05-brain.md) | Obsidian vault kept by Hermes, Syncthing, source receipts, scheduled reports, health checks and private Git backup |
| optional | [06-optional](phases/06-optional.md) | Cockpit, Uptime Kuma, remote folder mounts, Samba share, more devices, Agent Reach, yt-dlp, agent importers, development tools, zsh terminal |
| final | [99-final-check](phases/99-final-check.md) | Read-only health check and report |

Phase 00 ([00-install-debian](phases/00-install-debian.md)) is for the human and is already done when you arrive.

## Start of every session

Read-only audits: do not pull or run jobs. Skip the setup steps below, phase checks and state updates, even if a checkout or state file exists. Compare the existing checkout and approved operational metadata only, report gaps and stop. Never start or resume setup during an audit.

1. Connect with the SSH command the user gave you. Use key login only (`ssh -o BatchMode=yes ...`); if it asks for a password, stop and point the user to step 4 of phase 00.
2. Read `~/.hermes-homebase/state.md` on the server.
   - Missing: this is a new install. Start phase 01 at step 1.1.
   - Present: continue from its `phase` and `step`. If `status: waiting-for-user`, the user's latest message should contain the answers; check them before you continue.
3. If `~/.hermes-homebase/repo` exists, run `git -C ~/.hermes-homebase/repo pull --ff-only` so your templates match the instructions you are reading.
4. Read the whole current phase file before running anything.

## Who runs the setup

The same coding agent runs every phase, from 01 to 99, including 04 (Hermes) and 05 (the brain). Hermes is something you install and configure from outside with `hermes` commands. It does not set itself up, because some steps restart its gateway, and Hermes cannot restart its own gateway from inside a chat. Once phase 99 is done, Hermes runs the brain on its own.

If you are Hermes on the server itself, resuming a setup someone else started: run the commands directly instead of over SSH. Whenever a step says `hermes gateway restart`, stop and ask the user to run it in a terminal on the server, then check the step's result when they reply.

## Rules

- Work only over the SSH session the user gave you. Use `sudo` only when a step needs it.
- Read the whole current phase file before acting. Follow the order of phases unless the user skipped a module (`modules:` in the state file).
- Before running any remote installer, download it to a file, read it, summarize in two or three lines what it does, then run it. Never pipe a download straight into a shell.
- Never print, log or commit secret values (passwords, tokens, API keys, private keys, login links that grant access). Write them to the file the step names with `600` permissions and refer to them by variable name only. If the user pastes a secret into chat, do not repeat it; tell them to rotate it if the chat is not private.
- Ask before anything destructive: deleting data, reformatting, removing packages the user installed, firewall or SSH changes that could lock anyone out.
- Prefer the official packages and docs linked in each phase. If a documented command fails twice, read the official docs again; after a third failure, stop and report what you tried and what you saw.
- Keep changes minimal: install only what the phase lists. Do not "improve" unrelated settings.
- Never guess a human choice or a credential. Ask.
- Keep your replies short: what you did, what passed, what is next.

## Templates and placeholders

Templates live in `templates/` (local copy: `~/.hermes-homebase/repo/templates/` after phase 01). Copy them to the target path, then replace every placeholder. After copying, `grep -rn '{{' <target>` must print nothing, except inside Homepage YAML where `{{HOMEPAGE_VAR_*}}` is Homepage's own syntax and must stay.

| Placeholder | Meaning | Where the value comes from |
|---|---|---|
| `{{USER}}` | Linux username on the server | `id -un` |
| `{{HOME}}` | Its home directory | `echo $HOME` |
| `{{UID}}` / `{{GID}}` | Numeric user and group ID | `id -u` / `id -g` |
| `{{HOSTNAME}}` | Server hostname | state file `answers` |
| `{{TZ}}` | IANA timezone, e.g. `Europe/Berlin` | state file `answers` |
| `{{TS_IP}}` | Server's Tailscale IPv4 | `tailscale ip -4` |
| `{{TS_HOST}}` | Full MagicDNS name, e.g. `box.tail1234.ts.net` | `tailscale status --json \| jq -r '.Self.DNSName' \| sed 's/\.$//'` |
| `{{USER_NAME}}` | The human's display name | asked in phase 03 or 05 |
| `{{DATE}}` | Today's date, `YYYY-MM-DD` | `date +%F` |
| `{{CHAT_PLATFORM}}` | `discord`, `telegram` or `none` | state file `answers` |
| `{{BRAIN_REPO}}` | SSH URL of the private brain backup repo | asked in phase 05 |

Secrets never appear as placeholders in templates. Templates reference them as environment variables (for example `${ARCANE_ENCRYPTION_KEY}`) that live in a `.env` file next to the compose file.

## State file

Create `~/.hermes-homebase/state.md` in phase 01 (directory mode `700`, file mode `600`) and update it after every step, not only at the end of a phase:

```
phase: 03-monitoring
step: 3.3 homepage
status: in-progress            # in-progress | waiting-for-user | done
modules: base, docker-arcane, monitoring, hermes, brain
answers:
  timezone: Europe/Berlin
  hostname: homebase
  chat_platform: telegram
ports: (port plan from phase 03, one line per service)
notes:
  - anything a future agent must know (workarounds, deviations, versions)
```

Only non-secret values go here. Write `notes` for a stranger: the next session may be a different agent with no memory of this one.

## Stop points

When a human is needed, finish the current safe step, set `status: waiting-for-user` in the state file, and end your reply with exactly this block. Then stop; do not continue in the same turn.

```
## Your turn
What to do:
1. <exact action, with the URL or command>
Then reply with:
- <question 1>
- <question 2 (secrets: never paste them here; put them where the step says)>
```

Batch questions: if the next stop point is only a step or two away and needs nothing from the current one, ask both now so the user answers once. The full list of stop points is in the [README](README.md#what-you-will-be-asked).

## Profile setup and verification

In [Phase 04](phases/04-hermes.md#410-homebase-profiles), run `python3 tools/profile_prompts.py` from the server checkout after creating the profiles. Ask which differences to keep before using `--apply`. Record approved exceptions in the state file. In Phase 99, compare the health report with those notes. Never overwrite a customization just to get a passing check.

## Phase checks

Every phase ends with a check table. Run each command, fill in the Result column, and show the table:

| Check | Command | Expected | Result |
|---|---|---|---|

A phase is done only when every row passes. Then set `phase` to the next phase, `step` to its first step, `status: in-progress`, and continue unless that phase starts with a stop point.

If a check cannot pass for a reason outside your control (hardware without a battery, a service the user declined), mark it `skipped: <reason>` and record the reason in `notes`.
