#!/usr/bin/env bash
# Hermes Homebase: read-only health check (phase 99). Changes nothing.
# Usage: bash healthcheck.sh            prints one line per check: PASS, INFO, WARN or FAIL, then a summary.
# Sections for modules that are not installed are skipped.
set -uo pipefail
export LC_ALL=C
pass=0; warn=0; fail=0
say() { printf '%-4s  %-28s %s\n' "$1" "$2" "$3"; case $1 in PASS) pass=$((pass+1));; WARN) warn=$((warn+1));; FAIL) fail=$((fail+1));; esac; }
has() { command -v "$1" >/dev/null 2>&1; }
TS_IP=$(tailscale ip -4 2>/dev/null | head -1)

echo "== System"
used=$(df --output=pcent / | tail -1 | tr -dc 0-9)
[ "$used" -lt 80 ] && say PASS "disk /" "${used}% used" || { [ "$used" -lt 90 ] && say WARN "disk /" "${used}% used" || say FAIL "disk /" "${used}% used"; }
avail=$(free -m | awk '/^Mem:/{print $7}')
[ "$avail" -gt 500 ] && say PASS "memory" "${avail} MB available" || say WARN "memory" "${avail} MB available"
f=$(systemctl --failed --no-legend --plain | wc -l); [ "$f" -eq 0 ] && say PASS "system services" "none failed" || say FAIL "system services" "$(systemctl --failed --no-legend --plain | awk '{print $1}' | xargs)"
f=$(systemctl --user --failed --no-legend --plain | wc -l); [ "$f" -eq 0 ] && say PASS "user services" "none failed" || say FAIL "user services" "$(systemctl --user --failed --no-legend --plain | awk '{print $1}' | xargs)"
[ -f /var/run/reboot-required ] && say WARN "reboot" "an update needs a reboot" || say PASS "reboot" "not needed"
n=$(apt list --upgradable 2>/dev/null | grep -c upgradable); [ "$n" -eq 0 ] && say PASS "updates" "none pending" || say WARN "updates" "$n packages upgradable"
[ "$(loginctl show-user "$USER" -p Linger --value 2>/dev/null)" = yes ] && say PASS "linger" "user services run without login" || say FAIL "linger" "off: sudo loginctl enable-linger $USER"

echo "== Access"
# sshd lists the login methods it still accepts; this needs no sudo
m=$(ssh -v -o PubkeyAuthentication=no -o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=5 127.0.0.1 true 2>&1 | grep -m1 'Authentications that can continue' | sed 's/.*continue: //' | tr -d '\r')
case "$m" in
  "") say WARN "ssh" "could not ask sshd on 127.0.0.1" ;;
  *password*|*keyboard-interactive*) say FAIL "ssh" "password login is on ($m): phase 01 step 1.6" ;;
  *) say PASS "ssh" "keys only ($m)" ;;
esac
if sudo -n true 2>/dev/null; then
  s=$(sudo -n sshd -T 2>/dev/null | grep -E '^permitrootlogin ' | xargs)
  [ "$s" = "permitrootlogin no" ] && say PASS "ssh root" "root login off" || say FAIL "ssh root" "$s"
  [ -e /etc/sudoers.d/90-hermes-homebase-setup ] && say WARN "setup sudo rule" "still present (phase 99 offers removal)" || say PASS "setup sudo rule" "removed"
fi
if has tailscale; then
  tailscale status >/dev/null 2>&1 && say PASS "tailscale" "connected as $TS_IP" || say FAIL "tailscale" "not connected"
  fun=$(tailscale funnel status 2>/dev/null | grep -c '^https://.*(Funnel on)'); [ "$fun" -eq 0 ] && say PASS "funnel" "nothing public" || say WARN "funnel" "$fun route(s) public on the internet; confirm they are intended"
fi
open=$(ss -ltnH | awk '{print $4}' | grep -E '^(0\.0\.0\.0|\*|\[::\]):' | grep -vE ':(22|22000)$' | sort -u | xargs)
[ -z "$open" ] && say PASS "listening ports" "only SSH and Syncthing on all interfaces" || say WARN "listening ports" "on all interfaces: $open"

