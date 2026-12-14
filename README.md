# Hermes Homebase

![status: beta](https://img.shields.io/badge/status-beta-orange) ![license: MIT](https://img.shields.io/badge/license-MIT-blue)

Your own AI home server: [Hermes Agent](https://hermes-agent.nousresearch.com/docs), a self-maintaining memory vault, and a monitored Docker stack, built for you by your coding agent.

This is the blueprint of the home server I run every day. Every phase, template and job script in this repo comes from that machine and was tested on it, so following it gives you the same setup, including the same AI brain.

> Independent project. Not made by or affiliated with Nous Research.

**Just want the AI brain?** You already have a Linux machine (or a Raspberry Pi) with Hermes? [Start here: phases/05-brain.md](phases/05-brain.md). You get the same brain system, starting empty and filled from your own notes and AIs.

## What you get

| Part | What it does |
|---|---|
| **Docker + [Arcane](https://github.com/getarcaneapp/arcane)** | Docker Engine from Docker's official repo, managed from a web dashboard (containers, stacks, images, volumes). |
| **Monitoring** | [Beszel](https://beszel.dev) (system metrics and alerts), [Dozzle](https://dozzle.dev) (live container logs). Optional: [Uptime Kuma](https://github.com/louislam/uptime-kuma) (uptime checks with phone alerts). |
| **Start page** | [Homepage](https://gethomepage.dev): every service with a live status dot, plus CPU, memory, disk and temperature. |
| **Hermes Agent** | An always-on personal AI agent you can talk to from Discord, Telegram, the terminal or the web. |
| **The brain** | An Obsidian vault that Hermes maintains as an LLM Wiki: it reads your notes and chats every night, updates the wiki, backs it up to a private git repo, and syncs it to your devices with Syncthing. Any AI can read it through one `AGENTS.md` file. |

Everything is private: services listen only on your [Tailscale](https://tailscale.com) network, nothing is exposed to the internet.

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

## How the brain works

The brain is the heart of Homebase: a personal wiki about you (who you are, your projects, tools, preferences and what you worked on) that Hermes keeps up to date by itself. Hermes reads it before answering personal questions, and any other AI can read it too.

It follows three rules:

- **One writer.** Only Hermes' brain jobs edit wiki pages. You, your other AIs and normal Hermes chats only drop notes into `inbox/`. That keeps the wiki consistent, and every fact traceable to a source.
- **Nothing is lost.** After a note is read, it moves unchanged to `raw/YYYY/MM/`, and every page lists the sources it came from. Contradictions are kept side by side with their dates instead of being overwritten.
- **No secrets.** A note that contains passwords, keys or account numbers is not ingested. It stays in `inbox/` and the job tells you about it.

### Where knowledge comes from and where it goes

```mermaid
flowchart TD
    you["You<br/>notes written in Obsidian"] --> inbox
    ais["Your other AIs<br/>ChatGPT, Claude, Codex, ..."] --> inbox
    chats["Your Hermes chats<br/>all profiles"] -->|"22:30 brain-daily-digest<br/>keys and emails redacted"| inbox

    inbox["inbox/<br/>new notes"] -->|"23:00 brain-nightly-ingest"| ingest{"Hermes with the llm-wiki skill<br/>follows SCHEMA.md"}
    ingest -->|creates and updates| pages["Wiki pages<br/>me, projects, people, topics, tools,<br/>work activity, index, log"]
    ingest -->|moves the note, unchanged| raw[("raw/YYYY/MM<br/>original sources")]
    ingest -->|secrets found| blocked["Stays in inbox/<br/>logged as blocked"]

    lint["Sunday 10:00 brain-weekly-lint"] -->|"fixes links, tags, index<br/>asks you questions"| pages

    pages -->|"03:00 brain-backup"| backup[("Private git repo")]
    pages -->|"Syncthing, read-only"| obsidian["Obsidian on your devices"]
    pages -->|"read before personal questions"| readers["Hermes and any AI<br/>through AGENTS.md"]
```

### One day in the brain

```mermaid
sequenceDiagram
    actor You
    participant Inbox as inbox/
    participant Hermes
    participant Wiki as Wiki pages
    participant Repo as Private repo

    You->>Inbox: drop notes, any device, any time
    Note over Hermes: 22:30 brain-daily-digest
    Hermes->>Inbox: one note summarizing the day's chats
    Note over Hermes: 23:00 brain-nightly-ingest
    Hermes->>Inbox: read each note, oldest first
    Hermes->>Wiki: create or update pages, index, log
    Hermes->>Hermes: archive each note to raw/YYYY/MM
    Hermes-->>You: short report in chat, only when it did something
    Note over Hermes: 03:00 brain-backup
    Wiki->>Repo: commit and push
    Note over Hermes: Sunday 10:00 brain-weekly-lint
    Hermes->>Wiki: fix broken links, tags, index
    Hermes-->>You: open issues and questions for you
```

| Job | When | Kind | What it does |
|---|---|---|---|
| `brain-daily-digest` | 22:30 | script | Summarizes the last 24 hours of Hermes chats (every profile) into one inbox note. Silent unless it fails. |
| `brain-nightly-ingest` | 23:00 | agent | Turns inbox notes into wiki pages, updates `index.md`, `log.md`, `me.md` and the work-activity log, archives the notes to `raw/`. Reports in chat only when it did something. |
| `brain-weekly-lint` | Sunday 10:00 | agent | Checks links, tags, stale projects and contradictions, fixes the safe issues, and ends with questions for you. |
| `brain-backup` | 03:00 | script | Commits and pushes the vault to your private repo. Silent unless it fails. |

Times are in your timezone. The jobs run on your cheap cron model with Hermes' fallback chain, so one provider outage does not stop the night's run.

### What is inside the vault

```
~/brain
├── AGENTS.md      how any AI reads the brain and adds notes
├── SCHEMA.md      the rules Hermes follows when it edits the wiki
├── index.md       catalog of every page
├── log.md         what every job did, and when
├── me.md          short profile of you (under 400 words)
├── entities/      projects, people, organizations, tools
├── concepts/      topics, plus work-activity.md (dated log of your work)
├── comparisons/   side-by-side analyses
├── queries/       saved answers worth keeping
├── inbox/         new notes waiting for the nightly ingest
├── raw/           original sources, never edited
├── _archive/      superseded pages
└── .obsidian/     shared Obsidian settings
```

On your devices the wiki is read-only: Syncthing sends `inbox/` and the Obsidian settings both ways, and everything else only from the server. To change something, write a note into `inbox/` or tell Hermes in chat; the next ingest updates the pages.

To fill an empty brain, phase 05 asks your other AIs what they know about you with one prompt ([prompts/self-report.md](prompts/self-report.md)), and digests your past Hermes chats.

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

Devices: at least one computer with [Obsidian](https://obsidian.md) and [Syncthing](https://syncthing.net) to read the brain. Phones are optional (Syncthing-Fork on Android, Mobius Sync on iOS).

Debian 13 is the supported system. Ubuntu may work but is untested.

## Quick start

1. Follow [phases/00-install-debian.md](phases/00-install-debian.md): install Debian, set up SSH key login (about 30 minutes).
2. Paste this into your coding agent:
   ```
   Set up my home server by following https://github.com/XBEAST1/hermes-homebase/blob/main/AGENT.md. Connect with: ssh <user>@<ip>.
   ```
3. Answer the agent whenever it says "Your turn".

Keep the same coding agent until the end, phase 99. It also installs Hermes and builds the brain, so you do not need to switch to Hermes for the setup. When it is done, Hermes takes over: you chat with it, and it runs the brain's nightly jobs on its own.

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
| [01 Base](phases/01-base.md) | agent | Updates, timezone, key-only SSH, zram, Tailscale |
| [02 Docker and Arcane](phases/02-docker-arcane.md) | agent | Docker Engine, Arcane dashboard |
| [03 Monitoring](phases/03-monitoring.md) | agent | Beszel, Dozzle, Homepage |
| [04 Hermes](phases/04-hermes.md) | agent | Hermes Agent, providers, chat bot, safety |
| [05 Brain](phases/05-brain.md) | agent | Vault, Syncthing, nightly jobs, git backup |
| [06 Optional](phases/06-optional.md) | agent | Cockpit (host controls, storage, updates), Uptime Kuma, remote folder mounts, more devices, Steadway, zsh terminal |
| [99 Final check](phases/99-final-check.md) | agent | Health report and next steps |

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
| S12 | 05 | First fill | Paste the self-report prompt into your other AIs, save the answers to `inbox/` |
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
