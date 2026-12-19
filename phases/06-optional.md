# Phase 06: optional modules

## Purpose

Extras the user picked in phase 01 (`modules:` in the state file). Each module is independent: do only the chosen ones, in any order. Skip this phase if none were chosen.

Rule for every module with a web page: bind it to `{{TS_IP}}` or `127.0.0.1`, publish it with `tailscale serve` on the port from the phase 03 port plan, and add a Homepage card.

## Cockpit: private server controls

Cockpit provides a browser interface for Debian host administration. It includes **Overview** for host controls, **Storage** for disks, filesystems and mounts, and **Software updates** for Debian package updates. Keep Cockpit on the tailnet with its normal Debian account sign-in. Keep any existing public Funnel routes separate.

1. Check that TCP port 9090 is free (`ss -lnt '( sport = :9090 )'`) and port 8447 is unused in `tailscale serve status`. If Cockpit is already configured, review its settings before changing them. Replace `{{TS_HOST}}` with the server's full MagicDNS name. Set the socket binding before installing the packages so the listener starts on loopback.

   ```sh
   sudo install -d -m 0755 /etc/cockpit /etc/systemd/system/cockpit.socket.d
   sudo tee /etc/systemd/system/cockpit.socket.d/90-homebase-loopback.conf >/dev/null <<'SOCKET'
   [Socket]
   ListenStream=
   ListenStream=127.0.0.1:9090
   SOCKET
   sudo tee /etc/cockpit/cockpit.conf >/dev/null <<'CONFIG'
   [WebService]
   Origins = https://{{TS_HOST}}:8447
   ProtocolHeader = X-Forwarded-Proto
   LoginTo = false
   CONFIG
   sudo apt-get install -y --no-install-recommends cockpit-ws cockpit-system cockpit-storaged cockpit-packagekit
   sudo systemctl daemon-reload
   sudo systemctl enable --now cockpit.socket
   sudo systemctl restart cockpit.socket
   ss -H -lnt '( sport = :9090 )'
   ```

2. Confirm the only listener on port 9090 is `127.0.0.1:9090`. Run `tailscale serve --bg --https=8447 http://127.0.0.1:9090` using the Tailscale operator account (or with sudo if needed). Check that `tailscale serve status` shows 8447 as **tailnet only** and that port 8447 does not appear in the public Funnel list.

3. Add this card under `Server` in `~/homepage/config/services.yaml`:

   ```yaml
       - Server controls:
           icon: mdi-power
           href: https://{{TS_HOST}}:8447/
           description: Host controls, storage and software updates
   ```

4. From a tailnet device, open the Homepage card and verify that Cockpit prompts for a Debian account sign-in. Use the existing Debian admin account and Cockpit's administrative access when needed. Verify that **Overview**, **Storage**, and **Software updates** open. From the server, `cockpit-bridge --packages` should list `storage` and `updates`. Do not apply updates, modify disks, or restart just to test the pages.

**Existing Cockpit install:** add the two pages without changing its URL or socket settings:

```sh
sudo apt-get install -y --no-install-recommends cockpit-storaged cockpit-packagekit
cockpit-bridge --packages
```

Refresh the browser after installing. A server reboot is not needed.

To disable this module, remove the card, run `tailscale serve --https=8447 off`, and run `sudo systemctl disable --now cockpit.socket`. Check that the other Serve and Funnel routes still work.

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

Mounts chosen folders of the user's Mac or Linux PC on the server over SSHFS, so Hermes can read and edit project files without copying them. The mounts return when the other computer wakes or reconnects.

> This is a trusted-computer workflow, not an access boundary. The folder list limits what is mounted, not what the SSH key can reach. The key below permits login as the remote user, with that user's normal permissions, and these mounts are writable and follow remote symlinks. Use this setup only if you trust the server with that account. For restricted access, use a separately confined account or export; do not reuse this account key for read-only Brain intake.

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
      Mac: System Settings > General > Sharing > Remote Login: on. Allow only the account you intend to use. Leave full disk access off unless you explicitly need protected directories and accept the broader access it grants.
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

