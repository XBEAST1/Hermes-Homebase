# Phase 99: final check

## Purpose

Prove the whole server works, hand the user a short report, and tidy up the setup-only access. Everything here is read-only except step 99.3, which asks first.

## Steps

### 99.1 Health check

```
bash ~/.hermes-homebase/repo/tools/healthcheck.sh | tee ~/.hermes-homebase/final-check.txt
```

It checks, without changing anything: disk, memory, failed services, pending updates and reboots; SSH settings; Tailscale, public Funnel routes and ports open on all interfaces; every container's state and health; the target of every Homepage card (container health, or the URL the card monitors); every `tailscale serve` route; Hermes (version, gateway, `hermes doctor`, `.env` permissions, last cron runs, newest state snapshot); and the brain (files, inbox backlog, last log entry, backup age, Syncthing and its devices). Sections for modules that are not installed are skipped.

Every `FAIL` must be fixed before sign-off: go back to the phase that set it up, use its checks table and [docs/troubleshooting.md](../docs/troubleshooting.md). Explain each `WARN` to the user in one line; fix it if they want. Rerun until there is no `FAIL`.

If you have a browser tool that can reach the tailnet, also open `http://{{TS_IP}}:3000` at 1440 x 900, screenshot it and confirm every card's dot is green.

### 99.2 Reboot test

Ask the user before rebooting (their chat bot goes offline for a minute):

```
sudo systemctl reboot
```

Reconnect after about a minute and rerun step 99.1. The result must match the first run.

### 99.3 Remove the setup sudo rule

Phase 00 gave the user's account passwordless sudo for the setup. Daily use does not need it, and an agent with chat access should not have it. Ask:

```
## Your turn
Setup is done. I suggest removing the passwordless sudo rule I used during setup: afterwards sudo asks for your password again, and neither I nor Hermes can run admin commands without you.
Reply "remove it" (recommended) or "keep it".
```

If "remove it":

```
sudo rm /etc/sudoers.d/90-hermes-homebase-setup
sudo -k; sudo -n true 2>/dev/null && echo "still passwordless" || echo "sudo asks for a password: ok"
```

Note the choice in the state file.

### 99.4 Final report (stop point S13)

Write `~/.hermes-homebase/final-report.md` (mode 600) and show it to the user. Keep it to one screen:

```
# Your Hermes Homebase

## Addresses (open them on a device that is logged in to Tailscale)
| What | Address |
|---|---|
| Start page | https://{{TS_HOST}} |
| Arcane (containers) | https://{{TS_HOST}}:8443 |
| Beszel (metrics) | https://{{TS_HOST}}:8444 |
| Dozzle (logs) | https://{{TS_HOST}}:8445 |
| Hermes web chat | https://{{TS_HOST}}:8448 |
| (optional modules, from the state file) | |

## Health
<the summary line of the health check, and every WARN with its one-line explanation>

## What runs on its own
- Daily: optional Brain notes report 21:00, digest 22:30, ingest 23:00, private backup 03:00, Hermes snapshot 04:00, and Brain health 06:00 (quiet unless action is needed).
- Sundays 10:00: brain check with questions for you.
- Beszel alerts, if you turned on notifications.

## Your next steps
1. Bookmark the start page on every device.
2. Talk to Hermes in <chat platform>: try "what do you know about me?"
3. Drop notes into the inbox folder of your brain whenever something is worth remembering.
4. Point your other AIs at the brain: give them the AGENTS.md file in your vault.
5. Updates: see docs/updating.md. Once a month is enough.

## Where things are
Settings and secrets: ~/monitoring/.env, ~/.hermes/.env (never share these files).
Setup log for future agents: ~/.hermes-homebase/state.md
```

Set `phase: done`, `status: done` in the state file. Then end with:

```
## Your turn
Read the report above. Anything not working the way you expected? Tell me now; otherwise reply "done".
```

## Checks

| Check | Command | Expected |
|---|---|---|
| Health check | `bash ~/.hermes-homebase/repo/tools/healthcheck.sh; echo $?` | summary with `0 failed`, exit `0` |
| Profile prompts | Read the `profile prompts` line in the health report | `PASS` or `INFO` for confirmed local choices. For `INFO`, run `python3 ~/.hermes-homebase/repo/tools/profile_prompts.py` and compare with Phase 04 notes. Ask about unexpected differences. Investigate `WARN` or a missing result if Hermes is installed. Never apply changes during this check. |
| After reboot | same, after 99.2 | same result |
| Setup sudo rule | `ls /etc/sudoers.d/90-hermes-homebase-setup` | `No such file or directory` (unless the user kept it) |
| Report | `stat -c %a ~/.hermes-homebase/final-report.md` | `600` |
| State | `grep -E '^(phase|status):' ~/.hermes-homebase/state.md` | `phase: done`, `status: done` |
