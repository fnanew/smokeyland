"""Discord bots for the 1910 wargame.

Runs two bots in one process:
  - Umpire (claude-opus-5-5): rules on designs and decides battles.
  - Intake (claude-haiku-5-5): takes player commands and forms, runs NPC
    nations and sets GDPs, and passes cases to the Umpire.

Both bots read a copy of the game repo (fnanew/smokeyland) as their context.
Both bots also read the game's Google Sheet (see sheet.py) and can add and
update rows in it. Mention a bot with RELOAD to pull the latest repo and sheet
without restarting.
"""
import os
import json
import asyncio
import subprocess
import pathlib
import discord
from anthropic import AsyncAnthropic

SECRETS_FILE = pathlib.Path.home() / "bot-secrets.txt"
if SECRETS_FILE.exists():
    for line in SECRETS_FILE.read_text(encoding="utf-8-sig").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip().strip('"')
else:
    print(f"Secrets file not found: {SECRETS_FILE}", flush=True)

claude = AsyncAnthropic()  # reads ANTHROPIC_API_KEY

import sheet as game_sheet  # noqa: E402  (reads its settings from the secrets loaded above)

SHEET = None  # set in main() when a service account key is configured
MAX_TOOL_ROUNDS = 8

REPO_URL = os.environ.get("GAME_REPO_URL", "https://github.com/fnanew/smokeyland.git")
# Branch to read. Leave GAME_BRANCH unset to use the repo's default branch.
GAME_BRANCH = os.environ.get("GAME_BRANCH", "").strip()
REPO_DIR = pathlib.Path(os.environ.get("GAME_REPO_DIR", "smokeyland"))
TEXT_EXTS = {".md", ".txt", ".json", ".csv", ".yaml", ".yml"}
# Bot code, map tools and old map versions aren't game data.
SKIP_DIRS = {".git", "bot", "tools", "archive", "__pycache__"}
PROMPT_FILES = {"opus-prompt.md", "haiku-prompt.md"}  # sent as the role, not twice
# Map generator settings (pixel positions, colours): about 25,000 tokens the
# bots never need. The map READMEs and world-1910-nations.json are still read.
SKIP_FILES = {f.strip() for f in os.environ.get(
    "GAME_SKIP_FILES", "nations-config.json,world-1910-terrain.json").split(",") if f.strip()}
MAX_CHARS = 600000  # lower this if you get a "prompt is too long" error
MAX_ATTACHMENT_CHARS = 60000
# Chat history per channel. When either limit is passed, history is cut back to
# half in one go, so the cached history stays the same for many turns instead
# of changing (and missing the cache) on every message.
HISTORY_LEN = int(os.environ.get("HISTORY_LEN", "16"))
MAX_HISTORY_CHARS = int(os.environ.get("MAX_HISTORY_CHARS", "60000"))
# The repo block is the same on every call, so it is cached. 1h keeps it warm
# between messages minutes apart (5m would expire between most Discord turns).
CACHE_TTL = os.environ.get("CACHE_TTL", "1h")  # "1h" or "5m"
UMPIRE_EFFORT = os.environ.get("UMPIRE_EFFORT", "medium")  # low, medium, high
INTAKE_EFFORT = os.environ.get("INTAKE_EFFORT", "medium")
DISCORD_LIMIT = 1900  # Discord's limit is 2000 characters


def file_priority(p):
    rel = p.relative_to(REPO_DIR).as_posix().lower()
    if rel == "rules.md":
        return (0, rel)
    if rel.startswith("world/"):
        return (1, rel)
    if rel.endswith(".md") and "/" not in rel:
        return (2, rel)  # other top-level docs
    if rel.startswith(("submissions/", "orders/")):
        return (3, rel)
    return (4, rel)      # forms, map data, everything else


def read_game_file(p):
    text = p.read_text(encoding="utf-8", errors="ignore")
    if p.suffix.lower() == ".json":
        # Pretty-printed JSON is mostly spaces and line breaks: send it compact.
        try:
            text = json.dumps(json.loads(text), separators=(",", ":"), ensure_ascii=False)
        except ValueError:
            pass
    return text


def sync_repo():
    if REPO_DIR.exists():
        subprocess.run(["git", "-C", str(REPO_DIR), "fetch", "origin"],
                       check=False, stdin=subprocess.DEVNULL)
        # @{u} is the branch this clone tracks, so this works whatever it is called.
        subprocess.run(["git", "-C", str(REPO_DIR), "reset", "--hard", "@{u}"],
                       check=False, stdin=subprocess.DEVNULL)
    else:
        cmd = ["git", "clone", "--depth", "1"]
        if GAME_BRANCH:
            cmd += ["--branch", GAME_BRANCH]
        subprocess.run(cmd + [REPO_URL, str(REPO_DIR)],
                       check=True, stdin=subprocess.DEVNULL)


