# Troubleshooting

Known problems and their fixes, grouped by phase. Agents: check here before the third retry of a failing step.

## Phase 02: Docker and Arcane

### ghcr.io pull denied

Symptom: `docker compose up` or `docker pull` of a public `ghcr.io/...` image fails with `error from registry: denied` or `unauthorized`.

Cause: `~/.docker/config.json` holds an expired or narrow-scoped login for `ghcr.io`. Docker sends it even for public images, and the registry rejects it. A common source: a self-hosted CI runner on the server whose deploy job runs `docker login ghcr.io` with the job's short-lived token, which stops working when the job ends. Have that job log out at the end (`docker logout ghcr.io`), or give it its own `DOCKER_CONFIG` directory.

Check: `jq '.auths | keys' ~/.docker/config.json` lists `ghcr.io`.

Fix, pick one:

- The login is not needed any more: `docker logout ghcr.io`, then pull again.
- The login is still needed for something else: pull once with an empty client config, then start normally.
  ```
  mkdir -p /tmp/docker-anon && DOCKER_CONFIG=/tmp/docker-anon docker compose pull <service>
  docker compose up -d <service>
  rm -rf /tmp/docker-anon
  ```
  Ask the user to renew the token later; Arcane's update checks for that private image will keep failing until then.
