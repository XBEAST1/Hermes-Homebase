# Phase 03: monitoring and start page

## Purpose

Finish the `~/monitoring` stack (Beszel for metrics and alerts, Dozzle for live logs) and add Homepage, the start page that links every service with a live status dot and shows the server's vitals. Everything is reachable over HTTPS on the user's tailnet only.

## Inputs

- Phase 02 done: `~/monitoring/compose.yaml` (placeholders filled) and `~/monitoring/.env`, Arcane healthy.
- `{{TS_IP}}`, `{{TS_HOST}}`, hostname and timezone in the state file.

## Port plan

Every app binds to the Tailscale address (or `127.0.0.1`); `tailscale serve` adds HTTPS with a valid certificate. Copy this table into the state file under `ports:` as you go.

| Service | Listens on | HTTPS address | Phase |
|---|---|---|---|
| Homepage | `{{TS_IP}}:3000` | `https://{{TS_HOST}}` (443) | 03 |
| Arcane | `{{TS_IP}}:3552` | `https://{{TS_HOST}}:8443` | 02 |
| Beszel | `{{TS_IP}}:8090` | `https://{{TS_HOST}}:8444` | 03 |
| Dozzle | `{{TS_IP}}:8081` (container 8080) | `https://{{TS_HOST}}:8445` | 03 |
| Uptime Kuma (optional) | `{{TS_IP}}:3001` | `https://{{TS_HOST}}:8446` | 06 |
| Steadway (optional) | `127.0.0.1:8765` | `https://{{TS_HOST}}:8447` | 06 |
| Hermes web chat | `127.0.0.1:9120` | `https://{{TS_HOST}}:8448` | 04 |
| Homepage socket proxy | `127.0.0.1:2375` | none (internal) | 03 |

Before starting anything, confirm the ports are free: `ss -ltn | grep -E ':(3000|8090|8081|2375) '` must print nothing. If one is taken, stop and tell the user which process holds it (`sudo ss -ltnp`).

## Steps

### 3.1 Beszel hub and Dozzle

The compose file from phase 02 already contains these services.

```
cd ~/monitoring && docker compose up -d beszel dozzle
```

Wait until both are healthy:

```
docker ps --filter label=com.docker.compose.project=monitoring --format '{{.Names}} {{.Status}}'
```

`beszel-agent` is not started yet: it needs a key from the hub (step 3.4).

Notes for your report to the user:

- Dozzle has no login of its own. Anyone on the user's tailnet can read container logs; fine for a personal tailnet, worth knowing before sharing the tailnet with others.

### 3.2 HTTPS addresses

```
tailscale serve --bg --https=8444 http://{{TS_IP}}:8090
tailscale serve --bg --https=8445 http://{{TS_IP}}:8081
```

### 3.3 Homepage

```
mkdir -p ~/homepage/config ~/homepage/images
cp ~/.hermes-homebase/repo/templates/homepage/compose.yaml ~/homepage/
cp ~/.hermes-homebase/repo/templates/homepage/config/* ~/homepage/config/
cp ~/.hermes-homebase/repo/templates/homepage/images/* ~/homepage/images/
```

The background is "XBEAST Nocturne" (`~/homepage/images/xbeast-nocturne.jpg`). To use your own picture, put it in `~/homepage/images/`, set `background.image` in `settings.yaml` to `/images/<file name>`, and run `docker restart homepage`: Homepage only serves files that were there when it started.

Fill the placeholders in `~/homepage/compose.yaml` and `~/homepage/config/*.yaml`: `{{TS_IP}}`, `{{TS_HOST}}`, `{{UID}}`, `{{GID}}`, `{{HOSTNAME}}`, `{{TZ}}`, and `{{USER_NAME}}` (use the Linux username for now; S7 asks for the real greeting name). Leave every `{{HOMEPAGE_VAR_...}}` untouched: Homepage fills those itself from `~/homepage/.env`.

```
grep -rn '{{' ~/homepage | grep -v HOMEPAGE_VAR      # must print nothing
cd ~/homepage && docker compose up -d
tailscale serve --bg --https=443 http://{{TS_IP}}:3000
```

How it is wired, for your report:

- Homepage runs on the host network but listens only on the Tailscale address (`HOSTNAME`), so its status dots can reach services bound to `127.0.0.1`.
- The image's built-in healthcheck probes `127.0.0.1`, where Homepage does not listen; the template overrides it to probe `{{TS_IP}}:3000`.
- It reads container status through `docker-socket-proxy` on `127.0.0.1:2375`, which allows only listing containers (`CONTAINERS=1`, `POST=0`). Homepage never sees the Docker socket itself.
- The plain machine address `https://{{TS_HOST}}` opens Homepage.

Check it locally (a request from the server to its own `ts.net` name fails TLS, so test the app port directly):

```
curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: {{TS_HOST}}' http://{{TS_IP}}:3000/
```

Docs: https://gethomepage.dev/installation/docker/, https://gethomepage.dev/configs/services/, https://gethomepage.dev/configs/settings/, https://gethomepage.dev/widgets/, https://github.com/Tecnativa/docker-socket-proxy

### 3.4 First logins and personal touches (stop points S6, S7)

Both need the user in a browser, so ask once. Set `status: waiting-for-user` and stop:

