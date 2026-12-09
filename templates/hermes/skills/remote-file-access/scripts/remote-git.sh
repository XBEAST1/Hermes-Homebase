#!/usr/bin/env bash
# Run a git command ON THE WORKSTATION (via SSH) so it uses the workstation's own
# auth material and credential helpers. Private/auth tokens never reach the agent host.
#
# Companion to the "run git on the machine that owns the auth" rule in remote-file-access.
# Copy to the agent host, fill in WS_USER/WS_HOST, chmod +x.
#
# Usage:
#   remote-git.sh <repo-path-relative-to-workstation-~> [git args...]
#   remote-git.sh --list <folder-relative-to-~>     # discover git repos under a mounted folder
#
# Examples:
#   remote-git.sh Projects/web status
#   remote-git.sh "My Projects/web" status          # spaces in the repo path are fine
#   remote-git.sh Projects/web commit -am "fix: handle empty input"
#   remote-git.sh --list Projects

set -uo pipefail

WS_USER="CHANGE_ME"      # workstation SSH user
WS_HOST="CHANGE_ME"      # workstation host (e.g. its Tailscale name or IP)
WS_KEY="$HOME/.ssh/remote_mount_ed25519"   # key from phase 06 remote mounts
if echo "$WS_USER$WS_HOST" | grep -q CHANGE_ME; then
  echo "Edit WS_USER/WS_HOST at the top of this script first." >&2
  exit 1
fi

if [ $# -lt 1 ]; then
  sed -n '2,17p' "$0"
  exit 1
fi

if [ "$1" = "--list" ]; then
  shift
  folder="${1:-.}"
  ssh -i "$WS_KEY" -o BatchMode=yes "${WS_USER}@${WS_HOST}" \
    "find ~/$(printf '%q' "$folder") -maxdepth 4 -name .git -type d 2>/dev/null" \
    | sed -E "s#/.git\$##"
  exit 0
fi

repo="$1"; shift
# Quote the repo path and each arg for the remote shell: paths with spaces
# ("My Projects/x") and commit messages with spaces survive intact. The
# leading ~/ stays unquoted so the remote shell still expands it.
remote_cmd="git -C ~/$(printf '%q' "$repo")"
for a in "$@"; do
  remote_cmd+=" $(printf '%q' "$a")"
done
ssh -i "$WS_KEY" -o BatchMode=yes "${WS_USER}@${WS_HOST}" "$remote_cmd"
