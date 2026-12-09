# Phase 02: Docker and Arcane

## Purpose

Install Docker Engine from Docker's official repository and run Arcane, a web dashboard for containers, images, volumes and compose projects. Arcane is the first service of the `~/monitoring` stack; phase 03 adds the rest of the stack to the same file and creates the `~/homepage` stack. Arcane can edit and redeploy both.

## Inputs

- Phase 01 done: `{{TS_IP}}` and `{{TS_HOST}}` in the state file, `tailscale serve` works without sudo.
- Repo copy at `~/.hermes-homebase/repo`.

## Steps

### 2.1 Docker Engine (official apt repository)

Do **not** install Debian's `docker.io` package. Follow https://docs.docker.com/engine/install/debian/#install-using-the-repository; check it for changes before running. At the time of writing:

```
ls /etc/apt/sources.list.d/ | grep -i docker      # an older docker.list? remove it first: sudo rm /etc/apt/sources.list.d/docker.list
sudo apt-get remove -y $(dpkg --get-selections docker.io docker-compose docker-doc docker-buildx podman-docker containerd runc 2>/dev/null | cut -f1)
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources >/dev/null <<EOF
Types: deb
URIs: https://download.docker.com/linux/debian
Suites: $(. /etc/os-release && echo "$VERSION_CODENAME")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
sudo apt-get update
sudo apt-get -y install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker containerd
```

The first command may report that none of those packages are installed; that is fine. If it lists packages the user installed on purpose, ask before removing them.

### 2.2 Limit container log size

By default Docker keeps every line a container logs, forever; one chatty container can fill the disk. Keep at most 3 files of 10 MB per container. Do this before starting any container: the limit applies only to containers created afterwards.

```
sudo tee /etc/docker/daemon.json >/dev/null <<'EOF'
{
  "log-driver": "json-file",
  "log-opts": { "max-size": "10m", "max-file": "3" }
}
EOF
sudo systemctl restart docker
```

If `/etc/docker/daemon.json` already exists, merge these keys into it instead of overwriting. Dozzle (phase 03) still shows live logs; only old lines are dropped.

Docs: https://docs.docker.com/engine/logging/drivers/json-file/

### 2.3 Run Docker without sudo

```
sudo usermod -aG docker "$USER"
```

Group membership applies to new logins only: close your SSH connection and connect again, then confirm `id -nG` lists `docker`.

Tell the user in your next report: members of the `docker` group are effectively root on this machine. Only add accounts you trust.

Docs: https://docs.docker.com/engine/install/linux-postinstall/

### 2.4 Smoke test

```
docker run --rm hello-world
docker image rm hello-world
```

### 2.5 Monitoring folder and secrets

```
mkdir -p ~/monitoring ~/homepage
cp ~/.hermes-homebase/repo/templates/compose/monitoring/compose.yaml ~/monitoring/compose.yaml
install -m 600 ~/.hermes-homebase/repo/templates/compose/monitoring/.env.example ~/monitoring/.env
sed -i "s/^ARCANE_ENCRYPTION_KEY=.*/ARCANE_ENCRYPTION_KEY=$(openssl rand -hex 32)/" ~/monitoring/.env
chmod 600 ~/monitoring/compose.yaml
```

`~/homepage` stays empty until phase 03; it must exist now because Arcane mounts it (Docker would otherwise create it owned by root).

