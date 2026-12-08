# Hermes Homebase

![status: beta](https://img.shields.io/badge/status-beta-orange) ![license: MIT](https://img.shields.io/badge/license-MIT-blue)

Your own AI home server: [Hermes Agent](https://hermes-agent.nousresearch.com/docs), a self-maintaining memory vault, and a monitored Docker stack, built for you by your coding agent.

> Independent project. Not made by or affiliated with Nous Research.

**Just want the AI memory?** You already have a Linux box (or a Raspberry Pi) with Hermes? [Start here: phases/05-brain.md](phases/05-brain.md).

## What you get

| Part | What it does |
|---|---|
| **Docker + [Arcane](https://github.com/getarcaneapp/arcane)** | Docker Engine from Docker's official repo, managed from a web dashboard (containers, stacks, images, volumes). |
| **Monitoring** | [Beszel](https://beszel.dev) (system metrics and alerts), [Dozzle](https://dozzle.dev) (live container logs). Optional: [Uptime Kuma](https://github.com/louislam/uptime-kuma) (uptime checks with phone alerts). |
| **Start page** | [Homepage](https://gethomepage.dev): every service with a live status dot, plus CPU, memory, disk and temperature. |
| **Hermes Agent** | An always-on personal AI agent you can talk to from Discord, Telegram, the terminal or the web. |
| **The brain** | An Obsidian vault that Hermes maintains as an LLM Wiki: it reads your notes and chats every night, updates the wiki, backs it up to a private git repo, and syncs it to your devices with Syncthing. Any AI can read it through one `AGENTS.md` file. |

Everything is private: services listen only on your [Tailscale](https://tailscale.com) network, nothing is exposed to the internet.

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

## Phases

| Phase | Who | What |
|---|---|---|
| [00 Install Debian](phases/00-install-debian.md) | you | Headless Debian 13, SSH key, passwordless sudo for setup |
| [01 Base](phases/01-base.md) | agent | Updates, timezone, key-only SSH, zram, Tailscale |
| [02 Docker and Arcane](phases/02-docker-arcane.md) | agent | Docker Engine, Arcane dashboard |
| [03 Monitoring](phases/03-monitoring.md) | agent | Beszel, Dozzle, Homepage |
| [04 Hermes](phases/04-hermes.md) | agent | Hermes Agent, providers, chat bot, safety |
| [05 Brain](phases/05-brain.md) | agent | Vault, Syncthing, nightly jobs, git backup |
| [06 Optional](phases/06-optional.md) | agent | Uptime Kuma, remote folder mounts, more devices, Steadway |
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
| S7 | 03 | Homepage personalisation | Greeting name, city for weather, bookmarks; optional keys for live widgets |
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

## License

[MIT](LICENSE)
