# Removing a platform layer (e.g. CasaOS) safely

1. **Inventory what it really manages.** Compose project labels and working dirs on every container (`docker ps -a --format '{{.Names}}|{{.Label "com.docker.compose.project.working_dir"}}'`), its app-data dir, its systemd units (`systemctl list-units --all '<name>*'`). Apps started from your own compose dirs are independent of it.
2. **Read the uninstaller before the user runs it** (`grep -nE 'read |rm -rf|docker (rm|rmi)'`). Platform uninstallers often offer "delete all containers/images" with Y as default, and that means every container on the host. Give the user the exact answer per prompt (n to both for CasaOS).
3. **Verify after:** all containers up, volumes present, dashboards answer, its units/dirs gone, freed ports free.
4. **Find packages its installer added**: `zgrep -h 'Commandline:' /var/log/apt/history.log*`; installer-driven installs have a distinctive pattern (CasaOS: `apt-get -y -qq install <pkg> --no-upgrade`). Also check binaries installed outside apt (`which rclone` with no dpkg owner). Recommend purging the risky/large ones (samba incl. AD-DC, setuid udevil, mergerfs, rclone) and keeping small generic tools (smartmontools, parted, ntfs-3g, net-tools, cifs-utils, Docker).
5. **Review the `apt autoremove` list before the user confirms**: check nothing Docker-related, and that system-Python libs in it are unused (Hermes and other agents use their own venvs; grep user scripts for imports).
6. **Remove its reverse-proxy routes** (`tailscale serve --https=<port> off`), dashboard-shortcut backups, the skill that managed it, and references to it in other skills (`grep -rIl -i <name> ~/.hermes/skills`).
7. Leftover root-owned dirs and `systemctl reset-failed` go in one sudo command for the user.

## Disable an optional browser admin panel first

1. Confirm whether the user needs a browser-only feature or simply uses SSH for the same work. Inspect installed modules with `dpkg-query -W` or `apt-cache policy`; for Cockpit, Storage is a separate `cockpit-storaged` package. Identify the listener with `systemctl list-sockets --all` and map its exact route using `tailscale serve status`.
2. If disablement is authorized, verify SSH from the user's machine before removing the panel's entry point. For a socket-activated service, disable the socket with `sudo systemctl disable --now <panel>.socket` rather than only stopping the service; otherwise a request can start it again. Remove only its confirmed Tailscale route and dashboard card, preserving packages and configuration for rollback.
3. Read back socket state, listening ports and the remaining routes; verify SSH still works and the removed URL no longer serves the panel. Decide whether to purge later, separately from disabling access.