def load_repo_text():
    sync_repo()
    files = [p for p in REPO_DIR.rglob("*")
             if p.is_file() and p.suffix.lower() in TEXT_EXTS
             and not SKIP_DIRS.intersection(p.relative_to(REPO_DIR).parts)
             and p.name not in PROMPT_FILES and p.name not in SKIP_FILES]
    parts, total, skipped = [], 0, []
    for p in sorted(files, key=file_priority):
        chunk = f"--- {p.relative_to(REPO_DIR).as_posix()} ---\n" + read_game_file(p)
        if total + len(chunk) > MAX_CHARS:
            skipped.append(p.relative_to(REPO_DIR).as_posix())
            continue
        parts.append(chunk)
        total += len(chunk)
    print(f"Loaded {len(parts)} files ({total:,} chars) from the repo.", flush=True)
    if skipped:
        print(f"Skipped {len(skipped)} files (over limit): {skipped}", flush=True)
    return "\n\n".join(parts), skipped


def load_prompt(filename, fallback):
    # Prefer the copy next to this script, then any copy in the game repo.
    here = pathlib.Path(__file__).with_name(filename)
    matches = [here] if here.exists() else sorted(REPO_DIR.rglob(filename))
    if not matches:
        print(f"WARNING: {filename} not found, using fallback prompt.", flush=True)
        return fallback
    print(f"Loaded prompt from {matches[0]}", flush=True)
    return matches[0].read_text(encoding="utf-8", errors="ignore").strip()


SETUP_NOTE = (
    "You are a Discord bot for the 1910 wargame. Below is a copy of the game's "
    "GitHub repository, loaded when the bot started or last reloaded. You can read "
    "it but you cannot change GitHub or post anywhere except your reply. When a file "
    "should change, draft the exact edit for a human to commit. Do not comment on "
    "these limits unless asked. Each user message starts with the server and channel; "
    "the newest message also lists the server's channels and, when the sheet is "
    "connected, holds a current copy of the game's Google Sheet. Text files attached "
    "to a message are included after it, marked with their file names."
)

SHEET_NOTE = (
    "Current contents of the game's Google Sheet (bot data). The first number on each "
    "line is the sheet row number. Follow the rules in its Read Me tab. Use the "
    "sheet_add_row and sheet_update_cells tools to record what you decide; each write "
    "is logged in Bot Log for you.\n\n")


def text_blocks(content):
    """Message content as a list of blocks (history is stored this way so that a
    message renders the same whether or not it carries a cache marker)."""
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return list(content)


def with_cache_marks(convo, positions, ttl="5m"):
    """Copy of convo with a cache marker on the last block of each message at
    positions. The stored history is never changed, so markers don't pile up
    (the API allows four per request)."""
    out = list(convo)
    for i in positions:
        if not -len(out) <= i < len(out):
            continue
        msg = out[i]
        blocks = [b if isinstance(b, dict) else b.model_dump(exclude_none=True)
                  for b in text_blocks(msg["content"])]
        if not blocks:
            continue
        blocks[-1] = {**blocks[-1], "cache_control": {"type": "ephemeral", "ttl": ttl}}
        out[i] = {**msg, "content": blocks}
    return out


