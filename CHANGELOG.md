# Changelog

All notable changes to this project are listed here. Versions follow [Semantic Versioning](https://semver.org/); the project stays in beta until the acceptance test (fresh Debian 13 VM, phase 00 to 99, all green) passes.

## [Unreleased]

### Changed
- Time reference is international: the brain job helpers now default to `UTC` and display times in 12-hour AM/PM, replacing the previous regional (non-UTC) default and the 24-hour times in the docs and templates.

### Brain accuracy
- Added profile reading checks, dated current-state guidance, selective capture, queue exclusions, published-page validation and a bounded recall probe. The digest now requires `--with-digest`.
- Existing installs: [back up and preserve holds](docs/updating.md#brain-accuracy-checks), review private scope and job expectations, preview the refresh, then verify parity and profile prompts. Do not overwrite a populated vault.

### Removed
- Remote folder mounts over SSHFS: the phase 06 section, `templates/remote-mounts/`, the `remote-file-access` skill with its `remote-git.sh`, the healthcheck's remote-mounts check and the Samba/homelab rules that only existed because of the mount. Continuous copies stay on Syncthing and on-demand access stays on plain SSH; the Samba share still covers a mounted folder. The durable parts moved to the new `syncthing-sync` skill: the Syncthing recipe plus the portable remote-access rules (scope, separate credential, git where the auth lives, a systemd unit that retries).

### Added
- Agent entry point (`AGENT.md`): rules, state file, stop points, phase checks, placeholders.
- Phase 00 (install Debian, human guide) and phase 01 (base system).
- README, MIT license, security policy.
- Phase 02 (Docker Engine from Docker's apt repo, container log limits, Arcane 3) and the monitoring compose template with Arcane, which can edit and redeploy `~/monitoring` and `~/homepage`.
- Troubleshooting guide, starting with the ghcr.io "denied" pull error.
- Phase 03 (Beszel hub and agent, Dozzle, healthchecks for each) and the Homepage template: compose with a read-only socket proxy, settings, services with example cards for each status type, widgets with the weather, bookmarks.
- Optional Uptime Kuma template for phase 06.
- Phase 04 (Hermes Agent: install, providers with fallbacks, gateway service, Discord by default, web chat on the tailnet, smart approvals with a deny list, daily state snapshots) with the Hermes settings script, `.env` reference and backup timer.
- Phase 05 (the brain, also usable on its own): vault templates, Obsidian settings, Syncthing over Tailscale, the four nightly jobs with their scripts and prompts, private git backup with a deploy key, and the self-report prompt for the first fill.
- Phase 06 (Uptime Kuma, remote folder mounts, more brain devices) with the remote-mount script and service; phase 99 with a read-only health check script (`tools/healthcheck.sh`); docs for architecture, security, adding apps, updating (with a drift-check prompt), FAQ and more troubleshooting.
- README: how the brain works, with diagrams of the server, the brain's data flow, one day of brain jobs and the setup phases; contact and support.
- Phase 05 matches the reference brain in full: the four Obsidian community plugins, hotkeys and appearance, 30-day versioning on server and devices, low reasoning effort for the agent jobs, first-fill reports kept in `raw/self-reports/` and `raw/notes/`, a private-repo check before the first push, job test runs with checks of their effects, sync tests in both directions, a demo for other AIs, and setup for more Hermes profiles.
- Hermes Desktop app connection to the server's web chat (phase 04).
- Beautitab in Obsidian shows the Homebase background ("Cold Lonely Road") by default (phase 05).
- Homebase skills (phase 04): `homelab-services` and `linux-host-health`; `remote-file-access` with the optional remote mounts (phase 06).
- Profile avatars (phase 04): the main agent and every profile created later get the next colour of the Homebase avatar set, automatically.
- Checkpoints and the Memory Wiki plugin on by default; /voice, /goal and connectors in the setup report (phase 04).
- Optional Agent Reach, yt-dlp and agent importers (phase 06).
- Seven server profile identities and routing descriptions, including Default (phase 04). Check for differences without writing, then back up and replace only approved profiles. No extra role paragraph is appended.
- Profile isolation notes and the optional `skills.write_approval` gate (phase 04).
- Optional development tools (phase 06): RTK from its release package, used with explicit prefixes, and ast-grep, without shadowing `/usr/bin/sg`.
- Optional Samba share (phase 06): one folder on the tailnet, SMB3 only, own login, read-only by default, bound to the Tailscale address and loopback.
- Optional zsh terminal (phase 06): Oh My Zsh, a Starship prompt with the Debian logo, zoxide, fzf, eza, autosuggestions and syntax highlighting, with templates in `templates/terminal/`.

### Changed
- The Hermes deny list now covers recursive `rm` (with or without `-f`), force pushes, `git reset --hard`, `chmod -R 777`, piping into a shell, and destructive disk commands (`dd`, `mkfs`, `wipefs`, `blkdiscard`); the whole-command matching trade-off is documented (phase 04, docs/security.md).
- Brain now matches the six-job reference setup: optional notes-vault snapshots, coverage-aware Hermes digest, serialized maintenance, byte-verified receipts and quiet health checks. See Phase 05 and the upgrade guide for inbox-safe backups and migration without a history rewrite.
- Compressed swap (zram) and lid handling now apply to every machine (phase 01).
- The weather widget is on by default; the Arcane live-count widget is gone (phase 03).

### Fixed
- Laptops without a detected battery now get lid handling too (phase 01).
- The `/goal` description no longer claims a fixed 20-round limit; the budget is `goals.max_turns` (phase 04).
- The health check verifies key-only SSH without needing sudo.
