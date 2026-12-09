# Homepage start page (gethomepage.dev)

Chosen over Homarr because the whole config is YAML the agent can write and verify (Homarr is configured by drag-and-drop in its UI).

## Layout on the server
- Stack: `~/homepage/compose.yaml`, config in `~/homepage/config/` (`settings.yaml`, `services.yaml`, `widgets.yaml`, `docker.yaml`, `bookmarks.yaml`; empty `kubernetes.yaml`, `custom.css`, `custom.js`).
- Served at the plain Tailscale address: `tailscale serve --bg --https=443 http://<ts-ip>:3000`. Arcane keeps its own port.

## Compose shape that works
- `network_mode: host` so `siteMonitor` can reach services that listen on 127.0.0.1 only (Hermes webapp/dashboard).
- `HOSTNAME: <ts-ip>` and `PORT: "3000"` so Next.js binds the Tailscale IP only, not the LAN.
- `HOMEPAGE_ALLOWED_HOSTS: <host>.ts.net,<ts-ip>:3000` (required, else requests are rejected).
- Override healthcheck: `wget -q --tries=1 --spider -Y off http://<ts-ip>:3000/api/healthcheck || exit 1`.
- Socket proxy sidecar on `127.0.0.1:2375`; `docker.yaml`: `local: {host: 127.0.0.1, port: 2375}`. Cards get `server: local` + `container: <name>` for running/healthy dots.

## Look the user liked
`theme: dark`, `color: slate`, `headerStyle: clean`, `statusStyle: dot`, `cardBlur: md`, dimmed blurred background (`blur: sm, brightness: 50, opacity: 60`) using the Homebase wallpaper, groups as rows (Server, AI, Projects: 3 cols each), info widgets: greeting, one resources widget (cpu, memory, cputemp, uptime, `network: true`, `disk: /`, `expanded: true`, `refresh: 1000`), datetime, weather (`openmeteo` for the user's city, coordinates from `https://geocoding-api.open-meteo.com/v1/search?count=1&name=<city>`, `cache: 5`). No search widget (the user removed it: it only opens the search engine in the browser, which the address bar already does). Bookmarks as a 3-column grid, not full-width rows: give every bookmark group a `layout:` entry (`style: row`, `columns: 3`); the links group is `Code`. `expanded: true` adds the load average under CPU (tasks running or waiting; idle while below the core count, `nproc`). Icons: `sh-<app>` (selfh.st) for apps, `mdi-*` for custom services. 

## Responsive header
With many resources the default header wraps badly (Storage drops to its own line, date/weather float mid-page). Fix: put `disk: /` in the same `resources` widget as CPU/memory/network (no separate Storage widget), and in `config/custom.css` make `#widgets-wrap` a two-row layout: greeting (`order: 1`), `#information-widgets-right` (`order: 2; margin-left: auto`), and the resources container (`.widget-container:has(.information-widget-resource)`, `order: 3; flex: 1 1 100%`) whose first child is `display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr))`, with `margin-right: 0` on `.information-widget-resource`. Restart, then screenshot with browser_exec at 1600, 1280 and 900 px wide (`Emulation.setDeviceMetricsOverride`, wait ~8 s for stats) before reporting.

## Local background image
To use the user's own wallpaper: copy the file to `~/homepage/images/<kebab-name>.jpg`, mount `./images:/app/public/images:ro` in compose (`docker compose up -d --no-deps homepage`), and set `background.image: /images/<file>`. Homepage only serves files present at container start, so after adding or renaming an image run `docker restart homepage` (a new file returns 404 until then). Verify from the user's computer with `curl -w '%{http_code}'` on `https://<host>.ts.net/images/<file>`. 

## Editing (user asks "is there a GUI?")
No GUI editor; edit `config/*.yaml`. Saves do not always reach the served page (removed widgets and new layout entries stayed until a restart), so after every config edit run `docker restart homepage`, wait ~20 s, and verify the served HTML from the user's computer (`curl -s https://<host>.ts.net/ | grep -o '<marker>'`, e.g. `information-widget-search`, `"Code":{"style":"row","columns":3}`). Three paths, best first: ask the agent to edit it, edit the YAML over SSH, or add `homepage.*` labels to an app's compose file so its card appears automatically. Point to Homarr only if the user truly wants drag-and-drop (config then lives in its DB, not reproducible).

## Widgets that need user-provided values
Secrets go in `~/homepage/.env` as `HOMEPAGE_VAR_<NAME>` and are referenced as `{{HOMEPAGE_VAR_<NAME>}}` in YAML, never written into the YAML.
- Weather (openmeteo): on by default; ask for the city (do not guess), confirm an ambiguous geocoding match.
- Uptime Kuma: needs a status page slug.
- Beszel: needs a superuser login; avoid storing it unless the user asks.
