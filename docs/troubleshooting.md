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

### The Desktop app shows an old avatar

The Desktop app keeps a profile's picture once it has shown it, and does not fetch it again when the file on the server changes. The server side is right if `sha256sum ~/.hermes/assets/avatar.png` (or `~/.hermes/profiles/<name>/assets/avatar.png`) matches the picture in `~/.hermes/avatars/` that `assigned.json` names. To update the app: copy that picture to the computer, then in the Desktop app open the agent's settings, choose the avatar, Upload, and pick the file. New profiles are not affected: their first picture is the one from the set.

## Phase 05: the brain

### Syncthing shows "Locally Changed Items" on a device

Someone (or an app, e.g. Obsidian creating `Untitled.canvas`) changed a file in the receive-only brain folder on that device. Click "Revert Local Changes" in that folder. Notes belong in `inbox/`.

### A note stays in the inbox

The ingest blocked it because it contains sensitive data (see the `blocked` entry in `log.md`), or it was saved less than two minutes before the run. Remove the private details and save it again as a new file; the next ingest picks it up.

### The backup fails with "Permission denied (publickey)"

The deploy key is missing on the repo or lacks write access: repo Settings > Deploy keys, "Allow write access". Test with `ssh -i ~/.ssh/brain_backup_ed25519 -T git@github.com`.

### Hermes answers personal questions without using the brain

Its sessions do not see the vault path. `hermes chat -Q --oneshot -q "Run printenv WIKI_PATH and reply with only its output."` must print the vault path. If it is empty: check that `hermes config get terminal.env_passthrough` lists `WIKI_PATH` and `OBSIDIAN_VAULT_PATH`, run `hermes gateway restart`, and ask again. Also check the memory entry: `grep -c '^Personal brain wiki:' ~/.hermes/memories/MEMORY.md` prints `1`.

### Answers about recent work are thin

`concepts/work-activity.md` is missing days. Check that the digest ran (`hermes cron list`, `brain-daily-digest` shows `Last run ... ok`), that it wrote an inbox note, and that the next ingest took it (`grep hermes-daily-digest ~/brain/log.md`).

### Jobs run at the wrong time

Each job has its own timezone. `hermes cron list` shows it on the `Timezone:` line; it must be the owner's timezone, not UTC. Fix a job with `hermes cron edit <ID> --timezone <Area/City>`.

### Obsidian says the plugins are missing or turned off

Community plugins are off by default on every new device: Settings > Community plugins > "Turn on community plugins". If they are still missing, check that `ls ~/brain/.obsidian/plugins` on the server lists four folders and that the "Brain Obsidian settings" folder says "Up to Date" in Syncthing on the device.

### Private data reached `raw/` or a page

Stop the jobs from spreading it: `hermes cron pause <ingest ID>`. Tell the owner which file. Fixing it means editing `raw/` and the git history, which is normally never done, so the owner decides; if a password or key was in it, change that secret first. Resume the job afterwards with `hermes cron resume <ingest ID>`.
