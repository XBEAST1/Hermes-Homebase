# Phase 06: optional modules

## Purpose

Extras the user picked in phase 01 (`modules:` in the state file). Each module is independent: do only the chosen ones, in any order. Skip this phase if none were chosen.

Rule for every module with a web page: bind it to `{{TS_IP}}` or `127.0.0.1`, publish it with `tailscale serve` on the port from the phase 03 port plan, and add a Homepage card.

## Cockpit: private server controls

Cockpit provides a browser interface for Debian host administration. It includes **Overview** for host controls, **Storage** for disks, filesystems and mounts, and **Software updates** for Debian package updates. Keep Cockpit on the tailnet with its normal Debian account sign-in. Keep any existing public Funnel routes separate.

1. Check that TCP port 9090 is free (`ss -lnt '( sport = :9090 )'`) and port 8449 is unused in `tailscale serve status`. If Cockpit is already configured, review its settings before changing them. Replace `{{TS_HOST}}` with the server's full MagicDNS name. Set the socket binding before installing the packages so the listener starts on loopback.

   ```sh
   sudo install -d -m 0755 /etc/cockpit /etc/systemd/system/cockpit.socket.d
   sudo tee /etc/systemd/system/cockpit.socket.d/90-homebase-loopback.conf >/dev/null <<'SOCKET'
   [Socket]
   ListenStream=
   ListenStream=127.0.0.1:9090
   SOCKET
   sudo tee /etc/cockpit/cockpit.conf >/dev/null <<'CONFIG'
   [WebService]
   Origins = https://{{TS_HOST}}:8449
   ProtocolHeader = X-Forwarded-Proto
   LoginTo = false
   CONFIG
   sudo apt-get install -y --no-install-recommends cockpit-ws cockpit-system cockpit-storaged cockpit-packagekit
   sudo systemctl daemon-reload
   sudo systemctl enable --now cockpit.socket
   sudo systemctl restart cockpit.socket
   ss -H -lnt '( sport = :9090 )'
   ```

2. Confirm the only listener on port 9090 is `127.0.0.1:9090`. Run `tailscale serve --bg --https=8449 http://127.0.0.1:9090` using the Tailscale operator account (or with sudo if needed). Check that `tailscale serve status` shows 8449 as **tailnet only** and that port 8449 does not appear in the public Funnel list.

3. Add this card under `Server` in `~/homepage/config/services.yaml`:

   ```yaml
       - Server controls:
           icon: mdi-power
           href: https://{{TS_HOST}}:8449/
           description: Host controls, storage and software updates
   ```

4. From a tailnet device, open the Homepage card and verify that Cockpit prompts for a Debian account sign-in. Use the existing Debian admin account and Cockpit's administrative access when needed. Verify that **Overview**, **Storage**, and **Software updates** open. From the server, `cockpit-bridge --packages` should list `storage` and `updates`. Do not apply updates, modify disks, or restart just to test the pages.

**Existing Cockpit install:** add the two pages without changing its URL or socket settings:

```sh
sudo apt-get install -y --no-install-recommends cockpit-storaged cockpit-packagekit
cockpit-bridge --packages
```

Refresh the browser after installing. A server reboot is not needed.

To disable this module, remove the card, run `tailscale serve --https=8449 off`, and run `sudo systemctl disable --now cockpit.socket`. Check that the other Serve and Funnel routes still work.

