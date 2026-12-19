# Phase 04: Hermes Agent

## Purpose

Install Hermes Agent, connect it to the user's LLM providers with a fallback chain, run its gateway as an always-on service, connect the chat platform (Discord by default), publish the web chat on the tailnet, and set the safety defaults and a daily state backup.

## Inputs

- Phases 01 to 03 done. Homepage is up.
- State file: `chat_platform` (`discord` by default, `telegram` or `none`), `{{TS_IP}}`, `{{TS_HOST}}`.
- Docs: https://hermes-agent.nousresearch.com/docs/ (the site may redirect to hermesagent.com; both are official). For any detail this file does not cover, check https://hermes-agent.nousresearch.com/docs/llms.txt first.

## Steps

### 4.1 Install

Download the installer to a file, read it, summarize for the user in two or three lines what it does, then run it. Never pipe it into a shell.

```
mkdir -p ~/.hermes-homebase/tmp && cd ~/.hermes-homebase/tmp
curl -fsSL -o hermes-install.sh https://hermes-agent.nousresearch.com/install.sh
less hermes-install.sh          # read it (or open it with your file tool)
bash hermes-install.sh --non-interactive --skip-computer-use
```

- `--non-interactive` skips the setup wizard; the user runs the parts that need secrets in 4.2 and 4.5.
- `--skip-computer-use` skips desktop control, which a headless server cannot use. Keep the browser tool (it needs no display).
- Code goes to `~/.hermes/hermes-agent/`, data to `~/.hermes/`, the `hermes` command to `~/.local/bin/`.

```
export PATH="$HOME/.local/bin:$PATH"     # new shells get it from ~/.bashrc
hermes --version
sudo loginctl enable-linger "$USER"      # user services keep running with nobody logged in
loginctl show-user "$USER" -p Linger      # Linger=yes
rm ~/.hermes-homebase/tmp/hermes-install.sh
```

Docs: https://hermes-agent.nousresearch.com/docs/getting-started/installation

### 4.2 LLM providers (stop point S8)

Hermes needs at least one provider. More providers and more keys mean fewer stuck replies and nightly jobs: when one provider hits a rate limit or an outage, Hermes moves to the next. Order of use: the primary model, then every key in its pool, then each fallback in turn.

The user enters secrets directly into Hermes over SSH, so nothing passes through this chat. Set `status: waiting-for-user` and stop:

```
## Your turn
Hermes needs an AI provider. Good free or cheap starting points: Google Gemini (free API key at aistudio.google.com), OpenRouter (many models, one key), or a subscription you already pay for (ChatGPT, Claude, Nous Portal) through its login.
Run these on your computer (each one opens Hermes on the server; it asks for keys without showing them):
1. Primary model:
   ssh -t <user>@{{TS_IP}} hermes model
2. Fallbacks, at least one, ideally on a different provider (repeat for each):
   ssh -t <user>@{{TS_IP}} hermes fallback add
3. Optional, more keys for the same provider (rotated before falling back):
   ssh -t <user>@{{TS_IP}} hermes auth add <provider> --type api-key
For a subscription login, the command prints a link and a code: open the link on your computer and enter the code.
Then reply "providers done" and tell me which provider and model should run the nightly jobs (cheap and reliable is best; it can be the primary).
```

After the reply:

```
hermes fallback list
hermes fallback check            # exit 0: every entry is usable
hermes config set cron.model <model>
hermes config set cron.model_provider <provider>
hermes chat -q "Reply with the single word: ready" --oneshot -Q
```

The test must print `ready` (plus a `session_id:` line). Scheduled jobs are never pinned to a model, so they use `cron.model` and then the fallback chain.

Docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/fallback-providers, https://hermes-agent.nousresearch.com/docs/user-guide/features/credential-pools, https://hermes-agent.nousresearch.com/docs/guides/oauth-over-ssh

### 4.3 Safety and web settings

```
cp ~/.hermes-homebase/repo/templates/hermes/settings.sh ~/.hermes-homebase/tmp/
```

