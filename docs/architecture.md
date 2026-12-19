# Architecture

## The pieces

```
 Your devices (laptop, phone)                         Internet
   Tailscale ──────────── private tailnet ───────────┐   │ (nothing is exposed)
   Obsidian + Syncthing                               │   │
   Discord / Telegram app ──────────── chat bot ──────┼───┘
                                                      ▼
 Home server (Debian 13, headless)
 ├─ tailscale serve: HTTPS on the tailnet with real certificates
 │    443 Homepage   8443 Arcane   8444 Beszel   8445 Dozzle   8448 Hermes web chat
 ├─ Docker
 │    ~/monitoring   Arcane, Beszel hub + agent, Dozzle (+ Uptime Kuma, optional)
 │    ~/homepage     Homepage + read-only Docker socket proxy
 ├─ Hermes Agent (user services)
 │    gateway: chat bot, web chat (127.0.0.1:9120), cron jobs
 │    daily state snapshot (systemd timer)
 └─ The brain
      ~/brain        Obsidian vault, edited only by Hermes' brain jobs
      Syncthing      to your devices (wiki read-only there, inbox two-way)
      git            nightly push to your private repo
```

## Design choices

- **Tailscale instead of open ports.** Every web app listens on the server's Tailscale address or on `127.0.0.1`. `tailscale serve` adds HTTPS with a valid certificate. Nothing is reachable from the internet or, for most apps, even from the home LAN. Tailscale Funnel (public exposure) is never used by this repo; if you add it for an app, do it on purpose and per app.
- **One folder per stack.** `~/monitoring` and `~/homepage` each hold a `compose.yaml` and a `.env`. Arcane mounts both, so edits in Arcane, over SSH or by Hermes land in the same files.
- **Prompts, not scripts.** The phases describe goals, commands, official docs and checks. A coding agent adapts them to the versions it finds. Exact content (compose files, config, the brain's job scripts) ships as templates.
- **Published pages for recall.** The [reading contract](../templates/brain/AGENTS.md#reading-any-ai) separates interactive questions from maintenance. Only authorized maintenance runs inspect original evidence. A missing answer stays unknown.
- **One writer for the brain.** The default Hermes profile serializes the Brain jobs. The Mac contributes via Syncthing, and the optional mounted technical notes source is read-only.  Only Hermes' scheduled brain jobs edit wiki pages. Everyone else, you included, adds notes to `inbox/`. That keeps the wiki consistent and every change traceable to a source in `raw/`.
- **State on the server.** `~/.hermes-homebase/state.md` records the phase, the answers and the port plan, so any agent in any new chat can continue.

## Port plan

| Service | Listens on | HTTPS address |
|---|---|---|
| Homepage | `<tailscale IP>:3000` | `https://<machine>.<tailnet>.ts.net` |
| Arcane | `<tailscale IP>:3552` | `:8443` |
| Beszel | `<tailscale IP>:8090` | `:8444` |
| Dozzle | `<tailscale IP>:8081` | `:8445` |
| Uptime Kuma (optional) | `<tailscale IP>:3001` | `:8446` |
| Hermes web chat | `127.0.0.1:9120` | `:8448` |
| Homepage socket proxy | `127.0.0.1:2375` | none |
| Syncthing | `:22000` (device-authenticated) | GUI `127.0.0.1:8384` only |

New apps take the next free HTTPS port from 8449 upwards ([adding-apps.md](adding-apps.md)).
