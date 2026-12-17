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

## Profile prompts

From the updated checkout on the server, run `python3 tools/profile_prompts.py`. This checks `SOUL.md` and the routing description separately for each [Homebase profile](../phases/04-hermes.md#410-homebase-profiles). It does not compare credentials, models, permissions, private skills, conversation history or the separate `agent.system_prompt` layer. Review differences locally. Never export an entire Hermes home into this public repository.

To adopt the templates for specific profiles, get approval for both fields first. For example, to replace only Ops and Reviewer:

```sh
python3 tools/profile_prompts.py --apply ops reviewer
python3 tools/profile_prompts.py
```

Only changed profiles are backed up, under `~/.hermes/backups/profile-prompts-*/<name>/`. Keep the printed backup path. A repeat run on matching profiles makes no backup. An interrupted run can leave some profiles updated; compare again before continuing. For recovery, compare the saved files against current ones, then restore only the approved files to `~/.hermes/` for Default or `~/.hermes/profiles/<name>/` for specialists. Preserve any later metadata changes. A missing backup file means it did not exist before the update. Check the restored identity and `hermes -p default profile describe <name>`, then start a new chat.

## Brain jobs

For an existing Homebase, don't rerun the vault seed step. Keep the server vault, Syncthing folders, Git history and cron IDs. An upgrade changes job code and configuration, not private knowledge pages.

1. Check `hermes cron runs --limit 15` and `python3 ~/.hermes/scripts/brain_receipts.py verify` if the helper is already installed. Wait for running maintenance, and resolve any pending claim before upgrading. Save the current scripts and job definitions privately. If the old backup still stages everything, pause it during migration and resume it only after checking the new rule.
2. Preserve your existing `~/brain/.gitignore` and add `/inbox/` to it. Check with `git -C ~/brain check-ignore --no-index -v inbox/example.md`. Keep `core.sshCommand` scoped to the verified private repo deploy key; replace an absent or obsolete command using [Phase 05 §5.4](../phases/05-brain.md#54-git-and-backup-stop-point-s10). Do not change Syncthing's inbox share.
3. Set `BRAIN_TZ` and any optional notes path as in [Phase 05 §5.7](../phases/05-brain.md#57-jobs). From the updated blueprint run:

```bash
python3 brain-jobs/install.py --timezone Asia/Karachi --deliver discord --with-notes --dry-run
python3 brain-jobs/install.py --timezone Asia/Karachi --deliver discord --with-notes
```

Use your timezone and delivery. Omit `--with-notes` unless its source is approved and mounted. Existing named jobs are edited, not recreated; intentionally paused jobs stay paused. Resume just the job IDs you paused for this upgrade; restart the gateway only if needed to pick up changed environment variables, and only when no job is running.

4. Run the new backup once. It removes already tracked inbox paths from the branch tip without deleting the local files. Verify `git -C ~/brain ls-files -- inbox/` is empty, the remote tip equals `HEAD`, and the inputs are still in `inbox/`. Older commits still exist; don't rewrite them without explicit approval. Run a harmless Mac-to-server-to-Mac ingest test and check receipts, citations and the scheduler record. Confirm each first unattended trigger separately.

Keep `~/.hermes/state/brain/`, the digest cursor at `~/.hermes/cache/brain-digest-last`, and private configs/credentials in your independent recovery plan. They are intentionally not in the vault backup. Receipts under `~/brain/_meta/ingestion/` **are** part of the published vault backup. Do not synthesize previous receipts as proof of original bytes.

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
Hermes settings (approvals, deny list, webapp, cron jobs), seven profile prompts and descriptions
(python3 tools/profile_prompts.py), the brain jobs in ~/.hermes/scripts,
Syncthing folders, systemd user units. Never print secret values.
Report a table: item | repo | server | which one is better and why.
Then list the changes you suggest, for the server and for the repo, and wait for my decision.
```

Publishing any change to the repo is always your decision, never the agent's.
