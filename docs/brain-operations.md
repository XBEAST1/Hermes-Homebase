# Brain jobs on Hermes Homebase

Server default Hermes profile. Times are the reference server's zone. Syncthing remains the transport; `~/brain` is authoritative and the client's `Brain` folder contributes through `inbox/`.

| Job | Time | Purpose |
|---|---|---|
| `brain-notes-vault-report` | 9:00 PM daily | Hash eligible technical Markdown under the mounted client Programming-Notes vault. First run sets a baseline. Subsequent reports describe observed path changes only, with no source content, no guessed focus time, and no write to the source. A disconnected mount is a failure; the baseline is not advanced. |
| `brain-daily-digest` | Paused | Legacy transcript exporter. Do not resume it as a fallback. Use explicit shareable notes from the originating profile instead. |
| `brain-nightly-ingest` | 11:00 PM daily | Sole ingestion job, using `brain_ingest_prompt.txt` and `brain_receipts.py`; validates byte-preserving archives and records full SHA-256 under `_meta/ingestion/`. |
| `brain-backup` | 3:00 AM daily | Back up allowed published paths to GitHub; never stage inbox files. An unresolved intake claim stops publication. |
| `brain-health` | 6:00 AM daily | Send one Discord summary only if jobs are failed or stale, inbox notes are over 30 hours old, a claim is pending, or archive verification fails. |
| `brain-weekly-lint` | Sunday 10:00 AM | Existing wiki lint plus source hash drift, with no automatic project-status guesses. |

`cron.max_parallel_jobs=1` for the default profile; its current jobs are all Brain jobs. Other profiles untouched. The helpers and this document live in `~/.hermes/scripts/`. Runtime files: `~/.hermes/state/brain/` and the existing digest cursor at `~/.hermes/cache/brain-digest-last`. Keep those runtime files private. A client-side blueprint checkout is not changed by the deployment.

## Read-only checks

```sh
hermes cron runs --limit 20
hermes cron status
python3 ~/.hermes/scripts/brain_receipts.py scan
python3 ~/.hermes/scripts/brain_receipts.py verify
python3 ~/.hermes/scripts/brain_health.py --status
```

`--status` returns counts for ready, blocked, duplicate, held, and pending notes, the oldest ready age, and the last ingest attempt status. It does not print filenames, hashes, or note bodies. Blocked means the existing ingest log records a block for that still-present filename. A new note may not appear in the scan during its first 120 seconds. Scheduled health continues to alert at 30 hours and excludes intentionally held notes. For scheduled versus manual execution, check the `source` column in `hermes cron runs <id of brain-nightly-ingest> --limit 20`; the status command treats either as an attempt. Sample status for a week before changing the source cap.

## Restore and verify without touching production

1. From the server, run `git -C "$HOME/brain" ls-remote --exit-code origin refs/heads/main`. Select the returned hash only if it is present locally and is the checkpoint you intend to recover.
2. Set `commit` to that exact verified hash. Run `restore=$(mktemp -d "$TMPDIR/brain-restore.XXXXXX")` and `git -C "$HOME/brain" archive "$commit" | tar -x -C "$restore"`. This reads the checkpoint and extracts into empty scratch; it does not change the live vault.
3. Compare the extracted tracked paths against `git -C "$HOME/brain" ls-tree -r --name-only "$commit"`. Run `WIKI_PATH="$restore" BRAIN_JOB_STATE="$restore/.test-state" python3 ~/.hermes/scripts/brain_receipts.py verify`. Require zero drift and no pending claim. Review the expected pages in scratch before trusting recovery.
4. A restore covers tracked files at the checkpoint only. It does not recover unprocessed or held inbox notes, later changes, pending claims, or scheduler state. For an inbox loss, check the other synchronized device and existing Syncthing versions first; do not assume either still has the note. For a live pending claim, preserve actual state and reconcile it against the matching live ingest log rather than copying scratch state back.
5. Stop on a mismatched checkpoint, manifest, or hash. Never point a sync job at the scratch restore. Replacing the live vault, changing sync modes, or pushing a restored checkpoint requires a separate approved recovery action.

The original queued digest is listed under `held` by `brain_receipts.py scan`. The helper does not read or claim it. It stays unchanged in the inbox and is excluded from backlog alerts. Do not release, relabel, move, or archive it without owner approval.

A pending claim prevents automatic repetition of partially applied semantic edits. Review it with the latest `log.md` and wiki diff. If the correct ingest record and edits are complete, the approved maintenance job can resume with `finish` and verify the archive. If incomplete, reconcile before clearing anything; never delete a note or reset a pending claim to make the warning disappear. Legacy archives predate receipts and must not be marked as having verified original bytes. Keep older Git history intact unless the owner separately approves a coordinated privacy cleanup. A repository tip without `inbox/` does not erase its earlier snapshots.
