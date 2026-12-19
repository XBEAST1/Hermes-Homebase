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
3. Set `BRAIN_TZ` and any optional notes path as in [Phase 05 §5.7](../phases/05-brain.md#57-jobs). From the updated blueprint, decide on each producer explicitly and inspect the plan first:

```bash
python3 brain-jobs/install.py --timezone Asia/Karachi --deliver discord --without-digest --dry-run
python3 brain-jobs/install.py --timezone Asia/Karachi --deliver discord --without-digest
```

Use your timezone and delivery. The example excludes both optional jobs. Applying it **pauses** an enabled digest because `--without-digest` is present, and an enabled notes reporter because `--with-notes` is absent. Get approval for any pauses first. For an approved digest, replace `--without-digest` with `--with-digest`; for an approved and available notes source, add `--with-notes`. Existing jobs retain their IDs. Preserve prior pauses. Resume only jobs paused for this upgrade with explicit approval. Restart the gateway only if needed for environment changes and when no job is running.

## Brain accuracy checks

Optional migration: after owner approval, back up the private state and install the reviewed refresh. Run `python3 tools/brain_migration.py --stage` once from the checkout. This snapshots published files privately and stages two rendered reference contracts, without editing the vault. Only the weekly maintainer migrates pages. Each batch snapshots again, handles at most four entities and eight index summaries, and stops on conflicts. Verify the strict check and parity separately. Keep the newest verified snapshot and prior registrations for rollback through the maintainer; do not overwrite later work. Never trigger an extra manual run without approval.

Start with [selective capture](../prompts/capture-note.md). Back up the scripts, registrations, prompts and private state before upgrading. Stop on pending claims. Keep the public checkout separate from the live vault. Published changes go through the maintainer only.

- Keep `~/.hermes/brain-values.json` private (0600). Set string keys `user_name`, `home`, `hostname`, `tz`, `date` (original seed date), `wiki_path` and `hermes_home`. Never commit this file. `python3 tools/brain_parity.py` compares rendered contracts, seed structure, scripts and selected registration fields. Exit 1 lists drift, 2 means invalid inputs. Do not replace personalized pages to silence drift.
- The installer records intended `timezone` and `jobs` (name to enabled boolean) in `state/brain/install-args.json` under the default Hermes home. For older installs agree on intended values first. Never derive expectations from observed drift. Keep it and `state/brain/scope.json` owner-only (0600). The latter accepts `BRAIN_HOLD_INBOX` (comma-separated exact filenames, additive to environment holds), `BRAIN_NOTES_PATH`, `BRAIN_NOTES_MOUNT`, `BRAIN_NOTES_INCLUDE` (comma-separated top-level names). Unset includes scan the approved tree. Preserve existing holds and exclusions. A source or scope change requires a new baseline. Review before enabling collection.
- From the default profile use `python3 brain-jobs/install.py --timezone YOUR_IANA_ZONE --refresh-only --dry-run` first. This mode updates scripts and changed agent prompts, not schedules, delivery or pauses. Only remove `--dry-run` after approval. Check registration readback and `python3 tools/brain_access.py --check` separately.
- Run `python3 ~/.hermes/scripts/brain_check.py --strict --json ~/brain` for published-page counts (1 means findings, 2 means input error). Use `brain_health.py --status` for queue categories, not for proof of scheduled success. Verify receipts separately. Compare [recall probes](faq.md#how-do-i-measure-recall) before and after changes.

4. Run the new backup once. It removes already tracked inbox paths from the branch tip without deleting the local files. Verify `git -C ~/brain ls-files -- inbox/` is empty, the remote tip equals `HEAD`, and the inputs are still in `inbox/`. Older commits still exist; don't rewrite them without explicit approval. Run a harmless Mac-to-server-to-Mac ingest test and check receipts, citations and the scheduler record. Confirm each first unattended trigger separately.

Keep `~/.hermes/state/brain/`, the digest cursor at `~/.hermes/cache/brain-digest-last`, and private configs/credentials in your independent recovery plan. They are intentionally not in the vault backup. Receipts under `~/brain/_meta/ingestion/` **are** part of the published vault backup. Do not synthesize previous receipts as proof of original bytes.

## Syncthing

From Syncthing's apt repo, together with Debian updates.

## This repo

Read-only audits do not pull or run jobs: they change no settings and write no state. Skip all update commands during an audit. Use the following command only for an approved repository update.

```
git -C ~/.hermes-homebase/repo pull --ff-only
```

Read `CHANGELOG.md` for changes that need action on an existing server.

## Drift check

Servers change after setup: an app gets added, a setting moves. To find out where your server and this repo differ, give your coding agent this prompt. It needs the checkout already on the server; it does not pull, run or resume jobs, or print note or memory text.

```
Compare my server with the Hermes Homebase repo (~/.hermes-homebase/repo).
Read-only: do not pull, change settings, run jobs or resume them.
For each phase 01 to 06, check what the phase sets up against what is actually there:
compose files and images in ~/monitoring and ~/homepage, Homepage config, tailscale serve routes,
Hermes settings (approvals, deny list, webapp, cron jobs), seven profile prompts and descriptions
(python3 tools/profile_prompts.py), the brain jobs in ~/.hermes/scripts,
Syncthing folders, systemd user units. Never print secret values, note text or memory files.
Report a table: item | repo | server | which one is better and why.
Then list the changes you suggest, for the server and for the repo, and wait for my decision.
```

Publishing any change to the repo is always your decision, never the agent's.