[Cockpit reverse-proxy settings](https://docs.cockpit-project.org/cockpit-guide/main/man/cockpit.conf.5.html) · [Cockpit applications](https://cockpit-project.org/applications)

## Uptime Kuma: uptime checks with phone alerts

Beszel (phase 03) already alerts when the server goes offline or the disk fills up. Uptime Kuma adds checks per app and per website, with an uptime history and alerts to Discord, Telegram, email and many more. Like Beszel it runs on this server, so it cannot report the whole server being offline; for that, a free outside checker (for example UptimeRobot or Healthchecks.io) pointed at a public URL is the right tool.

Docs: https://github.com/louislam/uptime-kuma/wiki

1. Merge `templates/compose/optional/uptime-kuma.yaml` into `~/monitoring/compose.yaml`: the `uptime-kuma` service under `services:` and the `uptime-kuma-data:` volume under `volumes:`. Fill `{{TS_IP}}`.
   ```
   cd ~/monitoring && docker compose config --quiet && docker compose up -d uptime-kuma
   tailscale serve --bg --https=8446 http://{{TS_IP}}:3001
   ```
   It runs on the host network, listening on the Tailscale address only, so it can also check services bound to `127.0.0.1` (Hermes). Wait until `docker ps` shows it `(healthy)` (up to a minute).
2. Homepage card, in the `Server` group of `~/homepage/config/services.yaml` (and raise that group's `columns` in `settings.yaml` from 3 to 4):
   ```
       - Uptime Kuma:
           icon: sh-uptime-kuma
           href: https://{{TS_HOST}}:8446
           description: Uptime checks and alerts
           server: local
           container: uptime-kuma
   ```
3. Stop point:
   ```
   ## Your turn
   Open https://{{TS_HOST}}:8446
   1. When asked for a database, choose SQLite. Create the admin account (save it in your password manager).
   2. Settings > Notifications > Setup Notification: pick where alerts should go (Discord, Telegram, email, ...). Tick "Default enabled".
   3. Add New Monitor (type HTTP(s), interval 60 s) for each:
        Homepage       http://{{TS_IP}}:3000/api/healthcheck
        Arcane         http://{{TS_IP}}:3552/api/health
        Beszel         http://{{TS_IP}}:8090/api/health
        Dozzle         http://{{TS_IP}}:8081/healthcheck
        Hermes         http://127.0.0.1:9120/login
      plus any website or app of yours that should never be down.
   Reply "kuma done". Optional: create a Status Page with these monitors and tell me its slug (the part after /status/) for live counts on Homepage.
   ```
4. If the user gave a slug, add to the Uptime Kuma card:
   ```
           widget:
             type: uptimekuma
             url: http://{{TS_IP}}:3001
             slug: <slug>
   ```

Checks: `docker inspect -f '{{.State.Health.Status}}' uptime-kuma` is `healthy`; `ss -ltn | grep ':3001 '` shows only `{{TS_IP}}`; the card on Homepage is green.
Rollback: `cd ~/monitoring && docker compose rm -sf uptime-kuma`, remove the service and volume from `compose.yaml`, `tailscale serve --https=8446 off`, remove the card. Delete its data (`docker volume rm monitoring_uptime-kuma-data`) only after asking.

## Remote folder mounts: let Hermes work on files from another computer

Mounts chosen folders of the user's Mac or Linux PC on the server over SSHFS, so Hermes can read and edit project files without copying them. Only listed folders are mounted, never the whole home: the other computer's SSH keys, browser profiles and config stay out of reach. The mounts come back on their own when the other computer wakes up or returns to the network.

Docs: https://github.com/libfuse/sshfs

1. Server side:
   ```
   sudo apt-get install -y sshfs
   ssh-keygen -t ed25519 -N '' -C "remote-mount@{{HOSTNAME}}" -f ~/.ssh/remote_mount_ed25519
   cat ~/.ssh/remote_mount_ed25519.pub
   ```
2. Stop point:
   ```
   ## Your turn
   On the computer whose folders Hermes should reach:
   1. Turn on SSH login.
      Mac: System Settings > General > Sharing > Remote Login: on. Click (i), turn on "Allow full disk access for remote users" (needed for Desktop, Documents and Downloads), and allow only your user.
      Linux: sudo apt install openssh-server
   2. Add the server's key: append this line to ~/.ssh/authorized_keys on that computer:
      <the public key above>
      (In Terminal: mkdir -p ~/.ssh && echo '<key>' >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys)
   3. Show me its SSH fingerprint, so I can check I reach the right machine:
      Mac or Linux: ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
   Reply with: that fingerprint line, your username on that computer, its Tailscale name, and the folders to share (relative to your home, e.g. "Documents", "Projects/work").
   ```
3. Verify the host key before first use:
   ```
   ssh-keyscan -t ed25519 <tailscale IP> 2>/dev/null > /tmp/remote.key
   ssh-keygen -lf /tmp/remote.key        # must match the user's line exactly
   cat /tmp/remote.key >> ~/.ssh/known_hosts && rm /tmp/remote.key
   ssh -i ~/.ssh/remote_mount_ed25519 -o BatchMode=yes <user>@<tailscale IP> true && echo ok
   ```
   Find the Tailscale IP with `tailscale status`. If the fingerprint differs, stop and tell the user.
4. Install the script and service from `templates/remote-mounts/`:
   ```
   cp ~/.hermes-homebase/repo/templates/remote-mounts/remote-mount.sh ~/ && chmod 700 ~/remote-mount.sh
   mkdir -p ~/.config/systemd/user
   cp ~/.hermes-homebase/repo/templates/remote-mounts/remote-mount.service ~/.config/systemd/user/
   ```
   Fill the placeholders: `{{REMOTE_USER}}`, `{{REMOTE_TS_IP}}`, `{{REMOTE_HOME}}` (`/Users/<user>` on a Mac, `/home/<user>` on Linux), `{{MOUNT_ROOT}}` (a short name for the other computer, e.g. `mac`; used in both files) and `{{FOLDERS}}` (one quoted folder per line, e.g. `  "Documents"`).
   ```
   systemctl --user daemon-reload && systemctl --user enable --now remote-mount
   ls ~/<mount root>/
   ```
5. Install the `remote-file-access` skill, so Hermes knows how to work through the mounts (and how to recover a dropped one), and runs git on the other computer instead of the server:
   ```
   mkdir -p ~/.hermes/skills/autonomous-ai-agents
   cp -r ~/.hermes-homebase/repo/templates/hermes/skills/remote-file-access ~/.hermes/skills/autonomous-ai-agents/
   ```
   In its `scripts/remote-git.sh`, fill `WS_USER` and `WS_HOST` with the user name and Tailscale IP from step 2.
6. Tell the user: files under `~/<mount root>/` are the real files on their computer; Hermes edits them in place. When that computer sleeps, the folders are empty until it wakes up (the service retries every 30 seconds). Remove a folder from the list in `~/remote-mount.sh` and restart the service to stop sharing it.

Checks: `systemctl --user is-active remote-mount` is `active`; `findmnt -t fuse.sshfs` lists exactly the chosen folders; `ls` of a mounted folder shows the user's files.
Rollback: `systemctl --user disable --now remote-mount`, delete the two files and `~/.hermes/skills/autonomous-ai-agents/remote-file-access`, and ask the user to remove the key line from `authorized_keys` on their computer.

## More brain devices

Add a phone, a second computer or a tablet to the brain at any time: repeat phase 05 step 5.6 for the new device. On a phone, Syncthing-Fork (Android) or Möbius Sync (iPhone) plus Obsidian work the same way; keep the brain folder "Receive Only" there too.

## Steadway: model health checks for Hermes

Steadway tests every model Hermes has keys for on a schedule, reports which ones still work, and can repair Hermes' fallback list when one breaks. It has its own repo and install guide; follow those, then add the Homebase pieces below.

Repo and docs: https://github.com/XBEAST1/steadway (install: `docs/deployment.md` there).

- Use its tailnet setup: `STEADWAY_ACCESS_MODE=tailscale`, `STEADWAY_PUBLIC_ORIGIN=https://{{TS_HOST}}:8447`, `STEADWAY_OPERATOR_LOGIN=<the user's Tailscale login email>` (ask the user; `tailscale status --json | jq -r '.User[] | .LoginName'` lists the logins), port 8765 on `127.0.0.1`. Without the operator login the service does not start. Publish it: `tailscale serve --bg --https=8447 http://127.0.0.1:8765`.
- Homepage card in the `AI` group:
  ```
      - Steadway:
          icon: mdi-heart-pulse
          href: https://{{TS_HOST}}:8447
          description: Model health checks
  ```
  No status dot: Steadway answers plain probes with 403 by design, so a `siteMonitor` would always show red.

## Agent Reach: read X, Reddit, GitHub and any page

Lets Hermes read real posts and comments instead of search snippets. Both tools below install with `uv`, which the Hermes installer already put in `~/.local/bin`.

```
uv tool install agent-reach     # or follow github.com/Panniantong/Agent-Reach
agent-reach doctor
```

Report which platforms `doctor` shows as working. X and Reddit need a login and rate-limit bots: tell the user to use a spare account, never their main one.

## yt-dlp: video and audio from YouTube and other sites

Hermes uses it to fetch transcripts and audio.

```
uv tool install yt-dlp
yt-dlp --version
```

## Agent importers: bring history from other agents

Imports history from OpenClaw, Claude Code, Codex or Cursor into Hermes.

```
hermes plugins install agent-importers --enable
hermes import-agent --help
```

The user picks what to import; do not import on your own.

## Terminal: zsh with the Homebase prompt

Makes the server's terminal nicer for the user when they SSH in: zsh with Oh My Zsh, a Starship prompt (Catppuccin colours, the Debian logo, the folder, the git branch, the time), autosuggestions and syntax highlighting, smarter `cd` (zoxide), fuzzy history search (fzf) and `ls` with icons (eza). Hermes is not affected: it runs its commands in bash.

Docs: https://starship.rs, https://github.com/ohmyzsh/ohmyzsh/wiki

1. Install. Everything except Oh My Zsh comes from Debian, so normal updates keep it current. Oh My Zsh is cloned from its repo (never run its piped installer):
   ```
   sudo apt-get install -y zsh zsh-autosuggestions zsh-syntax-highlighting starship zoxide fzf eza
   [ -d ~/.oh-my-zsh ] || git clone --depth 1 https://github.com/ohmyzsh/ohmyzsh.git ~/.oh-my-zsh
   ```
2. Copy the templates, keeping a backup of an existing `.zshrc`:
   ```
   T=~/.hermes-homebase/repo/templates/terminal
   [ -f ~/.zshrc ] && cp ~/.zshrc ~/.zshrc.before-homebase
   mkdir -p ~/.config ~/.dotfiles/zsh
   cp $T/zshrc ~/.zshrc
   cp $T/starship.toml ~/.config/starship.toml
   cp $T/dotfiles/zsh/*.zsh ~/.dotfiles/zsh/
   ```
   If the old `.zshrc` added something to `PATH` (an installer's line, for example), copy that line into `~/.dotfiles/zsh/exports.zsh`.
3. Make zsh the login shell and test it:
   ```
   sudo chsh -s /usr/bin/zsh {{USER}}
   zsh -n ~/.zshrc && echo syntax-ok
   zsh -i -c 'command -v hermes; STARSHIP_SHELL=zsh starship prompt' 2>&1 | tail -2
   ```
   The last command prints the path of `hermes` and a prompt line. It must not print a `[WARN]` line: Debian's Starship is older than the newest one, and a setting it does not know switches off part of the prompt.
4. Stop point:
   ```
   ## Your turn
   The prompt uses icons from a Nerd Font. On the computer you SSH in from:
   1. Install a Nerd Font, e.g. "JetBrainsMono Nerd Font" from https://www.nerdfonts.com/font-downloads
      (Mac: brew install --cask font-jetbrains-mono-nerd-font)
   2. Select it in your terminal app's font settings.
   3. Open a new SSH session to the server. The prompt starts with the Debian logo.
   Reply "terminal done", or tell me what you see.
   ```
   Without a Nerd Font everything works, but the logo and icons show as empty boxes.

What the user gets, for your report: `ll`/`ls` with icons and git status, `cd` jumps to frequently used folders by part of their name (`cd brain`), Ctrl+R searches history, Ctrl+T finds files, grey suggestions from history (→ to accept), red commands that do not exist, git shortcuts (`gs`, `gp`, `glog`, ...), `dps`/`dcu`/`dcd` for Docker, and `mkcd`, `extract`, `killport`. `rm` asks before deleting. Aliases live in `~/.dotfiles/zsh/aliases.zsh`.

Checks: `getent passwd {{USER}} | cut -d: -f7` is `/usr/bin/zsh`; `zsh -n ~/.zshrc` prints nothing; the prompt test above shows no `[WARN]`; `command -v hermes` works inside zsh.
Rollback: `sudo chsh -s /bin/bash {{USER}}`, restore `~/.zshrc.before-homebase` if it exists. The packages and `~/.oh-my-zsh` can stay; remove them only if the user asks.

## Checks

Run the checks listed under each module the user chose. Then update `modules:` and the port plan in the state file.
