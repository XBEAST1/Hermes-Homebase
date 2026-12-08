#!/usr/bin/env bash
# Nightly git backup of the brain vault to its private repo. Silent on success; prints one line on failure.
# Install: copy to ~/.hermes/scripts/. Needs the deploy key ~/.ssh/brain_backup_ed25519 (phase 05).
set -uo pipefail
cd "${WIKI_PATH:-$HOME/brain}" || { echo "brain backup FAILED: vault missing"; exit 1; }
export GIT_SSH_COMMAND="ssh -i $HOME/.ssh/brain_backup_ed25519 -o IdentitiesOnly=yes -o BatchMode=yes"
git add -A >/dev/null 2>&1
if ! git diff --cached --quiet; then
  git commit -q -m "backup $(date +%F)" || { echo "brain backup FAILED: commit"; exit 1; }
fi
if git remote get-url origin >/dev/null 2>&1; then
  out=$(git push -q origin main 2>&1) || { echo "brain backup FAILED: push: ${out: -200}"; exit 1; }
fi
exit 0
