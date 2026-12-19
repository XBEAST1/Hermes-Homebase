---
name: linux-host-health
description: Health-check a Linux host and reclaim orphaned disk space.
version: 1.0.1
author: Hermes Homebase
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [linux, sysadmin, disk, cleanup, diagnostics, health]
    related_skills: [homelab-services]
---

# Linux Host Health & Cleanup

## When to Use

Use when the user asks for a server/host **health check**, "is everything OK",
what's using disk, or to clean up temp/cache/orphaned/leftover files on a Linux
box. Not for app-level debugging (use `systematic-debugging`) or container-app
management (Docker stacks are managed in Arcane).

Procedure for a full read-only health survey of a Linux host, then conservative,
confirm-gated cleanup. Run the survey in **batched parallel `terminal` calls**
(4-5 independent commands per turn): each command is cheap and they don't depend
on each other, so batching turns a 15-call walk into 3 turns.

## Survey (read-only, batched)

1. **Resources:** `uptime; free -h; df -hT -x tmpfs -x devtmpfs; df -i /`; `ps -eo pid,comm,%mem,%cpu --sort=-%mem | head`; OOM count: `journalctl --since '7 days ago' | grep -ciE 'out of memory|oom-kill'`.
2. **Services:** `systemctl --failed` and `systemctl --user --failed` (user units carry gateway/dashboard/mounts); `docker ps --format '{{.Names}} {{.Status}}'` plus `docker system df`.
3. **Updates:** `apt list --upgradable`, `/var/run/reboot-required`. Report pending updates; do not apply one that can drop the link you are working over (Tailscale) without asking.
4. **Mounts:** for network/FUSE mounts, check the owning user unit AND `timeout 5 ls <mount>` on each mount (a stale mount lists in `mount` but hangs on access); note the remote disk usage from `df`.
5. **Exposure:** `ss -tlnp` for listeners, `tailscale funnel status` (Funnel means public internet) and `tailscale serve status`; for each public route, probe the URL and identify the backend before judging it. Do not flag an intended public API as a finding; report it and ask.
6. **App logs:** count error types per day with `grep | sort | uniq -c` before diagnosing; classify by signature instead of reading raw lines.

## Leftover audit ("dead services or unused files")

1. Inventory in one batch: `ls -la ~` + `du -sh ~/* ~/.[!.]*` (exclude network mounts, they hang or inflate), user unit files in `~/.config/systemd/user/` with `systemctl --user list-unit-files`/`list-timers --all`, `crontab -l`, `docker ps -a`, `docker images`, volumes with their users, `ss -ltnp`.
2. Before calling anything orphaned, find its owner: a container or daemon not in any compose file may be an MCP server of another Hermes profile (`hermes -p <profile> mcp list`); a listener on 127.0.0.1 maps to a container via `docker ps --format '{{.Names}} {{.Ports}}'`; a package set came from `zgrep -h -A4 'Start-Date' /var/log/apt/history.log*` (its `Commandline` names the original install, which is the exact purge list).
3. Present one table: path, size, why it is unused. Recommend; delete nothing until the user picks (group the rows into a few choices for a `clarify` multi-select; a skipped answer means delete nothing). A personal document found in home goes to the brain inbox (`mv -n` to `~/brain/inbox/<date>-<time>-<name>-self-report.md`), not to deletion.
4. Before wiping a cache, check it is not in use: `ls -l /proc/*/fd | grep <cache dir>`. A live uv cache (uv-run services, uvx MCP servers) holds a lock; use `UV_LOCK_TIMEOUT=10 uv cache prune` per `UV_CACHE_DIR` and leave the rest, because `rm -rf` breaks the running services until restart and a plain prune blocks for 300 s on the lock. pnpm/npm/pip caches are safe to remove.
5. Purge packages with `apt-get -s purge <list>` first (shows what goes), then `sudo apt-get purge -y` and `sudo apt-get autoremove --purge -y`.
6. Measure `df` before and after and rerun the host health check; report freed space and remaining warnings.

## Scheduled-automation audit ("unnecessary jobs")

When the user asks what runs on its own and wants the clutter gone, sweep five
sources — `crontab -l` alone misses nearly everything on Debian:

1. **System cron:** `crontab -l`, `/etc/crontab`, `/etc/cron.d/*`, and the
   `run-parts` dirs `/etc/cron.{hourly,daily,weekly,monthly}`. Stock entries
   (e2scrub_all, apt-compat, dpkg, logrotate, man-db) are not findings.
