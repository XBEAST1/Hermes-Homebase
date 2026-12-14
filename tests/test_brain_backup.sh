#!/usr/bin/env bash
set -euo pipefail
root=$(mktemp -d "${TMPDIR:-/tmp}/brain-backup-test.XXXXXX")
trap 'rm -rf -- "$root"' EXIT
script=${1:?script path}
export BRAIN_JOB_STATE="$root/state"
git init -q --bare "$root/remote"
git init -q -b main "$root/vault"
cd "$root/vault"
git config user.name Test
git config user.email test@example.invalid
git remote add origin "$root/remote"
mkdir -p inbox entities
printf 'unreviewed\n' > inbox/old.md
git add inbox/old.md
git commit -qm original
git push -q origin main
printf '/inbox/\n' > .gitignore
printf 'do not copy\n' > inbox/new.md
printf 'do not copy either\n' > random.md
printf 'approved wiki page\n' > entities/page.md
WIKI_PATH="$PWD" bash "$script"
test -f inbox/old.md && test -f inbox/new.md
for path in inbox/old.md inbox/new.md random.md; do
  if git --git-dir="$root/remote" cat-file -e "main:$path" 2>/dev/null; then exit 112; fi
done
git --git-dir="$root/remote" cat-file -e main:entities/page.md
before=$(git rev-parse HEAD)
WIKI_PATH="$PWD" bash "$script"
test "$before" = "$(git rev-parse HEAD)"
git remote remove origin
if WIKI_PATH="$PWD" bash "$script" >/dev/null; then exit 111; fi
echo 'Backup fixture passed (untracking, exclusions, nonempty backup, no-op, missing remote).'