```
## Your turn
What to do (your computer must be logged in to Tailscale):
1. Beszel, https://{{TS_HOST}}:8444
   - Create the admin account (save the password in your password manager).
   - Click "Add System". Name: {{HOSTNAME}}. Host / IP: /beszel_socket/beszel.sock
   - Copy the "Public Key" (starts with ssh-ed25519), then click "Add System". It turns green once I start the agent.
   - Optional: Settings > Notifications, to get alerts on your phone (Discord, Telegram, email, ...) when the server goes offline or the disk fills up. Then turn on the alerts you want with the bell icon next to the system.
2. Homepage, https://{{TS_HOST}}: have a look. This is the page to bookmark.
Then reply with:
- The Beszel public key (safe to paste: it is a public key, not a password).
- The name Homepage should greet you with.
- Your city, if you want a weather widget (optional).
- Links you want on Homepage, as name and URL (optional).
- Optional live numbers on Homepage, Arcane container counts: in Arcane, System > API Keys > Create API Key with permissions containers:list, images:list, image-updates:list. Then run on your computer:
    ssh -t <user>@{{TS_IP}} nano ~/homepage/.env
    and paste the key after HOMEPAGE_VAR_ARCANE_KEY= (save with Ctrl+O, Enter, Ctrl+X). Reply "arcane key saved". Do not paste the key here.
```

Before stopping, prepare the file for the Arcane key so the user only pastes:

```
install -m 600 ~/.hermes-homebase/repo/templates/homepage/.env.example ~/homepage/.env
```

### 3.5 After the reply

Beszel agent (the key is public; still, do not echo `.env`):

```
cd ~/monitoring
sed -i "s|^BESZEL_AGENT_KEY=.*|BESZEL_AGENT_KEY=<key from the user>|" .env
docker compose up -d beszel-agent
docker logs beszel-agent 2>&1 | tail -5     # expect "SSH connection established"
```

Homepage, edit `~/homepage/config/` (Homepage reloads YAML on save, no restart):

- `widgets.yaml`: greeting text. Weather: look up the city with `curl -s 'https://geocoding-api.open-meteo.com/v1/search?count=1&name=<city>'`, confirm the match (name, country) with the user if ambiguous, then uncomment the `openmeteo` block with that latitude and longitude.
- `bookmarks.yaml`: add the user's links as a new group (keep or drop the `Help` group as they prefer). Give each bookmark group a grid entry in the `layout:` of `settings.yaml` (`style: row`, `columns: 3`), as the template does for `Help`.
- `services.yaml`: if the user saved an Arcane key, uncomment the Arcane `widget:` block, then run `cd ~/homepage && docker compose up -d` (the container reads `.env` only at start).
- If the user chose not to add an Arcane key, delete `~/homepage/.env` (it holds no value).

Record the non-secret answers (greeting name, city) in the state file.

### 3.6 How the user edits Homepage later

Homepage has no editor in the browser. Tell the user the options:

1. Ask Hermes or this agent: "add <app> to my homepage".
2. Edit `~/homepage/config/*.yaml` over SSH, or in Arcane (Projects > homepage). Changes show after a page reload.
3. For apps added later as compose stacks, add `homepage.*` labels to the service and the card appears by itself:
   ```
   labels:
     homepage.group: Projects
     homepage.name: My app
     homepage.icon: mdi-application
     homepage.href: https://{{TS_HOST}}:8450
     homepage.description: What it does
   ```
   See https://gethomepage.dev/configs/docker/#automatic-service-discovery and [docs/adding-apps.md](../docs/adding-apps.md).

## Checks

| Check | Command | Expected |
|---|---|---|
| Monitoring containers | `docker ps --filter label=com.docker.compose.project=monitoring --format '{{.Names}} {{.Status}}'` | `arcane`, `beszel`, `beszel-agent`, `dozzle` all `(healthy)` |
| Homepage containers | `docker ps --filter label=com.docker.compose.project=homepage --format '{{.Names}} {{.Status}}'` | `homepage (healthy)`, `homepage-dockerproxy` up |
| Tailscale address only | `ss -ltn \| grep -E ':(3000\|8090\|8081) '` | every line shows `{{TS_IP}}`, none `0.0.0.0` |
| Socket proxy local only | `ss -ltn \| grep ':2375 '` | `127.0.0.1:2375` only |
| Proxy refuses writes | `curl -s -o /dev/null -w '%{http_code}\n' -X POST http://127.0.0.1:2375/containers/does-not-exist/restart` | `403` (blocked by the proxy before Docker sees it) |
| Beszel paired | `docker logs beszel-agent 2>&1 \| grep -c 'SSH connection established'` | `1` or more |
| Apps answer | `curl -s -o /dev/null -w '%{http_code} ' http://{{TS_IP}}:8090/api/health http://{{TS_IP}}:8081/healthcheck` | `200 200` |
| Homepage answers | `curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: {{TS_HOST}}' http://{{TS_IP}}:3000/` | `200` |
| HTTPS routes | `tailscale serve status` | 443, 8443, 8444, 8445 each proxy to the right port |
| Secrets file | `stat -c %a ~/homepage/.env 2>/dev/null \|\| echo absent` | `600` or `absent` |
| From a client (user) | user opens `https://{{TS_HOST}}` | page loads; every Server card shows a green dot ("Healthy" on hover); CPU, memory, temperature and disk show numbers |
| Arcane projects | Arcane > Projects | `monitoring` and `homepage` both running |
| Reboot survives | `sudo systemctl reboot`, reconnect, rerun the first two rows | all healthy |

If you have a browser tool that can reach the tailnet, also open `http://{{TS_IP}}:3000` at 1440 x 900, take a screenshot and check the dots yourself.

## Rollback

- One app: `cd ~/monitoring && docker compose rm -sf <service>`; its data stays in the named volume (`docker volume ls`). Delete data only after asking.
- Homepage: `cd ~/homepage && docker compose down`; the config stays in `~/homepage/config`.
- HTTPS routes: `tailscale serve --https=<port> off` for each port.
