---
name: homelab-services
description: Use when adding/removing self-hosted apps on a server.
version: 1.0.0
author: Hermes Homebase
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [homelab, docker, compose, tailscale, arcane, homepage, self-hosted]
    related_skills: [linux-host-health, remote-file-access]
---

# Homelab services (Docker + Tailscale home server)

Add, change or remove a self-hosted app on the user's headless Debian server: Docker Engine, one compose stack per app, Arcane as the Docker dashboard, Homepage as the start page, everything reached over Tailscale only.

## When to Use

Installing, replacing, exposing or uninstalling a Docker app or platform layer (dashboard, monitoring, start page) on the home server, or changing its Tailscale serve routes. Not for host health surveys (`linux-host-health`) or Mac folder mounts (`remote-file-access`).

## Always-on rules

- **Inventory before changing anything.** `docker ps -a` with the compose project label and working dir, `docker volume ls`, `tailscale serve status`, `ss -ltn`. Know which stack owns each container before touching a layer that might own it.
- **Bind privately, never to 0.0.0.0.** Prefer `127.0.0.1` when Tailscale Serve is the only intended ingress; use the Tailscale IP when direct tailnet access is needed. For HTTP use `tailscale serve --bg --https=<port> http://<bind-address>:<backend-port>`; for raw TCP services use `tailscale serve --bg --tcp=<port> tcp://127.0.0.1:<backend-port>`. Check `tailscale serve status` to confirm tailnet-only exposure and preserved routes; Funnel (public) only when the user asks. A successful TCP connection verifies reachability, not authentication or application operation.
- **Scope web file managers to the files they need.** Verify what backs the app's virtual root before assuming an empty view is a permissions problem. Mount a dedicated writable directory and only selected read-only folders as needed; even read-only mounting of a whole home directory can expose credentials.
- **Never mount the raw Docker socket into a dashboard that only reads status.** Put `tecnativa/docker-socket-proxy` (Docker Hub) in front with `CONTAINERS: 1`, `POST: 0`, published on `127.0.0.1:2375`.
- **Secrets stay in the stack's `.env`** (`${VAR}` in compose), never in YAML, chat or the brain.
- **Root steps.** A failing non-interactive root check only means no passwordless root; in an interactive desktop/CLI session Hermes asks the user for their password through its own masked prompt, so when the user asks you to do a root step, run it yourself. Stage the new config file in scratch with write_file, then copy it into place, run the service's config validator, and reload in one chained line; verify by the real effect afterwards. Hand a multi-step root change over as one paste block that starts with `set -e` and aborts unless the validator passes (`grep -q 'Loaded services file OK'` for `testparm`), so a broken file can never reach a running daemon. In unattended cron sessions hand the user the exact command instead.
- **Changes that could cut off the user's access (remote login settings, firewall):** first confirm from the user's own device (`terminal(device="user")`) that the access path that will remain still works, then after the change confirm it still works and the removed path is refused.
- **Prefer SSH for routine host administration.** Keep browser admin panels optional unless they serve a task the user actually does in the browser. Verify installed feature modules before treating a missing tab as a product limit; do not install a plugin just to fill out a dashboard. When an optional panel is redundant, recommend reversible disablement before package removal, and leave the host unchanged if the user only asks for advice.
- **Ask before restarting the Docker daemon**: it stops every container, so never bundle it into another task.
- **After every change:** update the Homepage card and drop a note in `~/brain/inbox/` (never edit wiki pages).

## Add an app

1. Read the app's official compose/install docs (web_extract) and its Homepage widget page if one exists.
2. Write `~/<app>/compose.yaml` (existing stacks: `~/monitoring`, `~/homepage`).
3. Start detached: `docker compose -f ~/<app>/compose.yaml up --detach --quiet-pull` (a foreground `up` gets blocked by the terminal tool as a long-lived process; run `up -d` alone in its own call, not chained with `sleep`/`curl`, or the tool refuses the whole line).
4. Check `docker ps` status/health and `docker logs <c> | grep -iE 'error|warn'`.
5. Publish with `tailscale serve`, then verify **from another tailnet device** (`ssh <user's computer> 'curl -s -o /dev/null -w "%{http_code}" https://<host>.ts.net:<port>/'`): requests from the server to its own `ts.net` serve address fail TLS (hairpin), so a same-host failure proves nothing.
6. For UIs, open it with browser_exec at 1440x900 (`Emulation.setDeviceMetricsOverride`) and look at the screenshot; wait ~20 s before reading status widgets, they load async.
7. Add the card to Homepage (see `references/homepage.md`).

## SMB share (Samba, LAN only)

