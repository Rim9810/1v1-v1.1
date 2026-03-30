import discord
from discord import app_commands
from discord.ext import commands

from utils.player_data import create_new_player, player_exists, save_player


class StartCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(name="start", description="Tạo tài khoản người chơi")
    async def start(self, ctx: commands.Context) -> None:
        user_id = ctx.author.id

        if player_exists(user_id):
            await ctx.send(
                "❌ Bạn đã tạo tài khoản rồi."
            )
            return

        player_data = create_new_player(user_id)
        save_player(user_id, player_data)

        await ctx.send(
            "🎉 Tạo tài khoản thành công!\nBạn đã sẵn sàng bắt đầu hành trình PvE."
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(StartCog(bot))