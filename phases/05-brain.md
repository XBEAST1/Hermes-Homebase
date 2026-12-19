# Phase 05: the brain

## Purpose

Set up the server-owned Markdown Brain described in the [README](../README.md#how-the-brain-works). The reference uses an always-on Debian server (`~/brain`), a Mac mirror (`~/Brain`), Syncthing over Tailscale, optional read-only access to the Mac's technical notes, and private GitHub backup. The server publishes `brain` send-only; each client receives it. `brain-inbox` and `brain-obsidian` are separate two-way shares.

| Reference job | Reference time (UTC) | Role |
|---|---|---|
| `brain-notes-vault-report` | daily 9:00 PM | Optional changes-only report from the Mac source; local output, failures to configured chat. |
| `brain-daily-digest` | daily 10:30 PM | Hermes conversation digest with explicit coverage dates; quiet if successful. |
| `brain-nightly-ingest` | daily 11:00 PM | Review/claim source, update supported pages, log archive path, preserve bytes and record SHA-256. |
| `brain-backup` | daily 3:00 AM | Push approved paths only; exclude all inbox files and stop on an unresolved claim. |
| `brain-health` | daily 6:00 AM | Alert on age, failure, stuck intake or hash drift; silent when healthy. |
| `brain-weekly-lint` | Sunday 10:00 AM | Mechanical fixes, verify receipts and report contradictions or stale pages. |

All maintenance is on the default Hermes profile. A missed job is not a completed report; inspect the scheduler history for catch-up, with the notes job explicitly enabling it. The notes and conversation cursors retain their last verified coverage. Unapproved or interrupted intake stays out of Git backups. An interrupted claim is reconciled before another claim can start.

## Standalone use

This file also works on its own. If the user gave you only this file (no `~/.hermes-homebase/state.md` from earlier phases), you need:

- A Linux machine (Debian, Ubuntu or Raspberry Pi OS) you reach over SSH, with `sudo`.
- Hermes Agent installed, working (`hermes chat -q "hi" --oneshot -Q` answers) and its gateway running as a service (`hermes gateway status`). If not, follow https://hermes-agent.nousresearch.com/docs/getting-started/installation first. A chat platform is optional; without one, job results stay on the server.
- Network reach between the machine and the owner's devices: Tailscale (recommended, works from anywhere) or the same LAN. Use the machine's Tailscale IP or LAN IP wherever this file says `{{TS_IP}}`.
- `git`, `curl`, `jq`, `python3` (3.10+), `tzdata`, and `flock` (`util-linux` on Debian) installed.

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
cp -n $T/brain/{SCHEMA,AGENTS,index,log,me}.md $T/brain/.gitignore $T/brain/.stignore $B/
cp -n $T/brain/concepts/work-activity.md $B/concepts/
cp -n $T/obsidian/*.json $T/obsidian/.stignore $B/.obsidian/
```

Fill the placeholders in `$B/*.md` and `$B/concepts/work-activity.md`: `{{USER_NAME}}`, `{{TZ}}`, `{{HOME}}`, `{{HOSTNAME}}`, `{{DATE}}` (today, `date +%F`). Then `grep -rn '{{' $B` must print nothing.

Record the same values as `user_name`, `tz`, `home`, `hostname`, `date` plus absolute `wiki_path` and `hermes_home` in the private [Brain values file](../docs/updating.md#brain-accuracy-checks) (0600). Use the new owner's values. Fresh vaults already have the new schema and need no migration.

Obsidian plugins. The vault uses four community plugins. Install them once on the server; Syncthing copies them to every device. Each comes from its author's GitHub release, pinned to the version the reference vault runs:

```
P=~/brain/.obsidian/plugins
get() { mkdir -p "$P/$1"; for f in $4; do curl -fsSL -o "$P/$1/$f" "https://github.com/$2/releases/download/$3/$f"; done; }
get beautitab           andrewmcgivery/obsidian-beautitab                   1.6.1  "main.js manifest.json styles.css"
get url-into-selection  denolehov/obsidian-url-into-selection               1.7.0  "main.js manifest.json"
get various-complements tadashi-aikawa/obsidian-various-complements-plugin  10.1.0 "main.js manifest.json styles.css"
get unitade             Falcion/UNITADE.md                                  3.0.2  "main.js manifest.json styles.css"
ls $P/*/main.js
for d in $P/*/; do jq -r '.id + " " + .version' "$d/manifest.json"; done
```

Beautitab settings, with the Homebase background ("Cold Lonely Road") built in, so new tabs show it on every device, offline too:

```
python3 - <<'EOF'
import base64, json, pathlib
t = pathlib.Path.home() / ".hermes-homebase/repo/templates/obsidian/beautitab"
d = json.loads((t / "data.json").read_text())
d["localBackgrounds"] = ["data:image/jpeg;base64," + base64.b64encode((t / "cold-lonely-road.jpg").read_bytes()).decode()]
(pathlib.Path.home() / "brain/.obsidian/plugins/beautitab/data.json").write_text(json.dumps(d))
EOF
jq -r '.backgroundTheme, (.localBackgrounds | length)' ~/brain/.obsidian/plugins/beautitab/data.json     # local, 1
```

`ls` must list four `main.js` files, and the last command prints the four ids with those versions. If a download fails, tell the user which plugin is missing and continue; the vault works without it. (The block has no pipe after `curl` on purpose: Hermes' deny list from phase 04 blocks commands that look like a piped installer.)

What the files and folders are, for your report:

- `SCHEMA.md`: the rules Hermes follows when it edits the wiki (page types, tags, evidence, the sensitive-data rule, the ingest and lint steps).
- `AGENTS.md`: how any AI reads the brain and adds notes. Point other AIs at this file.
- `index.md`: catalog of every page, one line each. `log.md`: what every job did, newest at the end. `me.md`: a short profile of the owner (under 400 words).
- `entities/`: projects, people, organizations, tools. `concepts/`: topics, plus `work-activity.md`, the dated log of the owner's work. `comparisons/`: side-by-side analyses. `queries/`: saved answers worth keeping.
- `inbox/`: new notes waiting for the nightly ingest. `raw/`: original sources, never edited (`raw/YYYY/MM/` for processed inbox notes, `raw/self-reports/` and `raw/notes/` for legacy or specialized archives, not first-fill destinations). `_archive/`: superseded pages. `_meta/`: operational files, including `ingestion/` receipts; not part of the wiki index.
- Page files use lowercase names with hyphens, carry the frontmatter from `SCHEMA.md`, and link to at least 2 other pages with `[[wikilinks]]`.
- `.obsidian/`: reading mode by default, graph colours by tag, bookmarks for Index, Me and Work activity, hotkeys (Alt+1 to Alt+6 for headings, Ctrl/Cmd+R to switch between reading and editing), template dates as DD-MM-YYYY, daily notes off, and the four plugins: Beautitab (a start page for new tabs, with the Homebase background), Paste URL into selection, Various Complements (autocomplete) and UNITADE.md (opens other file types). The owner can change settings in Obsidian; changes sync to every device.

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
printf '%s' 'Personal brain wiki: ~/brain (WIKI_PATH; device copies at ~/Brain). Read me.md + index.md + relevant pages for context about the user, their projects, people or recent work. Never edit wiki pages; to remember something there, write a new note to ~/brain/inbox/ (format in the vault'"'"'s agent instructions file; nightly job ingests).' >> "$M"
grep -c '^Personal brain wiki:' "$M"        # 1
hermes gateway restart
sleep 20
hermes chat -Q --oneshot -q "Run printenv WIKI_PATH in your terminal tool and reply with only its output."
```

The last command must print the vault path (`/home/<user>/brain`), plus a `session_id:` line. If it prints nothing, the gateway restart did not finish: wait a minute and ask again.

The memory step adds one entry to Hermes' built-in memory (entries are separated by a line with `§`), so every new session knows where the brain is. The entry names the "agent instructions file" instead of its file name on purpose: Hermes' memory filter can reject entries that name such files. Docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/memory

Connect the six Homebase specialists using [More profiles](#more-profiles) below.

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

The brain holds personal data, so make sure the repo really is private before the first push. For GitHub (`owner/repo` is the part between `:` and `.git` of the SSH address):

```
curl -s -o /dev/null -w '%{http_code}\n' https://api.github.com/repos/<owner>/<repo>     # must print 404
```

Require the owner to confirm **Private** in GitHub Settings or verify it using an authenticated repository read. Anonymous `404` is a cross-check, not proof: a missing repository also returns `404`. `200` is public; stop before pushing.

```
cd ~/brain
git config user.name "<name>"
git config user.email "<email>"
git remote add origin <ssh address>  # only if absent; if present, verify it is the intended private repo
git config core.sshCommand "ssh -i $HOME/.ssh/brain_backup_ed25519 -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=yes"
git ls-remote origin HEAD          # succeeds; the initial empty repo may produce no output
git check-ignore --no-index -v inbox/example.md
```

For an existing vault, preserve its `.gitignore` and add the `/inbox/` rule before testing the new backup. This changes Git only, not Syncthing. Let the new job remove already tracked intake from the branch tip without deleting local notes. Do not replace `core.sshCommand` if it is already correctly scoped to the private repo. The first push is tested after jobs are installed. Record `brain_repo` (the address, not the key) in the state file. The commit identity is set in this repo only; never invent a name or email.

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

To add another folder later, load the `syncthing-sync` skill from step 4.9a: it holds the direction rules, the ignore patterns and the exact REST calls (`references/syncthing.md`), plus the rules for reaching another computer's files safely.

Private network only: no public discovery or relays, devices connect over their Tailscale (or LAN) addresses; Syncthing still authenticates every device by its ID. Usage and crash reports are off too.

```
syncthing cli config options global-ann-enabled set false
syncthing cli config options local-ann-enabled set false
syncthing cli config options relays-enabled set false
syncthing cli config options natenabled set false
syncthing cli config options uraccepted set -- -1
syncthing cli config options crenabled set false
```

The three folders. The `.stignore` files from 5.2 keep `inbox/` and `.obsidian/` out of the main folder. The two two-way folders keep 30 days of old versions (staggered versioning, `maxAge` in seconds):

```
syncthing cli config folders add --id brain --label "Brain" --path "$HOME/brain" --type sendonly
syncthing cli config folders add --id brain-inbox --label "Brain Inbox" --path "$HOME/brain/inbox" --type sendreceive
syncthing cli config folders add --id brain-obsidian --label "Brain Obsidian settings" --path "$HOME/brain/.obsidian" --type sendreceive
for f in brain-inbox brain-obsidian; do
  syncthing cli config folders $f versioning type set staggered
  syncthing cli config folders $f versioning params set maxAge 2592000
  syncthing cli config folders $f versioning params set cleanInterval 3600
  syncthing cli config folders $f versioning params dump      # cleanInterval = 3600, maxAge = 2592000
done
for f in brain brain-inbox brain-obsidian; do syncthing cli config folders $f fswatcher-enabled get; done     # true, three times
syncthing cli show system | jq -r .myID       # the server's device ID, needed in 5.6
```

If a folder prints `false` for the watcher, run `syncthing cli config folders <id> fswatcher-enabled set true`; without it, changes wait up to an hour for the next scan.

Docs: https://docs.syncthing.net/users/syncthing.html, https://docs.syncthing.net/users/ignoring.html, https://docs.syncthing.net/users/versioning.html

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
2. Within a minute Syncthing offers three folders from {{HOSTNAME}}. Accept them in this order.
   For each one, also open the File Versioning tab: Staggered File Versioning, Maximum Age 30 days.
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
4. In Obsidian: Settings > Community plugins > "Turn on community plugins". The four plugins are already there; check that each one's toggle is on. New tabs show the Homebase background; to use your own picture or greeting, see Settings > Beautitab.
5. Test: in Obsidian create a note inside the "inbox" folder, e.g. "test from <device>", type a line, and reply "devices done".
```

Versioning on the device keeps 30 days of old copies of anything the server deletes or rewrites; the git repo is the long-term history.

After the reply:

1. Check the test note reached the server (`ls ~/brain/inbox/`) and that `syncthing cli show connections | jq '.connections[] | .connected'` shows `true` for each device. Then delete the test note on the server (`rm ~/brain/inbox/<test note>`); it disappears from the devices too.
2. Test the other direction: `echo "sync test" > ~/brain/_meta/sync-test.md`. Ask the user to look for `_meta/sync-test.md` in Obsidian (it appears within a minute). Then `rm ~/brain/_meta/sync-test.md`; it disappears on the device too.

Explain the rule to the user: on devices the wiki is read-only by design. If they edit a page there, Syncthing marks the folder "Locally Changed" and the server's copy wins; the "Revert Local Changes" button restores it. For corrections, use the [local review and approval steps](../prompts/self-report.md) before sharing anything in chat or adding a note to `inbox/`.

### 5.7 Jobs

Run the jobs in the **default Hermes profile**. Before setting its concurrency to one, inspect `hermes cron list`: this serializes the whole profile, not other profiles. Keep all publishers and maintenance runs here. Use `hermes cron run <ID>` for manual runs, not a competing page writer. If other workloads need parallel execution, move those workloads to a separate profile rather than making Brain run concurrently.

1. Add `BRAIN_TZ={{TZ}}` once to the default profile's `~/.hermes/.env` (mode `600`); include `BRAIN_TZ` in the agent's `terminal.env_passthrough`, preserving all existing entries, so the receipt helper uses the same timezone. A missing `BRAIN_TZ` uses the reference `UTC`. Set the scheduler timezone to the same IANA value. Make the environment visible to the gateway before testing.
2. `brain-notes-vault-report` is optional and has no default source. In `~/.hermes/.env`, set `BRAIN_NOTES_PATH` to a dedicated, approved Markdown directory on your own server. The reporter scans eligible Markdown only within that directory and emits relative paths, never note bodies. Do not point it at your home directory, Brain vault, or a shared tree with unrelated files. For a remote source, use a separate read-only export that limits the remote credential to just the approved notes directory, then set `BRAIN_NOTES_MOUNT` to its mountpoint. Do not point it at a writable share of your workstation; a read-only mount on this server alone does not restrict the remote account key. Skip the reporter if you have no approved source; the other jobs do not need one.
3. Ask separately about each optional job before installation. Use `local` delivery without a chat bot. The example excludes both producers. Replace `--without-digest` with `--with-digest` only after the owner approves summarizing conversations across all profiles with the configured providers, including fallbacks. Add `--with-notes` only for the approved source in step 2. Get separate approval for a wider first digest window. Start with [selective capture](../prompts/capture-note.md). Existing installations must review [private scope and parity](../docs/updating.md#brain-accuracy-checks) before installing.

```bash
cd "$HOME/.hermes-homebase/repo"
# UTC and discord are placeholders: use the recorded timezone and the approved
# delivery (local unless a chat bot was approved). Inspect the dry run before applying.
python3 brain-jobs/install.py --timezone UTC --deliver discord --without-digest --dry-run
python3 brain-jobs/install.py --timezone UTC --deliver discord --without-digest
hermes cron list
hermes cron status
```

The installer creates missing selected jobs, edits existing jobs by ID and refuses duplicate names. Excluding a producer skips creation or pauses an enabled registration. Review any pauses with the owner before applying. Do not resume a previously paused job. The installer copies prompts into the scheduler, so updating files alone does not change registered prompts. It sets no model pins. Check existing pins and fallbacks before running. The digest tries the configured cron, main and fallback choices without tools. If none can respond, it keeps its cursor.

Test only approved, enabled jobs using `hermes cron run <ID>` with IDs from `hermes cron list`. If the caller times out, inspect `hermes cron runs <ID> --limit 5` before retrying. The first successful notes scan establishes a baseline without a report. Confirm quiet backup, notes and health runs in the execution record. Ingest and lint are tested in 5.8.

Privacy: the notes reporter hashes selected local files and reports paths, not bodies. The digest redacts common patterns before model calls, but this is not a guarantee. Ingest is model-backed; never put sensitive data in the inbox in the first place. The private Git branch tip must not contain `inbox/`; older commits may still contain historically tracked files. Keep the backup repo private and don't rewrite history without separate approval.

Docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/cron

### 5.8 First fill (stop point S12)

First fill is optional. Do not copy memory files into the vault. Set `status: waiting-for-user` and stop before adding a note or running any first-fill job:

```
## Your turn
Would you like to start with a short note, or skip first fill?

Draft a short dated summary privately, locally outside sync. Review it in your own editor before sharing it with an assistant. Do not upload full reports, transcripts, notes exports or memory dumps. A contribution syncs to your devices and may reach the configured model and its fallbacks.

If you want to contribute, approve the exact text before sharing it with me or adding it to the inbox. Send only that text. I will show the proposed note and wait for your explicit approval before writing it. Any change to the text or recipients requires fresh approval. You can also request a rule change for the maintainer to review.

Reply "skip" to continue without a note or manual first-fill jobs.
```

On `skip`, leave registrations unchanged, add no note, and go to [More profiles](#more-profiles). Otherwise, add only the exact text the owner approves as a new inbox note. The same rule applies to schema requests, corrections and examples. A request is not permission to edit `SCHEMA.md`. Only the authorized maintainer can change published rules.

An initial digest is separate and optional. Only run it with explicit approval, an enabled job and no existing cursor. A wider first window (argument `720` with the cron script's interpreter) requires separate approval. Never reset a cursor or resume a paused producer for first fill.

For an approved manual ingest, confirm the default job is enabled and only approved sources are eligible. If uncertain, stop. Run one batch of at most five sources at a time. Verify each batch before requesting another. Do not stage unreviewed inputs in the vault.

```
ID=$(hermes cron list | grep -B1 'Name: *brain-nightly-ingest' | head -1 | awk '{print $1}')
ls ~/brain/inbox/                         # the notes this run will take
timeout 1800 hermes cron run $ID          # 5 to 20 minutes; give your terminal tool a 1800 s timeout
```

Check its effects, do not trust its report alone:

```
ls ~/brain/inbox/                         # processed inputs absent; blocked, recent, duplicate or deferred inputs can remain
python3 ~/.hermes/scripts/brain_receipts.py verify  # no drift or unresolved claim
ls ~/brain/raw/$(date +%Y/%m)/ ~/brain/raw/self-reports/ ~/brain/raw/notes/     # where the notes went
tail -20 ~/brain/log.md                   # one "ingest |" entry per note
git -C ~/brain status --short | head -20  # pages created or changed
grep -c . ~/brain/index.md                # the index grew
```

If `brain_receipts.py scan` reports a pending claim, follow [interrupted intake](../docs/troubleshooting.md#brain-intake-pending-or-hash-drift) instead of redoing page edits. If `log.md` marks a filename blocked, ask for a sanitized replacement. Unclaimed, recent, or duplicate entries do not by themselves imply sensitive content.

After the approved batches, run lint only if approved and enabled (`hermes cron run <brain-weekly-lint ID>`, same timeout). Read `~/brain/me.md` and `~/brain/index.md` and ask the owner to confirm the summary. Offer corrections as a new note for approval, not an automatic follow-up run.

Optional demonstration in an approved Hermes session:

```
Read the published pages relevant to my recent work. Cite the pages you used. If evidence is missing, say so.
```

For a contribution, ask Hermes to propose a short note without writing it. Approve the exact text before it creates a new inbox file. Only the maintenance jobs publish changes.

## More profiles

Set up Brain access for `coder`, `business`, `researcher`, `writer`, `ops`, and `reviewer`, and repeat these steps for any additional profiles you want connected. Use the shared [reading contract](../templates/brain/AGENTS.md#reading-any-ai) for every profile. Verify that a fresh session cites the indexed page, reports an unsupported claim as unknown and skips the Brain for unrelated questions. A memory pointer alone does not enforce access. Only the default profile's maintenance jobs process original evidence and edit published pages. The optional cross-profile digest is separate from recall.

For a full setup, review the contract and role hints with the owner, then run from the checkout after profile and routine installation:

```bash
python3 tools/brain_access.py --apply default coder ops researcher reviewer business writer
python3 tools/brain_access.py --check
python3 tools/brain_parity.py
python3 ~/.hermes/scripts/brain_check.py --strict --json ~/brain
```

Stop on mismatches. For legacy rules follow [profile migration instructions](04-hermes.md#410-homebase-profiles). Optional producers are off by default. Unregistered and paused jobs both mean no collection but have different registrations.

```
N=<profile name>
hermes -p $N config set WIKI_PATH "$HOME/brain"
hermes -p $N config set OBSIDIAN_VAULT_PATH "$HOME/brain"
hermes -p $N config set terminal.env_passthrough '["WIKI_PATH", "OBSIDIAN_VAULT_PATH"]'     # keep its existing entries
```

For each profile, append the same memory entry as in 5.3 to `~/.hermes/profiles/$N/memories/MEMORY.md` (with the `§` separator if the file is not empty). Restart the gateway once after changing the profiles.

## Checks

| Check | Command | Expected |
|---|---|---|
| Vault | `ls ~/brain` | `AGENTS.md SCHEMA.md index.md log.md me.md` and the folders |
| No placeholders | `grep -rn '{{' ~/brain --include=*.md \| grep -v '^.*/raw/'` | nothing |
| Obsidian plugins | `ls ~/brain/.obsidian/plugins` | `beautitab unitade url-into-selection various-complements` |
| Hermes paths | `hermes config get terminal.env_passthrough` | includes `WIKI_PATH`, `OBSIDIAN_VAULT_PATH` |
| Paths in sessions | `hermes chat -Q --oneshot -q "Run printenv WIKI_PATH and reply with only its output."` | `/home/<user>/brain` |
| Memory entry | `grep -c '^Personal brain wiki:' ~/.hermes/memories/MEMORY.md` | `1` |
| Skill | `hermes skills list \| grep llm-wiki` | enabled |
| Repo private | `curl -s -o /dev/null -w '%{http_code}' https://api.github.com/repos/<owner>/<repo>` | `404` |
| Syncthing | `systemctl --user is-active syncthing` | `active` |
| Folder types | `syncthing cli config folders brain type get` (and `brain-inbox`, `brain-obsidian`) | `sendonly`, `sendreceive`, `sendreceive` |
| Versioning | `syncthing cli config folders brain-inbox versioning params dump` (and `brain-obsidian`) | `maxAge = 2592000` |
| Private network | `syncthing cli config options global-ann-enabled get` (and `relays-enabled`, `crenabled`) | `false` |
| Devices connected | `syncthing cli show connections \| jq '[.connections[] \| .connected]'` | all `true` |
| GUI local only | `ss -ltn \| grep ':8384 '` | `127.0.0.1:8384` only |
| Jobs | `hermes cron list` | six reference jobs (fewer when an optional source is disabled), one default-profile scheduler lane, reference timezone (UTC) |
| Inbox excluded | `git -C ~/brain check-ignore --no-index -v inbox/test.md` and `git -C ~/brain ls-files -- inbox/` | matching ignore rule; nothing tracked after migration |
| Archive receipts | `python3 ~/.hermes/scripts/brain_receipts.py verify` | no drift; no pending claim |
| Notes source | manual notes job run, if enabled | successful baseline; no report until change is observed |
| Health | manual health job run | successful and quiet when healthy |
| Low effort | `hermes cron list` or `~/.hermes/cron/jobs.json` | ingest and lint have reasoning effort `low` |
| Backup | `hermes cron run <backup ID>` then compare `git -C ~/brain rev-parse HEAD` to `git -C ~/brain ls-remote origin refs/heads/main` | equal SHA; `git ls-tree -r --name-only HEAD -- inbox/` is empty |
| Device to server | user writes a note in `inbox/` on a device | appears in `~/brain/inbox/` within a minute |
| Server to device | `echo test > ~/brain/_meta/sync-test.md`, then `rm` it | appears, then disappears, in Obsidian |
| Ingest | after `hermes cron run <ingest ID>` | a harmless Mac note archives byte-for-byte, its receipt and any citation/log return to the Mac, and the processed note disappears from both inboxes |
| Read-only wiki | user edits a page on a device | Syncthing shows "Locally Changed"; "Revert Local Changes" restores it |
| Hermes uses it | `hermes chat -Q --oneshot -q "What are my working preferences? Cite the brain pages you used."` | an answer citing `[[me]]` or other pages |
| First timed runs | `hermes cron runs --limit 30` after the corresponding slots | timed completed runs distinct from manual and any late catch-up; lint after the first Sunday |
| Reboot survives | `sudo systemctl reboot`, reconnect | Syncthing active, devices reconnect, `hermes cron list` unchanged |

Report manual test runs and the first scheduled runs separately; the timed runs are only proven the next day. Add a reminder to the state file to check them in the next session.

## Rollback

- Pause the jobs: `hermes cron pause <id>` for each, or remove one with `hermes cron remove <id>`.
- Stop syncing: `systemctl --user disable --now syncthing`. The vault stays on the server and on the devices.
- Remove a device: `syncthing cli config devices <ID> delete`.
- The wiki itself: every night's state is in the private repo; restore a page with `git -C ~/brain checkout <commit> -- <file>`.
- Delete the vault or the repo only if the user asks, after confirming twice.