Fill `{{TS_HOST}}` in the copy, read it, then `sh ~/.hermes-homebase/tmp/settings.sh`. It must end with `Hermes settings applied`. It sets:

- `approvals.mode: smart`: an auxiliary model approves low-risk commands, blocks dangerous ones and asks the user about the rest.
- A deny list that is checked even if approvals are later switched off: recursive `rm` (with or without `-f`), force pushes and `git reset --hard`, piping a download into a shell, `chmod -R 777`, and destructive disk commands (`dd` to a device, `mkfs`, `wipefs`, `blkdiscard`). The rules match the whole command text, so a command that only mentions `rm -rf` is refused too, and `write_file` is not gated at all: a guardrail, not a sandbox.
- `security.allow_private_urls: true`, so Hermes can open services on this server and the tailnet.
- `gateway.allow_all_users: false`: only allowlisted chat users get answers.
- The web chat (`webapp`), published in 4.6.
- `checkpoints.enabled: true`: Hermes snapshots files before it changes them. `/rollback` lists the snapshots and restores any file; `/rewind` only rewinds the chat. Off by default in Hermes.
- The official Memory Wiki plugin: a browsable page in Hermes Desktop (its dashboard tab belonged to the deprecated `hermes dashboard`) built from the chats and the memory files.

MCP servers added later must get `trust: untrusted` unless the user wrote them; every tool call from an untrusted server then needs approval. Tell the user this in your report.

Docs: https://hermes-agent.nousresearch.com/docs/user-guide/security

### 4.4 Gateway service

```
hermes gateway install           # systemd user service hermes-gateway
hermes gateway status
systemctl --user is-enabled hermes-gateway    # enabled
```

Logs: `journalctl --user -u hermes-gateway -f`. Restart after config changes: `hermes gateway restart`.

Docs: https://hermes-agent.nousresearch.com/docs/user-guide/messaging/

### 4.5 Chat platform (stop point S9)

Skip this step if `chat_platform: none`.

**Discord** (default). Set `status: waiting-for-user` and stop:

```
## Your turn
Create the Discord bot (about 5 minutes). Use a Discord server that only you (or people you trust) are in; create one with the + button if needed.
1. Open https://discord.com/developers/applications > New Application, name it (e.g. Hermes).
2. Bot tab: click Reset Token and copy the token (you paste it in step 4, nowhere else).
   On the same page turn ON "Server Members Intent" and "Message Content Intent", then Save.
3. Leave this page open.
4. On your computer run:
   ssh -t <user>@{{TS_IP}} hermes gateway setup
   Pick Discord and paste the token. The wizard checks it, prints an invite link and adds you as the only allowed user.
5. Open the invite link, add the bot to your server.
6. In the channel where Hermes should post reminders and job results, type /sethome
Then reply "discord done" and answer:
- Should Hermes answer every message in your server without an @mention? Recommended "yes" if the server is only yours. (Direct messages are always answered.)
```

After the reply:

- If the answer was yes: `hermes config set platforms.discord.free_response_channels '*'`
- `hermes gateway restart`, wait 20 seconds, then `journalctl --user -u hermes-gateway --since -2min | grep -iE 'discord|error'` must show the Discord connection and no errors.
- `grep -c '^DISCORD_ALLOWED_USERS=.\+' ~/.hermes/.env` must print `1` (never print the line itself).

**Telegram**: the same flow with @BotFather (`/newbot` gives the token), `hermes gateway setup` > Telegram, and the user's numeric ID from @userinfobot as the allowed user. Home channel: `/sethome` in the chat.

Docs: https://hermes-agent.nousresearch.com/docs/user-guide/messaging/discord, https://hermes-agent.nousresearch.com/docs/user-guide/messaging/telegram

### 4.6 Web chat on the tailnet