Samba serves the user's client computers over the LAN: `[home]` = the Unix home directory, and optionally `[media]` = a hand-mounted optical disc. `valid users = <server-user>`, `interfaces = lo <lan-iface>` + `bind interfaces only = yes` — the tailnet is deliberately out of scope. Config is `/etc/samba/smb.conf` + `/etc/samba/user.map`; smbd only, `disable netbios = yes`. No staging scripts exist: the live config is the only copy, so back it up before editing. Verified config and full rationale: `references/samba-shares.md`; copyable starting point: `templates/smb.conf`.

- **Samba never binds a point-to-point interface**, so `bind interfaces only = yes` + `interfaces = ... tailscale0` silently leaves 100.x unbound while the LAN address listens. `smbd -d 3` logs `not adding non-broadcast interface tailscale0`; naming the tailnet IP or `100.64.0.0/10` fails identically (tailscale/tailscale#6856, open). Use `bind interfaces only = no` + `hosts allow = 127.0.0.1 ::1 <lan-subnet> 100.64.0.0/10 fd7a:115c:a1e0::/48` + `hosts deny = ALL`, or `tailscale serve --bg --tcp=445 tcp://127.0.0.1:445` if binding must stay loopback-only.
- **Samba passwords are separate from Unix ones.** `smbpasswd -a <user>` after any password change or the client gets `NT_STATUS_LOGON_FAILURE`; Finder reports only "connection failed". The user must type that password themselves, so the authenticated test is theirs to run.
- **`user.map` is written `UNIX_user = client_name`, never the reverse.** To accept the client's prefill of its own account: `<server-user> = <client-user>`. Reversed, every `<server-user>` login maps to the nonexistent user `<client-user>` and the working account breaks too. With `log level = 1 auth:3` the log shows `Checking password for unmapped user [WORKGROUP]\[name]` then `mapped user is: [WORKGROUP]\[name]` — compare the two names to see whether a rule fired at all.
- **`read only = yes` breaks macOS Finder browsing.** Finder opens a folder with write access desired, gets ACCESS_DENIED and reports "The folder can't be opened because you don't have permission to see its contents", while Terminal `ls` on the same `/Volumes/<share>/...` path succeeds. Keep `read only = no` and let the kernel's `ro` mount block writes. Before editing server config, list the share from `terminal(device="user")` — Terminal working and Finder failing means client-side, not Samba.
- **A share-level `vfs objects` replaces the global list** — repeat `vfs objects = fruit streams_xattr` in every share or macOS metadata silently breaks. On read-only media set it empty (`vfs objects =`) so nothing tries to write `._` files onto the disc.
- **If a share is the home directory, veto what must not leak:** `~/<mount-root>` is an sshfs mount of the client (SMB would recurse into it) and `~/.ssh`, `~/.hermes`, `~/.gnupg`, `~/.docker` hold keys and tokens — `veto files = /<mount-root>/.ssh/.hermes/.gnupg/.docker/` plus `delete veto files = no`. Vetoed paths stay invisible and are never deleted; `hide dot files = yes` still shows ordinary dotfiles.
- **`samba` Recommends `samba-ad-dc`**, so a plain `apt-get install` drags in `samba-ad-dc`, `samba-ad-provision` and `libnss-winbind`; purge them afterwards (verified to leave `samba` intact) unless AD is wanted.
- **`pdbedit -L` as non-root prints `tdbsam_open: Failed to open/create TDB passwd`** — a file-permission artifact, not a missing account. Read the passdb with `sudo pdbedit -L`; an entry looks like `user:uid:fullname`.
- Debian's smbd links libavahi but the daemon is a separate package: without `avahi-daemon` the server does not appear in Finder's sidebar (no `_smb._tcp` record).
- `testparm` from the distro package can validate a config before Samba is installed: `apt-get download samba-common-bin samba-libs samba-common libtalloc2 libtevent0t64 libtdb1 libldb2 libicu76 libwbclient0`, `dpkg -x`, then run with `LD_LIBRARY_PATH` covering the extracted `.so` dirs. It warns about missing `/run/samba` and `/var/lib/samba` dirs that only matter once installed.
- **An optical drive has no automount.** The old polling timer, its unit files and its script are gone. Mount by hand (`sudo mount /dev/sr0 <optical-mount>`, `sudo umount <optical-mount>`) and point an SMB share at that mount point so it simply goes empty between discs. Media present = non-zero `cat /sys/block/sr0/size` or a `findmnt <optical-mount>` entry; UDF discs mount `ro` as `nobody:nogroup 0777`.

## FTP/FTPS with vsftpd (Debian)

- **"FileZilla FTP server" means the client will be FileZilla, not that FileZilla Server must be installed.** FileZilla Server has no Debian package; its only Linux build is a Debian 11 `.deb` needing wxWidgets 3.0 (Debian 13 ships only 3.2) and `download.filezilla-project.org` 403s datacenter IPs. Offer vsftpd (FTPS-capable, in-repo) and confirm before installing.
- **vsftpd 3.0.5 directive names have no underscores in the TLS versions**: `ssl_tlsv1`, `ssl_tlsv11`, `ssl_tlsv12`, `ssl_tlsv13`. Writing `ssl_tlsv1_2=YES` makes the unit die instantly with `status=2/INVALIDARGUMENT` and *no* journal detail — grep the binary for the real names (`python3 -c "print(open('/usr/sbin/vsftpd','rb').read().find(b'ssl_tlsv1'))"`) instead of guessing, or run `vsftpd -obackground=NO /etc/vsftpd.conf` to surface the parse error.
- **vsftpd on :21 is explicit FTPS** (plaintext greeting, then `AUTH TLS`). A raw `ssl.wrap_socket` on port 21 fails with `WRONG_VERSION_NUMBER`; that is the protocol, not a misconfiguration. Test with `ftplib.FTP_TLS` + `prot_p()`, and check the negotiated version by sending `AUTH TLS` by hand.
- Set `require_ssl_reuse=NO` (FileZilla clients do not reuse the TLS session for data connections) and `seccomp_sandbox=NO` if transfers hang; bind `listen_address` + `pasv_address` to the tailnet IP and keep the passive range small (30000–30010) so the data channel survives the tailnet.
- Restrict logins with `userlist_enable=YES`, `userlist_file`, `userlist_deny=NO`. `ss -ltnp | grep <name>` can come back empty for root-owned sockets even while the service listens — re-check with plain `ss -ltn` before assuming a crash.
- To prove a service end to end without knowing the owner's password, create a throwaway account (`useradd -m -d /srv/<x> ...`, random password, appended to the allow-list), run a full FTPS round trip from the server *and* from the client over Tailscale, then `userdel -r` it and drop the allow-list line.

## Recover an app account

Prefer the app's supported reset mechanism. If recovery must reopen first-run setup, use `references/account-recovery.md` to isolate it before changing auth state and restore the exact route afterward.

## Remove a platform or app

See `references/removing-a-platform.md`: inventory what it actually manages, read the uninstaller's prompts before the user runs it, then clean packages its installer added, serve routes, skills and notes.

## Pitfalls

- **`error from registry: denied` on a public image means a stale stored login for that registry**, not a missing image. Pull anonymously: `DOCKER_CONFIG=$TMPDIR/anon-docker docker pull <image>`, then `up --pull never`. Tell the user the stored login is rejected; deploys that pull private images from that registry depend on it.
- **In compose, a failed parallel pull interrupts the others**; re-run after fixing the one that failed.
- **Image healthchecks hard-code `127.0.0.1:$PORT`**; if you bind the app to another address (host network + `HOSTNAME`), override `healthcheck.test` to the bound address or the container shows unhealthy.
- **Removing a bind-mount volume from compose leaves its mountpoint behind.** Docker creates the host directory for a bind mount; after you delete the volume line and `docker compose up -d`, that empty directory is still inside the app's root and surfaces in the UI as a permanent empty folder. `rmdir` it once you confirm it is empty, then check with `docker exec <c> ls <dest>`.
- **A slow first health check after recreating a container is not breakage.** Images that run signature or schema updates on startup (FileRise runs `freshclam`) sit at `health: starting` for a minute or more. Poll `docker inspect --format '{{.State.Health.Status}}' <c>` until `healthy` before judging, and read `docker logs <c> --tail 40` to see which startup step it is on.
- **Before removing a service the user calls a duplicate, find what depends on it:** `ss -tnp state established '( sport = :<port> )'` for live clients, and check whether your own session runs under it (`cat ~/.hermes/gateway-connections.json` on the user's computer shows which URL the desktop app uses; that service carries the current chat). Remove only the redundant parts (a Homepage card, a route) and say what keeps the rest alive.
- **Never type a user's password, even one they pasted into chat.** Set up the change so they type it themselves (an `ssh -t <host> <command>` line for their own terminal), and tell them a password sent in chat is stored in history and should be replaced with a different, longer one.
- **Arcane password reset:** `arcane admin reset-password --username <user>` refuses unless the container has `ARCANE_ALLOW_CLI_PASSWORD_RESET=true`. Back up `~/monitoring/compose.yaml`, add the variable marked TEMPORARY, `docker compose up -d --no-deps arcane`, confirm with `docker inspect arcane --format '{{range .Config.Env}}{{println .}}{{end}}'` (the image has no shell or `printenv`). The user runs `ssh -t <host> docker exec -it arcane arcane admin reset-password --username <user>`; rename the user in Arcane's UI afterwards. Read users without exec by `docker cp arcane:/app/data/arcane.db` to scratch and querying `users`. Remove the variable and recreate the container as soon as the user confirms, so the reset path is closed again.
- **Services that validate the Host header return 403 to plain probes** (some dashboards); leave them without a status check rather than weakening the service.

## Before reporting done

Before you say this worked, open what you produced and check it against what was asked. If you cannot open it, you did not do it. Report what you actually found, not what you intended.
