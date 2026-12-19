# macOS client side of an SMB share

When the Mac misbehaves against a working Samba share, the cause is nearly always the client. Split the layers before editing the server.

Run Mac-side commands with the `terminal` tool at `device="user"`. The `execute_code` wrapper's `terminal()` helper has no device argument, so it cannot reach the Mac — keep Mac probes in their own tool calls.

## Is it the server or Finder?

1. `mount | grep -E 'smbfs|afpfs|nfs'` — is it mounted at all, and where (`/Volumes/<share>`)?
2. `ls -la /Volumes/<share>/<folder>` in the Mac's Terminal. **Terminal working while Finder fails proves the problem is client-side** — do not touch `smb.conf` for it.
3. To test Finder's own access path without screenshots: `osascript -e 'tell application "Finder" to count files of folder "<folder>" of disk "<volume>"'`. A number back means Finder can enumerate it, so the error the user sees is a stale cached view — remount.
4. `touch /Volumes/<share>/<folder>/probe` — `Permission denied` (EACCES) is Samba refusing at the share layer; `Read-only file system` (EROFS) is the kernel refusing on the mounted media, which is the expected, harmless case.

**macOS displays every SMB entry as `drwx------ <mounting user>:staff`**, whatever the server's real modes are. Never read the Mac's `ls -l` output as evidence about server-side permissions.

## Stuck eject / volume that will not unmount

`diskutil unmount force /Volumes/<share>` works without elevation for volumes the user mounted. Then relaunch Finder (`killall Finder`) — a mount left over from a config change keeps a cached permission view that makes folders look inaccessible.

## Clearing Finder state

`killall Finder` (launchd relaunches it immediately), then remove `~/Library/Caches/com.apple.finder` and `~/Library/Saved Application State/com.apple.finder.savedState`.

Finder stores the last connection target as `FXConnectToLastURL` in `com.apple.finder.plist`. Server icons in **Finder → Network** are *not* stored there, and not in `com.apple.sidebarlists` or `com.apple.NetworkBrowser` (those domains may not exist at all) — do not go deleting preferences to remove them; see below.

## Stale servers listed in Finder → Network

Those icons are Bonjour discoveries plus mDNS cache, not mounts. Check what is actually advertising before concluding anything is running:

```python
# dns-sd block-buffers when piped, so read it through a pty or you get nothing
import os, pty, select, subprocess, time
m, s = pty.openpty()
p = subprocess.Popen(["dns-sd", "-B", "_smb._tcp", "local."], stdout=s, stderr=s); os.close(s)
buf, end = b"", time.time() + 10
while time.time() < end:
    r, _, _ = select.select([m], [], [], 0.4)
    if r:
        try: buf += os.read(m, 4096)
        except OSError: break
p.kill(); p.wait()
print("\n".join(l for l in buf.decode(errors="replace").splitlines() if "Add" in l or "Rmv" in l) or "(nothing advertised)")
```

Repeat for `_workstation._tcp`. No services = the icons are cache. Clear it by restarting the mDNS responder, which needs the user's approval: run it through `osascript` with `do shell script "killall -HUP mDNSResponder" with administrator privileges`, which raises the standard macOS password dialog so the user approves and types their own password. Then `killall Finder` and `dscacheutil -flushcache`.

A server with no `avahi-daemon` cannot re-advertise itself, so its icon will not come back — if an icon does return, some other device on the LAN owns that name.
