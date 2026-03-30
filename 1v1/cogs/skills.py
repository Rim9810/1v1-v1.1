from __future__ import annotations

from typing import Any

import discord
from discord import app_commands
from discord.ext import commands

from data.skills_data import (
    calculate_total_int,
    get_skill,
    get_skill_int_cost,
    skill_exists,
)
from utils.player_data import load_player, save_player


MAX_EQUIPPED_SKILLS = 3
MAX_TOTAL_INT = 8


def format_owned_skills(skills: list[Any]) -> str:
    if not skills:
        return "None"

    lines: list[str] = []
    for skill_name in skills:
        skill = get_skill(str(skill_name))
        if skill is None:
            lines.append(f"- {skill_name} [Unknown]")
            continue

        lines.append(
            f"- {skill['name']} [{skill['rarity'].capitalize()}] "
            f"(INT {skill['int_cost']}, MP {skill['mp_cost']}, CD {skill['cooldown']})"
        )

    return "\n".join(lines)


def format_equipped_skills(skills: list[Any]) -> str:
    if not skills:
        return "None"

    lines: list[str] = []
    for index, skill_name in enumerate(skills, start=1):
        skill = get_skill(str(skill_name))
        if skill is None:
            lines.append(f"{index}. {skill_name} [Unknown]")
            continue

        lines.append(
            f"{index}. {skill['name']} [{skill['rarity'].capitalize()}] "
            f"(INT {skill['int_cost']}, MP {skill['mp_cost']}, CD {skill['cooldown']})"
        )

    return "\n".join(lines)


def build_skills_embed(display_name: str, owned_skills: list[Any], equipped_skills: list[Any]) -> discord.Embed:
    total_int = calculate_total_int([str(skill) for skill in equipped_skills])

    embed = discord.Embed(
        title=f"🧠 Skills - {display_name}",
        description="Danh sách skill hiện tại của bạn",
    )

    embed.add_field(
        name="⚔️ Equipped Skills",
        value=format_equipped_skills(equipped_skills),
        inline=False,
    )

    embed.add_field(
        name="📚 Owned Skills",
        value=format_owned_skills(owned_skills),
        inline=False,
    )

    embed.add_field(
        name="📊 Loadout Info",
        value=(
            f"Equipped: {len(equipped_skills)}/{MAX_EQUIPPED_SKILLS}\n"
            f"INT: {total_int}/{MAX_TOTAL_INT}"
        ),
        inline=False,
    )

    return embed


