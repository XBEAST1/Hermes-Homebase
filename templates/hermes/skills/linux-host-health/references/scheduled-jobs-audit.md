# Quantifying and replacing polling jobs

## Measure before you judge

A schedule string hides the cost. Turn it into numbers:

- Runs/day = 86400 / interval-seconds (10 s → 8,640/day, ~3.1M/year).
- Time one real invocation. For I/O-bound jobs wall time matters more than CPU:
  a job that opens a block device spends its life waiting, so it never appears in
  `top` while still waking hardware and blocking the idle state.

`TIMEFORMAT='%3Rs'; time <command>` works without `/usr/bin/time`, which this
host does not have.

**Do not time a root-only script from a non-root shell.** A script that begins
`exec 9>/run/<name>.lock` dies immediately when a non-root user cannot open the
root-owned lock, so the measurement returns ~1 ms and proves nothing. An
absurdly fast result is the tell. Time the individual commands instead, or run
the job under `sudo`.

## Removable media: event-driven beats polling

Measured on this host's optical drive: `blockdev --getdiskseq /dev/sr0` costs
~135–200 ms per call because it opens and wakes the drive. Polling that every
10 s keeps the drive spinning forever for a media change that happens a few
times a month.

Preferred shape — a udev rule that fires only on a real change, plus a slow
timer as a safety net in case an event is ever missed:

```udev
# /etc/udev/rules.d/99-<name>.rules
ACTION=="change", SUBSYSTEM=="block", KERNEL=="sr0", ENV{SYSTEMD_WANTS}+="<name>.service"
```

Use `ENV{SYSTEMD_WANTS}` rather than `RUN+="/usr/bin/systemctl ..."`: udev runs
`RUN` with a restricted environment and calling `systemctl` from there is a
known deadlock source.

Timer safety net: `OnBootSec=30s`, `OnUnitInactiveSec=300s`, `AccuracySec=10s`.

Validate the rule before installing with `udevadm verify <file>` (prints
Success/Fail counts). That checks syntax only — it does not prove the rule fires
on a real insert, so do not report the replacement as working until a disc has
actually been cycled.

## Removing a job completely

1. `sudo systemctl stop <u>.timer && sudo systemctl disable <u>.timer`
2. `rm -f /etc/systemd/system/<u>.timer /etc/systemd/system/<u>.service`, and
   check `timers.target.wants/` for a leftover symlink.
3. Remove the `ExecStart` script and its `/run` state files.
4. `systemctl daemon-reload`; `systemctl reset-failed <u>.service`.
5. **Find the real consumer before deleting anything the job served.** An
   empty-looking mount is often still a bind mount in a container:
   `grep -rn '<path>' ~/<app>/compose.yaml`. The answer decides whether the fix
   is "remove" or "make it event-driven".
6. `findmnt -M <path>` to confirm nothing is mounted, then `rmdir` the
   mountpoint.

## Handing root work to the user

When polkit/sudo will not authenticate from your session, write **one** script
instead of a list of ad-hoc commands: `bash -n` it, then make it self-verifying
— end with a per-item check printing `OK: ...` or `STILL PRESENT`, so the user's
single run tells them whether it worked. Keep destructive steps non-fatal where
a benign refusal is possible (`rmdir <dir> 2>/dev/null || echo 'left alone'`), so
a busy mount does not abort the rest.
