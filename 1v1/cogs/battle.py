from __future__ import annotations

import time

import discord
from discord import app_commands
from discord.ext import commands

from data.monsters import build_monster_data, is_valid_dungeon
from systems.battle_engine import simulate_battle
from systems.item_generator import format_item_detail, format_item_short
from systems.reward_system import generate_battle_reward
from utils.player_data import load_player, save_player


VALID_DUNGEONS = ("D1", "D2", "D3", "D4", "D5")
VALID_EQUIP_SLOTS = {"weapon", "armor", "gloves", "pants", "ring", "necklace"}

DUNGEON_ORDER = {
    "D1": 1,
    "D2": 2,
    "D3": 3,
    "D4": 4,
    "D5": 5,
}

BATTLE_COOLDOWN_SECONDS = 15
ITEM_CHOICE_TIMEOUT = 30

battle_cooldowns: dict[int, float] = {}


def normalize_dungeon(dungeon: str) -> str:
    return dungeon.strip().upper()


def get_exp_needed(level: int) -> int:
    return 100 + (max(1, level) - 1) * 50


def get_next_dungeon(dungeon: str) -> str | None:
    dungeon = normalize_dungeon(dungeon)
    mapping = {
        "D1": "D2",
        "D2": "D3",
        "D3": "D4",
        "D4": "D5",
        "D5": None,
    }
    return mapping.get(dungeon)


def apply_exp_and_level_up(player: dict, gained_exp: int) -> tuple[int, int]:
    old_level = int(player.get("level", 1))
    current_level = old_level
    current_exp = int(player.get("exp", 0)) + max(0, gained_exp)

    base_stats = player.setdefault(
        "base_stats",
        {
            "hp": 500,
            "atk": 100,
            "def": 50,
            "spd": 100,
            "mp": 100,
        },
    )

    while current_exp >= get_exp_needed(current_level):
        current_exp -= get_exp_needed(current_level)
        current_level += 1

        # Tăng chỉ số mỗi lần lên level
        base_stats["hp"] = int(base_stats.get("hp", 0)) + 20
        base_stats["atk"] = int(base_stats.get("atk", 0)) + 10
        base_stats["def"] = int(base_stats.get("def", 0)) + 2

    player["level"] = current_level
    player["exp"] = current_exp
    return old_level, current_level


def update_dungeon_progress(player: dict, cleared_dungeon: str, won: bool) -> None:
    if not won:
        return

    cleared_dungeon = normalize_dungeon(cleared_dungeon)
    progress = player.setdefault("dungeon_progress", {"highest_unlocked": "D1"})
    current_highest = normalize_dungeon(str(progress.get("highest_unlocked", "D1")))

    next_dungeon = get_next_dungeon(cleared_dungeon)
    candidate = next_dungeon if next_dungeon is not None else cleared_dungeon

    if DUNGEON_ORDER.get(candidate, 0) > DUNGEON_ORDER.get(current_highest, 0):
        progress["highest_unlocked"] = candidate


def can_enter_dungeon(player: dict, dungeon: str) -> bool:
    progress = player.get("dungeon_progress", {})
    highest_unlocked = normalize_dungeon(str(progress.get("highest_unlocked", "D1")))
    return DUNGEON_ORDER.get(dungeon, 0) <= DUNGEON_ORDER.get(highest_unlocked, 0)


def build_progress_text(player: dict, current_dungeon: str, won: bool) -> str:
    current_dungeon = normalize_dungeon(current_dungeon)
    highest_unlocked = normalize_dungeon(
        str(player.get("dungeon_progress", {}).get("highest_unlocked", "D1"))
    )

    next_dungeon = get_next_dungeon(current_dungeon)

    if won and next_dungeon is not None and highest_unlocked == next_dungeon:
        return f"🔓 Bạn đã mở khóa **{next_dungeon}**."

    if next_dungeon is None:
        return "🏁 Bạn đã mở toàn bộ dungeon hiện tại."

    return f"➡️ Để mở **{next_dungeon}**, hãy thắng **{current_dungeon}**."


