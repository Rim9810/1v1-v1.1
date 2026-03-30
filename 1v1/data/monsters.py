from __future__ import annotations

import random
from typing import Any


# =========================
# Dungeon scaling
# =========================

DUNGEON_DIFFICULTY: dict[str, float] = {
    "D1": 0.85,
    "D2": 1.0,
    "D3": 1.5,
    "D4": 3.0,
    "D5": 5.0,
}

# SPD không scale theo difficulty chính để tránh vỡ action gauge
DUNGEON_SPD_MULTIPLIER: dict[str, float] = {
    "D1": 1.0,
    "D2": 1.0,
    "D3": 1.0,
    "D4": 1.05,
    "D5": 1.10,
}


# =========================
# Base monster
# =========================

BASE_MONSTER_STATS: dict[str, int] = {
    "hp": 500,
    "atk": 100,
    "def": 50,
    "spd": 100,
    "mp": 0,
}


# =========================
# Archetypes
# =========================

MONSTER_ARCHETYPES: dict[str, dict[str, Any]] = {
    "orc": {
        "display_name": "Orc",
        "hp_multiplier": 2.2,
        "atk_multiplier": 1.3,
        "def_multiplier": 0.6,
        "spd_multiplier": 0.5,
        "crit_rate": 0.05,
        "crit_damage": 1.5,
    },
    "goblin": {
        "display_name": "Goblin",
        "hp_multiplier": 0.9,
        "atk_multiplier": 1.5,
        "def_multiplier": 0.7,
        "spd_multiplier": 1.4,
        "crit_rate": 0.05,
        "crit_damage": 1.5,
    },
    "skeleton": {
        "display_name": "Skeleton",
        "hp_multiplier": 1.1,
        "atk_multiplier": 1.0,
        "def_multiplier": 1.3,
        "spd_multiplier": 1.0,
        "crit_rate": 0.05,
        "crit_damage": 1.5,
    },
    "shadow": {
        "display_name": "Shadow",
        "hp_multiplier": 0.7,
        "atk_multiplier": 1.0,
        "def_multiplier": 0.7,
        "spd_multiplier": 1.7,
        "crit_rate": 0.50,
        "crit_damage": 2.0,
    },
}


# =========================
# Utils
# =========================

def is_valid_dungeon(dungeon: str) -> bool:
    return dungeon.upper() in DUNGEON_DIFFICULTY


def is_valid_archetype(archetype: str) -> bool:
    return archetype.lower() in MONSTER_ARCHETYPES


def get_random_archetype_name() -> str:
    return random.choice(list(MONSTER_ARCHETYPES.keys()))


def get_dungeon_multiplier(dungeon: str) -> float:
    return DUNGEON_DIFFICULTY.get(dungeon.upper(), 1.0)


def get_dungeon_spd_multiplier(dungeon: str) -> float:
    return DUNGEON_SPD_MULTIPLIER.get(dungeon.upper(), 1.0)


# =========================
# Core build
# =========================

def scale_base_stats(dungeon: str) -> dict[str, int]:
    dungeon = dungeon.upper()
    multiplier = get_dungeon_multiplier(dungeon)
    spd_multiplier = get_dungeon_spd_multiplier(dungeon)

    return {
        "hp": int(BASE_MONSTER_STATS["hp"] * multiplier),
        "atk": int(BASE_MONSTER_STATS["atk"] * multiplier),
        "def": int(BASE_MONSTER_STATS["def"] * multiplier),
        "spd": int(BASE_MONSTER_STATS["spd"] * spd_multiplier),
        "mp": 0,
    }


def calculate_final_stats(
    scaled_base_stats: dict[str, int],
    archetype_data: dict[str, Any],
) -> dict[str, int]:
    return {
        "hp": max(1, int(scaled_base_stats["hp"] * archetype_data["hp_multiplier"])),
        "atk": max(1, int(scaled_base_stats["atk"] * archetype_data["atk_multiplier"])),
        "def": max(
            0,
            int(scaled_base_stats["def"] * archetype_data["def_multiplier"]),
        ),
        "spd": max(1, int(scaled_base_stats["spd"] * archetype_data["spd_multiplier"])),
        "mp": 0,
    }


def build_monster_data(dungeon: str, archetype: str | None = None) -> dict[str, Any]:
    dungeon = dungeon.upper()

    if not is_valid_dungeon(dungeon):
        raise ValueError(f"Invalid dungeon: {dungeon}")

    if archetype is None:
        archetype = get_random_archetype_name()

    archetype = archetype.lower()

    if not is_valid_archetype(archetype):
        raise ValueError(f"Invalid archetype: {archetype}")

    scaled_base_stats = scale_base_stats(dungeon)
    archetype_data = MONSTER_ARCHETYPES[archetype]
    final_stats = calculate_final_stats(scaled_base_stats, archetype_data)

    return {
        "name": archetype_data["display_name"],
        "display_name": f"{archetype_data['display_name']} ({dungeon})",
        "dungeon": dungeon,
        "archetype": archetype,
        "base_stats": scaled_base_stats,
        "modifiers": {
            "hp_multiplier": archetype_data["hp_multiplier"],
            "atk_multiplier": archetype_data["atk_multiplier"],
            "def_multiplier": archetype_data["def_multiplier"],
            "spd_multiplier": archetype_data["spd_multiplier"],
            "crit_rate": archetype_data["crit_rate"],
            "crit_damage": archetype_data["crit_damage"],
        },
        "stats": final_stats,
        "crit_rate": archetype_data["crit_rate"],
        "crit_damage": archetype_data["crit_damage"],
    }