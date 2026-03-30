from __future__ import annotations

from typing import Any


BASE_CRIT_RATE = 0.05
BASE_CRIT_DAMAGE = 1.50
BASE_ARMOR_PEN = 0.0
BASE_LIFESTEAL = 0.0


EQUIPMENT_SLOTS = (
    "weapon",
    "armor",
    "gloves",
    "pants",
    "ring",
    "necklace",
)


def build_default_combat_stats() -> dict[str, float]:
    return {
        "max_hp": 0.0,
        "atk": 0.0,
        "def": 0.0,
        "spd": 0.0,
        "max_mp": 0.0,
        "crit_rate": BASE_CRIT_RATE,
        "crit_damage": BASE_CRIT_DAMAGE,
        "armor_pen": BASE_ARMOR_PEN,
        "lifesteal": BASE_LIFESTEAL,
        "atk_percent": 0.0,
        "hp_percent": 0.0,
        "def_percent": 0.0,
    }


def safe_number(value: Any) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    return 0.0


def apply_stat_line(stats: dict[str, float], stat_name: str, value: Any) -> None:
    amount = safe_number(value)

    if stat_name == "hp":
        stats["max_hp"] += amount
    elif stat_name == "atk":
        stats["atk"] += amount
    elif stat_name == "def":
        stats["def"] += amount
    elif stat_name == "spd":
        stats["spd"] += amount
    elif stat_name == "mp":
        stats["max_mp"] += amount
    elif stat_name == "atk_percent":
        stats["atk_percent"] += amount
    elif stat_name == "hp_percent":
        stats["hp_percent"] += amount
    elif stat_name == "def_percent":
        stats["def_percent"] += amount
    elif stat_name == "crit_rate":
        stats["crit_rate"] += amount
    elif stat_name == "crit_damage":
        stats["crit_damage"] += amount
    elif stat_name == "armor_pen":
        stats["armor_pen"] += amount
    elif stat_name == "lifesteal":
        stats["lifesteal"] += amount


def apply_main_stat(stats: dict[str, float], main_stat: dict[str, Any] | None) -> None:
    if not isinstance(main_stat, dict):
        return

    stat_name = str(main_stat.get("type", "")).strip().lower()
    value = main_stat.get("value", 0)
    apply_stat_line(stats, stat_name, value)


def apply_substats(stats: dict[str, float], substats: list[dict[str, Any]] | None) -> None:
    if not isinstance(substats, list):
        return

    for substat in substats:
        if not isinstance(substat, dict):
            continue

        stat_name = str(substat.get("type", "")).strip().lower()
        value = substat.get("value", 0)
        apply_stat_line(stats, stat_name, value)


def apply_equipment_piece(stats: dict[str, float], item: dict[str, Any] | None) -> None:
    if not isinstance(item, dict):
        return

    apply_main_stat(stats, item.get("main_stat"))
    apply_substats(stats, item.get("substats"))


def apply_base_stats(stats: dict[str, float], base_stats: dict[str, Any] | None) -> None:
    if not isinstance(base_stats, dict):
        return

    apply_stat_line(stats, "hp", base_stats.get("hp", 0))
    apply_stat_line(stats, "atk", base_stats.get("atk", 0))
    apply_stat_line(stats, "def", base_stats.get("def", 0))
    apply_stat_line(stats, "spd", base_stats.get("spd", 0))
    apply_stat_line(stats, "mp", base_stats.get("mp", 0))


def finalize_stats(stats: dict[str, float]) -> dict[str, int | float]:
    base_hp = stats["max_hp"]
    base_atk = stats["atk"]
    base_def = stats["def"]

    final_hp = base_hp * (1 + stats["hp_percent"])
    final_atk = base_atk * (1 + stats["atk_percent"])
    final_def = base_def * (1 + stats["def_percent"])

    final_stats: dict[str, int | float] = {
        "max_hp": int(round(final_hp)),
        "atk": int(round(final_atk)),
        "def": int(round(final_def)),
        "spd": int(round(stats["spd"])),
        "max_mp": int(round(stats["max_mp"])),
        "crit_rate": max(0.0, stats["crit_rate"]),
        "crit_damage": max(1.0, stats["crit_damage"]),
        "armor_pen": min(max(0.0, stats["armor_pen"]), 1.0),
        "lifesteal": max(0.0, stats["lifesteal"]),
    }

    final_stats["hp"] = final_stats["max_hp"]
    final_stats["mp"] = final_stats["max_mp"]

    return final_stats


def calculate_player_stats(player_data: dict[str, Any]) -> dict[str, int | float]:
    stats = build_default_combat_stats()

    apply_base_stats(stats, player_data.get("base_stats"))
    equipment = player_data.get("equipment", {})

    if isinstance(equipment, dict):
        for slot in EQUIPMENT_SLOTS:
            apply_equipment_piece(stats, equipment.get(slot))

    return finalize_stats(stats)


def calculate_monster_stats(base_stats: dict[str, Any], archetype_modifiers: dict[str, Any] | None = None) -> dict[str, int | float]:
    stats = build_default_combat_stats()
    apply_base_stats(stats, base_stats)

    if isinstance(archetype_modifiers, dict):
        hp_multi = safe_number(archetype_modifiers.get("hp_multiplier", 1.0))
        atk_multi = safe_number(archetype_modifiers.get("atk_multiplier", 1.0))
        def_multi = safe_number(archetype_modifiers.get("def_multiplier", 1.0))
        spd_multi = safe_number(archetype_modifiers.get("spd_multiplier", 1.0))

        stats["max_hp"] *= hp_multi
        stats["atk"] *= atk_multi
        stats["def"] *= def_multi
        stats["spd"] *= spd_multi

        if "crit_rate" in archetype_modifiers:
            stats["crit_rate"] = safe_number(archetype_modifiers["crit_rate"])
        if "crit_damage" in archetype_modifiers:
            stats["crit_damage"] = safe_number(archetype_modifiers["crit_damage"])

    return finalize_stats(stats)