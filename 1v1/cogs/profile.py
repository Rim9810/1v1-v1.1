from __future__ import annotations

from typing import Any

import discord
from discord.ext import commands

from systems.stat_system import calculate_player_stats
from utils.player_data import load_player


SLOT_ORDER = ("weapon", "armor", "gloves", "pants", "ring", "necklace")


def format_skill_list(skills: list[Any]) -> str:
    if not skills:
        return "None"

    formatted: list[str] = []
    for skill in skills:
        if isinstance(skill, dict):
            name = skill.get("name", "Unknown Skill")
            rarity = skill.get("rarity", "Unknown")
            formatted.append(f"- {name} [{rarity}]")
        else:
            formatted.append(f"- {skill}")

    return "\n".join(formatted)


def format_percent(value: Any) -> str:
    if isinstance(value, (int, float)):
        return f"{float(value) * 100:.1f}%"
    return "0.0%"


def collect_equipment_bonus(player: dict[str, Any]) -> dict[str, float]:
    equipment = player.get("equipment", {})
    result = {
        "hp_flat": 0.0,
        "atk_flat": 0.0,
        "def_flat": 0.0,
        "spd_flat": 0.0,
        "mp_flat": 0.0,
        "hp_percent": 0.0,
        "atk_percent": 0.0,
        "def_percent": 0.0,
        "crit_rate": 0.0,
        "crit_damage": 0.0,
        "armor_pen": 0.0,
        "lifesteal": 0.0,
    }

    def add_stat(stat_type: str, value: Any) -> None:
        if not isinstance(value, (int, float)):
            return

        if stat_type == "hp":
            result["hp_flat"] += float(value)
        elif stat_type == "atk":
            result["atk_flat"] += float(value)
        elif stat_type == "def":
            result["def_flat"] += float(value)
        elif stat_type == "spd":
            result["spd_flat"] += float(value)
        elif stat_type == "mp":
            result["mp_flat"] += float(value)
        elif stat_type == "hp_percent":
            result["hp_percent"] += float(value)
        elif stat_type == "atk_percent":
            result["atk_percent"] += float(value)
        elif stat_type == "def_percent":
            result["def_percent"] += float(value)
        elif stat_type == "crit_rate":
            result["crit_rate"] += float(value)
        elif stat_type == "crit_damage":
            result["crit_damage"] += float(value)
        elif stat_type == "armor_pen":
            result["armor_pen"] += float(value)
        elif stat_type == "lifesteal":
            result["lifesteal"] += float(value)

    for slot in SLOT_ORDER:
        item = equipment.get(slot)
        if not isinstance(item, dict):
            continue

        main_stat = item.get("main_stat")
        if isinstance(main_stat, dict):
            add_stat(str(main_stat.get("type", "")).strip(), main_stat.get("value", 0))

        substats = item.get("substats", [])
        if isinstance(substats, list):
            for sub in substats:
                if not isinstance(sub, dict):
                    continue
                add_stat(str(sub.get("type", "")).strip(), sub.get("value", 0))

    return result


def build_stat_line(
    label: str,
    final_value: Any,
    *,
    flat_bonus: float = 0.0,
    percent_bonus: float = 0.0,
    is_percent_stat: bool = False,
) -> str:
    parts: list[str] = []

    if is_percent_stat:
        if isinstance(final_value, (int, float)):
            parts.append(f"{label}: {float(final_value) * 100:.1f}%")
        else:
            parts.append(f"{label}: 0.0%")

        if percent_bonus:
            parts.append(f"(+{percent_bonus * 100:.1f}%)")
        return " ".join(parts)

    if isinstance(final_value, (int, float)):
        parts.append(f"{label}: {int(round(float(final_value)))}")
    else:
        parts.append(f"{label}: 0")

    if flat_bonus:
        parts.append(f"(+{int(round(flat_bonus))})")

    if percent_bonus:
        parts.append(f"(+{percent_bonus * 100:.1f}%)")

    return " ".join(parts)


class ProfileCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(name="profile", description="Xem hồ sơ nhân vật của bạn")
    async def profile(self, ctx: commands.Context) -> None:
        player = load_player(ctx.author.id)
        if player is None:
            await ctx.send("❌ Bạn chưa có tài khoản. Hãy dùng `1ng start` trước.")
            return

        current_stats = calculate_player_stats(player)
        gear_bonus = collect_equipment_bonus(player)
        skill_stones = player.get("skill_stones", {})
        dungeon_progress = player.get("dungeon_progress", {})

        stat_lines = [
            build_stat_line(
                "HP",
                current_stats.get("max_hp", 0),
                flat_bonus=gear_bonus["hp_flat"],
                percent_bonus=gear_bonus["hp_percent"],
            ),
            build_stat_line(
                "ATK",
                current_stats.get("atk", 0),
                flat_bonus=gear_bonus["atk_flat"],
                percent_bonus=gear_bonus["atk_percent"],
            ),
            build_stat_line(
                "DEF",
                current_stats.get("def", 0),
                flat_bonus=gear_bonus["def_flat"],
                percent_bonus=gear_bonus["def_percent"],
            ),
            build_stat_line(
                "SPD",
                current_stats.get("spd", 0),
                flat_bonus=gear_bonus["spd_flat"],
            ),
            build_stat_line(
                "MP",
                current_stats.get("max_mp", 0),
                flat_bonus=gear_bonus["mp_flat"],
            ),
            build_stat_line(
                "Crit Rate",
                current_stats.get("crit_rate", 0.0),
                percent_bonus=gear_bonus["crit_rate"],
                is_percent_stat=True,
            ),
            build_stat_line(
                "Crit Damage",
                current_stats.get("crit_damage", 0.0),
                percent_bonus=gear_bonus["crit_damage"],
                is_percent_stat=True,
            ),
            build_stat_line(
                "Armor Pen",
                current_stats.get("armor_pen", 0.0),
                percent_bonus=gear_bonus["armor_pen"],
                is_percent_stat=True,
            ),
            build_stat_line(
                "Lifesteal",
                current_stats.get("lifesteal", 0.0),
                percent_bonus=gear_bonus["lifesteal"],
                is_percent_stat=True,
            ),
        ]

        embed = discord.Embed(
            title=f"👤 Profile - {ctx.author.display_name}",
            description="Thông tin nhân vật hiện tại",
        )

        embed.add_field(
            name="📈 Progress",
            value=(
                f"Level: {player.get('level', 1)}\n"
                f"EXP: {player.get('exp', 0)}\n"
                f"Gold: {player.get('gold', 0)}\n"
                f"Highest Unlocked: {dungeon_progress.get('highest_unlocked', 'D1')}"
            ),
            inline=False,
        )

        embed.add_field(
            name="📊 Stats",
            value="\n".join(stat_lines),
            inline=False,
        )

        embed.add_field(
            name="🧠 Equipped Skills",
            value=format_skill_list(player.get("equipped_skills", [])),
            inline=True,
        )

        embed.add_field(
            name="📚 Owned Skills",
            value=format_skill_list(player.get("owned_skills", [])),
            inline=True,
        )

        embed.add_field(
            name="💎 Skill Stones",
            value=(
                f"Rare: {skill_stones.get('rare', 0)}\n"
                f"Epic: {skill_stones.get('epic', 0)}\n"
                f"Legend: {skill_stones.get('legend', 0)}"
            ),
            inline=True,
        )

        embed.set_footer(text=f"User ID: {player.get('user_id', ctx.author.id)}")

        await ctx.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ProfileCog(bot))