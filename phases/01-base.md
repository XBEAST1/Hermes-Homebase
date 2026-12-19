# Phase 01: base system

## Purpose

Bring a fresh Debian 13 install to a safe, updated, always-on baseline: packages, network utilities, wired Ethernet settings, timezone and hostname, user services that survive reboots, key-only SSH, compressed swap, laptop lid handling, and Tailscale for private remote access.

## Inputs

- SSH access as a sudo user (phase 00).
- Answers from stop point S2 (asked in step 1.2).

## Steps

### 1.1 Preflight and state file

Run and keep the output for the state file:

```
. /etc/os-release; echo "$PRETTY_NAME"
uname -m
nproc; free -h; df -h /
sudo -n true && echo sudo-ok
ls /sys/class/power_supply/ 2>/dev/null
ls /proc/acpi/button/lid 2>/dev/null; cat /sys/class/dmi/id/chassis_type 2>/dev/null
```

- Not Debian 13: tell the user it is untested and ask whether to continue.
- `sudo -n true` fails: stop and point the user to phase 00, step 5.
- RAM under 4 GB or disk under 64 GB: warn, and ask whether to continue.
- The machine is a laptop if any of these is true: `/proc/acpi/button/lid` exists, the chassis type is 8, 9, 10, 14, 31 or 32, or there is a `BAT*` entry. A laptop with a dead or removed battery shows no `BAT*` entry, so do not rely on that alone. Note `laptop: yes` and `battery: yes/no` for step 1.8.

Create the state file:

```
mkdir -p ~/.hermes-homebase && chmod 700 ~/.hermes-homebase
touch ~/.hermes-homebase/state.md && chmod 600 ~/.hermes-homebase/state.md
```