def build_battle_embed(
    *,
    player_name: str,
    dungeon: str,
    monster_name: str,
    result: dict,
    reward: dict,
    level_before: int,
    level_after: int,
    progress_text: str,
) -> discord.Embed:
    player_final = result.get("player_final", {})
    monster_final = result.get("monster_final", {})
    player_won = bool(result.get("player_won", False))
    winner_text = "✅ Victory" if player_won else "❌ Defeat"

    stone_text = "Không có"
    if isinstance(reward.get("stone"), dict):
        stone_text = str(reward["stone"].get("rarity", "unknown")).capitalize()

    item_text = "Không có"
    if isinstance(reward.get("item"), dict):
        item_text = format_item_short(reward["item"])

    embed = discord.Embed(
        title=f"⚔️ Battle - {player_name}",
        description=(
            f"{winner_text}\n"
            f"Dungeon: **{dungeon}**\n"
            f"Enemy: **{monster_name}**"
        ),
    )

    embed.add_field(
        name="📊 Result",
        value=(
            f"Rounds: {result.get('rounds', 0)}\n"
            f"Player HP: {player_final.get('hp', 0)}/{player_final.get('max_hp', 0)}\n"
            f"Player MP: {player_final.get('mp', 0)}/{player_final.get('max_mp', 0)}\n"
            f"Monster HP: {monster_final.get('hp', 0)}/{monster_final.get('max_hp', 0)}"
        ),
        inline=False,
    )

    reward_text = (
        f"EXP: +{reward.get('exp', 0)}\n"
        f"Gold: +{reward.get('gold', 0)}\n"
        f"Stone: {stone_text}\n"
        f"Item: {item_text}"
    )

    if level_after > level_before:
        reward_text += f"\nLevel Up: {level_before} → {level_after}"

    embed.add_field(
        name="🎁 Reward",
        value=reward_text,
        inline=False,
    )

    embed.add_field(
        name="🏰 Dungeon Progress",
        value=progress_text,
        inline=False,
    )

    return embed


def format_item_comparison_visual(old_item: dict | None, new_item: dict) -> str:
    from systems.item_generator import (
        format_stat_value,
        get_main_stat,
        get_substat_map,
        stat_type_label,
    )

    lines: list[str] = []

    new_main = get_main_stat(new_item)
    old_main = get_main_stat(old_item)

    if new_main:
        new_type = str(new_main.get("type", ""))
        new_val = new_main.get("value", 0)

        if not old_main or old_main.get("type") != new_type:
            lines.append(
                f"**[NEW]** {stat_type_label(new_type)}: "
                f"{format_stat_value(new_type, new_val)}"
            )
        else:
            old_val = old_main.get("value", 0)
            delta = new_val - old_val

            if delta > 0:
                icon = "📈"
            elif delta < 0:
                icon = "📉"
            else:
                icon = "➖"

            lines.append(
                f"{icon} {stat_type_label(new_type)}: "
                f"{format_stat_value(new_type, old_val)} → "
                f"{format_stat_value(new_type, new_val)}"
            )

    old_map = get_substat_map(old_item)
    new_map = get_substat_map(new_item)

    for stat in sorted(set(old_map) | set(new_map)):
        old_val = old_map.get(stat, 0)
        new_val = new_map.get(stat, 0)

        if stat not in old_map:
            lines.append(
                f"**[NEW]** {stat_type_label(stat)}: {format_stat_value(stat, new_val)}"
            )
            continue

        delta = new_val - old_val

        if delta > 0:
            icon = "📈"
        elif delta < 0:
            icon = "📉"
        else:
            icon = "➖"

        lines.append(
            f"{icon} {stat_type_label(stat)}: "
            f"{format_stat_value(stat, old_val)} → {format_stat_value(stat, new_val)}"
        )

    return "\n".join(lines) if lines else "Không có thay đổi"