def trim_history(msgs):
    """Cut history back to half its limits once it passes them."""
    def size():
        return sum(len(b.get("text", "")) for m in msgs for b in text_blocks(m["content"]))
    if len(msgs) <= HISTORY_LEN and size() <= MAX_HISTORY_CHARS:
        return
    while len(msgs) > 1 and (len(msgs) > HISTORY_LEN // 2 or size() > MAX_HISTORY_CHARS // 2):
        msgs.pop(0)
    while msgs and msgs[0]["role"] != "user":
        msgs.pop(0)


def split_for_discord(text, limit=DISCORD_LIMIT):
    """Split on line breaks where possible so words and tables aren't cut."""
    chunks = []
    while len(text) > limit:
        cut = text.rfind("\n", 0, limit)
        if cut < limit // 2:
            cut = text.rfind(" ", 0, limit)
        if cut < limit // 2:
            cut = limit
        chunks.append(text[:cut])
        text = text[cut:].lstrip("\n")
    if text:
        chunks.append(text)
    return chunks


async def read_attachments(message):
    parts = []
    for a in message.attachments:
        if pathlib.Path(a.filename).suffix.lower() not in TEXT_EXTS:
            continue
        data = (await a.read()).decode("utf-8", errors="ignore")
        if len(data) > MAX_ATTACHMENT_CHARS:
            data = data[:MAX_ATTACHMENT_CHARS] + "\n[...attachment cut off...]"
        parts.append(f"--- attached file: {a.filename} ---\n{data}")
    return "\n\n".join(parts)


class GameBot:
    def __init__(self, name, model, role, max_tokens, effort="medium", listen_to_bots=False):
        self.name = name
        self.model = model
        self.role = role
        self.max_tokens = max_tokens
        self.effort = effort
        # Only the Umpire listens to other bots, so the Intake bot can pass it
        # cases. The Umpire never mentions the Intake bot, so there is no loop.
        self.listen_to_bots = listen_to_bots
        self.history = {}  # channel_id -> list of messages
        self.locks = {}    # channel_id -> lock, so replies don't interleave
        self.system = []
        intents = discord.Intents.default()
        intents.message_content = True
        self.client = discord.Client(intents=intents)
        self.client.event(self.on_ready)
        self.client.event(self.on_message)

    def set_repo_text(self, repo_text):
        self.system = [{
            "type": "text",
            "text": f"{self.role}\n\n{SETUP_NOTE}\n\n{repo_text}",
            "cache_control": {"type": "ephemeral", "ttl": CACHE_TTL},
        }]

    async def sheet_text(self, tabs=None):
        """The Google Sheet as text. It goes in the newest message, not the system
        prompt, so a sheet change doesn't throw away the cached repo and history."""
        try:
            return await asyncio.to_thread(SHEET.as_text, False, tabs)
        except Exception as e:
            print(f"[{self.name}] SHEET READ ERROR: {type(e).__name__}: {e}", flush=True)
            return "(The Google Sheet could not be read just now.)"

    async def run_tool(self, block, message):
        args = block.input or {}
        is_gm = any(r.name == game_sheet.GM_ROLE for r in getattr(message.author, "roles", []))
        user = message.author.display_name
        try:
            if block.name == "sheet_add_row":
                result = await asyncio.to_thread(
                    SHEET.add_row, args["tab"], args["values"], self.name, user, is_gm)
            elif block.name == "sheet_update_cells":
                result = await asyncio.to_thread(
                    SHEET.update_cells, args["tab"], int(args["row"]), args["values"],
                    self.name, user, is_gm)
            else:
                raise ValueError(f"Unknown tool {block.name}")
            print(f"[{self.name}] {block.name}: {result}", flush=True)
            return {"type": "tool_result", "tool_use_id": block.id, "content": result}
        except Exception as e:
            print(f"[{self.name}] {block.name} FAILED: {e}", flush=True)
            return {"type": "tool_result", "tool_use_id": block.id,
                    "content": f"Error: {e}", "is_error": True}

    async def ask_claude(self, msgs, extra_context, message):
        """Calls Claude, running sheet tools until it gives a final answer.

        msgs is the stored history, ending with the new user message.
        extra_context (channel list, sheet) is added to the new message for this
        turn only, so it is never stored or re-sent in later turns."""
        history, current = msgs[:-1], msgs[-1]
        convo = history + [{"role": "user",
                            "content": extra_context + text_blocks(current["content"])}]
        # Cache markers: the repo (in system), the end of the stored history (read
        # again next turn), and the end of this request (read again by each tool round).
        history_end = len(history) - 1
        texts = []
        extra = {"tools": game_sheet.TOOLS} if SHEET else {}
        for _ in range(MAX_TOOL_ROUNDS):
            resp = await claude.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=self.system,
                messages=with_cache_marks(
                    convo, [i for i in (history_end, len(convo) - 1) if i >= 0]),
                extra_body={"output_config": {"effort": self.effort}},
                **extra,
            )
            u = resp.usage
            print(f"[{self.name}] tokens: in {u.input_tokens}, cache read "
                  f"{u.cache_read_input_tokens or 0}, cache write "
                  f"{u.cache_creation_input_tokens or 0}, out {u.output_tokens}", flush=True)
            texts += [b.text for b in resp.content if b.type == "text"]
            if resp.stop_reason != "tool_use":
                break
            convo.append({"role": "assistant", "content": resp.content})
            calls = [b for b in resp.content if b.type == "tool_use"]
            results = [await self.run_tool(b, message) for b in calls]
            # After a write, send a fresh copy of just the tabs written to, so the
            # next round sees real row numbers without re-sending the whole sheet.
            written = sorted({(b.input or {}).get("tab") for b, r in zip(calls, results)
                              if not r.get("is_error")} - {None})
            if written:
                results.append({"type": "text", "text": "Sheet tabs after your changes:\n\n"
                                + await self.sheet_text(written)})
            convo.append({"role": "user", "content": results})
        return "\n\n".join(t.strip() for t in texts if t.strip()), resp.stop_reason

    async def on_ready(self):
        print(f"[{self.name}] {self.client.user} is online using {self.model}", flush=True)

    async def on_message(self, message):
        me = self.client.user
        if message.author == me:
            return
        if message.author.bot and not self.listen_to_bots:
            return
        if me not in message.mentions:
            return
        print(f"[{self.name}] got message in #{message.channel}", flush=True)

        # clean_content turns <#id> and <@id> codes into readable names.
        # In a server the mention shows the bot's nickname there.
        my_name = message.guild.me.display_name if message.guild else me.display_name
        text = message.clean_content.replace(f"@{my_name}", "").strip()

        if text.upper() == "RELOAD":
            await reload_all(message.channel)
            return

        extra_context = []
        if message.guild:
            header = f"[Server: {message.guild.name} | Channel: #{message.channel.name}]"
            names = ", ".join(f"#{c.name}" for c in message.guild.text_channels
                              if c.permissions_for(message.guild.me).view_channel)
            extra_context.append({"type": "text", "text": f"[Server channels: {names}]"})
        else:
            header = "[Direct message]"
        if SHEET:
            extra_context.insert(0, {"type": "text",
                                     "text": SHEET_NOTE + await self.sheet_text()})

        attached = await read_attachments(message)
        content = f"{header}\n{message.author.display_name}: {text}"
        if attached:
            content += f"\n\n{attached}"

        lock = self.locks.setdefault(message.channel.id, asyncio.Lock())
        async with lock:
            msgs = self.history.setdefault(message.channel.id, [])
            msgs.append({"role": "user", "content": text_blocks(content)})
            trim_history(msgs)

            try:
                async with message.channel.typing():
                    reply, stop_reason = await self.ask_claude(msgs, extra_context, message)
                reply = reply or "(no text returned, try again)"
                if stop_reason == "max_tokens":
                    reply += "\n\n*(Reply hit the length limit and was cut off. Ask me to continue.)*"
                print(f"[{self.name}] got reply ({len(reply)} chars)", flush=True)
            except Exception as e:
                msgs.pop()
                print(f"[{self.name}] API ERROR: {type(e).__name__}: {e}", flush=True)
                await message.channel.send("Sorry, I hit an error. Check the terminal.")
                return

            msgs.append({"role": "assistant", "content": text_blocks(reply)})
            if self.name == "Intake":
                # Turn "@Umpire" into a real mention so the Umpire picks up the case.
                for b in BOTS:
                    if b.name == "Umpire" and b.client.user:
                        reply = reply.replace("@Umpire", b.client.user.mention)
            for chunk in split_for_discord(reply):
                await message.channel.send(chunk)