## Samba: one folder in Finder and Explorer (optional)

Makes one folder on the server appear as a network drive on the tailnet, with its own login. Samba listens on the Tailscale address only, so nothing is exposed on the LAN, and the share is read-only by default. Use it to move files by hand; it does not replace Syncthing for the brain.

Docs: https://www.samba.org/samba/docs/current/man-html/smb.conf.5.html

1. Install Samba, create the folder, and render the template:
   ```sh
   sudo apt-get install -y samba
   sudo install -d -m 0750 ~/share
   cp ~/.hermes-homebase/repo/templates/samba/smb.conf ~/.hermes-homebase/tmp/smb.conf
   ```
   Fill `{{TS_IP}}`, `{{HOME}}` and `{{USER}}` in the copy, check it, and install it:
   ```sh
   sudo testparm -s ~/.hermes-homebase/tmp/smb.conf     # "Loaded services file OK."
   sudo cp /etc/samba/smb.conf /etc/samba/smb.conf.before-homebase
   sudo cp ~/.hermes-homebase/tmp/smb.conf /etc/samba/smb.conf
   rm ~/.hermes-homebase/tmp/smb.conf
   sudo systemctl disable --now nmbd
   sudo systemctl enable --now smbd
   ```
   The template binds to the Tailscale address, requires SMB3 and refuses guest logins. Add a drop-in so smbd waits for Tailscale and retries if the address is not up yet at boot:
   ```sh
   sudo install -d -m 0755 /etc/systemd/system/smbd.service.d
   sudo cp ~/.hermes-homebase/repo/templates/samba/10-homebase.conf /etc/systemd/system/smbd.service.d/
   sudo systemctl daemon-reload && sudo systemctl restart smbd
   ```
2. Stop point (the Samba password is a secret, so the user types it):
   ```
   ## Your turn
   Samba needs its own password for your account. It is not your Linux password; use a new one and save it in your password manager.
   On your computer run:
      ssh -t <user>@{{TS_IP}} sudo smbpasswd -a <user>
   Then open the share and tell me what you see:
      Mac: Finder > Go > Connect to Server (Cmd+K), enter smb://{{TS_HOST}}/share
      Windows: Explorer's address bar, enter \\{{TS_HOST}}\share
      Linux: smb://{{TS_HOST}}/share in your file manager
   Reply "share works", or paste the error.
   ```
3. For uploads, change `read only = yes` to `read only = no` in `[share]`, keep the masks, and run `sudo systemctl restart smbd`. Files stay owned by `{{USER}}`; the share never follows symlinks out of its folder.
4. If the share opens but is empty, Debian's AppArmor profile is the usual cause: it regenerates `/etc/apparmor.d/samba/smbd-shares` from the share paths at start. Check `sudo journalctl -u smbd -n 20` and that this file lists the folder; if it does not, restart smbd and open the share again. Lower `server min protocol` only for a client too old for SMB3.

Checks: `systemctl is-active smbd` is `active`; `ss -ltnH` shows `445` on `{{TS_IP}}` and `127.0.0.1` only, never `0.0.0.0`; `sudo testparm -s` exits 0; `sudo pdbedit -L` lists `{{USER}}`; the user opens the share and reads a test file.
Rollback: `sudo systemctl disable --now smbd`, restore or delete `/etc/samba/smb.conf.before-homebase`, delete the drop-in and run `sudo systemctl daemon-reload`, then `sudo smbpasswd -x {{USER}}` if the login should go too. Remove `~/share` only after asking.

## More brain devices

Add a phone, a second computer or a tablet to the brain at any time: repeat phase 05 step 5.6 for the new device. On a phone, Syncthing-Fork (Android) or Möbius Sync (iPhone) plus Obsidian work the same way; keep the brain folder "Receive Only" there too.

## Agent Reach: read X, Reddit, GitHub and any page