class ItemDecisionView(discord.ui.View):
    def __init__(
        self,
        *,
        user_id: int,
        ephemeral_message: bool,
        timeout: float = ITEM_CHOICE_TIMEOUT,
    ) -> None:
        super().__init__(timeout=timeout)
        self.user_id = user_id
        self.ephemeral_message = ephemeral_message
        self.message: discord.Message | None = None
        self.resolved = False

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "❌ Đây không phải item của bạn.",
                ephemeral=True,
            )
            return False
        return True

    async def cleanup_message(self, *, text: str | None = None) -> None:
        if self.message is None:
            return

        try:
            if self.ephemeral_message:
                await self.message.edit(
                    content=text,
                    embed=None,
                    view=None,
                )
            else:
                await self.message.delete()
        except discord.HTTPException:
            pass

    async def on_timeout(self) -> None:
        if self.resolved:
            return

        player = load_player(self.user_id)
        if player is not None and isinstance(player.get("pending_item"), dict):
            player["pending_item"] = None
            save_player(self.user_id, player)

        self.resolved = True
        await self.cleanup_message(text="⏱️ Hết thời gian chọn item.")
        self.stop()

    @discord.ui.button(label="Replace", style=discord.ButtonStyle.green)
    async def replace_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:
        if self.resolved:
            await interaction.response.send_message(
                "❌ Item này đã được xử lý.",
                ephemeral=True,
            )
            return

        player = load_player(self.user_id)
        if player is None:
            await interaction.response.send_message(
                "❌ Không tìm thấy dữ liệu người chơi.",
                ephemeral=True,
            )
            return

        pending_item = player.get("pending_item")
        if not isinstance(pending_item, dict):
            await interaction.response.send_message(
                "❌ Item đã hết hạn hoặc không còn tồn tại.",
                ephemeral=True,
            )
            return

        slot = str(pending_item.get("slot", "")).lower().strip()
        if slot not in VALID_EQUIP_SLOTS:
            await interaction.response.send_message(
                f"❌ Slot item không hợp lệ: `{slot}`",
                ephemeral=True,
            )
            return

        equipment = player.setdefault("equipment", {})
        old_item = equipment.get(slot)
        equipment[slot] = pending_item
        player["pending_item"] = None
        save_player(self.user_id, player)

        old_text = (
            format_item_short(old_item)
            if isinstance(old_item, dict)
            else "Không có item cũ"
        )
        new_text = format_item_short(pending_item)

        self.resolved = True
        await interaction.response.defer(ephemeral=True)
        await self.cleanup_message(text="✅ Đã thay trang bị.")
        await interaction.followup.send(
            (
                f"✅ Đã thay trang bị ở slot **{slot}**.\n"
                f"Old: {old_text}\n"
                f"New: {new_text}"
            ),
            ephemeral=True,
        )
        self.stop()

    @discord.ui.button(label="Keep", style=discord.ButtonStyle.red)
    async def keep_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:
        if self.resolved:
            await interaction.response.send_message(
                "❌ Item này đã được xử lý.",
                ephemeral=True,
            )
            return

        player = load_player(self.user_id)
        if player is None:
            await interaction.response.send_message(
                "❌ Không tìm thấy dữ liệu người chơi.",
                ephemeral=True,
            )
            return

        pending_item = player.get("pending_item")
        if not isinstance(pending_item, dict):
            await interaction.response.send_message(
                "❌ Item đã hết hạn hoặc không còn tồn tại.",
                ephemeral=True,
            )
            return

        item_text = format_item_short(pending_item)
        player["pending_item"] = None
        save_player(self.user_id, player)

        self.resolved = True
        await interaction.response.defer(ephemeral=True)
        await self.cleanup_message(text="🗑️ Đã bỏ item mới.")
        await interaction.followup.send(
            f"🗑️ Bạn đã giữ trang bị cũ và bỏ item mới: {item_text}",
            ephemeral=True,
        )
        self.stop()


class BattleCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def send_text_response(
        self,
        source: discord.Interaction | commands.Context,
        message: str,
        *,
        ephemeral: bool = False,
        view: discord.ui.View | None = None,
    ) -> discord.Message | None:
        if isinstance(source, discord.Interaction):
            if source.response.is_done():
                return await source.followup.send(
                    message,
                    ephemeral=ephemeral,
                    view=view,
                )
            await source.response.send_message(
                message,
                ephemeral=ephemeral,
                view=view,
            )
            return await source.original_response()

        return await source.send(message, view=view)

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

    def check_battle_cooldown(self, user_id: int) -> int:
        now = time.time()
        ready_at = battle_cooldowns.get(user_id, 0.0)

        if now < ready_at:
            return int(ready_at - now + 0.999)

        battle_cooldowns[user_id] = now + BATTLE_COOLDOWN_SECONDS
        return 0

    async def handle_battle(
        self,
        source: discord.Interaction | commands.Context,
        user_id: int,
        display_name: str,
        dungeon: str,
    ) -> None:
        remaining_cd = self.check_battle_cooldown(user_id)
        if remaining_cd > 0:
            await self.send_text_response(
                source,
                f"⏳ Bạn cần chờ **{remaining_cd}s** trước khi dùng lại lệnh battle.",
                ephemeral=True,
            )
            return

        dungeon = normalize_dungeon(dungeon)

        if not is_valid_dungeon(dungeon):
            await self.send_text_response(
                source,
                f"❌ Dungeon không hợp lệ. Hãy dùng: {', '.join(VALID_DUNGEONS)}",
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

        pending_item = player.get("pending_item")
        if isinstance(pending_item, dict):
            await self.send_text_response(
                source,
                (
                    "❌ Bạn đang có item chưa chọn Replace/Keep.\n"
                    "Hãy xử lý item hiện tại trước rồi mới battle tiếp."
                ),
                ephemeral=True,
            )
            return

        if not can_enter_dungeon(player, dungeon):
            highest = player.get("dungeon_progress", {}).get("highest_unlocked", "D1")
            await self.send_text_response(
                source,
                f"❌ Bạn chưa mở khóa {dungeon}. Dungeon cao nhất hiện tại: {highest}",
                ephemeral=True,
            )
            return

        player.setdefault("name", display_name)
        player.setdefault("pending_item", None)

        monster = build_monster_data(dungeon)
        result = simulate_battle(player, monster)
        reward = generate_battle_reward(dungeon, bool(result.get("player_won", False)))

        level_before = int(player.get("level", 1))
        player["gold"] = int(player.get("gold", 0)) + int(reward.get("gold", 0))
        _, level_after = apply_exp_and_level_up(player, int(reward.get("exp", 0)))

        stone = reward.get("stone")
        if isinstance(stone, dict):
            rarity = str(stone.get("rarity", "")).lower()
            skill_stones = player.setdefault(
                "skill_stones",
                {"rare": 0, "epic": 0, "legend": 0},
            )
            if rarity in skill_stones:
                skill_stones[rarity] = int(skill_stones.get(rarity, 0)) + 1

        dropped_item = reward.get("item")
        if isinstance(dropped_item, dict):
            player["pending_item"] = dropped_item

        update_dungeon_progress(player, dungeon, bool(result.get("player_won", False)))
        progress_text = build_progress_text(
            player,
            dungeon,
            bool(result.get("player_won", False)),
        )
        save_player(user_id, player)

        battle_embed = build_battle_embed(
            player_name=display_name,
            dungeon=dungeon,
            monster_name=str(monster.get("name", "Monster")),
            result=result,
            reward=reward,
            level_before=level_before,
            level_after=level_after,
            progress_text=progress_text,
        )
        await self.send_embed_response(source, battle_embed)

        if not isinstance(dropped_item, dict):
            return

        current_item = player.get("equipment", {}).get(
            str(dropped_item.get("slot", "")).lower()
        )
        comparison_text = format_item_comparison_visual(current_item, dropped_item)

        item_embed = discord.Embed(
            title="🎁 Item Drop!",
            description=f"Bạn nhận được **{dropped_item.get('name', 'Unknown')}**",
        )
        item_embed.add_field(
            name="📦 Item Detail",
            value=f"```yaml\n{format_item_detail(dropped_item)}\n```",
            inline=False,
        )
        item_embed.add_field(
            name="📊 So sánh",
            value=comparison_text,
            inline=False,
        )
        item_embed.set_footer(text=f"Chọn trong {ITEM_CHOICE_TIMEOUT}s")

        ephemeral_drop = isinstance(source, discord.Interaction)
        view = ItemDecisionView(
            user_id=user_id,
            ephemeral_message=ephemeral_drop,
            timeout=ITEM_CHOICE_TIMEOUT,
        )

        msg = await self.send_text_response(
            source,
            "🎁 Bạn có item mới.",
            view=view,
            ephemeral=ephemeral_drop,
        )

        if msg is not None:
            try:
                await msg.edit(content=None, embed=item_embed, view=view)
            except discord.HTTPException:
                pass
            view.message = msg

    @app_commands.command(name="battle", description="Chiến đấu với quái trong dungeon")
    @app_commands.describe(dungeon="Dungeon muốn vào: D1 / D2 / D3 / D4 / D5")
    async def battle_slash(self, interaction: discord.Interaction, dungeon: str) -> None:
        await self.handle_battle(
            interaction,
            interaction.user.id,
            interaction.user.display_name,
            dungeon,
        )

    @commands.command(name="battle")
    async def battle_prefix(self, ctx: commands.Context, dungeon: str) -> None:
        await self.handle_battle(
            ctx,
            ctx.author.id,
            ctx.author.display_name,
            dungeon,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(BattleCog(bot))