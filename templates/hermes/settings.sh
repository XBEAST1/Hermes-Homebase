#!/bin/sh
# Hermes Homebase: Hermes settings applied in phase 04 (step 4.3).
# Fill {{TS_HOST}}, read it, then run: sh settings.sh
# Uses `hermes config set` only; never edit config.yaml by hand.
# Docs: https://hermes-agent.nousresearch.com/docs/user-guide/security
set -e

# Approvals: an auxiliary model approves low-risk commands, blocks dangerous ones
# and asks the user about the rest. The deny list is checked even when approvals are off.
hermes config set approvals.mode smart
hermes config set approvals.deny '["git push --force*", "*curl*|*sh*", "dd if=* of=/dev/*"]'

# Let Hermes reach services on this server and the tailnet (Homepage, Arcane, Beszel).
# Cloud metadata endpoints stay blocked.
hermes config set security.allow_private_urls true

# Messaging: only allowlisted users may talk to the bot (set per platform in .env).
hermes config set gateway.allow_all_users false

# Web chat (Webapp), served by the gateway on 127.0.0.1:9120 and published by
# `tailscale serve` on port 8448. A public_url turns on the sign-in gate.
hermes config set webapp.enabled true
hermes config set webapp.public_url https://{{TS_HOST}}:8448

# Checkpoints: a snapshot before Hermes changes files, so /rollback can put any file back.
hermes config set checkpoints.enabled true

# Memory Wiki: browsable pages of what Hermes knows, in the dashboard and the Desktop app.
hermes plugins install memory-wiki --enable

hermes config check >/dev/null && echo "Hermes settings applied"
