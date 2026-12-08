# Phase 05: the brain

## Purpose

Give the owner a personal AI memory: an Obsidian vault on the server ("the brain") that Hermes maintains as a wiki. Every night Hermes summarizes the day's chats, reads new notes from the inbox, updates the wiki pages and backs everything up to a private git repo. Syncthing mirrors the vault to the owner's devices, where they read it in Obsidian and drop new notes into `inbox/`. Any AI can read it through the vault's `AGENTS.md`.

```
 Server  ~/brain  (master, only Hermes jobs edit pages) ── git push ──> private repo
            │ Syncthing over Tailscale
            ▼
 Devices ~/Brain in Obsidian
   brain           receive only    (the wiki)
   brain/inbox     send & receive  (notes from the owner and other AIs)
   brain/.obsidian send & receive  (shared Obsidian settings)
```

Nightly jobs (owner's timezone):

| Job | When | What |
|---|---|---|
| `brain-daily-digest` | 22:30 | Script: summarizes the last 24 h of Hermes chats into one inbox note. Silent unless it fails |
| `brain-nightly-ingest` | 23:00 | Agent: turns inbox notes into wiki pages, archives them to `raw/`. Reports in chat only when it did something |
| `brain-weekly-lint` | Sunday 10:00 | Agent: checks links, tags, stale projects; fixes safe issues; ends with questions for the owner |
| `brain-backup` | 03:00 | Script: commits and pushes the vault to the private repo. Silent unless it fails |

## Standalone use

This file also works on its own. If the user gave you only this file (no `~/.hermes-homebase/state.md` from earlier phases), you need:

- A Linux machine (Debian, Ubuntu or Raspberry Pi OS) you reach over SSH, with `sudo`.
- Hermes Agent installed, working (`hermes chat -q "hi" --oneshot -Q` answers) and its gateway running as a service (`hermes gateway status`). If not, follow https://hermes-agent.nousresearch.com/docs/getting-started/installation first. A chat platform is optional; without one, job results stay on the server.
- Network reach between the machine and the owner's devices: Tailscale (recommended, works from anywhere) or the same LAN. Use the machine's Tailscale IP or LAN IP wherever this file says `{{TS_IP}}`.
- `git`, `curl` and `jq` installed.

Then:

```
mkdir -p ~/.hermes-homebase && chmod 700 ~/.hermes-homebase
git clone https://github.com/XBEAST1/hermes-homebase ~/.hermes-homebase/repo
```

Create `~/.hermes-homebase/state.md` (mode 600) as described in [AGENT.md](../AGENT.md#state-file) with `modules: brain`, and ask the questions of step 5.1. Templates and placeholders work as described in [AGENT.md](../AGENT.md#templates-and-placeholders).

## Inputs

- Hermes working, gateway active (phase 04), chat home channel set (`/sethome`) if a chat platform is used.
- State file: `{{TZ}}`, `{{HOSTNAME}}`, `{{TS_IP}}`, `chat_platform`.

## Steps

### 5.1 Questions (skip what the state file already has)

Ask once, in one message:

- Name the brain should use for you (first name or nickname).
- Timezone (IANA name, e.g. `Europe/Berlin`), for job times and note names.
- Which devices should get the brain (computer, phone)? At least one computer.

Record the answers in the state file.

### 5.2 Vault

```
B=~/brain
mkdir -p $B/{entities,concepts,comparisons,queries,inbox,raw/self-reports,raw/notes,_archive,_meta,.obsidian}
T=~/.hermes-homebase/repo/templates
cp $T/brain/{SCHEMA,AGENTS,index,log,me}.md $T/brain/.gitignore $T/brain/.stignore $B/
cp $T/brain/concepts/work-activity.md $B/concepts/
cp $T/obsidian/*.json $T/obsidian/.stignore $B/.obsidian/
```

Fill the placeholders in `$B/*.md` and `$B/concepts/work-activity.md`: `{{USER_NAME}}`, `{{TZ}}`, `{{HOME}}`, `{{HOSTNAME}}`, `{{DATE}}` (today, `date +%F`). Then `grep -rn '{{' $B` must print nothing.

What the files are, for your report:

- `SCHEMA.md`: the rules Hermes follows when it edits the wiki (page types, tags, evidence, the sensitive-data rule).
- `AGENTS.md`: how any AI reads the brain and adds notes. Point other AIs at this file.
- `.obsidian/`: reading mode by default, graph colours by tag, bookmarks for Index, Me and Work activity, daily notes off. The owner can change settings in Obsidian; changes sync to every device.

### 5.3 Hermes wiring

```
hermes config set WIKI_PATH "$HOME/brain"
hermes config set OBSIDIAN_VAULT_PATH "$HOME/brain"
hermes config get terminal.env_passthrough
```

Add `WIKI_PATH` and `OBSIDIAN_VAULT_PATH` to that list, keeping any existing entries, e.g. `hermes config set terminal.env_passthrough '["WIKI_PATH", "OBSIDIAN_VAULT_PATH"]'`.

```
hermes skills list | grep -q llm-wiki || hermes skills install official/research/llm-wiki
M=~/.hermes/memories/MEMORY.md; mkdir -p ~/.hermes/memories
[ -s "$M" ] && printf '\n§\n' >> "$M"
printf '%s' "Brain: $HOME/brain (WIKI_PATH) is the source of truth about the user, their projects and preferences. Read me.md, index.md and relevant pages before personal questions. Sessions only add notes to $HOME/brain/inbox/ (format in AGENTS.md); only the brain cron jobs edit pages." >> "$M"
grep -c '^Brain:' "$M"        # 1
hermes gateway restart
```

This adds one entry to Hermes' built-in memory (entries are separated by a line with `§`), so every new session knows where the brain is. Docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/memory

### 5.4 Git and backup (stop point S10)

```
cd ~/brain && git init -b main
ssh-keygen -t ed25519 -N '' -C "brain-backup@{{HOSTNAME}}" -f ~/.ssh/brain_backup_ed25519
cat ~/.ssh/brain_backup_ed25519.pub
```

Set `status: waiting-for-user` and stop:

```
## Your turn
Your brain gets a private backup on GitHub (any git host works the same way).
1. Create a new PRIVATE repository, e.g. "brain", with no README: https://github.com/new
2. In the repo: Settings > Deploy keys > Add deploy key.
   Title: {{HOSTNAME}}. Key: <the public key above>. Tick "Allow write access". Add key.
   (This key opens only this one repo. It is public; safe to paste.)
3. Reply with:
   - The repo's SSH address (green Code button > SSH), e.g. git@github.com:you/brain.git
   - The name and email for the backup commits. Use the ones you commit with, so the commits show under your account. The email must be verified on GitHub; your GitHub "noreply" address works and keeps your real one private (Settings > Emails).
```

After the reply, verify GitHub's host key against its published fingerprint before trusting it (https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints):

```
ssh-keyscan -t ed25519 github.com 2>/dev/null > /tmp/gh.key
ssh-keygen -lf /tmp/gh.key        # must show SHA256:+DiY3wvvV6TuJJhbpZisF/zLDA0zPMSvHdkr4UvCOqU
cat /tmp/gh.key >> ~/.ssh/known_hosts && rm /tmp/gh.key
```

If the fingerprint differs, stop and tell the user. For another git host, use that host's published fingerprint.

```
cd ~/brain
git config user.name "<name>"
git config user.email "<email>"
git remote add origin <ssh address>
mkdir -p ~/.hermes/scripts/brain_prompts
cp ~/.hermes-homebase/repo/brain-jobs/brain_*.py ~/.hermes-homebase/repo/brain-jobs/brain_backup.sh ~/.hermes/scripts/
bash ~/.hermes/scripts/brain_backup.sh && git log --oneline -1    # prints nothing, then "backup <date>"
```

Record `brain_repo` (the address, not the key) in the state file. The commit identity is set in this repo only; never invent a name or email.

### 5.5 Syncthing on the server

Install from Syncthing's apt repo (https://apt.syncthing.net):

```
sudo mkdir -p /etc/apt/keyrings
sudo curl -fsSL -o /etc/apt/keyrings/syncthing-archive-keyring.gpg https://syncthing.net/release-key.gpg
echo "deb [signed-by=/etc/apt/keyrings/syncthing-archive-keyring.gpg] https://apt.syncthing.net/ syncthing stable-v2" | sudo tee /etc/apt/sources.list.d/syncthing.list
printf "Package: *\nPin: origin apt.syncthing.net\nPin-Priority: 990\n" | sudo tee /etc/apt/preferences.d/syncthing.pref
sudo apt-get update && sudo apt-get install -y syncthing
systemctl --user enable --now syncthing
sleep 10; syncthing cli config gui raw-address get        # 127.0.0.1:8384
```

If the GUI address is anything else, set it with `syncthing cli config gui raw-address set 127.0.0.1:8384` and `systemctl --user restart syncthing`. The GUI stays on localhost; the agent configures everything with `syncthing cli`.

Private network only: no public discovery or relays, devices connect over their Tailscale (or LAN) addresses; Syncthing still authenticates every device by its ID.

```
syncthing cli config options global-ann-enabled set false
syncthing cli config options local-ann-enabled set false
syncthing cli config options relays-enabled set false
syncthing cli config options natenabled set false
syncthing cli config options uraccepted set -- -1
```

The three folders. The `.stignore` files from 5.2 keep `inbox/` and `.obsidian/` out of the main folder:

```
syncthing cli config folders add --id brain --label "Brain" --path "$HOME/brain" --type sendonly
syncthing cli config folders add --id brain-inbox --label "Brain Inbox" --path "$HOME/brain/inbox" --type sendreceive
syncthing cli config folders add --id brain-obsidian --label "Brain Obsidian settings" --path "$HOME/brain/.obsidian" --type sendreceive
syncthing cli config folders brain-inbox versioning type set staggered
syncthing cli config folders brain-obsidian versioning type set staggered
syncthing cli show system | jq -r .myID       # the server's device ID, needed in 5.6
```

Docs: https://docs.syncthing.net/users/syncthing.html, https://docs.syncthing.net/users/ignoring.html

### 5.6 Devices (stop point S11)

Set `status: waiting-for-user` and stop:

```
## Your turn
Install the apps on each device that should get your brain:
- Obsidian: https://obsidian.md/download
- Syncthing:
  Mac: brew install --cask syncthing-app   (or download "Syncthing for macOS")
  Windows: "Syncthing Windows Setup" from https://syncthing.net/downloads/
  Linux: https://apt.syncthing.net
  Android: Syncthing-Fork (F-Droid or Play Store). iPhone: Möbius Sync (App Store).
Open Syncthing (on a computer: http://127.0.0.1:8384), then Actions > Show ID.
Reply with each device's name and its device ID (not a secret; safe to paste).
```

For each device ID the user sends:

```
syncthing cli config devices add --device-id <ID> --name <device name> --addresses tcp://<device Tailscale IP>:22000
syncthing cli config folders brain devices add --device-id <ID>
syncthing cli config folders brain-inbox devices add --device-id <ID>
syncthing cli config folders brain-obsidian devices add --device-id <ID>
```

Find the device's Tailscale IP with `tailscale status`. Use `dynamic` instead of a `tcp://` address only if the device is on the LAN without Tailscale.

Then stop again:

```
## Your turn
On each device, in Syncthing:
1. Add Remote Device: Device ID <server device ID>, name {{HOSTNAME}}. In the Advanced tab, Addresses: tcp://{{TS_IP}}:22000. Save.
2. Within a minute Syncthing offers three folders from {{HOSTNAME}}. Accept them in this order:
   a) "Brain": Folder Path ~/Brain. Advanced tab: Folder Type "Receive Only".
      Ignore Patterns tab, paste:
        /inbox
        .obsidian
        .trash
        .git
        (?d).DS_Store
        *.sync-conflict-*
      Save.
   b) "Brain Inbox": Folder Path ~/Brain/inbox. Keep "Send & Receive". Save.
   c) "Brain Obsidian settings": Folder Path ~/Brain/.obsidian. Keep "Send & Receive".
      Ignore Patterns tab, paste:
        workspace.json
        workspace-mobile.json
        workspaces.json
        (?d).DS_Store
        plugins/*/histories.json
        *.sync-conflict-*
      Save.
   On a phone, use the same structure inside the folder the app offers.
3. When all three say "Up to Date": open Obsidian > Open folder as vault > choose ~/Brain.
4. Test: in Obsidian create a note inside the "inbox" folder, e.g. "test from <device>", type a line, and reply "devices done".
```

After the reply, check the test note reached the server (`ls ~/brain/inbox/`) and that `syncthing cli show connections | jq '.connections[] | .connected'` shows `true` for each device. Then delete the test note on the server (`rm ~/brain/inbox/<test note>`); it disappears from the devices too.

Explain the rule to the user: on devices the wiki is read-only by design. If they edit a page there, Syncthing marks the folder "Locally Changed" and the server's copy wins; the "Revert Local Changes" button restores it. To change something in the wiki, they write a note into `inbox/` (or tell Hermes in chat).

### 5.7 Jobs

```
cp ~/.hermes-homebase/repo/brain-jobs/prompts/*.md ~/.hermes/scripts/brain_prompts/
```

Fill `{{HOME}}` in both prompt files. `D` is where results go: the state file's `chat_platform` (`discord` or `telegram`), or `local` if none.

```
D=<discord|telegram|local>; TZ_=<{{TZ}}>; P=~/.hermes/scripts/brain_prompts
hermes cron create '30 22 * * *' --name brain-daily-digest --script brain_digest.py --no-agent --deliver $D --timezone $TZ_
hermes cron create '0 23 * * *' "$(cat $P/nightly_ingest.md)" --name brain-nightly-ingest --skill llm-wiki --workdir "$HOME/brain" --deliver $D --timezone $TZ_
hermes cron create '0 10 * * 0' "$(cat $P/weekly_lint.md)" --name brain-weekly-lint --skill llm-wiki --workdir "$HOME/brain" --deliver $D --timezone $TZ_
hermes cron create '0 3 * * *' --name brain-backup --script brain_backup.sh --no-agent --deliver $D --timezone $TZ_
hermes cron list
```

No job is pinned to a model: they use `cron.model` from phase 04 and then the fallback chain, so a provider outage does not stop the nightly run. If `cron.model` is not set, set it now to a cheap, reliable model (`hermes config set cron.model <model>`, `hermes config set cron.model_provider <provider>`).

Privacy note for your report: the digest sends the day's chat text to the model the user chose, after removing keys, tokens, emails and account IDs. If the user does not want that, skip the `brain-daily-digest` job; everything else still works.

Docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/cron

### 5.8 First fill (stop point S12)

An empty wiki is not useful. Fill it from what the user's AIs already know.

1. Hermes' own memory: write a note into the inbox (Hermes reads its memory files; you copy, not summarize):
   ```
   F=~/brain/inbox/$(date +%F-%H%M%S)-hermes-memory-snapshot.md
   { printf -- '---\ncreated: %s\ncontributor: hermes\ncoverage: %s\n---\n# Hermes memory snapshot\n\n## MEMORY.md\n' "$(date -Iseconds)" "$(date +%F)"; cat ~/.hermes/memories/MEMORY.md; printf '\n\n## USER.md\n'; cat ~/.hermes/memories/USER.md; } > "$F"
   ```
   Read the file and remove any secret or private detail before it is ingested.
2. Hermes chat history of the last 30 days, if Hermes was used before: `python3 ~/.hermes/scripts/brain_digest.py 720` (one inbox note; may take a few minutes).
3. Set `status: waiting-for-user` and stop:

```
## Your turn
Let your other AIs introduce you to the brain. The prompt and instructions are here:
https://github.com/XBEAST1/hermes-homebase/blob/main/prompts/self-report.md
For each assistant you use (ChatGPT, Claude, Gemini, ...): paste the prompt in a new chat, read the answer, remove anything private, and save it as a .md file in the "inbox" folder of your brain on your computer.
You can also drop in any notes about yourself or your projects. Reply "first fill done" when finished (or "skip").
```

After the reply, run the ingest once and wait for it:

```
hermes cron list | grep -B1 -A2 brain-nightly-ingest     # its job ID
hermes cron run <job ID>
```

When it finishes (the result arrives in chat, or `hermes cron list` shows the last run), read `~/brain/me.md` and `~/brain/index.md`, and summarize them for the user: "This is what your brain knows about you. Anything wrong or missing? Correct it by telling me, or with a note in the inbox." Put their corrections into one inbox note and run the ingest again.

## Checks

| Check | Command | Expected |
|---|---|---|
| Vault | `ls ~/brain` | `AGENTS.md SCHEMA.md index.md log.md me.md` and the folders |
| No placeholders | `grep -rn '{{' ~/brain --include=*.md \| grep -v '^.*/raw/'` | nothing |
| Hermes paths | `hermes config get terminal.env_passthrough` | includes `WIKI_PATH`, `OBSIDIAN_VAULT_PATH` |
| Skill | `hermes skills list \| grep llm-wiki` | enabled |
| Syncthing | `systemctl --user is-active syncthing` | `active` |
| Folder types | `syncthing cli config folders list` then `syncthing cli config folders brain type get` | `sendonly` (inbox and obsidian: `sendreceive`) |
| Devices connected | `syncthing cli show connections \| jq '[.connections[] \| .connected]'` | all `true` |
| GUI local only | `ss -ltn \| grep ':8384 '` | `127.0.0.1:8384` only |
| Jobs | `hermes cron list` | four `brain-*` jobs, active, in the owner's timezone |
| Backup | `git -C ~/brain log origin/main --oneline -1` after `bash ~/.hermes/scripts/brain_backup.sh` | a `backup <date>` commit; visible on the git host |
| Device to server | user writes a note in `inbox/` on a device | appears in `~/brain/inbox/` within a minute |
| Ingest | after `hermes cron run <ingest ID>` | the note moved to `raw/YYYY/MM/`, pages updated, a `log.md` entry |
| Read-only wiki | user edits a page on a device | Syncthing shows "Locally Changed"; "Revert Local Changes" restores it |
| Hermes uses it | `hermes chat -Q --oneshot -q "What are my working preferences? Cite the brain pages you used."` | an answer citing `[[me]]` or other pages |
| Reboot survives | `sudo systemctl reboot`, reconnect | Syncthing active, devices reconnect, `hermes cron list` unchanged |

## Rollback

- Pause the jobs: `hermes cron pause <id>` for each, or remove one with `hermes cron remove <id>`.
- Stop syncing: `systemctl --user disable --now syncthing`. The vault stays on the server and on the devices.
- Remove a device: `syncthing cli config devices <ID> delete`.
- The wiki itself: every night's state is in the private repo; restore a page with `git -C ~/brain checkout <commit> -- <file>`.
- Delete the vault or the repo only if the user asks, after confirming twice.
