# FAQ

**Do I need a powerful machine?**
No. Everything except the AI models runs locally and is light: an old laptop with 8 GB RAM is plenty. The models run in the cloud (or wherever your provider is).

**What does it cost?**
The software is free. Tailscale's free plan covers personal use. The only running cost is the AI provider; free tiers work, and the brain jobs add a few short model runs per night; pick a cheap model for them (`cron.model`).

**Can I use Telegram (or another app) instead of Discord?**
Yes. Discord is the default; phase 04 has the Telegram steps, and Hermes supports many more platforms (see its messaging docs). You can also skip chat and use the web chat only.

**Can I run this on a Raspberry Pi?**
A Pi 5 with 8 GB and an SSD works; arm64 is less tested. For only the brain, use [phases/05-brain.md](../phases/05-brain.md) on its own.

**Do I have to use the brain?**
No. Leave out the `brain` module in phase 01. Hermes works without it.

**Why can't I edit wiki pages on my laptop?**
On purpose: only Hermes' brain jobs edit pages, so every fact keeps its source and date. Write a note into `inbox/` (or tell Hermes in chat), and the next ingest updates the page. If you edited a page by accident, Syncthing shows "Locally Changed" on that folder; "Revert Local Changes" restores it.

**What is sent to the cloud?**
Your messages to Hermes go to the model you chose, as with any AI chat. The brain jobs send that day's chat text and your new notes, with keys, emails and account IDs removed first. See [security.md](security.md#known-trade-offs).

**Can other AIs use my brain?**
Yes. Point them at `AGENTS.md` in your vault: it tells them how to read the wiki and how to add notes to the inbox without touching pages.

**Something broke. Where do I start?**
Run `bash ~/.hermes-homebase/repo/tools/healthcheck.sh`, then see [troubleshooting.md](troubleshooting.md). Or ask your coding agent to run phase 99 again.

**How do I uninstall a part?**
Each phase ends with a Rollback section.
