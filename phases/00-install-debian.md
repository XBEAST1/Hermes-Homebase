# Phase 00: install Debian (for you, the human)

This is the only phase you do by hand. It takes about 30 minutes. At the end you paste one prompt into your coding agent and it takes over.

## What you need

- The machine that will become the server (see [requirements](../README.md#requirements)). Everything on its disk will be erased.
- A USB stick (1 GB or more) and another computer to write the installer to it.
- A wired network connection if possible.
- Your everyday computer (the one your coding agent runs on).

## 1. Download and write the installer

1. Download the **Debian 13 "trixie" netinst** image for your CPU (`amd64` for most PCs and laptops, `arm64` for ARM boards): https://www.debian.org/distrib/netinst
2. Write it to the USB stick with [balenaEtcher](https://etcher.balena.io/) or Raspberry Pi Imager (both work on macOS, Windows and Linux).
3. Raspberry Pi 5: use Raspberry Pi Imager and pick "Raspberry Pi OS Lite (64-bit)" instead; it is Debian 13 based. Untested in v1 but expected to work.

## 2. Install

Boot the machine from the USB stick (usually F12, F2 or Esc at power on picks the boot device). The graphical and the text installer are both fine. Full manual: https://www.debian.org/releases/trixie/installmanual

Choices that matter:

| Screen | Choose |
|---|---|
| Hostname | Something short, e.g. `homebase`. The agent can change it later. |
| Root password | **Leave it empty.** Debian then gives your user `sudo`, which the agent needs. |
| User | Your name and a username, plus a strong password. Write it down somewhere safe. |
| Partitioning | "Guided, use entire disk". One partition is fine. |
| Software selection | **Untick** "Debian desktop environment" and every desktop (GNOME, KDE, ...). **Tick** only "SSH server" and "standard system utilities". |

If you already set a root password: log in as root after the install and run `apt install sudo && usermod -aG sudo <your-user>`, then log out and back in as your user.

## 3. Find the IP and reserve it

1. Log in on the machine itself (keyboard and screen) and run:
   ```
   ip -br a
   ```
   Note the address on the line that says `UP`, e.g. `192.168.1.50`.
2. In your router's admin page, create a **DHCP reservation** for this machine so the address never changes. The setting is usually under LAN, DHCP or "address reservation". If you cannot find it, the agent will still work; you will just use the Tailscale address later.
3. Laptop as server: keep it plugged in. The agent will make it ignore the lid, so you can close it.

## 4. Let your computer log in with a key

Coding agents cannot type passwords, so they need key login. On your **everyday computer** (macOS, Linux, or Windows PowerShell):

1. Create a key if you do not have one (press Enter at every question):
   ```
   ssh-keygen -t ed25519
   ```
2. Copy it to the server (asks for your server password once):
   ```
   ssh-copy-id <user>@<ip>
   ```
   Windows without `ssh-copy-id`:
   ```
   type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh <user>@<ip> "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
   ```
3. Test it. This must log you in **without** asking for a password:
   ```
   ssh <user>@<ip>
   ```

## 5. Allow passwordless sudo during setup

The agent runs `sudo` without a terminal, so it cannot answer password prompts. While still logged in to the server, run:

```
echo "$USER ALL=(ALL) NOPASSWD:ALL" | sudo tee /etc/sudoers.d/90-hermes-homebase-setup
sudo chmod 440 /etc/sudoers.d/90-hermes-homebase-setup
sudo visudo -c
```

The last command must print `parsed OK` for every file. The final phase offers to remove this file again once setup is done.

## 6. Hand over to your agent

Open your coding agent (Claude Code, Codex, Cursor, Antigravity, Hermes, ...) on your everyday computer and paste:

```
Set up my home server by following https://github.com/XBEAST1/hermes-homebase/blob/main/AGENT.md. Connect with: ssh <user>@<ip>.
```

From here the agent works on its own and stops whenever it needs you. Each time it stops, it ends with a "Your turn" block: do what it says and answer in a new message. You can close the chat at any time; any agent in a new chat continues from where the last one stopped.

## Checks (you)

| Check | How | Expected |
|---|---|---|
| No desktop installed | The machine boots to a text login | `login:` prompt, no graphical screen |
| SSH key login | `ssh <user>@<ip>` from your computer | Logged in, no password asked |
| Sudo without password | `sudo -n true && echo ok` on the server | `ok` |
| Address reserved | Router shows the reservation | Same IP after a reboot |

## Rollback

Nothing to roll back: reinstalling Debian starts over cleanly.