Fill it in using the format in [AGENT.md](../AGENT.md#state-file): `phase: 01-base`, `step: 1.2`, hardware facts under `notes`.

### 1.2 First questions (stop point S2, includes S3)

Set `status: waiting-for-user` and ask everything at once:

```
## Your turn
What to do:
1. Nothing to install yet. Just answer the questions below.
Then reply with:
- Timezone (IANA name, e.g. Europe/Berlin, America/New_York, Asia/Tokyo)?
- Hostname for the server (lowercase letters, digits, hyphens; current: <hostname>)?
- Modules: all core modules (base, docker-arcane, monitoring, hermes, brain)? Any optional ones (Cockpit, Uptime Kuma, remote folder mounts, Samba share, more brain devices, Agent Reach, yt-dlp, agent importers, development tools, zsh terminal)?
- Chat platform for Hermes: Discord, Telegram, or none (web and terminal only)?
- Did you create a DHCP reservation for <ip> in your router (yes / no / can't)?
- SSH: I will turn off password login and root login. Every device you SSH from needs a key first (phase 00 step 4). Is that done for all of them (yes / list the missing ones)?
```

Record the answers under `answers:` and `modules:`. If the user lists devices without a key, help them add those keys first and only then do step 1.6.

### 1.3 Packages and automatic security updates

```
sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get -y full-upgrade
sudo DEBIAN_FRONTEND=noninteractive apt-get -y install curl git ca-certificates jq htop rsync unattended-upgrades apt-listchanges
```

Enable daily unattended upgrades (Debian's default config already limits them to security and stable updates):

```
printf 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n' | sudo tee /etc/apt/apt.conf.d/20auto-upgrades
sudo systemctl enable --now unattended-upgrades
```

If the upgrade installed a new kernel (`/var/run/reboot-required` exists), reboot now (`sudo systemctl reboot`), wait, and reconnect before continuing.

Docs: https://wiki.debian.org/UnattendedUpgrades

### 1.4 Local copy of this repository

```
git clone https://github.com/XBEAST1/hermes-homebase.git ~/.hermes-homebase/repo
```

Later phases copy templates from here.

### 1.4a Network commands and wired Ethernet power saving

Install `net-tools` for `ifconfig`, `wireless-tools` for `iwconfig`, and `network-manager` for `nmcli`. On a fresh server install the drop-in before the package can start. It limits NetworkManager to Wi-Fi and leaves the wired interfaces and DNS with their existing managers. Preserve the NetworkManager configuration on machines where it is already installed.

```sh
T="$HOME/.hermes-homebase/repo/templates/network"
if ! dpkg-query -W -f='${Status}\n' network-manager 2>/dev/null | grep -Fxq 'install ok installed'; then
    sudo install -D -m 644 "$T/90-homebase-networkmanager.conf" /etc/NetworkManager/conf.d/90-homebase-networkmanager.conf
fi
sudo apt-get install -y --no-install-recommends net-tools wireless-tools network-manager wpasupplicant ethtool
sudo systemctl enable --now NetworkManager.service
for tool in ifconfig iwconfig; do
    if [ ! -e "/usr/local/bin/$tool" ] && [ ! -L "/usr/local/bin/$tool" ]; then
        sudo ln -s "/usr/sbin/$tool" "/usr/local/bin/$tool"
    fi
done
command -v ifconfig iwconfig nmcli
nmcli device status
```

On a fresh wired install, `nmcli device status` lists the existing Debian-managed Ethernet interface as `unmanaged`. `iwconfig` reports no wireless extensions for a wired interface.

Disable **Energy-Efficient Ethernet (EEE)** on each physical wired interface whose driver supports it. The script discovers interfaces by type and hardware backing. It leaves Wi-Fi and virtual interfaces alone and skips adapters that report EEE is unsupported. A boot service applies the policy and hooks reapply it when ifupdown or NetworkManager brings an interface up. This targets Ethernet link power saving and keeps the existing speed, duplex and auto-negotiation settings.

Changing EEE on a live interface can briefly renegotiate the link. Use the server console for the first application when available, or enable the service for the next planned reboot if SSH is your only access.

```sh
sudo install -D -m 755 "$T/hermes-homebase-ethernet-eee" /usr/local/sbin/hermes-homebase-ethernet-eee
sudo install -D -m 644 "$T/hermes-homebase-ethernet-eee.service" /etc/systemd/system/hermes-homebase-ethernet-eee.service
sudo install -d /etc/network/if-up.d
sudo ln -sfn /usr/local/sbin/hermes-homebase-ethernet-eee /etc/network/if-up.d/hermes-homebase-ethernet-eee
sudo install -D -m 755 "$T/hermes-homebase-ethernet-eee-dispatcher" /etc/NetworkManager/dispatcher.d/90-hermes-homebase-ethernet-eee
sudo systemctl daemon-reload
sudo systemctl enable hermes-homebase-ethernet-eee.service
```

At the console, run `sudo systemctl start hermes-homebase-ethernet-eee.service`. After applying the setting or rebooting, run `sudo /usr/local/sbin/hermes-homebase-ethernet-eee --check` and verify a fresh SSH connection. The check reports `EEE disabled` on supported wired adapters and `EEE unsupported` where the driver lacks the feature. A server without a wired adapter has no adapter entries. Check the service journal if a supported adapter cannot be verified.

Docs: [Debian NetworkManager](https://wiki.debian.org/NetworkManager/), [ethtool](https://manpages.debian.org/trixie/ethtool/ethtool.8.en.html), [ifupdown hooks](https://manpages.debian.org/trixie/ifupdown/interfaces.5.en.html)

### 1.5 Timezone, hostname, lingering

```
sudo timedatectl set-timezone <timezone>
sudo hostnamectl set-hostname <hostname>
sudo sed -i "s/^127\.0\.1\.1\s.*/127.0.1.1\t<hostname>/" /etc/hosts
grep -q '^127\.0\.1\.1' /etc/hosts || echo -e "127.0.1.1\t<hostname>" | sudo tee -a /etc/hosts
sudo loginctl enable-linger "$USER"
```

Lingering lets user services (Hermes gateway, Syncthing) start at boot and keep running after logout.

### 1.6 SSH hardening (key login only)

Only after S2 confirmed every device has a key. Your own SSH session must already be key based (it is, if you connected with `BatchMode=yes`).

```
sudo tee /etc/ssh/sshd_config.d/10-hermes-homebase.conf >/dev/null <<'EOF'
# Hermes Homebase: key-only SSH
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
EOF
sudo sshd -t && sudo systemctl reload ssh
```

Keep the current session open. From the agent's machine, open a **new** connection to prove keys still work, and prove passwords are refused:

```
ssh -o BatchMode=yes <user>@<ip> true && echo key-ok
ssh -v -o PubkeyAuthentication=no -o BatchMode=yes <user>@<ip> true 2>&1 | grep 'Authentications that can continue'
```

The second command must list only `publickey` (no `password`, no `keyboard-interactive`).

If `key-ok` does not print, immediately undo through the session that is still open: `sudo rm /etc/ssh/sshd_config.d/10-hermes-homebase.conf && sudo systemctl reload ssh`, then report.

Note: Debian reads the first value it finds for each option, and files in `sshd_config.d/` are read before the main file, so this drop-in wins. `sudo sshd -T` shows the effective values.

### 1.7 Compressed swap (zram)

On every machine: it keeps the server responsive when memory runs short, and costs nothing while memory is free.

```
sudo apt-get -y install systemd-zram-generator
sudo tee /etc/systemd/zram-generator.conf >/dev/null <<'EOF'
[zram0]
zram-size = ram / 2
compression-algorithm = zstd
swap-priority = 100
EOF
sudo systemctl daemon-reload
sudo systemctl start systemd-zram-setup@zram0.service
```

An existing disk swap partition stays as a lower-priority fallback; do not remove it.

### 1.8 Laptop servers

On every machine. It keeps a laptop running when its lid is closed and does nothing on a machine without a lid, so a laptop the detection in 1.1 missed is covered too:

```
sudo mkdir -p /etc/systemd/logind.conf.d
sudo tee /etc/systemd/logind.conf.d/99-ignore-lid.conf >/dev/null <<'EOF'
[Login]
HandleLidSwitch=ignore
HandleLidSwitchExternalPower=ignore
HandleLidSwitchDocked=ignore
EOF
sudo systemctl kill -s HUP systemd-logind
```

Optional battery charge limit (only with `battery: yes`), which helps a battery that is always plugged in: if `/sys/class/power_supply/BAT0/charge_control_end_threshold` exists, offer the user a limit of 80 and, if they agree, make it persistent with a udev rule:

```
echo 'SUBSYSTEM=="power_supply", KERNEL=="BAT0", ATTR{charge_control_end_threshold}="80"' | sudo tee /etc/udev/rules.d/90-battery-limit.rules
echo 80 | sudo tee /sys/class/power_supply/BAT0/charge_control_end_threshold
```

If the file does not exist, the firmware does not support it from Linux; say so and move on (some vendors offer the setting in the BIOS instead).

### 1.9 Tailscale (stop point S4)

Install from Tailscale's apt repository. Check the current commands for Debian trixie at https://tailscale.com/kb/1031/install-linux (use the manual "Debian" instructions, not the one-line script) and https://pkgs.tailscale.com/stable/#debian-trixie. At the time of writing:

```
curl -fsSL https://pkgs.tailscale.com/stable/debian/trixie.noarmor.gpg | sudo tee /usr/share/keyrings/tailscale-archive-keyring.gpg >/dev/null
curl -fsSL https://pkgs.tailscale.com/stable/debian/trixie.tailscale-keyring.list | sudo tee /etc/apt/sources.list.d/tailscale.list
sudo apt-get update && sudo apt-get -y install tailscale
sudo systemctl enable --now tailscaled
```

Start the login in the background and read the login link. `--operator` lets the user (and later Hermes) run `tailscale serve` without sudo.

```
sudo sh -c "nohup tailscale up --operator=$USER > /root/tailscale-up.log 2>&1 &"
sleep 5; sudo cat /root/tailscale-up.log
```

Set `status: waiting-for-user` and stop:

```
## Your turn
What to do:
1. Open this link and log in to Tailscale (create a free account if you have none): <login link>
2. In the Tailscale admin console (https://login.tailscale.com/admin/machines), open the new machine's menu and choose "Disable key expiry", so the server never drops off your network.
3. In https://login.tailscale.com/admin/dns: make sure MagicDNS is on, and under "HTTPS Certificates" click "Enable".
4. Install Tailscale on your everyday computer and phone (https://tailscale.com/download) and log in with the same account.
Then reply with:
- Done with 1 to 4?
```

After the reply:

```
tailscale status
tailscale ip -4
tailscale status --json | jq -r '.Self.DNSName' | sed 's/\.$//'
sudo rm -f /root/tailscale-up.log
```

Write the Tailscale IP and the MagicDNS name (`{{TS_IP}}`, `{{TS_HOST}}`) into the state file `notes`. From now on, prefer connecting over the Tailscale IP: it also works away from home.

Docs: https://tailscale.com/kb/1031/install-linux, https://tailscale.com/kb/1081/magicdns, https://tailscale.com/kb/1153/enabling-https

## Checks

| Check | Command | Expected |
|---|---|---|
| Debian 13 | `. /etc/os-release; echo $VERSION_ID` | `13` |
| Sudo for setup | `sudo -n true && echo ok` | `ok` (setup rule is removed in phase 99) |
| Services | `systemctl is-active ssh tailscaled unattended-upgrades` | `active` three times |
| Auto updates | `apt-config dump \| grep -E 'Periodic::(Update-Package-Lists\|Unattended-Upgrade)'` | both `"1"` |
| Network commands | `command -v ifconfig iwconfig nmcli; nmcli device status` | all three resolve and the device list loads |
| Wired EEE | `systemctl is-enabled hermes-homebase-ethernet-eee.service; sudo /usr/local/sbin/hermes-homebase-ethernet-eee --check` | service enabled and EEE disabled on supported wired adapters |
| Timezone | `timedatectl show -p Timezone --value` | the chosen timezone |
| Hostname | `hostnamectl --static` | the chosen hostname |
| Lingering | `loginctl show-user "$USER" -p Linger` | `Linger=yes` |
| SSH hardened | `sudo sshd -T \| grep -E '^(passwordauthentication\|kbdinteractiveauthentication\|permitrootlogin) '` | all three `no` |
| Key login | from the agent's machine: `ssh -o BatchMode=yes <user>@<ip> true && echo ok` | `ok` |
| Password refused | the second command in step 1.6 | only `publickey` listed |
| zram | `swapon --show` | `/dev/zram0` with priority 100 |
| Lid | `systemd-analyze cat-config systemd/logind.conf \| grep HandleLidSwitch=` | `ignore` |
| Tailscale up | `tailscale status --json \| jq -r .BackendState` | `Running` |
| Tailscale address | `tailscale ip -4` | a `100.x.y.z` address |
| MagicDNS name | `tailscale status --json \| jq -r .Self.DNSName` | ends in `.ts.net.` |
| Operator | `tailscale serve status` (no sudo) | no permission error |
| Reboot survives | `sudo systemctl reboot`, reconnect over the Tailscale IP, rerun the "Services" row | `active` three times |

## Rollback

- SSH locked out: log in on the machine's own keyboard and screen, `sudo rm /etc/ssh/sshd_config.d/10-hermes-homebase.conf && sudo systemctl reload ssh`.
- Wired EEE: disable `hermes-homebase-ethernet-eee.service` and remove `/etc/network/if-up.d/hermes-homebase-ethernet-eee` and `/etc/NetworkManager/dispatcher.d/90-hermes-homebase-ethernet-eee` to stop applying the policy. From the console, restore the previous EEE setting on the affected interface with `sudo ethtool --set-eee <interface> eee on` if it was enabled before.
- zram: `sudo apt-get purge systemd-zram-generator && sudo reboot`.
- Lid: `sudo rm /etc/systemd/logind.conf.d/99-ignore-lid.conf && sudo systemctl kill -s HUP systemd-logind`.
- Battery limit: `sudo rm /etc/udev/rules.d/90-battery-limit.rules`, then write `100` to the threshold file.
- Tailscale: `sudo tailscale logout && sudo apt-get purge tailscale`, and remove the machine in the admin console.
