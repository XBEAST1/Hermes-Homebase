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
  rm -r /tmp/docker-anon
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

The Desktop app keeps a profile's picture once it has shown it, and does not fetch it again when the file on the server changes. The server side is right if `sha256sum ~/.hermes/assets/avatar.png` (or `~/.hermes/profiles/<name>/assets/avatar.png`) matches the picture in `~/.hermes/avatars/` that `assigned.json` names. To update the app, copy that picture to your computer. In Hermes Desktop 1.0, open **Chats**, find the agent under **Agents** in the sidebar, and choose **⋯ → Edit…**. In the avatar picker, select **Upload** and choose the file. See the [Hermes avatar guide](https://hermesagent.com/docs/user-guide/bot-mode#avatars). New profiles are not affected: their first picture is the one from the set.

## Phase 05: the brain

### Syncthing shows "Locally Changed Items" on a device

Someone (or an app, e.g. Obsidian creating `Untitled.canvas`) changed a file in the receive-only brain folder on that device. Click "Revert Local Changes" in that folder. Notes belong in `inbox/`.

### A note stays in the inbox

Run `python3 ~/.hermes/scripts/brain_receipts.py scan` on the server. A note may be too recent, deferred to another batch, a byte-identical duplicate, or blocked by the sensitivity check. Check `log.md` for a filename-only `blocked` entry. Replace blocked intake with a new sanitized file; do not force it into `raw/`.

### Brain intake pending or hash drift

Use `hermes cron runs <ingest ID> --limit 5`, then `python3 ~/.hermes/scripts/brain_receipts.py scan` and `python3 ~/.hermes/scripts/brain_receipts.py verify`. For a pending claim, compare its source hash, final path, wiki diff and log. If the completed edits can be verified, run the normal ingest job again to finish the exact claim and receipt; it must not repeat the page edits. If it is unclear what was written, preserve the claim and note, pause maintenance, and reconcile with the owner. Do not delete the pending JSON to get a green check. An unresolved claim prevents backup. For hash drift, compare the archived source to the verified Git copy; never edit the expected hash to hide drift. Legacy sources without receipts are not hash mismatches.

### The optional notes source did not report

The first run seeds a baseline; changing the source directory does the same. Later runs produce no note if nothing changed in scope. Confirm `BRAIN_NOTES_PATH` names a readable directory and, if using a remote mount, that `mountpoint -q "$BRAIN_NOTES_MOUNT"` succeeds. If the mount was unavailable, the old baseline is retained; the next reachable scan reports changes since the last successful scan. An observed change does not establish when an edit was made or how long it took.

### The backup fails with "Permission denied (publickey)"

The deploy key is missing on the repo or lacks write access: repo Settings > Deploy keys, "Allow write access". Test with `ssh -i ~/.ssh/brain_backup_ed25519 -T git@github.com`.

### Hermes answers personal questions without using the brain

Its sessions do not see the vault path. `hermes chat -Q --oneshot -q "Run printenv WIKI_PATH and reply with only its output."` must print the vault path. If it is empty: check that `hermes config get terminal.env_passthrough` lists `WIKI_PATH` and `OBSIDIAN_VAULT_PATH`, run `hermes gateway restart`, and ask again. Also check the memory entry: `grep -c '^Personal brain wiki:' ~/.hermes/memories/MEMORY.md` prints `1`.

### Answers about recent work are thin

`concepts/work-activity.md` is missing days. Check that the digest ran (`hermes cron list`, `brain-daily-digest` shows `Last run ... ok`), that it wrote an inbox note, and that the next ingest took it (`grep hermes-daily-digest ~/brain/log.md`).

### Jobs run at the wrong time

Each job has its own timezone. `hermes cron list` shows it on the `Timezone:` line; it must match the `BRAIN_TZ` you set in Phase 05 (the reference is UTC). Fix a job with `hermes cron edit <ID> --timezone <Area/City>`.

### Obsidian says the plugins are missing or turned off

Community plugins are off by default on every new device: Settings > Community plugins > "Turn on community plugins". If they are still missing, check that `ls ~/brain/.obsidian/plugins` on the server lists four folders and that the "Brain Obsidian settings" folder says "Up to Date" in Syncthing on the device.

### Private data reached `raw/` or a page

Stop the jobs from spreading it: `hermes cron pause <ingest ID>`. Tell the owner which file. Fixing it means editing `raw/` and the git history, which is normally never done, so the owner decides; if a password or key was in it, change that secret first. Resume the job afterwards with `hermes cron resume <ingest ID>`.
