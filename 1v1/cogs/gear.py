from __future__ import annotations

from typing import Any

import discord
from discord import app_commands
from discord.ext import commands

from systems.item_generator import format_item_detail, format_item_short
from utils.player_data import load_player


SLOT_ORDER = ("weapon", "armor", "gloves", "pants", "ring", "necklace")
SLOT_DISPLAY_NAMES = {
    "weapon": "Weapon",
    "armor": "Armor",
    "gloves": "Gloves",
    "pants": "Pants",
    "ring": "Ring",
    "necklace": "Necklace",
}


def build_item_page_embed(
    *,
    display_name: str,
    slot_key: str,
    item: dict[str, Any] | None,
    page_index: int,
    total_pages: int,
    is_pending: bool = False,
) -> discord.Embed:
    if is_pending:
        title = f"🎒 Gear - {display_name}"
        slot_title = "Pending Item"
    else:
        title = f"🛡️ Gear - {display_name}"
        slot_title = SLOT_DISPLAY_NAMES.get(slot_key, slot_key.capitalize())

    embed = discord.Embed(title=title)

    embed.add_field(name="Slot", value=slot_title, inline=False)

    if isinstance(item, dict):
        embed.add_field(
            name="Item",
            value=format_item_short(item),
            inline=False,
        )
        embed.add_field(
            name="Detail",
            value=f"```yaml\n{format_item_detail(item)}\n```",
            inline=False,
        )
    else:
        embed.add_field(
            name="Item",
            value="None",
            inline=False,
        )

    embed.set_footer(text=f"Trang {page_index + 1}/{total_pages}")
    return embed


class GearPaginatorView(discord.ui.View):
    def __init__(
        self,
        *,
        user_id: int,
        display_name: str,
        entries: list[dict[str, Any]],
        timeout: float = 120,
    ) -> None:
        super().__init__(timeout=timeout)
        self.user_id = user_id
        self.display_name = display_name
        self.entries = entries
        self.index = 0
        self.message: discord.Message | None = None
        self.update_buttons()

    def current_embed(self) -> discord.Embed:
        entry = self.entries[self.index]
        return build_item_page_embed(
            display_name=self.display_name,
            slot_key=entry["slot_key"],
            item=entry["item"],
            page_index=self.index,
            total_pages=len(self.entries),
            is_pending=entry.get("is_pending", False),
        )

    def update_buttons(self) -> None:
        has_multiple = len(self.entries) > 1
        self.prev_button.disabled = (not has_multiple) or self.index <= 0
        self.next_button.disabled = (not has_multiple) or self.index >= len(self.entries) - 1

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "❌ Đây không phải bảng gear của bạn.",
                ephemeral=True,
            )
            return False
        return True

    async def on_timeout(self) -> None:
        for child in self.children:
            child.disabled = True

        if self.message is not None:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                pass

    @discord.ui.button(label="◀️", style=discord.ButtonStyle.secondary)
    async def prev_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:
        if self.index > 0:
            self.index -= 1
        self.update_buttons()
        await interaction.response.edit_message(
            embed=self.current_embed(),
            view=self,
        )

    @discord.ui.button(label="▶️", style=discord.ButtonStyle.secondary)
    async def next_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:
        if self.index < len(self.entries) - 1:
            self.index += 1
        self.update_buttons()
        await interaction.response.edit_message(
            embed=self.current_embed(),
            view=self,
        )


class GearCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def send_text_response(
        self,
        source: discord.Interaction | commands.Context,
        message: str,
        *,
        ephemeral: bool = False,
    ) -> discord.Message | None:
        if isinstance(source, discord.Interaction):
            if source.response.is_done():
                return await source.followup.send(message, ephemeral=ephemeral)
            await source.response.send_message(message, ephemeral=ephemeral)
            return await source.original_response()

        return await source.send(message)

    async def send_embed_response(
        self,
        source: discord.Interaction | commands.Context,
        embed: discord.Embed,
        *,
        ephemeral: bool = False,
        view: discord.ui.View | None = None,
    ) -> discord.Message | None:
        if isinstance(source, discord.Interaction):
            if source.response.is_done():
                return await source.followup.send(embed=embed, ephemeral=ephemeral, view=view)
            await source.response.send_message(embed=embed, ephemeral=ephemeral, view=view)
            return await source.original_response()

        return await source.send(embed=embed, view=view)

    async def handle_gear(
        self,
        source: discord.Interaction | commands.Context,
        user_id: int,
        display_name: str,
    ) -> None:
        player = load_player(user_id)
        if player is None:
            await self.send_text_response(
                source,
                "❌ Bạn chưa có tài khoản. Hãy dùng `/start` hoặc `1ng start` trước.",
                ephemeral=True,
            )
            return

        equipment = player.get("equipment", {})
        if not isinstance(equipment, dict):
            equipment = {}

        pending_item = player.get("pending_item")

        entries: list[dict[str, Any]] = []
        for slot in SLOT_ORDER:
            entries.append(
                {
                    "slot_key": slot,
                    "item": equipment.get(slot),
                    "is_pending": False,
                }
            )

        if isinstance(pending_item, dict):
            entries.append(
                {
                    "slot_key": "pending",
                    "item": pending_item,
                    "is_pending": True,
                }
            )

        if not entries:
            await self.send_text_response(
                source,
                "❌ Không có dữ liệu gear.",
                ephemeral=True,
            )
            return

        view = GearPaginatorView(
            user_id=user_id,
            display_name=display_name,
            entries=entries,
        )
        embed = view.current_embed()

        message = await self.send_embed_response(
            source,
            embed,
            ephemeral=False,
            view=view,
        )
        view.message = message

    @app_commands.command(name="gear", description="Xem trang bị hiện tại")
    async def gear_slash(self, interaction: discord.Interaction) -> None:
        await self.handle_gear(
            interaction,
            interaction.user.id,
            interaction.user.display_name,
        )

    @commands.command(name="gear")
    async def gear_prefix(self, ctx: commands.Context) -> None:
        await self.handle_gear(
            ctx,
            ctx.author.id,
            ctx.author.display_name,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(GearCog(bot))