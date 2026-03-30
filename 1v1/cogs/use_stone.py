from __future__ import annotations

import random

import discord
from discord import app_commands
from discord.ext import commands

from data.skills_data import get_skills_by_rarity
from utils.player_data import load_player, save_player


DUPLICATE_GOLD_REWARD: dict[str, int] = {
    "rare": 50,
    "epic": 120,
    "legend": 300,
}


VALID_RARITIES = ("rare", "epic", "legend")


def normalize_rarity(rarity: str) -> str:
    return rarity.strip().lower()


def build_result_embed(
    display_name: str,
    rarity: str,
    result_skill_name: str | None,
    duplicate: bool,
    gold_reward: int,
    remaining_stones: int,
) -> discord.Embed:
    rarity_title = rarity.capitalize()

    if duplicate:
        embed = discord.Embed(
            title=f"💎 {rarity_title} Skill Stone",
            description=(
                f"Bạn mở ra skill **{result_skill_name}**, nhưng đây là skill bị trùng.\n"
                f"Bạn nhận được **{gold_reward} Gold** thay thế."
            ),
        )
    else:
        embed = discord.Embed(
            title=f"💎 {rarity_title} Skill Stone",
            description=f"Chúc mừng **{display_name}** đã nhận được skill **{result_skill_name}**!",
        )

    embed.add_field(name="Rarity", value=rarity_title, inline=True)
    embed.add_field(name="Remaining Stones", value=str(remaining_stones), inline=True)
    if duplicate:
        embed.add_field(name="Duplicate Convert", value=f"{gold_reward} Gold", inline=True)

    return embed


class UseStoneCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def send_text_response(
        self,
        source: discord.Interaction | commands.Context,
        message: str,
        *,
        ephemeral: bool = False,
    ) -> None:
        if isinstance(source, discord.Interaction):
            if source.response.is_done():
                await source.followup.send(message, ephemeral=ephemeral)
            else:
                await source.response.send_message(message, ephemeral=ephemeral)
        else:
            await source.send(message)

    async def send_embed_response(
        self,
        source: discord.Interaction | commands.Context,
        embed: discord.Embed,
        *,
        ephemeral: bool = False,
    ) -> None:
        if isinstance(source, discord.Interaction):
            if source.response.is_done():
                await source.followup.send(embed=embed, ephemeral=ephemeral)
            else:
                await source.response.send_message(embed=embed, ephemeral=ephemeral)
        else:
            await source.send(embed=embed)

    async def handle_use_stone(
        self,
        source: discord.Interaction | commands.Context,
        user_id: int,
        display_name: str,
        rarity: str,
    ) -> None:
        rarity = normalize_rarity(rarity)

        if rarity not in VALID_RARITIES:
            await self.send_text_response(
                source,
                "❌ Rarity không hợp lệ. Hãy dùng: `rare`, `epic`, hoặc `legend`.",
                ephemeral=True,
            )
            return

        player = load_player(user_id)
        if player is None:
            await self.send_text_response(
                source,
                "❌ Bạn chưa có tài khoản. Hãy dùng `/start` hoặc `1ng start` trước.",
                ephemeral=True,
            )
            return

        skill_stones = player.setdefault(
            "skill_stones",
            {
                "rare": 0,
                "epic": 0,
                "legend": 0,
            },
        )

        current_stones = int(skill_stones.get(rarity, 0))
        if current_stones <= 0:
            await self.send_text_response(
                source,
                f"❌ Bạn không có {rarity.capitalize()} Skill Stone.",
                ephemeral=True,
            )
            return

        rarity_pool = get_skills_by_rarity(rarity)
        if not rarity_pool:
            await self.send_text_response(
                source,
                f"❌ Không tìm thấy skill pool cho rarity `{rarity}`.",
                ephemeral=True,
            )
            return

        rolled_skill = random.choice(rarity_pool)
        rolled_skill_name = str(rolled_skill["name"])

        owned_skills = [str(skill) for skill in player.get("owned_skills", [])]

        skill_stones[rarity] = current_stones - 1

        duplicate = rolled_skill_name in owned_skills
        gold_reward = 0

        if duplicate:
            gold_reward = DUPLICATE_GOLD_REWARD[rarity]
            player["gold"] = int(player.get("gold", 0)) + gold_reward
        else:
            owned_skills.append(rolled_skill_name)
            player["owned_skills"] = owned_skills

        save_player(user_id, player)

        embed = build_result_embed(
            display_name=display_name,
            rarity=rarity,
            result_skill_name=rolled_skill_name,
            duplicate=duplicate,
            gold_reward=gold_reward,
            remaining_stones=skill_stones[rarity],
        )
        await self.send_embed_response(source, embed)

    @app_commands.command(name="use_stone", description="Dùng skill stone để nhận random skill cùng rarity")
    @app_commands.describe(rarity="Rarity của stone: rare / epic / legend")
    async def use_stone_slash(self, interaction: discord.Interaction, rarity: str) -> None:
        await self.handle_use_stone(
            interaction,
            interaction.user.id,
            interaction.user.display_name,
            rarity,
        )

    @commands.command(name="use_stone")
    async def use_stone_prefix(self, ctx: commands.Context, rarity: str) -> None:
        await self.handle_use_stone(
            ctx,
            ctx.author.id,
            ctx.author.display_name,
            rarity,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(UseStoneCog(bot))