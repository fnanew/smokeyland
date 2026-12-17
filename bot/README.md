# Discord bots

`bot.py` runs both game bots in one process:

| Bot | Model | Prompt | Does |
| --- | --- | --- | --- |
| Umpire | `claude-opus-5-5` | `opus-prompt.md` | Rules on designs (E-1) and decides battles |
| Intake | `claude-haiku-5-5` | `haiku-prompt.md` | Checks player forms, runs NPC nations, sets GDPs, passes cases to the Umpire |

Both bots read a copy of this repo (text files only, not `bot/` or images) and the game's Google Sheet, [Smoklen x Mathy 1910: bot data](https://docs.google.com/spreadsheets/d/13OvwlVhfbfPPHnE2ED6-isVc971NcdXxycIMt78QocY/edit). The sheet is reread at most once a minute, so they see changes almost right away. They can add and update rows in the sheet (`sheet.py`), but never write the formula columns, the Read Me tab, or the Settings tab (GM only), and every write gets a row in Bot Log.

## Setup

1. `pip install -r requirements.txt`
2. Create `~/bot-secrets.txt`:
   ```
   ANTHROPIC_API_KEY=...
   DISCORD_TOKEN_OPUS=...
   DISCORD_TOKEN_HAIKU=...
   GOOGLE_SERVICE_ACCOUNT_FILE=C:\path\to\service-account.json
   # Optional:
   # GAME_BRANCH=claude/initial-rules-1894   (read another branch than the repo's default)
   # GAME_SHEET_ID=13OvwlVhfbfPPHnE2ED6-isVc971NcdXxycIMt78QocY
   # GM_ROLE=GM                              (Discord role allowed to change the Settings tab)
   ```
3. In the Discord developer portal, turn on **Message Content Intent** for both bots.
4. For the Google Sheet: in Google Cloud, enable the **Google Sheets API**, create a **service account** and download its JSON key. Keep the key on the bots' computer, never in this repo. Then share the sheet as **Editor** with the service account's email (it ends in `.iam.gserviceaccount.com`). Without the key the bots still run, using the repo only.
5. `python bot.py`. The terminal says `Connected to the Google Sheet` when the sheet works.

## Using them

- Mention a bot to talk to it. Text files (`.md`, `.txt`, `.json`, `.csv`) attached to the message are read too, so a player can attach a filled form instead of committing it first.
- Mention either bot with `RELOAD` to pull the latest repo and reread the sheet without a restart.
- The Umpire also answers messages from other bots that mention it, so the Intake bot can pass cases on: when the Intake bot writes `@Umpire CASE ...`, it becomes a real mention and the Umpire answers.
- The bots cannot write to GitHub. They draft the edits; a human commits them.

## Token use

The bots are set up to send as few tokens as they can without changing what they do:

- **Prompt caching.** The role prompt and the repo copy are cached for an hour (`CACHE_TTL`), and each channel's chat history is cached too, so a reply mostly pays the cheap cached-read price for what it has seen before.
- **The sheet and channel list go in the newest message only**, not the system prompt, so a sheet change never throws the cache away, and old copies are never re-sent. After a sheet write, only the tabs written to are sent again.
- **Bot Log is not sent** to the bots (`SHEET_CONTEXT_SKIP_TABS`); they still write to it.
- **Map generator files are skipped** (`GAME_SKIP_FILES`, `map/tools/`, `map/archive/`) and JSON files are sent compact.
- **History is capped** at `HISTORY_LEN` messages and `MAX_HISTORY_CHARS` characters per channel, cut back to half in one go so the cached history stays stable.
- **Effort** is set per bot (`UMPIRE_EFFORT`, `INTAKE_EFFORT`, default `medium`).

The terminal prints each call's tokens (`cache read` should be most of the input after the first message). Optional settings for `~/bot-secrets.txt`:

```
# CACHE_TTL=1h            (or 5m if the bots get a message every few minutes all day)
# HISTORY_LEN=16
# MAX_HISTORY_CHARS=60000
# UMPIRE_EFFORT=medium     (low, medium or high)
# INTAKE_EFFORT=medium
# SHEET_CONTEXT_SKIP_TABS=Bot Log
# GAME_SKIP_FILES=nations-config.json,world-1910-terrain.json
```
