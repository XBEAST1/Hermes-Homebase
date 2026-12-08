# Adding an app later

The pattern every app in this repo follows. Ask Hermes or your coding agent to do it with: "add <app> to my server following docs/adding-apps.md".

## 1. A folder with a compose file

```
mkdir ~/<app> && cd ~/<app>
# write compose.yaml from the app's official docs, then adjust:
```

- `container_name: <app>` and `restart: unless-stopped`.
- Bind ports to the Tailscale address, never to all interfaces: `ports: ["<tailscale IP>:<port>:<container port>"]`. For an app only Hermes or Homepage needs, use `127.0.0.1`.
- Secrets in `~/<app>/.env` (`chmod 600`), referenced as `${VAR}`.
- Prefer a published major-version tag (`:2`, `:v3`) over `:latest` when the app offers one.
- Add a `healthcheck` if the image has a health command, so Homepage can show "Healthy".

```
docker compose config --quiet && docker compose up -d
docker ps --filter name=<app>
```

## 2. HTTPS on the tailnet

Take the next free port from 8449 upwards (`tailscale serve status` shows the used ones):

```
tailscale serve --bg --https=<port> http://<tailscale IP>:<app port>
```

Add the port to the port plan in `~/.hermes-homebase/state.md`.

## 3. Arcane

To manage the app in Arcane's Projects page, add one line to the Arcane volumes in `~/monitoring/compose.yaml` and recreate Arcane over SSH:

```
      - "<home>/<app>:/stacks/<app>"
```
```
cd ~/monitoring && docker compose up -d arcane
```

## 4. A Homepage card

Either add it to `~/homepage/config/services.yaml` (Homepage reloads on save):

```
- Projects:
    - My app:
        icon: mdi-application          # or sh-<app> from https://selfh.st/icons
        href: https://<machine>.<tailnet>.ts.net:<port>
        description: What it does
        server: local
        container: <app>
```

or let the card appear on its own with labels on the service in the app's `compose.yaml`:

```
    labels:
      homepage.group: Projects
      homepage.name: My app
      homepage.icon: mdi-application
      homepage.href: https://<machine>.<tailnet>.ts.net:<port>
      homepage.description: What it does
```

For a service that is not a container (a script, a systemd service), use `siteMonitor: http://127.0.0.1:<port>` instead of `server` and `container`. Docs: https://gethomepage.dev/configs/services/

## 5. Check

- `bash ~/.hermes-homebase/repo/tools/healthcheck.sh` shows the container healthy, the route answering and the card passing.
- Uptime Kuma (if installed): add a monitor.
