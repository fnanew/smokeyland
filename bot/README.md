# Discord bots

`bot.py` runs both game bots in one process:

| Bot | Model | Prompt | Does |
| --- | --- | --- | --- |
| Umpire | `claude-opus-5-5` | `opus-prompt.md` | Rules on designs (E-1) and decides battles |
| Intake | `claude-haiku-5-5` | `haiku-prompt.md` | Checks player forms, runs NPC nations, sets GDPs, passes cases to the Umpire |

Both bots read a copy of this repo (text files only, not `bot/` or images) as their context.

## Setup

1. `pip install -r requirements.txt`
2. Create `~/bot-secrets.txt`:
   ```
   ANTHROPIC_API_KEY=...
   DISCORD_TOKEN_OPUS=...
   DISCORD_TOKEN_HAIKU=...
   # Optional: read another branch than the repo's default
   # GAME_BRANCH=claude/initial-rules-1894
   ```
3. In the Discord developer portal, turn on **Message Content Intent** for both bots.
4. `python bot.py`

## Using them

- Mention a bot to talk to it. Text files (`.md`, `.txt`, `.json`, `.csv`) attached to the message are read too, so a player can attach a filled form instead of committing it first.
- Mention either bot with `RELOAD` to pull the latest repo into both bots without a restart.
- The Umpire also answers messages from other bots that mention it, so the Intake bot can pass cases on: when the Intake bot writes `@Umpire CASE ...`, it becomes a real mention and the Umpire answers.
- The bots cannot write to GitHub. They draft the edits; a human commits them.
