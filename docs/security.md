# Security

What this setup protects, how, and what it does not.

## Exposure

- Web apps listen on the Tailscale address or on `127.0.0.1`. HTTPS comes from `tailscale serve`, reachable only by devices in your tailnet.
- No router port forwarding. No Tailscale Funnel.
- Open on all interfaces: SSH (22) and Syncthing (22000). Syncthing only talks to devices whose ID you approved; its public discovery and relays are off.
- Optional: the Samba file share (445) listens on the Tailscale address and loopback only, with its own login, and is read-only until you change it.
- `tools/healthcheck.sh` warns about any other port or container published on all interfaces, and about any Funnel route.

## Logins and secrets

- SSH accepts keys only; root cannot log in.
- The passwordless sudo rule from phase 00 is removed in phase 99 (recommended).
- Secrets live in `.env` files with mode `600`: `~/monitoring/.env`, `~/.hermes/.env`. Never in YAML, git or chat. Templates list variable names only (`.env.example`).
- Passwords and API keys are typed by you into the server (Hermes' own prompts, `nano` over SSH), not pasted into an AI chat. If a secret lands in a chat anyway, rotate it.
- Arcane, Beszel, Uptime Kuma and the Hermes web chat each have their own login. Dozzle has none: everyone in your tailnet can read container logs. Fine for a personal tailnet; reconsider before sharing the tailnet.

## Docker socket

Access to `/var/run/docker.sock` equals root on the server.

- Arcane has full access (it manages containers).
- The Beszel agent and Dozzle mount it read-only.
- Homepage never touches it: it reads container status through `docker-socket-proxy`, which allows listing containers and refuses every write (`POST=0`).

## Hermes

- Only allowlisted chat users get answers (`DISCORD_ALLOWED_USERS` or `TELEGRAM_ALLOWED_USERS`); `gateway.allow_all_users` stays `false`.
- `approvals.mode: smart`: a second model approves low-risk commands, blocks dangerous ones and asks you about the rest.
- A deny list applies even with approvals off: recursive `rm` (with or without `-f`), force pushes and `git reset --hard`, piping into a shell, `chmod -R 777`, and destructive disk commands (`dd` to a device, `mkfs`, `wipefs`, `blkdiscard`). Globs match the whole command text (a command that only mentions `rm -rf` is refused too) and `write_file` is not gated: this is a guardrail against the agent's habits, not a sandbox.
- MCP servers you did not write get `trust: untrusted`: every tool call needs approval.
- Daily snapshots of Hermes' state stay on the server (mode 600). They protect against a broken config, not against a dead disk.

## The brain

- `SCHEMA.md` forbids storing passwords, keys, tokens, payment details, account numbers, health information and private contact details. The ingest job is instructed to flag sensitive notes, but that check happens after sync and may involve a provider. Do not rely on it to prevent disclosure.
- The digest targets common credential, contact and identifier patterns before the model call and again on output. Pattern redaction is not a guarantee. The notes-vault reporter does not call a model or copy note text, but its approved change paths are still private Brain data.
- Published vault backups go to a private repo through a write-enabled deploy key scoped to that repo, with host verification configured locally. Inbox files are excluded even when ingest leaves them behind; removing history is a separate operation. Keep secrets out of the two-way inbox too: it is synced to devices, and agent-based review may send its contents to the configured model.

## Upgrade review

Compare the checkout and the running system without changing either. Do not pull, run or resume jobs, or print secrets or note text. Keep the inventory of rules, scripts, jobs, profiles, sync, editor settings and recovery inputs outside Git. Record intended settings and owner exceptions there. Classify differences as server ahead, repo ahead, a parameter, private content or device-local. An unchecked surface is not a match.

The installer does **not** check consent. Without `--without-digest` it can schedule chat summarization. Get explicit approval for all included profiles and model providers, including fallbacks. The optional notes reporter needs separate source approval. See [Phase 05 §5.7](../phases/05-brain.md#57-jobs) before installing, resuming or manually testing either job. Deployment and destructive changes still need separate approval.

First fill is optional. Draft a short dated summary locally outside sync, in your own editor, and review it yourself first. Skip first fill to leave registrations unchanged and add no note. For every contribution, approve the exact text before sharing with an assistant or adding a new note to the synced inbox. Review and approve again if the text or recipients change. A contribution syncs to your devices and may reach the configured model and its fallbacks. Never direct anyone to save full reports, transcripts, notes exports or memory dumps. A model checking for sensitive data has already received the input.

## Known trade-offs

- The nightly digest and ingest use the configured model provider; only the digest applies its own pattern redaction. Skip chat summarization if you don't want that input sent, or configure a local model for the relevant jobs. The notes report and status check do not use a model.
- Everything runs on one machine. A dead disk loses the containers' data (Arcane, Beszel history, Kuma). The brain survives in its git repo and on your devices; back up the rest yourself if it matters.
- Monitoring that runs on the server cannot report the server itself being offline. Use a free outside checker for that.

## Reporting a vulnerability

See [SECURITY.md](../SECURITY.md).
