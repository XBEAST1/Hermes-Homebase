# Security policy

## Reporting a vulnerability

Please do not open a public issue for security problems. Use GitHub's private reporting instead: **Security > Report a vulnerability** on this repository. Include what you found, which file or phase it affects, and how to reproduce it.

You will get an answer within 7 days. Fixes land as a normal commit with a CHANGELOG entry once a fix is ready.

## Scope

In scope:

- Instructions in `AGENT.md` and `phases/` that lead an agent to weaken a server (exposed ports, leaked secrets, unsafe installers, lockouts).
- Templates in `templates/` that ship unsafe defaults.
- The brain job scripts in `templates/brain-jobs/` (redaction gaps, secrets reaching a model, logs or git).

Out of scope: vulnerabilities in the upstream projects this repo installs (Debian, Docker, Arcane, Beszel, Uptime Kuma, Dozzle, Homepage, Hermes Agent, Tailscale, Syncthing, Obsidian). Report those to their maintainers.

## Never share secrets in a report

Do not paste API keys, tokens, `.env` contents or private keys into a report, even your own. Describe the variable name and where it leaked.

See [docs/security.md](docs/security.md) for the security model.
