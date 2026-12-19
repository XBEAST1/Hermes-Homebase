# Samba shares on the home server (LAN only)

Verified working shape: SMB2/3, `smbd` only, `[home]` = the Unix home directory, `[media]` = a hand-mounted optical disc. Copyable config: `templates/smb.conf`. The tailnet is deliberately out of scope (see the point-to-point interface note in SKILL.md).

## Files on disk

| Path | Purpose |
|---|---|
| `/etc/samba/smb.conf` | the config; owned by root, back it up before every edit |
| `/etc/samba/user.map` | one line, `<server-user> = <client-user>` |
| `/var/lib/samba/private/passdb.tdb` | SMB accounts, written by `smbpasswd`; read it as root (`pdbedit -L`) |
| `/var/log/samba/log.<client name or IP>` | auth lines land here at `auth:3` |

Install `samba smbclient` and nothing else. Debian's `samba` Recommends `samba-ad-dc`, which drags in the AD payload — purge `samba-ad-dc`, `samba-ad-provision` and `libnss-winbind` afterwards (confirmed to leave `samba` installed).

`avahi-daemon` is a separate optional package. Without it the server is reachable only by IP (`smb://<ip>/<share>`), which is the intended state — and it also means the host can never resurface as a stale icon in a client's network browser.

## Applying a config change

The config is root-owned, so the user runs the privileged half. Stage the files with `write_file` in scratch, then hand over one paste block that cannot install a broken config: copy the live `smb.conf` aside with a timestamped name, install the staged `smb.conf` and `user.map` with mode 0644, run `testparm -s` and abort unless it prints `Loaded services file OK.`, then enable and restart `smbd` last.

Restarting `smbd` also drops every client mount, which is exactly what clears a client's cached permission view after a config change — tell the user to remount.

## Verification gates (all of them, in this order)

1. **Listeners are LAN-only:** `ss -ltn | grep -E ':445|:139'` shows the LAN address plus `127.0.0.1`/`[::1]` and the LAN IPv6 link addresses. Anything on `0.0.0.0` or a `100.64/10` tailnet address is a wrong config — stop.
2. **Config parses:** `testparm -s` prints `Loaded services file OK.` plus the share parameters.
3. **Alive from the client:** `nc -z -G 5 <ip> 445` succeeds, and `smbutil view -N //<ip>` answers `server rejected the authentication` — for a guest-disabled share that refusal is the correct result, not a failure.
4. **Authenticated listing** (the user types the password, never you): `smbclient //127.0.0.1/home -U <server-user> -m SMB3 -c 'ls'`. `NT_STATUS_LOGON_FAILURE` = account/password mismatch; `NT_STATUS_ACCESS_DENIED` = `valid users` or file permissions.
5. **The mapped name works too:** repeat with `-U <client-user>` to prove `user.map` fires — that is the exact case Finder's prefilled username hits.
6. **Round trip:** `smbclient ... -c 'put /tmp/f.txt smb-test.txt'`, then `ls -l` the file from the shell to check owner and create mask, then delete it.
7. **Veto list works:** `smbclient ... -c 'ls mac; ls .ssh'` must answer `NT_STATUS_NO_SUCH_FILE` for each.

`pdbedit -L` failing as a normal user with `tdbsam_open: Failed to open/create TDB passwd` is a file-permission artifact, not a missing account.

## Share decisions

- **Home directory as a share:** veto the client's sshfs mount (`~/<mount-root>` — SMB would recurse into it) plus the credential dot-directories (`.ssh`, `.gnupg`, `.docker`, `.hermes`) with `veto files = /<mount-root>/.ssh/.hermes/.gnupg/.docker/` and keep `delete veto files = no` so those paths are invisible and never deleted. `~/.config` stays visible for convenience; add `/.config/` if it turns out to hold a token the user cares about.
- **Share-level `vfs objects` replaces the global list**, so repeat `fruit streams_xattr` on every share that needs macOS metadata, and set it empty (`vfs objects =`) on read-only media so nothing tries to write `._` files onto a disc.
- **Optical drive:** no automount exists. Point the share at the mount point (`<optical-mount>`) and let it go empty between discs; the user mounts by hand (`mount /dev/sr0 <optical-mount>`). UDF discs mount `ro` as `nobody:nogroup 0777`, so file modes never block access — the kernel `ro` flag does. Media present shows as a non-zero `cat /sys/block/sr0/size`; `findmnt <optical-mount>` shows whether it is mounted.
- **Never `read only = yes` on a share a Mac browses** (see `references/macos-smb-client.md`): Finder asks for write access to open a folder and reports the refusal as "The folder can't be opened because you don't have permission to see its contents". Leave it `read only = no`; the kernel-level `ro` mount is what actually protects removable media.

## Rollback

Stop and disable `smbd`, purge the samba packages, remove the four samba state directories (`/etc/samba`, `/var/lib/samba`, `/var/cache/samba`, `/var/log/samba`), delete the `sambashare` and `winbindd_priv` groups, then autoremove and clean. Nothing of the user's data is touched when the share is the home directory. Confirm with `dpkg -l | grep -i samba` empty and `ss -ltn | grep 445` empty.