if has docker; then
  echo "== Docker"
  while read -r name status; do
    case "$status" in
      *unhealthy*|Exited*|Restarting*|Dead*) say FAIL "container $name" "$status" ;;
      *"health: starting"*) say WARN "container $name" "$status" ;;
      *) say PASS "container $name" "$status" ;;
    esac
  done < <(docker ps -a --format '{{.Names}} {{.Status}}')
  pub=$(docker ps --format '{{.Names}} {{.Ports}}' | grep -E '0\.0\.0\.0:|\[::\]:' | awk '{print $1}' | xargs)
  [ -z "$pub" ] && say PASS "docker ports" "none on all interfaces" || say WARN "docker ports" "on all interfaces: $pub"
  [ "$(docker info --format '{{.LoggingDriver}}' 2>/dev/null)" = json-file ] && docker info --format '{{json .}}' 2>/dev/null | grep -q '"max-size"' \
    && say PASS "docker log limits" "set" || { grep -q max-size /etc/docker/daemon.json 2>/dev/null && say PASS "docker log limits" "set" || say WARN "docker log limits" "not set (phase 02)"; }
fi

if [ -f "$HOME/homepage/config/services.yaml" ]; then
  echo "== Homepage cards"
  while read -r kind value; do
    if [ "$kind" = container ]; then
      st=$(docker inspect -f '{{.State.Status}} {{if .State.Health}}{{.State.Health.Status}}{{end}}' "$value" 2>/dev/null)
      case "$st" in "running healthy"|"running ") say PASS "card $value" "$st" ;; "") say FAIL "card $value" "container missing" ;; *) say FAIL "card $value" "$st" ;; esac
    else
      code=$(curl -s -o /dev/null -m 10 -w '%{http_code}' "$value")
      [ "${code:0:1}" = 2 ] || [ "${code:0:1}" = 3 ] && say PASS "card $value" "HTTP $code" || say FAIL "card $value" "HTTP $code"
    fi
  done < <(grep -oE '^\s+(container|siteMonitor): \S+' "$HOME/homepage/config/services.yaml" | sed -E 's/^\s+//; s/^siteMonitor:/site/; s/^container:/container/')
  code=$(curl -s -o /dev/null -m 10 -w '%{http_code}' "http://$TS_IP:3000/api/healthcheck")
  [ "$code" = 200 ] && say PASS "homepage" "answers" || say FAIL "homepage" "HTTP $code"
fi

