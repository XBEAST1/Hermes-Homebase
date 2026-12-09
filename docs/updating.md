# Updating

Once a month is enough. Security updates for Debian install themselves every night (unattended upgrades, phase 01).

## Debian

```
sudo apt update && sudo apt full-upgrade
[ -f /var/run/reboot-required ] && sudo systemctl reboot
```

## Containers

Per stack, over SSH:

```
cd ~/monitoring && docker compose pull && docker compose up -d
cd ~/homepage && docker compose pull && docker compose up -d
docker image prune -f
```

- Major-version tags (`manager:v3`, `homepage:v2`, `dozzle:v11`, `uptime-kuma:2`) get every update within that major version. Moving to the next major version is a deliberate change: read the app's release notes first, then edit the tag.
- `latest` tags (Beszel, the socket proxy) follow the app's newest release.
- Update Arcane over SSH as above, not with Arcane's own Redeploy button on the `monitoring` project: that recreates Arcane while it runs the redeploy.
- Arcane shows available image updates on its dashboard; you can update other stacks from there.

## Hermes

```
hermes update
hermes doctor
```

The update pauses the chat bot for a minute and takes a state snapshot first. Changelog: https://hermes-agent.nousresearch.com/docs

## Brain jobs

The job scripts in `~/.hermes/scripts/` are read at every run, so copying a newer version from this repo is enough. The prompts are different: each agent job keeps its own copy, made when it was created. After you change `~/.hermes/scripts/brain_prompts/nightly_ingest.md` or `weekly_lint.md`, update the job:

```
hermes cron edit <job ID> --prompt "$(cat ~/.hermes/scripts/brain_prompts/nightly_ingest.md)"
```

## Syncthing

From Syncthing's apt repo, together with Debian updates.

## This repo

```
git -C ~/.hermes-homebase/repo pull --ff-only
```

Read `CHANGELOG.md` for changes that need action on an existing server.

## Drift check

Servers change after setup: an app gets added, a setting moves. To find out where your server and this repo differ, give your coding agent this prompt:

```
Compare my server with the Hermes Homebase repo (~/.hermes-homebase/repo, pull it first).
Read-only: change nothing on the server.
For each phase 01 to 06, check what the phase sets up against what is actually there:
compose files and images in ~/monitoring and ~/homepage, Homepage config, tailscale serve routes,
Hermes settings (approvals, deny list, webapp, cron jobs), the brain jobs in ~/.hermes/scripts,
Syncthing folders, systemd user units. Never print secret values.
Report a table: item | repo | server | which one is better and why.
Then list the changes you suggest, for the server and for the repo, and wait for my decision.
```

Publishing any change to the repo is always your decision, never the agent's.
