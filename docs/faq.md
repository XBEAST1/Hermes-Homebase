# FAQ

## How do I measure recall?

Use `tools/brain_recall_bench.py PROFILE PRIVATE_JSON` in the installed Hermes Python runtime with the matching `HERMES_HOME`. Choose `default` or `coder`. Use a private 0600 file outside the checkout based on [this example](../templates/brain/recall-questions.example.json). Each row contains question, exact expected answer and source slug. Approve the provider, excerpt selection and cost first. One request sends the Brain rules, evidence and eight questions to SenseNova 6.9 Flash, not the expected answers. Compare both answer and citation scores using the same evidence. Exit 1 means misses, 2 means the probe could not run. This measures supplied-context interpretation, not independent retrieval or whether a tool was actually skipped.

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
Hermes chats and model-backed inbox review go to your configured model provider. The conversation digest applies pattern-based redaction; that is not a guarantee. The optional notes-vault changes reporter does not call a model or copy note bodies. Your private Git backup contains approved vault paths, never unreviewed inbox files at the new branch tip. See [security.md](security.md#the-brain).

**Can other AIs use my brain?**
Yes. Share the [reading contract](../templates/brain/AGENTS.md#reading-any-ai) with trusted agents. For recall they use published pages, cite their sources and say when evidence is missing. They may contribute only new inbox notes with your approval of the text. These are instructions, not filesystem permissions.

**Something broke. Where do I start?**
Run `bash ~/.hermes-homebase/repo/tools/healthcheck.sh`, then see [troubleshooting.md](troubleshooting.md). Or ask your coding agent to run phase 99 again.

**How do I uninstall a part?**
Each phase ends with a Rollback section.