2. **Systemd timers, both scopes:** `systemctl list-timers --all --no-pager` and
   `systemctl --user list-timers --all --no-pager`. Without `--all`, elapsed and
   inactive timers stay hidden.
3. **udev triggers:** `ls /etc/udev/rules.d/`. An empty directory is itself
   evidence — say so, it rules out a hidden event hook.
4. **Hermes' own scheduler:** `~/.hermes/cron/jobs.json` (per profile).
   Agent-scheduled jobs are invisible to cron and systemd, and a user who
   "set this up in chat" usually means these.
5. **The unit and its script, not just the schedule string:**
   `systemctl cat <unit>.timer <unit>.service`, then read the `ExecStart` script.

Judge a job by **measured cost**, never by its schedule string: a 10 s timer is
8,640 runs/day, and each run can carry a slow blocking call. Method and the
event-driven replacement are in `references/scheduled-jobs-audit.md`.

**After any service removal, grep the job tree for its name** (`smbd`,
`smbcontrol`, …). Timers keep dead `After=<gone>.service` deps and scripts keep
calls to purged binaries; under `|| :` those fail silently and make a job look
alive when half of it is not.

Narrow `grep -r` to `/etc` and the specific app dirs. A recursive grep across a
whole home directory blows the terminal timeout and returns nothing usable.

## Root changes (sudo)

In an interactive session, `sudo` commands prompt the user through Hermes's masked password prompt, so do not assume "no sudo": a failed `sudo -n true` only proves there is no passwordless root. Run unit changes as `sudo systemctl ...` — bare `systemctl stop/disable` goes through polkit, which refuses non-interactively with "Interactive authentication required" even when `sudo` would prompt. Write config files with `write_file` to scratch, then `sudo install -m 644 -o root -g root <scratch> <dest>`, validate (`sudo sshd -t`), reload, and delete the scratch copy.

Key-only SSH: before reloading, prove key login works from the client (`ssh -o BatchMode=yes -o PreferredAuthentications=publickey <host> true` on the user's machine) so the change cannot lock them out. After the reload, verify from both sides: `sudo sshd -T | grep -E '^(passwordauthentication|kbdinteractiveauthentication|permitrootlogin) '` and a client `ssh -o PubkeyAuthentication=no` that must end in `Permission denied (publickey)`.

## Cleanup rules

- List matches and their count before deleting; scope globs to files you created, since broad patterns (`*.bak*`) also remove other tools' restore points.
- Use `shred -u` for files that held secrets.
- Removing a whole platform (CasaOS-style) and its installer-added packages: follow the homelab-services skill's `references/removing-a-platform.md`.
- After any reboot, check user units that depend on the network (network mounts) actually came back; a boot-time race with Tailscale leaves them inactive with exit 0.
- A system service that binds a specific interface at startup (Samba with `bind interfaces only = yes`, some VPNs) can come up bound to loopback only: if it starts the instant the NIC link is still down, the interface isn't there to bind yet. `After=network-online.target` does NOT prevent this — network-online is satisfied while DHCP is still negotiating. Symptom: the service runs and looks healthy, `ss -tlnp` shows only 127.0.0.1 on its port, and it is unreachable over LAN. Diagnose with `ss -tlnp | grep :<port>`, not the service status. Fix with a drop-in (`/etc/systemd/system/<svc>.service.d/*.conf`): `After=dhcpcd.service NetworkManager-wait-online.service` plus an `ExecStartPre` loop that waits up to 60s for `ip -4 addr show dev <iface>` to hold an `inet` address before bind. Verify with `systemctl show -p ExecStartPre` and a re-listening check.
- Verifying a udev rule is gone: `udevadm test --action=change /sys/block/sr0 | grep -i cdrom` is a false-positive trap, because stock `/usr/lib/udev/rules.d/60-cdrom_id.rules` always prints ID_CDROM properties and the `/dev/cdrom` symlink. Grep for your rule's own RUN target (e.g. `cdrom-sync|systemd-run`) instead, and confirm the only RUN left is stock (`73-seat-late.rules:16 RUN 'uaccess'`).
- Fixes that restart a service hosting your own session need a delayed restart (`systemd-run --user --on-active=30 systemctl --user restart <unit>`).

## Before reporting done

Before you say this worked, open what you produced and check it against what was asked. If you cannot open it, you did not do it. Report what you actually found, not what you intended.