Replace the placeholders in `~/monitoring/compose.yaml` (`{{TS_IP}}`, `{{TS_HOST}}`, `{{HOME}}`, `{{UID}}`, `{{GID}}`; see [AGENT.md](../AGENT.md#templates-and-placeholders)), then:

```
grep -n '{{' ~/monitoring/compose.yaml        # must print nothing
cd ~/monitoring && docker compose config --quiet && echo config-ok
```

Never print `.env` or `docker compose config` output in full: it contains the expanded secret.

### 2.6 Start Arcane

```
cd ~/monitoring && docker compose up -d arcane
```

Wait until it reports healthy (usually under a minute):

```
docker inspect -f '{{.State.Health.Status}}' arcane
```

If the pull fails with `error from registry: denied`, Docker has a stale `ghcr.io` login (Arcane's image is public). See [troubleshooting](../docs/troubleshooting.md#ghcrio-pull-denied).

### 2.7 HTTPS address

```
tailscale serve --bg --https=8443 http://{{TS_IP}}:3552
```

Arcane is now at `https://{{TS_HOST}}:8443`, reachable from devices on the user's tailnet only. Add this line under `ports:` in the state file:

```
arcane: {{TS_IP}}:3552 -> https://{{TS_HOST}}:8443
```

Docs: https://tailscale.com/kb/1312/serve

### 2.8 First login (stop point S5)

Arcane created an admin account named `arcane` with a random password. Copy it to a file only the user can read; do not print it:

```
cd ~/monitoring && docker compose cp arcane:/app/data/initial-admin-password ./arcane-initial-password
chmod 600 ./arcane-initial-password
```

Set `status: waiting-for-user` and stop:

```
## Your turn
What to do:
1. On your computer, show the first Arcane password: ssh <user>@{{TS_IP}} cat ~/monitoring/arcane-initial-password
2. Open https://{{TS_HOST}}:8443 (your computer must be logged in to Tailscale) and sign in as "arcane" with that password.
3. Arcane asks for a new password. Choose a strong one and save it in your password manager.
Then reply with:
- Did you sign in and set a new password?
- Does the Projects page list "monitoring" as running?
```

After the reply:

```
rm -f ~/monitoring/arcane-initial-password
```

Explain to the user:

- `~/monitoring` and `~/homepage` appear in Arcane's Projects page. Arcane edits the same files that live on the server (it sees them as `/stacks/<name>`), so changes made in Arcane, over SSH, or by Hermes all land in one place.
- Update Arcane itself over SSH (`docs/updating.md`), not with Arcane's Redeploy button on `monitoring`: that button recreates the Arcane container while Arcane is running the redeploy.
- New apps created inside Arcane are stored in Arcane's own data volume. Apps that should live next to the others as `~/<app>` follow [docs/adding-apps.md](../docs/adding-apps.md).

## Checks

| Check | Command | Expected |
|---|---|---|
| Official Docker packages | `apt-cache policy docker-ce \| grep -m1 -o 'https://download.docker.com[^ ]*'` | `https://download.docker.com/linux/debian` |
| No distro Docker | `dpkg -l docker.io 2>/dev/null \| grep -c '^ii'` | `0` |
| Log limits | `docker info --format '{{.LoggingDriver}}'`; `docker inspect -f '{{json .HostConfig.LogConfig.Config}}' arcane` | `json-file`; `max-size 10m`, `max-file 3` |
| Engine reachable without sudo | `docker info --format '{{.ServerVersion}}'` | a version number |
| Compose plugin | `docker compose version` | `Docker Compose version v...` |
| Starts on boot | `systemctl is-enabled docker containerd` | `enabled` twice |
| Smoke test | `docker run --rm hello-world \| grep -c 'Hello from Docker'` | `1` |
| Secrets file locked | `stat -c %a ~/monitoring/.env` | `600` |
| Placeholders filled | `grep -c '{{' ~/monitoring/compose.yaml` | `0` |
| Arcane healthy | `docker inspect -f '{{.State.Health.Status}}' arcane` | `healthy` |
| Tailscale address only | `docker port arcane` | only `3552/tcp -> {{TS_IP}}:3552` |
| Projects found | `docker logs arcane 2>&1 \| grep -c 'path=/stacks/'` | `1` or more (`monitoring`; `homepage` joins in phase 03) |
| API answers | `curl -s http://{{TS_IP}}:3552/api/health` | contains `"status":"UP"` |
| HTTPS route | `tailscale serve status` | `:8443` proxies to `http://{{TS_IP}}:3552` |
| UI from a client | user opens `https://{{TS_HOST}}:8443` (S5) | Arcane loads, user signed in |
| First password removed | `ls ~/monitoring/arcane-initial-password` | `No such file or directory` |
| Reboot survives | `sudo systemctl reboot`, reconnect, rerun "Arcane healthy" | `healthy` |

## Rollback

- Stop Arcane but keep its data: `cd ~/monitoring && docker compose rm -sf arcane`. Delete its data as well (ask first): `docker volume rm monitoring_arcane-data`.
- Log limits: `sudo rm /etc/docker/daemon.json && sudo systemctl restart docker`.
- Remove the HTTPS route: `tailscale serve --https=8443 off`.
- Remove Docker entirely: follow https://docs.docker.com/engine/install/debian/#uninstall-docker-engine (ask first: it deletes every container, image and volume).
