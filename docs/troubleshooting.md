# Troubleshooting

Known problems and their fixes, grouped by phase. Agents: check here before the third retry of a failing step.

## Phase 02: Docker and Arcane

### ghcr.io pull denied

Symptom: `docker compose up` or `docker pull` of a public `ghcr.io/...` image fails with `error from registry: denied` or `unauthorized`.

Cause: `~/.docker/config.json` holds an expired or narrow-scoped login for `ghcr.io`. Docker sends it even for public images, and the registry rejects it. A common source: a self-hosted CI runner on the server whose deploy job runs `docker login ghcr.io` with the job's short-lived token, which stops working when the job ends. Have that job log out at the end (`docker logout ghcr.io`), or give it its own `DOCKER_CONFIG` directory.

Check: `jq '.auths | keys' ~/.docker/config.json` lists `ghcr.io`.

Fix, pick one:

- The login is not needed any more: `docker logout ghcr.io`, then pull again.
- The login is still needed for something else: pull once with an empty client config, then start normally.
  ```
  mkdir -p /tmp/docker-anon && DOCKER_CONFIG=/tmp/docker-anon docker compose pull <service>
  docker compose up -d <service>
  rm -rf /tmp/docker-anon
  ```
  Ask the user to renew the token later; Arcane's update checks for that private image will keep failing until then.

## Phase 03: monitoring and Homepage

### A card shows "Not Found" or a removed card is still there

Homepage caches the page in the browser. Reload with the cache bypassed (Shift + reload, or Cmd/Ctrl + Shift + R). If a container card still says "Not Found", the `container:` name in `services.yaml` does not match `docker ps --format '{{.Names}}'`.

### A status dot stays red although the app opens fine

Some apps answer a plain probe with 401 or 403 (for example apps with their own access checks). Remove `siteMonitor` from that card; it then shows no dot.

## Phase 04: Hermes

### `hermes doctor` exits with 1 but lists only warnings

Warnings (⚠) about optional features, logins you did not choose, or npm audit notes in Hermes' own dependencies also set exit code 1. Only lines with ✗ are real problems: `hermes doctor 2>&1 | grep -E '✗|✘'`.

### The bot is online but never answers

Check that your user ID is in the allowlist (`grep -c '^DISCORD_ALLOWED_USERS=.\+' ~/.hermes/.env` prints `1`) and, in server channels, that you @mention the bot or the channel is free-response. Direct messages always work. Discord's "Message Content Intent" must be on in the Developer Portal.

## Phase 05: the brain

### Syncthing shows "Locally Changed Items" on a device

Someone (or an app, e.g. Obsidian creating `Untitled.canvas`) changed a file in the receive-only brain folder on that device. Click "Revert Local Changes" in that folder. Notes belong in `inbox/`.

### A note stays in the inbox

The ingest blocked it because it contains sensitive data (see the `blocked` entry in `log.md`), or it was saved less than two minutes before the run. Remove the private details and save it again as a new file; the next ingest picks it up.

### The backup fails with "Permission denied (publickey)"

The deploy key is missing on the repo or lacks write access: repo Settings > Deploy keys, "Allow write access". Test with `ssh -i ~/.ssh/brain_backup_ed25519 -T git@github.com`.
