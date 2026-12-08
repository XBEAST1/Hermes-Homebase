# Changelog

All notable changes to this project are listed here. Versions follow [Semantic Versioning](https://semver.org/); the project stays in beta until the acceptance test (fresh Debian 13 VM, phase 00 to 99, all green) passes.

## [Unreleased]

### Added
- Agent entry point (`AGENT.md`): rules, state file, stop points, phase checks, placeholders.
- Phase 00 (install Debian, human guide) and phase 01 (base system).
- README, MIT license, security policy.
- Phase 02 (Docker Engine from Docker's apt repo, container log limits, Arcane 3) and the monitoring compose template with Arcane, which can edit and redeploy `~/monitoring` and `~/homepage`.
- Troubleshooting guide, starting with the ghcr.io "denied" pull error.
- Phase 03 (Beszel hub and agent, Dozzle, healthchecks for each) and the Homepage template: compose with a read-only socket proxy, settings, services with example cards for each status type, widgets, bookmarks, optional Arcane live widget.
- Optional Uptime Kuma template for phase 06.
- Phase 04 (Hermes Agent: install, providers with fallbacks, gateway service, Discord by default, web chat on the tailnet, smart approvals with a deny list, daily state snapshots) with the Hermes settings script, `.env` reference and backup timer.
- Phase 05 (the brain, also usable on its own): vault templates, Obsidian settings, Syncthing over Tailscale, the four nightly jobs with their scripts and prompts, private git backup with a deploy key, and the self-report prompt for the first fill.
- Phase 06 (Uptime Kuma, remote folder mounts, more brain devices, Steadway) with the remote-mount script and service; phase 99 with a read-only health check script (`tools/healthcheck.sh`); docs for architecture, security, adding apps, updating (with a drift-check prompt), FAQ and more troubleshooting.