Lets Hermes read real posts and comments instead of search snippets. Both tools below install with `uv`. If `uv` is missing from PATH, use the Hermes-managed executable under `~/.hermes/tools/uv-*/uv`, or install it from the [uv documentation](https://docs.astral.sh/uv/getting-started/installation/).

```
uv tool install https://github.com/Panniantong/Agent-Reach/releases/latest/download/agent-reach.zip
agent-reach setup
agent-reach doctor
```

Docs: https://github.com/Panniantong/Agent-Reach/blob/main/docs/install.md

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

## Development tools: RTK and ast-grep (optional)

For using the server as a coding machine. Neither tool is needed by Hermes, the Brain or the default agent; skip this module if the user will only chat. Both are single binaries in `~/.local/bin`, so removing one is a file delete.

### RTK

RTK (Rust Token Killer) filters command output before it reaches the model: `git`, tests, grep, `ls` and similar commands return a compact summary. Hermes does not rewrite commands by itself, so the agent calls it with an explicit prefix: `rtk git status`, `rtk test`, `rtk grep <pattern>`. `rtk init --agent hermes` installs a third-party plugin that rewrites every `terminal` command; that changes what the agent runs, so offer it and do not install it unasked.

Install from the release package, never from a piped installer. Check the architecture and pick the matching file. `rtk` is the default build (source-available under BUSL-1.1); `rtk-oss` is the same binary under Apache-2.0, use it when the user wants an OSI licence only.

```sh
arch=$(dpkg --print-architecture)      # amd64 or arm64
case "$arch" in amd64|arm64) ;; *) echo "unsupported architecture: $arch"; exit 1 ;; esac
mkdir -p ~/.hermes-homebase/tmp
curl -fsSL -o ~/.hermes-homebase/tmp/rtk.deb "https://github.com/rtk-ai/rtk/releases/latest/download/rtk_${arch}.deb"
sudo apt-get install -y ~/.hermes-homebase/tmp/rtk.deb
rm ~/.hermes-homebase/tmp/rtk.deb
rtk --version
rtk gain                                # the savings dashboard
```

`rtk gain` must be a known subcommand: on a fresh install it prints `No tracking data yet` and fills in as RTK runs commands. If it reports an unknown command, the wrong `rtk` (Rust Type Kit) is installed: remove it with `cargo uninstall rtk` and repeat with the release package.

### ast-grep

ast-grep searches and rewrites code by syntax tree instead of text, e.g. `ast-grep --pattern 'print($A)' --lang python .`. Install the release binary and copy only `ast-grep` out of the archive: the same archive also holds an `sg` binary, and `/usr/bin/sg` belongs to `login`, so installing that file would shadow the system tool.

```sh
arch=$(dpkg --print-architecture)      # amd64 -> x86_64, arm64 -> aarch64
case "$arch" in
    amd64) target=x86_64 ;;
    arm64) target=aarch64 ;;
    *) echo "unsupported architecture: $arch"; exit 1 ;;
esac
mkdir -p ~/.local/bin ~/.hermes-homebase/tmp/ast-grep
curl -fsSL -o ~/.hermes-homebase/tmp/ast-grep.zip "https://github.com/ast-grep/ast-grep/releases/latest/download/app-${target}-unknown-linux-gnu.zip"
python3 -m zipfile -e ~/.hermes-homebase/tmp/ast-grep.zip ~/.hermes-homebase/tmp/ast-grep
install -m 755 ~/.hermes-homebase/tmp/ast-grep/ast-grep ~/.local/bin/ast-grep
rm ~/.hermes-homebase/tmp/ast-grep/ast-grep ~/.hermes-homebase/tmp/ast-grep/sg ~/.hermes-homebase/tmp/ast-grep.zip
rmdir ~/.hermes-homebase/tmp/ast-grep
ast-grep --version
```

Checks: `rtk --version` and `ast-grep --version` print versions; `rtk gain` prints the dashboard; `rtk git status` in a repository prints a compact status; `ast-grep --pattern 'print($A)' --lang python .` in a Python repository lists matches; `command -v sg` still prints `/usr/bin/sg`. A postinstall warning from `ast-grep` on each run is harmless.
Rollback: `sudo apt-get remove rtk`, `rm ~/.local/bin/ast-grep`, and delete `~/.config/rtk` if RTK was configured.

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
