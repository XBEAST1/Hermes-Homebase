<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/NousResearch/hermes-agent/2e77d637ce498629bc1d28f7e6641302a6df151f/apps/docs/public/img/logo-dark.png">
    <img src="https://raw.githubusercontent.com/NousResearch/hermes-agent/2e77d637ce498629bc1d28f7e6641302a6df151f/apps/docs/public/img/logo.png" alt="Hermes Agent logo" width="96">
  </picture>
</p>

# Hermes Homebase

![status: beta](https://img.shields.io/badge/status-beta-orange) ![license: MIT](https://img.shields.io/badge/license-MIT-blue)

Your own AI home server: [Hermes Agent](https://hermes-agent.nousresearch.com/docs), a self-maintaining memory vault, and a monitored Docker stack, built for you by your coding agent.

This blueprint follows the home server I run every day. The Brain templates and jobs reproduce its workflow with your own devices, accounts and data.

> Independent project. Not made by or affiliated with Nous Research.

**Just want the AI brain?** You already have a Linux machine (or a Raspberry Pi) with Hermes? [Start here: phases/05-brain.md](phases/05-brain.md). You get the same brain system, starting empty and filled from your own notes and AIs.

## What you get

| Part | What it does |
|---|---|
| **Docker + [Arcane](https://github.com/getarcaneapp/arcane)** | Docker Engine from Docker's official repo, managed from a web dashboard (containers, stacks, images, volumes). |
| **Monitoring** | [Beszel](https://beszel.dev) (system metrics and alerts), [Dozzle](https://dozzle.dev) (live container logs). Optional: [Uptime Kuma](https://github.com/louislam/uptime-kuma) (uptime checks with phone alerts). |
| **Start page** | [Homepage](https://gethomepage.dev): every service with a live status dot, plus CPU, memory, disk and temperature. |
| **Hermes Agent** | An always-on assistant for Discord, Telegram, the terminal or the web. [Choose a profile](#which-hermes-profile-should-i-use) based on the task. |
| **The brain** | A server-owned Obsidian wiki with a two-way inbox, source receipts, scheduled maintenance and health checks, Syncthing to your devices, and a private Git backup. |

Homebase dashboards and sync are private to your [Tailscale](https://tailscale.com) network. Configured model providers, chat delivery and the private Git host are external services; see [security](docs/security.md).

```mermaid
flowchart TB
    subgraph devices["Your devices"]
        browser["Browser"]
        chatapp["Discord or Telegram"]
        obsidian["Obsidian + Syncthing"]
    end

    subgraph server["Home server: Debian 13, headless"]
        serve["tailscale serve<br/>HTTPS on your tailnet"]
        docker["Docker apps<br/>Homepage, Arcane, Beszel, Dozzle"]
        hermes["Hermes Agent<br/>chat bot, web chat, cron jobs"]
        vault[("~/brain<br/>Obsidian vault")]
        syncthing["Syncthing"]
    end

    backup[("Private git repo")]

    browser -->|Tailscale| serve
    serve --> docker
    serve -->|web chat| hermes
    chatapp <-->|bot| hermes
    hermes -->|brain jobs| vault
    vault <--> syncthing
    syncthing <-->|Tailscale| obsidian
    vault -->|nightly push| backup
```

## Which Hermes profile should I use?

Start with `default` if you're unsure. It can recommend a specialist and give you a short brief to take into that chat.

| Profile | Use it for | Example request |
|---|---|---|
| `default` | Everyday questions, planning and a candid second opinion. | “What should I tackle first this weekend, and why?” |
| `coder` | Building features, finding the cause of a bug and testing the fix. | “Fix the duplicate notifications and add a regression test.” |
| `ops` | Checking device and service health, troubleshooting outages and planning safe maintenance. | “Why is the server running out of disk space? Show me what’s safe to remove.” |
| `researcher` | Comparing options, checking primary sources and explaining trade-offs. | “Which backup option fits my budget? Compare restore times and cite your sources.” |
| `reviewer` | Independently checking code, plans or configuration without editing them. | “Review this backup change. What could cause data loss, and which tests are missing?” |
| `business` | Finding potential clients, qualifying leads and evaluating offers. | “Which of these leads fit our service? Explain why, but don’t contact anyone.” |
| `writer` | Drafting and editing posts, messages and proposals in your voice. | “Turn these release notes into a short launch post for existing users.” |

The [seven Homebase profiles](phases/04-hermes.md#410-homebase-profiles) describe how Hermes should work, not what it can access. All are instructed to ask before deleting anything or making structural configuration changes. Business asks before outreach, and Writer asks before sending, scheduling or publishing.

## How the Brain works

Use [selective capture](prompts/capture-note.md) by default. Approve the exact note before saving it. The cross-profile digest and the notes reporter are opt-in. Leave them paused unless you want that collection. See [upgrade checks](docs/updating.md#brain-accuracy-checks) for existing vaults.

The Brain is a personal Markdown wiki, not a transcript dump. It tracks your preferences, projects, decisions and recent work, with sources you can check. **The Linux server owns the wiki.** Hermes' default profile runs maintenance; its other profiles and tools such as Codex or Claude Code can read the wiki and contribute a new note to `inbox/`, but they do not edit published pages.

### What you need

| Component | Role |
|---|---|
| **Always-on Linux server** | Debian 13 is the reference. Runs the Hermes gateway and cron, Syncthing and Git. It holds `~/brain`, the authoritative vault. Install Hermes with a working model provider; Obsidian, Docker, a GPU and a Raspberry Pi are not required for Brain itself. |
| **Mac or another computer** | Runs Obsidian and Syncthing. Open the mirrored vault (`~/Brain` on the reference Mac) in Obsidian. Phone or tablet readers are optional. |
| **Private device network** | The reference uses Tailscale for Syncthing, with discovery and relays disabled and the admin GUI on loopback. No public sync or Obsidian Sync subscription is needed. |
| **Private Git repo** | GitHub on the reference setup. The server uses a write-enabled SSH deploy key scoped to that repo. It is a backup of published files, not the transport to the Mac and not a full-server backup. |
| **Optional source and alerts** | You can opt in to a read-only report from a Markdown directory you control. It can be on the server or on a separate read-only export with credentials restricted to that directory. Discord receives results and alerts on the reference; Telegram or local-only delivery also works. |

### Where knowledge goes

```mermaid
flowchart LR
    Device["Obsidian / other AIs"] <-->|"two-way intake"| Inbox["Server inbox/"]
    Notes["Optional Markdown directory"] -->|"read-only change report"| Inbox
    Chats["Hermes conversations"] -->|"optional digest"| Inbox
    Inbox -->|"review and claim SHA-256"| Ingest["Default Hermes maintainer"]
    Ingest -->|"updates and cites"| Wiki["Wiki pages + index + log"]
    Ingest -->|"same source bytes + receipt"| Raw["raw/ + _meta/ingestion/"]
    Wiki -->|"receive-only mirror"| Device
    Raw -->|"receive-only mirror"| Device
    Wiki --> Backup[("Private Git backup")]
    Raw --> Backup
```

There are three Syncthing shares. `brain` sends published pages, archives and receipts **server → devices**. `brain-inbox` is **two-way**, so contributions arrive on the server and disappear from the inbox after processing. `brain-obsidian` is also **two-way** for shared themes, plugins and settings; per-device workspace files stay local. The Mac mirror is not a Git checkout. The reference keeps 30 days of synced versions on the client and 30 days for the two-way shares on the server. This is a short-term safety net, not a replacement for Git. Edit an original notes project where it lives. For corrections, review the note locally outside sync and approve the exact text before sharing it with an assistant or adding it to `inbox/`.

| Job | Reference time (UTC) | What it does |
|---|---|---|
| `brain-notes-vault-report` | 9:00 PM daily | First run establishes a baseline. Later runs report added, changed or missing paths from approved technical Markdown folders. No original note body is copied. An unreachable scan does not advance the baseline. |
| `brain-daily-digest` | 10:30 PM daily | Summarizes eligible user/assistant messages across Hermes profiles, with explicit start/end timestamps and a last-success cursor. It excludes tool messages and cron/subagent runs. It uses pattern-based redaction before a model call; that is not a guarantee against all sensitive text. |
| `brain-nightly-ingest` | 11:00 PM daily | Reviews inbox notes, updates supported facts and citations, and archives approved sources unchanged. Blocked inputs stay in the inbox. Each newly ingested source gets a SHA-256 receipt. |
| `brain-backup` | 3:00 AM daily | Commits approved vault paths to the private repo. Unreviewed inbox notes are never staged, and unresolved intake stops the backup rather than publishing partial work. Older commits are not rewritten. |
| `brain-health` | 6:00 AM daily | Quiet if healthy; alerts on failed or stale jobs, lingering intake, interrupted ingest and archive hash drift. |
| `brain-weekly-lint` | Sunday 10:00 AM | Checks links, tags, index, source hashes, stale projects and contradictions. Fixes mechanical issues, but doesn't guess project status. |

The six jobs share one default-profile scheduler lane. New installs can use their own IANA timezone. The notes report and health check do not call a model; the digest and the two agent maintenance jobs do. Codex/Claude transcript harvesting, offline `/ask`, and hardware displays aren't part of this setup.

### What stays in the vault

- `AGENTS.md` tells readers how to cite the wiki and contribute. `SCHEMA.md` sets the editorial rules. Start with `me.md`, `index.md`, and the relevant pages.
- `entities/`, `concepts/`, `comparisons/`, and `queries/` hold the wiki. `concepts/work-activity.md` separates observed work from plans and verified outcomes; a note edit is not evidence of hours worked or a completed task.
- `inbox/` is temporary intake. `raw/` is approved, immutable evidence. `_meta/ingestion/` holds receipts for newly processed notes; older archives may predate receipts. `log.md` records the actions and final source paths. An interrupted claim is reconciled before edits are repeated.
- `_archive/` holds superseded wiki pages; `.obsidian/` holds client settings. The public Homebase repo ships templates and jobs, **not** a live vault, transcripts, credentials or runtime state.

See [Phase 05](phases/05-brain.md) for setup and device pairing, [updating](docs/updating.md#brain-jobs) for existing installs, and [troubleshooting](docs/troubleshooting.md) for interrupted intake or backup problems. Skip first fill or use the [local worksheet](prompts/self-report.md) to review a short dated summary outside sync and approve the exact text before sharing with an assistant or adding it to the inbox. Never share full reports or memory dumps.

## How it works

You install Debian on a spare machine and give a coding agent (Claude Code, Codex, Cursor, Antigravity, Hermes, ...) SSH access and the link to this repo. The agent follows the phase files: it reads the official docs, installs each part, verifies it with concrete checks, and stops to ask you whenever a human is needed (logins, passwords, choices). Progress is saved on the server, so any agent in any new chat can pick up where the last one stopped.

The phases are prompts, not scripts. Agents adapt to version drift; scripts break. Where exact content matters (compose files, config, the brain's job scripts), the repo ships templates.

## Requirements

| | Minimum | Recommended |
|---|---|---|
| CPU | 64-bit x86_64 or arm64, 2 cores | 4+ cores |
| RAM | 4 GB | 8 GB+ (16 GB comfortable) |
| Disk | 64 GB SSD | 128 GB+ SSD |
| Network | Ethernet or stable Wi-Fi | Ethernet with a DHCP reservation |

Good candidates: an old laptop, a mini PC, a Raspberry Pi 5 with 8 GB (arm64, less tested).

Accounts:

- [Tailscale](https://tailscale.com) (free) for private remote access.
- At least one LLM provider for Hermes (API key or a supported subscription login). Free tiers work; more providers mean more fallbacks.
- A git host (e.g. GitHub) with one **private** repo for brain backups.
- Optional: a Discord or Telegram bot for chatting with Hermes from your phone.

Devices: see [Brain requirements](#what-you-need) for desktop readers, optional Mac notes reporting and optional phone or tablet mirrors.

Debian 13 is the supported system. Ubuntu may work but is untested.

## Quick start

1. Follow [phases/00-install-debian.md](phases/00-install-debian.md): install Debian, set up SSH key login (about 30 minutes).
2. Paste this into your coding agent:
   ```
   Set up my home server by following https://github.com/XBEAST1/hermes-homebase/blob/main/AGENT.md. Connect with: ssh <user>@<ip>.
   ```
3. Answer the agent whenever it says "Your turn".

Keep the same coding agent until the end, phase 99. It also installs Hermes and builds the brain, so you do not need to switch to Hermes for the setup. When it is done, Hermes takes over: you chat with it, and it runs the brain's nightly jobs on its own.

**Using Hermes Desktop?** The same chat can run commands on your server or, with your permission, [on your own computer](phases/04-hermes.md#run-commands-on-your-computer-from-desktop-optional).

## Phases

```mermaid
flowchart LR
    p00["00 Install Debian<br/>you"] --> p01["01 Base<br/>SSH, Tailscale"]
    p01 --> p02["02 Docker<br/>and Arcane"]
    p02 --> p03["03 Monitoring<br/>and Homepage"]
    p03 --> p04["04 Hermes<br/>Agent"]
    p04 --> p05["05 Brain"]
    p05 --> p06["06 Optional<br/>extras"]
    p06 --> p99["99 Final<br/>check"]
    shortcut(["Already have Hermes?"]) -.-> p05
```

| Phase | Who | What |
|---|---|---|
| [00 Install Debian](phases/00-install-debian.md) | you | Headless Debian 13, SSH key, passwordless sudo for setup |
| [01 Base](phases/01-base.md) | agent | Updates, network tools, wired EEE policy, timezone, key-only SSH, zram, Tailscale |
| [02 Docker and Arcane](phases/02-docker-arcane.md) | agent | Docker Engine, Arcane dashboard |
| [03 Monitoring](phases/03-monitoring.md) | agent | Beszel, Dozzle, Homepage |
| [04 Hermes](phases/04-hermes.md) | agent | Hermes Agent, providers, chat bot, safety |
| [05 Brain](phases/05-brain.md) | agent | Vault, device sync, evidence intake, six reference jobs, private backup |
| [06 Optional](phases/06-optional.md) | agent | Cockpit, Uptime Kuma, remote folder mounts, Samba share, more devices, Agent Reach, yt-dlp, agent importers, development tools, zsh terminal |
| [99 Final check](phases/99-final-check.md) | agent | Health report and next steps |

## Maintenance tools

Run these from the repository root on your server as the Hermes user.

| Command | What it checks |
|---|---|
| `bash tools/healthcheck.sh` | Server health, including profile prompts when Hermes is installed. |
| `python3 tools/profile_prompts.py` | Which profiles differ from Homebase and whether the identity, description or both changed. |

Neither command replaces your prompts. `INFO` means a difference was found, not that the server is unhealthy. For a new installation, follow [Phase 04](phases/04-hermes.md#410-homebase-profiles). To update selected profiles or recover a backup, see [Updating profile prompts](docs/updating.md#profile-prompts).

## What you will be asked

The agent stops at these points and tells you exactly what to do. Secrets are never pasted into the chat; the agent tells you which file to put them in.

| # | Phase | Why the agent stops | What you do |
|---|---|---|---|
| S1 | 00 | Debian install is physical | Install Debian 13 (no desktop, SSH server), create a user, note the IP |
| S2 | 01 | First questions | Timezone, hostname, modules, chat platform, IP reservation, SSH keys on all devices |
| S3 | 01 | SSH key login | Confirm key login works everywhere before passwords are disabled (asked with S2) |
| S4 | 01 | Tailscale login | Open the login link, approve the machine, enable HTTPS certificates |
| S5 | 02 | Arcane first login | Log in to Arcane, set the admin password |
| S6 | 03 | Beszel pairing | Create the hub admin, copy the agent key where the agent says |
| S7 | 03 | Homepage personalisation | Greeting name, city for weather, bookmarks |
| S8 | 04 | LLM providers | Add API keys or run the provider login the agent shows |
| S9 | 04 | Chat platform and web chat | Create the Discord (or Telegram) bot and enter its token in Hermes' setup; set the web chat password |
| S10 | 05 | Brain git backup | Create a private repo, add the server's deploy key, give the repo URL and your commit name and email |
| S11 | 05 | Client devices | Install Syncthing and Obsidian, share the device ID, accept the three folders, open the vault |
| S12 | 05 | First fill | Skip first fill or review a short dated summary locally outside sync and approve the exact text before sharing with an assistant or adding it to the inbox. Never share full reports or memory dumps. |
| S13 | 99 | Sign-off | Read the final report |

## Security in short

- Services listen on the Tailscale address or localhost only. No port forwarding.
- SSH is key-only after phase 01; root login is off.
- Secrets live in `.env` files with `600` permissions, never in YAML, git or chat.
- Hermes answers only allowlisted chat users, asks before risky commands, and blocks a deny list (force push, piped installers, raw disk writes).
- The brain's job scripts redact keys, emails and account IDs before any model call. They still send (redacted) chat text to the cloud model you choose; know that before you enable them.

Details: [docs/security.md](docs/security.md). Report vulnerabilities as described in [SECURITY.md](SECURITY.md).

## 💬 Contact & Support

* **GitHub:** [@xbeast1](https://github.com/xbeast1)
* **Email:** [xbeast1@proton.me](mailto:xbeast1@proton.me)

## License

[MIT](LICENSE)
