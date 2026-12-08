#!/usr/bin/env bash
# Hermes Homebase: scoped SSHFS mounts of chosen folders from another computer (phase 06).
# Install: copy to ~/remote-mount.sh, fill the placeholders, chmod 700.
# Only the folders listed below are mounted, never the whole home, so the other machine's
# ~/.ssh, ~/Library, ~/.config and other credential stores stay off this server.
# Idempotent: folders that are already mounted are skipped.
set -uo pipefail

REMOTE_USER="{{REMOTE_USER}}"
REMOTE_HOST="{{REMOTE_TS_IP}}"       # the other computer's Tailscale IP
REMOTE_HOME="{{REMOTE_HOME}}"        # e.g. /Users/alex on a Mac, /home/alex on Linux
ROOT="$HOME/{{MOUNT_ROOT}}"           # server-side mount root, one subfolder per mounted folder
OPTS="reconnect,ServerAliveInterval=15,ServerAliveCountMax=3,follow_symlinks,IdentityFile=$HOME/.ssh/remote_mount_ed25519,IdentitiesOnly=yes"

# Folders to expose, relative to REMOTE_HOME. Edit this list to add or remove.
FOLDERS=(
{{FOLDERS}}
)

mkdir -p "$ROOT"
mounted=0
for f in "${FOLDERS[@]}"; do
  target="$ROOT/$f"
  mkdir -p "$target"
  if mountpoint -q "$target"; then
    echo "  [skip] $f (already mounted)"
    continue
  fi
  echo "  [mount] $f -> $target"
  if sshfs "${REMOTE_USER}@${REMOTE_HOST}:${REMOTE_HOME}/${f}" "$target" -o "$OPTS"; then
    mounted=$((mounted+1))
  else
    echo "  [WARN] failed to mount $f" >&2
  fi
done

failed=0
for f in "${FOLDERS[@]}"; do mountpoint -q "$ROOT/$f" || failed=$((failed+1)); done
echo "Scoped mounts ready ($mounted newly mounted, $failed missing)."
# Non-zero only when nothing is mounted (other computer unreachable, e.g. asleep or Tailscale not
# up yet at boot), so systemd retries. A partial result stays up: failing it would kill the working
# sshfs mounts in the service's cgroup.
[ "$failed" -lt "${#FOLDERS[@]}" ]
