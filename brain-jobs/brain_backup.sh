#!/usr/bin/env bash
# Nightly backup of published vault paths only. Unreviewed intake never goes to Git.
set -euo pipefail
trap 'printf "brain backup FAILED at line %s\n" "$LINENO"' ERR
cd "${WIKI_PATH:-$HOME/brain}"
test "$(git branch --show-current)" = main || { echo 'brain backup: not on main'; exit 1; }
git remote get-url origin >/dev/null || { echo 'brain backup: origin missing'; exit 1; }
git diff --cached --quiet || { echo 'brain backup: unrelated changes already staged; review before retry'; exit 1; }
git check-ignore --no-index -q inbox/__backup_guard_probe__.md || { echo 'brain backup: inbox is not excluded'; exit 1; }
exec 9>"$(git rev-parse --git-path brain-backup.lock)"
flock -n 9 || { echo 'brain backup: another backup is running'; exit 1; }
test ! -e "${BRAIN_JOB_STATE:-${HERMES_HOME:-$HOME/.hermes}/state/brain}/pending-ingest.json" || { echo 'brain backup: intake is pending; no changes pushed'; exit 1; }
# Remove older tracked intake from the branch tip without removing local files.
git rm --quiet -r --cached --ignore-unmatch -- inbox
allowed=()
for path in .gitignore .stignore .obsidian AGENTS.md SCHEMA.md me.md index.md log.md log-[0-9][0-9][0-9][0-9].md entities concepts comparisons queries raw _archive _meta; do
  if [[ -e "$path" ]] || [[ -n "$(git ls-files -- "$path")" ]]; then allowed+=("$path"); fi
done
git add -A -- "${allowed[@]}"
if ! git diff --cached --quiet; then
  git commit -q -m "backup $(date +%F)"
fi
git push -q origin HEAD:refs/heads/main
