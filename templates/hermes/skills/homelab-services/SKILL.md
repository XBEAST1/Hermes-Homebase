---
name: homelab-services
description: Use when adding/removing self-hosted apps on a server.
version: 1.0.0
author: Hermes Homebase
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [homelab, docker, compose, tailscale, arcane, homepage, self-hosted]
    related_skills: [linux-host-health, remote-file-access]
---

# Homelab services (Docker + Tailscale home server)

Add, change or remove a self-hosted app on the user's headless Debian server: Docker Engine, one compose stack per app, Arcane as the Docker dashboard, Homepage as the start page, everything reached over Tailscale only.

## When to Use

Installing, replacing, exposing or uninstalling a Docker app or platform layer (dashboard, monitoring, start page) on the home server, or changing its Tailscale serve routes. Not for host health surveys (`linux-host-health`) or Mac folder mounts (`remote-file-access`).

## Always-on rules

- **Inventory before changing anything.** `docker ps -a` with the compose project label and working dir, `docker volume ls`, `tailscale serve status`, `ss -ltn`. Know which stack owns each container before touching a layer that might own it.
- **Bind to the Tailscale IP, never 0.0.0.0** (`ports: ["<ts-ip>:<port>:<port>"]`), then publish HTTPS with `tailscale serve --bg --https=<port> http://<ts-ip>:<port>`. Funnel (public) only when the user asks.
- **Never mount the raw Docker socket into a dashboard that only reads status.** Put `tecnativa/docker-socket-proxy` (Docker Hub) in front with `CONTAINERS: 1`, `POST: 0`, published on `127.0.0.1:2375`.
- **Secrets stay in the stack's `.env`** (`${VAR}` in compose), never in YAML, chat or the brain.
- **Root steps.** A failing non-interactive root check only means no passwordless root; in an interactive desktop/CLI session Hermes asks the user for their password through its own masked prompt, so when the user asks you to do a root step, run it yourself. Stage the new config file in scratch with write_file, then copy it into place, run the service's config validator, and reload in one chained line; verify by the real effect afterwards. In unattended cron sessions hand the user the exact command instead.
- **Changes that could cut off the user's access (remote login settings, firewall):** first confirm from the user's own device (`terminal(device="user")`) that the access path that will remain still works, then after the change confirm it still works and the removed path is refused.
- **Ask before restarting the Docker daemon**: it stops every container, so never bundle it into another task.
- **After every change:** update the Homepage card and drop a note in `~/brain/inbox/` (never edit wiki pages).

## Add an app

1. Read the app's official compose/install docs (web_extract) and its Homepage widget page if one exists.
2. Write `~/<app>/compose.yaml` (existing stacks: `~/monitoring`, `~/homepage`).
3. Start detached: `docker compose -f ~/<app>/compose.yaml up --detach --quiet-pull` (a foreground `up` gets blocked by the terminal tool as a long-lived process; run `up -d` alone in its own call, not chained with `sleep`/`curl`, or the tool refuses the whole line).
4. Check `docker ps` status/health and `docker logs <c> | grep -iE 'error|warn'`.
5. Publish with `tailscale serve`, then verify **from another tailnet device** (`ssh <user's computer> 'curl -s -o /dev/null -w "%{http_code}" https://<host>.ts.net:<port>/'`): requests from the server to its own `ts.net` serve address fail TLS (hairpin), so a same-host failure proves nothing.
6. For UIs, open it with browser_exec at 1440x900 (`Emulation.setDeviceMetricsOverride`) and look at the screenshot; wait ~20 s before reading status widgets, they load async.
7. Add the card to Homepage (see `references/homepage.md`).

## Remove a platform or app

See `references/removing-a-platform.md`: inventory what it actually manages, read the uninstaller's prompts before the user runs it, then clean packages its installer added, serve routes, skills and notes.

## Pitfalls

- **`error from registry: denied` on a public image means a stale stored login for that registry**, not a missing image. Pull anonymously: `DOCKER_CONFIG=$TMPDIR/anon-docker docker pull <image>`, then `up --pull never`. Tell the user the stored login is rejected; deploys that pull private images from that registry depend on it.
- **In compose, a failed parallel pull interrupts the others**; re-run after fixing the one that failed.
- **Image healthchecks hard-code `127.0.0.1:$PORT`**; if you bind the app to another address (host network + `HOSTNAME`), override `healthcheck.test` to the bound address or the container shows unhealthy.
- **Before removing a service the user calls a duplicate, find what depends on it:** `ss -tnp state established '( sport = :<port> )'` for live clients, and check whether your own session runs under it (`cat ~/.hermes/gateway-connections.json` on the user's computer shows which URL the desktop app uses; that service carries the current chat). Remove only the redundant parts (a Homepage card, a route) and say what keeps the rest alive.
- **Never type a user's password, even one they pasted into chat.** Set up the change so they type it themselves (an `ssh -t <host> <command>` line for their own terminal), and tell them a password sent in chat is stored in history and should be replaced with a different, longer one.
- **Arcane password reset:** `arcane admin reset-password --username <user>` refuses unless the container has `ARCANE_ALLOW_CLI_PASSWORD_RESET=true`. Back up `~/monitoring/compose.yaml`, add the variable marked TEMPORARY, `docker compose up -d --no-deps arcane`, confirm with `docker inspect arcane --format '{{range .Config.Env}}{{println .}}{{end}}'` (the image has no shell or `printenv`). The user runs `ssh -t <host> docker exec -it arcane arcane admin reset-password --username <user>`; rename the user in Arcane's UI afterwards. Read users without exec by `docker cp arcane:/app/data/arcane.db` to scratch and querying `users`. Remove the variable and recreate the container as soon as the user confirms, so the reset path is closed again.
- **Services that validate the Host header return 403 to plain probes** (some dashboards); leave them without a status check rather than weakening the service.

## Before reporting done

Before you say this worked, open what you produced and check it against what was asked. If you cannot open it, you did not do it. Report what you actually found, not what you intended.