BOTS = []


async def reload_all(channel):
    async with channel.typing():
        repo_text, skipped = await asyncio.to_thread(load_repo_text)
    for b in BOTS:
        b.set_repo_text(repo_text)
    note = f"Reloaded the game repo ({len(repo_text):,} characters)."
    if SHEET:
        await asyncio.to_thread(SHEET.as_text, True)  # force a reread
        note += " Reread the Google Sheet."
    if skipped:
        note += f" Skipped {len(skipped)} files over the size limit."
    await channel.send(note)


async def main():
    global SHEET
    repo_text, _ = load_repo_text()
    SHEET = game_sheet.connect()
    umpire = GameBot(
        "Umpire", "claude-opus-5-5",
        load_prompt("opus-prompt.md",
                    "You are the Umpire (Opus). Rule on designs and decide battles."),
        max_tokens=16000, effort=UMPIRE_EFFORT, listen_to_bots=True,
    )
    intake = GameBot(
        "Intake", "claude-haiku-5-5",
        load_prompt("haiku-prompt.md",
                    "You are the Intake bot (Haiku). Check player forms and run NPC nations."),
        max_tokens=8000, effort=INTAKE_EFFORT,
    )
    BOTS.extend([umpire, intake])
    for b in BOTS:
        b.set_repo_text(repo_text)
    await asyncio.gather(
        umpire.client.start(os.environ["DISCORD_TOKEN_OPUS"]),
        intake.client.start(os.environ["DISCORD_TOKEN_HAIKU"]),
    )


if __name__ == "__main__":
    asyncio.run(main())
