from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import discord
from discord.ext import commands


BASE_DIR = Path(__file__).resolve().parent
COGS_DIR = BASE_DIR / "cogs"
TOKEN_FILE = BASE_DIR / "token.txt"


logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("bot")


class PvEBot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True

        super().__init__(
            command_prefix=commands.when_mentioned_or("1ng ", "b "),
            intents=intents,
            help_command=None, 
        )

    async def setup_hook(self) -> None:
        await self.load_all_cogs()
        self.add_command(reload_cogs)

        try:
            synced = await self.tree.sync()
            logger.info("Synced %s application command(s).", len(synced))
        except Exception:
            logger.exception("Failed to sync application commands.")

    async def load_all_cogs(self) -> None:
        if not COGS_DIR.exists():
            logger.warning("Cogs directory not found: %s", COGS_DIR)
            return

        for file in sorted(COGS_DIR.glob("*.py")):
            if file.name.startswith("_"):
                continue

            extension = f"cogs.{file.stem}"
            try:
                await self.load_extension(extension)
                logger.info("Loaded cog: %s", extension)
            except Exception:
                logger.exception("Failed to load cog: %s", extension)

    async def on_ready(self) -> None:
        if self.user is None:
            return

        logger.info("Logged in as %s (ID: %s)", self.user, self.user.id)
        logger.info("Bot is ready.")


@commands.hybrid_command(name="reload", description="Reload tất cả cogs")
@commands.has_permissions(administrator=True)
async def reload_cogs(ctx: commands.Context) -> None:
    bot = ctx.bot
    if not isinstance(bot, PvEBot):
        return

    reloaded = []
    failures = []

    for file in sorted(COGS_DIR.glob("*.py")):
        if file.name.startswith("_"):
            continue

        extension = f"cogs.{file.stem}"
        try:
            if extension in bot.extensions:
                await bot.reload_extension(extension)
            else:
                await bot.load_extension(extension)
            reloaded.append(extension)
        except Exception as exc:
            failures.append(f"{extension}: {exc}")

    message = f"✅ Reloaded {len(reloaded)} cogs."
    if failures:
        message += "\n⚠️ Failed to reload:\n" + "\n".join(failures)

    await ctx.send(message)


def load_token() -> str:
    if not TOKEN_FILE.exists():
        raise FileNotFoundError(
            f"Không tìm thấy file token: {TOKEN_FILE}\n"
            "Hãy tạo file token.txt và đặt bot token vào đó."
        )

    token = TOKEN_FILE.read_text(encoding="utf-8").strip()
    if not token:
        raise ValueError("File token.txt đang trống.")

    return token


async def main() -> None:
    token = load_token()

    bot = PvEBot()
    async with bot:
        await bot.start(token)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped manually.")