class SkillsCog(commands.Cog):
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

    async def handle_skills(self, source: discord.Interaction | commands.Context, user_id: int, display_name: str) -> None:
        player = load_player(user_id)
        if player is None:
            await self.send_text_response(
                source,
                "❌ Bạn chưa có tài khoản. Hãy dùng `/start` hoặc `1ng start` trước.",
                ephemeral=True,
            )
            return

        owned_skills = player.get("owned_skills", [])
        equipped_skills = player.get("equipped_skills", [])

        embed = build_skills_embed(display_name, owned_skills, equipped_skills)
        await self.send_embed_response(source, embed)

    async def handle_equip_skill(
        self,
        source: discord.Interaction | commands.Context,
        user_id: int,
        skill_name: str,
    ) -> None:
        skill_name = skill_name.strip()

        player = load_player(user_id)
        if player is None:
            await self.send_text_response(
                source,
                "❌ Bạn chưa có tài khoản. Hãy dùng `/start` hoặc `1ng start` trước.",
                ephemeral=True,
            )
            return

        owned_skills = [str(skill) for skill in player.get("owned_skills", [])]
        equipped_skills = [str(skill) for skill in player.get("equipped_skills", [])]

        if not skill_exists(skill_name):
            await self.send_text_response(
                source,
                f"❌ Skill `{skill_name}` không tồn tại.",
                ephemeral=True,
            )
            return

        if skill_name not in owned_skills:
            await self.send_text_response(
                source,
                f"❌ Bạn chưa sở hữu skill `{skill_name}`.",
                ephemeral=True,
            )
            return

        if skill_name in equipped_skills:
            await self.send_text_response(
                source,
                f"❌ Skill `{skill_name}` đã được trang bị rồi.",
                ephemeral=True,
            )
            return

        if len(equipped_skills) >= MAX_EQUIPPED_SKILLS:
            await self.send_text_response(
                source,
                f"❌ Bạn chỉ có thể trang bị tối đa {MAX_EQUIPPED_SKILLS} skill.",
                ephemeral=True,
            )
            return

        new_total_int = calculate_total_int(equipped_skills) + get_skill_int_cost(skill_name)
        if new_total_int > MAX_TOTAL_INT:
            await self.send_text_response(
                source,
                f"❌ Không đủ INT. Sau khi trang bị, INT sẽ là {new_total_int}/{MAX_TOTAL_INT}.",
                ephemeral=True,
            )
            return

        equipped_skills.append(skill_name)
        player["equipped_skills"] = equipped_skills
        save_player(user_id, player)

        await self.send_text_response(
            source,
            f"✅ Đã trang bị skill `{skill_name}`.\nINT hiện tại: {new_total_int}/{MAX_TOTAL_INT}"
        )

    async def handle_unequip_skill(
        self,
        source: discord.Interaction | commands.Context,
        user_id: int,
        skill_name: str,
    ) -> None:
        skill_name = skill_name.strip()

        player = load_player(user_id)
        if player is None:
            await self.send_text_response(
                source,
                "❌ Bạn chưa có tài khoản. Hãy dùng `/start` hoặc `1ng start` trước.",
                ephemeral=True,
            )
            return

        equipped_skills = [str(skill) for skill in player.get("equipped_skills", [])]

        if skill_name not in equipped_skills:
            await self.send_text_response(
                source,
                f"❌ Skill `{skill_name}` không nằm trong loadout.",
                ephemeral=True,
            )
            return

        equipped_skills.remove(skill_name)
        player["equipped_skills"] = equipped_skills
        save_player(user_id, player)

        new_total_int = calculate_total_int(equipped_skills)

        await self.send_text_response(
            source,
            f"✅ Đã gỡ skill `{skill_name}` khỏi loadout.\nINT hiện tại: {new_total_int}/{MAX_TOTAL_INT}"
        )

    @app_commands.command(name="skills", description="Xem skill đang sở hữu và đang trang bị")
    async def skills_slash(self, interaction: discord.Interaction) -> None:
        await self.handle_skills(interaction, interaction.user.id, interaction.user.display_name)

    @commands.command(name="skills")
    async def skills_prefix(self, ctx: commands.Context) -> None:
        await self.handle_skills(ctx, ctx.author.id, ctx.author.display_name)

    @app_commands.command(name="equip_skill", description="Trang bị một skill vào loadout")
    @app_commands.describe(skill_name="Tên skill muốn trang bị")
    async def equip_skill_slash(self, interaction: discord.Interaction, skill_name: str) -> None:
        await self.handle_equip_skill(interaction, interaction.user.id, skill_name)

    @commands.command(name="equip_skill")
    async def equip_skill_prefix(self, ctx: commands.Context, *, skill_name: str) -> None:
        await self.handle_equip_skill(ctx, ctx.author.id, skill_name)

    @app_commands.command(name="unequip_skill", description="Gỡ một skill khỏi loadout")
    @app_commands.describe(skill_name="Tên skill muốn gỡ")
    async def unequip_skill_slash(self, interaction: discord.Interaction, skill_name: str) -> None:
        await self.handle_unequip_skill(interaction, interaction.user.id, skill_name)

    @commands.command(name="unequip_skill")
    async def unequip_skill_prefix(self, ctx: commands.Context, *, skill_name: str) -> None:
        await self.handle_unequip_skill(ctx, ctx.author.id, skill_name)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(SkillsCog(bot))