The gateway serves the web chat (Hermes' browser workspace) on `127.0.0.1:9120`. Because `webapp.public_url` is set, it requires a sign-in. Ask the user to set the password themselves:

```
## Your turn
Set the username and password for Hermes' web chat (save them in your password manager). On your computer run:
   ssh -t <user>@{{TS_IP}} hermes webapp password
`hermes dashboard` is deprecated in favour of the Webapp: do not install it, and do not use its `password` command.
Reply "password set".
```

Then:

```
hermes gateway restart
tailscale serve --bg --https=8448 http://127.0.0.1:9120
hermes webapp --status            # Serving at http://127.0.0.1:9120
```

The user opens `https://{{TS_HOST}}:8448` and signs in. Hermes' separate `hermes dashboard` is deprecated in favour of this web chat; do not install it.

#### Connect Hermes Desktop 1.0 (redesigned interface)

1. In Hermes Desktop on your computer, click the **Settings** gear at the bottom of the left rail. Open **Machines → Saved connections → Add connection** and choose **Remote machine**.
2. Set **Name** to `{{HOSTNAME}}` and **Machine URL** to `https://{{TS_HOST}}:8448`.
3. Under **Authentication**, choose **Sign in**, not **Session token**. Click **Sign in** and enter the Webapp username and password in the window that opens.
4. Click **Save connection**, then **Test** on the saved row. Once it says **Reachable**, open **Agents** in the left rail and select an agent listed under your Homebase machine.

[Official Desktop connection guide](https://hermesagent.com/docs/user-guide/multi-connection-desktop#adding-a-connection-step-by-step)

#### Add the Webapp to Homepage

In `~/homepage/config/services.yaml` replace `- AI: []` with

```
- AI:
    - Hermes:
        icon: mdi-robot-happy-outline
        href: https://{{TS_HOST}}:8448
        description: Chat with your agent
        siteMonitor: http://127.0.0.1:9120
```

Docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/webapp-auth

#### Run commands on your computer from Desktop (optional)

After connecting Hermes Desktop to the Homebase gateway, you can let the server-side agent also run commands and work with files on the computer running Desktop. This is separate from the Terminal backend: `terminal.backend: local` means ordinary commands run on the Homebase server, not on your laptop. You do not need to switch the backend to SSH or Docker to use this feature.

1. In the redesigned Desktop interface, open **Agents** in the left rail, select your Homebase agent, then open **Settings → Safety → Your computer → Execution on this computer**. If your redesigned build still uses a single setting for the whole app, open the main **Settings → Machines** page and look for **Your computer** below **Saved connections** instead.
2. Start with **Ask every time** (the current Desktop default). Choose **Always allow** only for an agent you trust to run actions as your desktop user without a Desktop confirmation. **Off** blocks access through Desktop. This setting belongs to the Desktop app; the Homebase setup does not change it. Keep Homebase's separate `approvals.mode: smart` in place.
3. From the same chat, ask Hermes to run `uname -s` **on the server** and again **on your computer**. The server call should report `Linux`. On a Mac, approve the second call if prompted; it should report `Darwin` and show a **Your computer** label. If Desktop disconnects, calls targeting your computer fail rather than running on the server.

[Official Desktop execution docs](https://hermesagent.com/docs/user-guide/features/execution-on-this-computer)

### 4.7 Voice messages (optional)

If the user sends voice messages from their phone, Hermes can transcribe them. Ask once, in the next message you send anyway:

- Default, no key: `hermes config set stt.enabled true` (the `local` provider runs a small Whisper model on the CPU; slower, private).
- Faster: a free Groq key (console.groq.com). The user runs `ssh -t <user>@{{TS_IP}} 'read -rs -p "Groq API key: " k && echo && hermes config set GROQ_API_KEY "$k" >/dev/null && echo saved'` (the key is not shown), then you run `hermes config set stt.provider groq` and `hermes config set stt.enabled true`.

Docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/voice-mode

### 4.7a Features to mention (no setup)

Put these in the final report, they need nothing installed:

- `/voice on`: every voice note gets a voice note back; `/voice tts`: every reply is spoken.
- `/goal <job>`: a standing job in this chat. After each turn a judge model checks the last reply and continues on its own until the job is done, the user pauses it, or the turn budget runs out. The budget is `goals.max_turns` (20 turns by default; raise it for long refactors). `/goal status` shows the turns used, `/goal pause` stops the loop, `/goal resume` restarts the count, `/goal clear` drops it. `/goal draft <job>` first writes a completion contract: outcome, verification, boundaries, stop conditions. The judge reads the agent's own report, so check the result with an independent run.
- `hermes connectors`: connect app accounts (Gmail, Notion, GitHub and more) through Nous Portal; `hermes connectors list` shows what is available. Needs a Nous Portal account.

Docs: https://hermesagent.com/docs/user-guide/features/goals

### 4.8 Daily state backup

Hermes snapshots its state before every update, but not on a schedule. Add a daily snapshot (config, `.env`, `auth.json`, cron jobs, sessions database) at 04:00:

```
mkdir -p ~/.config/systemd/user
cp ~/.hermes-homebase/repo/templates/hermes/systemd/hermes-backup.* ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now hermes-backup.timer
systemctl --user start hermes-backup.service       # one run now, to test
ls ~/.hermes/state-snapshots/                       # a <timestamp>-daily folder
```

Snapshots are mode 600 and stay on this machine; Hermes keeps the newest 20 (about 70 MB each on a busy install). They protect against a broken config or a bad update, not against a dead disk. Restore commands: https://hermes-agent.nousresearch.com/docs/reference/cli-commands#hermes-backup

### 4.9 Avatars

Homebase reserves one picture for each of its seven named profiles (see 4.10). The watcher chooses the colour by profile name. Later avatar choices are preserved. Extra profiles use Hermes' generated avatars or unused extra PNGs that you add to the set.

```
mkdir -p ~/.hermes/avatars ~/.hermes/scripts ~/.config/systemd/user
cp ~/.hermes-homebase/repo/templates/hermes/avatars/*.png ~/.hermes/avatars/
install -m 700 ~/.hermes-homebase/repo/templates/hermes/profile_avatars.py ~/.hermes/scripts/
cp ~/.hermes-homebase/repo/templates/hermes/systemd/hermes-profile-avatars.* ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now hermes-profile-avatars.path
python3 ~/.hermes/scripts/profile_avatars.py          # prints: default: 01-teal.png
```

`~/.hermes/avatars/assigned.json` records the Homebase assignments. You can use your own square PNGs by replacing the corresponding files in `~/.hermes/avatars/` before creating profiles. To apply the roster colours to existing profiles, including ones with custom avatars, run `python3 ~/.hermes/scripts/profile_avatars.py --apply-roster`. Clients that already cached an avatar can be updated using the [Desktop avatar troubleshooting steps](../docs/troubleshooting.md#the-desktop-app-shows-an-old-avatar).

### 4.9a Homebase skills

Three skills that teach Hermes how this server is built, so it can look after it later:

- `homelab-services`: add, change or remove an app the Homebase way (one compose stack per app, bound to the Tailscale IP, published with `tailscale serve`, a Homepage card, checked from another device).
- `linux-host-health`: a read-only health survey of the server and a confirm-gated cleanup of leftover files, images and packages.
- `syncthing-sync`: keep a folder in sync between a workstation and this server, plus the rules that keep credentials and git auth on the right machine.

```
mkdir -p ~/.hermes/skills/software-development ~/.hermes/skills/autonomous-ai-agents
cp -r ~/.hermes-homebase/repo/templates/hermes/skills/homelab-services ~/.hermes-homebase/repo/templates/hermes/skills/linux-host-health ~/.hermes/skills/software-development/
cp -r ~/.hermes-homebase/repo/templates/hermes/skills/syncthing-sync ~/.hermes/skills/autonomous-ai-agents/
hermes skills list | grep -E 'homelab-services|linux-host-health|syncthing-sync'      # all three listed
```

Profiles created later with `--clone` copy them.

### 4.10 Homebase profiles

Run this step on the **server** as the Hermes user. Desktop is a client: connecting a Mac does not move these profiles to the Mac. The default profile lives at `~/.hermes/`, not `~/.hermes/profiles/default/`. Each specialist lives at `~/.hermes/profiles/<name>/`.

| Profile | Avatar | When to use it |
|---|---|---|
| `default` | Teal | Everyday questions, decisions, Discord and scheduled Brain upkeep |
| `coder` | Blue | Build and debug software, including Brain tooling and Homebase itself |
| `business` | Sepia | Find and qualify client leads, evaluate terms and brief Writer |
| `researcher` | Purple | Check sources and compare options before a decision |
| `writer` | Amber | Draft and edit in the owner's voice; confirm before publishing |
| `ops` | Slate | Diagnose and maintain the server and connected devices; inventory before cleanup |
| `reviewer` | Grey | Review code, configurations and releases independently, read-only by default |

One gateway serves these profiles. Keep messaging on `default`. A clone takes a one-time copy of configuration, credentials, skills and identity without cloning messaging channels. Each specialist has separate sessions, memories, skills and jobs. Never run two gateways on one profile.

#### Create missing specialists

Review the [routing descriptions](../templates/hermes/roles.json) and [identities](../templates/hermes/soul/) with the owner. A description helps Hermes route work. `SOUL.md` governs voice and judgment. Neither grants access or enforces permissions. Keep the approval, tool and deny settings from 4.3.

```sh
cd "$HOME/.hermes-homebase/repo" || exit 1
for name in coder business researcher writer ops reviewer; do
    if [ ! -f "$HOME/.hermes/profiles/$name/config.yaml" ]; then
        role=$(jq -er --arg name "$name" '.[$name]' templates/hermes/roles.json) || exit 1
        hermes -p default profile create "$name" --clone-from default --description "$role" </dev/null || exit 1
    fi
done
python3 ~/.hermes/scripts/profile_avatars.py
hermes profile list
```

#### Compare and install the approved prompts

Run `python3 tools/profile_prompts.py` from the checkout. It checks the seven files byte for byte and compares their routing descriptions without printing private text. Exit 0 means an exact match; 1 lists differences (expected on first setup); 2 means an error. Stop on errors. If the default home, config or identity is missing or linked, inspect it with the owner before running Hermes. If any profiles differ, ask which ones to replace, including `default`. Never assume an existing customization is disposable.

Only if the owner approves all seven, run the following. Otherwise list **only** the approved names after `--apply`. To keep every local choice, skip the first command entirely.

```sh
python3 tools/profile_prompts.py --apply default coder business researcher writer ops reviewer
python3 tools/profile_prompts.py
```

The tool saves existing `SOUL.md` and `profile.yaml` files for changed profiles in a private backup before writing. It installs the exact Markdown without appending a second role paragraph. It uses `hermes -p default profile describe` for descriptions and leaves other metadata, model settings, Brain instructions and Coder's separate engineering rules alone. Record intentional differences in the state file. Start a new conversation for each updated profile. See [updates and recovery](../docs/updating.md#profile-prompts).

**Optional specialist skills:** the reference keeps `devops-master` on Ops and `code-review` on Reviewer in addition to Coder's own collection. Personal skill files are not distributed here. If the owner supplies trusted copies, review them, check for name collisions, and copy only the corresponding skill directory (including references) into `~/.hermes/profiles/<name>/skills/`. Verify with `hermes -p ops skills list --enabled-only` and `hermes -p reviewer skills list --enabled-only`. These are independent copies, not a shared coding library.

### 4.10a Optional: approve skill writes

Hermes can create and edit its own skills after a task, including from the background review that runs after a turn. To review those writes first, enable the gate per profile:

```sh
hermes config set skills.write_approval true              # default profile
hermes -p coder config set skills.write_approval true     # any other profile
```

A staged write waits in `~/.hermes/pending/skills/` and survives restarts. Review it with `/skills pending`, `/skills diff <id>`, `/skills approve <id>` or `/skills reject <id>` (`all` applies to a batch); `/skills approval off` turns the gate off and persists it. The gate covers the `skill_manage` tool only: the agent can still edit skill files through `write_file`, `patch` or the terminal, so it is a review prompt, not a sandbox. For one skill that must never change, `hermes curator lock <skill>` also blocks those direct edits.

Wire the specialists into Brain in [phase 05](05-brain.md#more-profiles). Once the vault exists, run `python3 tools/brain_access.py --check` from the checkout. Exit 1 means differences; 2 means stop and inspect the inputs. Review the reading contract and role hints first. With approval, use `--apply` followed by the approved names only. The tool backs up the previous prompt values privately, then uses Hermes configuration commands. For a legacy heading, review the entire suffix locally and supply its exact SHA-256 via `--legacy-sha256` only if replacing that suffix is approved. Never replace unfamiliar rules. Recheck from a fresh session. Docs: https://hermes-agent.nousresearch.com/docs/user-guide/profiles, https://hermesagent.com/docs/user-guide/features/skills#gating-agent-skill-writes-skillswrite_approval

## Checks

| Check | Command | Expected |
|---|---|---|
| Installed | `hermes --version` | a version line |
| Health | `hermes doctor 2>&1 \| grep -cE '✗\|✘'` | `0`. Warnings (⚠) about optional features, logins the user did not choose or upstream npm audit notes are fine; fix real problems with `hermes doctor --fix` |
| One-shot prompt | `hermes chat -q "Reply with the single word: ready" --oneshot -Q` | `ready` |
| Fallbacks usable | `hermes fallback check` | exit 0, at least one fallback |
| Approvals | `hermes config get approvals.mode` | `smart` |
| Deny list | `hermes config get approvals.deny --json \| jq 'length >= 15'` | `true` |
| Gateway service | `systemctl --user is-active hermes-gateway` | `active` |
| Linger | `loginctl show-user "$USER" -p Linger` | `Linger=yes` |
| Web chat local | `curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' http://127.0.0.1:9120/` | `302` to `/login` (sign-in gate on) |
| HTTPS route | `tailscale serve status` | 8448 proxies to `http://127.0.0.1:9120` |
| Homebase skills | `hermes skills list \| grep -cE 'homelab-services\|linux-host-health\|syncthing-sync'` | `3` |
| Checkpoints, Memory Wiki | `hermes config get checkpoints.enabled`; `hermes plugins list \| grep memory-wiki` | `true`; `enabled` |
| Backup timer | `systemctl --user list-timers hermes-backup.timer` | next run listed |
| Profiles and avatars | `hermes profile list`; `systemctl --user is-active hermes-profile-avatars.path`; `jq . ~/.hermes/avatars/assigned.json` | all seven profiles, an active watcher, and the colours from step 4.10 |
| Profile prompts | `python3 ~/.hermes-homebase/repo/tools/profile_prompts.py` | `OK` for all seven identities and descriptions, or explicitly record owner-kept exceptions as skipped |
| Secrets file | `stat -c %a ~/.hermes/.env` | `600` |
| Chat (user) | user sends "hi" to the bot in a DM | a reply within a minute |
| Stranger blocked | `grep -c '^DISCORD_ALLOWED_USERS=.\+' ~/.hermes/.env` | `1` |
| Homepage (user) | user opens `https://{{TS_HOST}}` | the Hermes card has a green dot |
| Reboot survives | `sudo systemctl reboot`, reconnect, rerun "Gateway service" and "Web chat local", then the user messages the bot | active, 200, a reply |

## Rollback

- Stop the bot: `hermes gateway stop`; remove the service: `hermes gateway uninstall`.
- Web chat route: `tailscale serve --https=8448 off`.
- Backup timer: `systemctl --user disable --now hermes-backup.timer`, then delete the two unit files.
- A setting: `hermes config set <key> <old value>`; full restore from a snapshot with the commands in the backup docs above.
- Uninstall Hermes only if the user asks: follow https://hermes-agent.nousresearch.com/docs/getting-started/installation (keeps `~/.hermes` unless the user wants it gone).