if has tailscale; then
  echo "== HTTPS routes"
  tailscale serve status 2>/dev/null | awk '/^https:\/\//{h=$1} /proxy/{print h, $NF}' | while read -r url target; do
    code=$(curl -s -o /dev/null -m 10 -w '%{http_code}' "$target")
    port=${url##*:}; case "$port" in //*) port=443 ;; esac
    [ "$code" != 000 ] && say PASS "route $port" "$target answers ($code)" || say FAIL "route $port" "$target does not answer"
  done
fi

check_profile_prompts() {
  local report rc
  if report=$(timeout 90 python3 "$(dirname -- "${BASH_SOURCE[0]}")/profile_prompts.py" 2>/dev/null); then
    say PASS "profile prompts" "identities and descriptions match Homebase"
  else
    rc=$?
    if [[ $rc == 1 && $report == *': differs: '* ]]; then
      say INFO "profile prompts" "local differences; review in phase 04 before changing anything"
    else
      say WARN "profile prompts" "comparison incomplete; run python3 tools/profile_prompts.py from the checkout"
    fi
  fi
}

if has hermes; then
  echo "== Hermes"
  check_profile_prompts
  hermes --version >/dev/null 2>&1 && say PASS "hermes" "$(hermes --version 2>/dev/null | head -1)" || say FAIL "hermes" "command fails"
  [ "$(systemctl --user is-active hermes-gateway 2>/dev/null)" = active ] && say PASS "gateway" "active" || say FAIL "gateway" "not active"
  bad=$(timeout 180 hermes doctor 2>&1 | grep -cE '✗|✘'); [ "$bad" -eq 0 ] && say PASS "hermes doctor" "no failures" || say FAIL "hermes doctor" "$bad failure(s): run hermes doctor"
  [ "$(stat -c %a "$HOME/.hermes/.env" 2>/dev/null)" = 600 ] && say PASS "hermes .env" "mode 600" || say FAIL "hermes .env" "mode $(stat -c %a "$HOME/.hermes/.env" 2>/dev/null)"
  errs=$(hermes cron list 2>/dev/null | grep -cE 'Last run:.*error')
  [ "$errs" -eq 0 ] && say PASS "cron jobs" "$(hermes cron list 2>/dev/null | grep -c 'Name:') jobs, no failed last run" || say WARN "cron jobs" "$errs job(s) failed last run: hermes cron list"
  snap=$(ls -1t "$HOME/.hermes/state-snapshots" 2>/dev/null | head -1)
  if [ -n "$snap" ]; then
    age=$(( ( $(date +%s) - $(stat -c %Y "$HOME/.hermes/state-snapshots/$snap") ) / 3600 ))
    [ "$age" -le 36 ] && say PASS "hermes snapshot" "$snap (${age} h old)" || say WARN "hermes snapshot" "newest is ${age} h old"
  else say WARN "hermes snapshot" "none yet"; fi
fi

B="${WIKI_PATH:-$HOME/brain}"
if [ -d "$B" ]; then
  echo "== Brain"
  for f in SCHEMA.md AGENTS.md index.md log.md me.md; do [ -f "$B/$f" ] || say FAIL "brain file" "$f missing"; done
  say PASS "brain pages" "$(find "$B/entities" "$B/concepts" "$B/comparisons" "$B/queries" -name '*.md' 2>/dev/null | wc -l) knowledge pages"
  n=$(find "$B/inbox" -maxdepth 1 -type f ! -name '.*' -mmin +1500 | wc -l)
  [ "$n" -eq 0 ] && say PASS "brain inbox" "nothing older than a day" || say WARN "brain inbox" "$n note(s) waiting over a day (blocked? see log.md)"
  last=$(grep -E '^## \[' "$B/log.md" | tail -1); say PASS "brain log" "${last:-empty}"
  if git -C "$B" rev-parse --git-dir >/dev/null 2>&1; then
    if git -C "$B" check-ignore --no-index -q inbox/__check__.md && [ -z "$(git -C "$B" ls-files -- inbox/)" ]; then
      say PASS "brain backup scope" "inbox ignored and untracked"
    else
      say FAIL "brain backup scope" "inbox is not excluded; see docs/updating.md"
    fi
    local_head=$(git -C "$B" rev-parse --verify HEAD 2>/dev/null || true)
    tracked_head=$(git -C "$B" rev-parse --verify origin/main 2>/dev/null || true)
    if [ -n "$local_head" ] && [ "$local_head" = "$tracked_head" ]; then
      say PASS "brain backup ref" "matches local origin/main cache; use cron history for backup freshness"
    else
      say WARN "brain backup ref" "local HEAD differs from the cached origin/main or backup not initialized"
    fi
  fi
  brain_state="${BRAIN_JOB_STATE:-${HERMES_HOME:-$HOME/.hermes}/state/brain}"
  [ ! -f "$brain_state/pending-ingest.json" ] || say WARN "brain intake" "unresolved claim; see docs/troubleshooting.md"
  if has syncthing && [ "$(systemctl --user is-active syncthing 2>/dev/null)" = active ]; then
    say PASS "syncthing" "active"
    conn=$(syncthing cli show connections 2>/dev/null | grep -c '"connected": true'); total=$(syncthing cli show connections 2>/dev/null | grep -c '"connected":')
    [ "$conn" -gt 0 ] && say PASS "syncthing devices" "$conn of $total connected" || say WARN "syncthing devices" "none connected now (devices asleep?)"
    ss -ltnH | grep -q '127.0.0.1:8384' && say PASS "syncthing GUI" "localhost only" || say WARN "syncthing GUI" "not on 127.0.0.1:8384"
  else
    say FAIL "syncthing" "not active"
  fi
fi

U="$HOME/.config/systemd/user"
if [ -f "$U/remote-mount.service" ]; then
  echo "== Optional"
  [ "$(systemctl --user is-active remote-mount)" = active ] && say PASS "remote mounts" "$(findmnt -t fuse.sshfs -n | wc -l) folder(s) mounted" || say WARN "remote mounts" "service not active (computer asleep?)"
fi

echo "== Summary: $pass passed, $warn warnings, $fail failed"
[ "$fail" -eq 0 ]
