from __future__ import annotations

import random
from typing import Any


ITEM_SLOTS = ("weapon", "armor", "gloves", "pants", "ring", "necklace")
ITEM_TIERS = ("T1", "T2", "T3", "T4")

RARITY_SUBSTAT_COUNT = {
    "common": 0,
    "rare": 1,
    "epic": 2,
    "legend": 3,
}

RARITY_WEIGHTS = {
    "common": 55,
    "rare": 30,
    "epic": 12,
    "legend": 3,
}

TIER_MAIN_STAT_MULTIPLIER = {
    "T1": 1.00,
    "T2": 1.75,
    "T3": 3.0,
    "T4": 5.20,
}

# Main stat mặc định theo slot
SLOT_MAIN_STAT_POOL: dict[str, list[tuple[str, float]]] = {
    "weapon": [
        ("atk", 40),
    ],
    "armor": [
        ("hp", 120),
        ("def", 18),
    ],
    "gloves": [
        ("atk", 25),
        ("crit_rate", 0.05),
    ],
    "pants": [
        ("hp", 100),
        ("def", 15),
        ("spd", 10),
    ],
    "ring": [
        ("atk", 20),
        ("crit_damage", 0.20),
        ("armor_pen", 0.05),
    ],
    "necklace": [
        ("hp", 80),
        ("lifesteal", 0.04),
        ("mp", 30),
    ],
}

# Substat pool
SUBSTAT_POOL: list[tuple[str, float]] = [
    ("hp", 60),
    ("atk", 12),
    ("def", 8),
    ("spd", 6),
    ("mp", 20),
    ("crit_rate", 0.03),
    ("crit_damage", 0.10),
    ("armor_pen", 0.03),
    ("lifesteal", 0.02),
]

ITEM_NAMES_BY_SLOT: dict[str, list[str]] = {
    "weapon": ["Iron Sword", "Knight Blade", "Hunter Spear", "Moon Cutter"],
    "armor": ["Leather Armor", "Steel Armor", "Guardian Mail", "Dragon Plate"],
    "gloves": ["Battle Gloves", "Swift Gloves", "Iron Grips", "Phantom Claws"],
    "pants": ["Leather Pants", "War Greaves", "Shadow Leggings", "Titan Legguards"],
    "ring": ["Bronze Ring", "Ruby Ring", "Assassin Ring", "Ancient Band"],
    "necklace": ["Bone Necklace", "Silver Necklace", "Spirit Charm", "Royal Pendant"],
}


def safe_float(value: Any, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    return default


def safe_int(value: Any, default: int = 0) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return int(round(value))
    return default


def normalize_slot(slot: str) -> str:
    return str(slot).strip().lower()


def normalize_rarity(rarity: str) -> str:
    return str(rarity).strip().lower()


def normalize_tier(tier: str) -> str:
    return str(tier).strip().upper()


def stat_type_label(stat_type: str) -> str:
    mapping = {
        "hp": "HP",
        "atk": "ATK",
        "def": "DEF",
        "spd": "SPD",
        "mp": "MP",
        "crit_rate": "Crit Rate",
        "crit_damage": "Crit Damage",
        "armor_pen": "Armor Pen",
        "lifesteal": "Lifesteal",
    }
    return mapping.get(stat_type, stat_type.replace("_", " ").title())


def is_percent_stat(stat_type: str) -> bool:
    return stat_type in {"crit_rate", "crit_damage", "armor_pen", "lifesteal"}


def format_stat_value(stat_type: str, value: Any) -> str:
    number = safe_float(value, 0.0)
    if is_percent_stat(stat_type):
        return f"{number * 100:.1f}%"

    if abs(number - round(number)) < 1e-9:
        return str(int(round(number)))
    return f"{number:.1f}"


def build_stat(stat_type: str, value: Any) -> dict[str, Any]:
    return {
        "type": str(stat_type),
        "value": safe_float(value, 0.0),
    }


def get_main_stat(item: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(item, dict):
        return None

    main_stat = item.get("main_stat")
    if isinstance(main_stat, dict) and "type" in main_stat:
        return {
            "type": str(main_stat.get("type")),
            "value": safe_float(main_stat.get("value", 0.0)),
        }

    # fallback nếu item cũ lưu theo format khác
    stat_type = item.get("main_stat_type")
    stat_value = item.get("main_stat_value")
    if stat_type is not None:
        return build_stat(str(stat_type), stat_value)

    return None


def get_substats(item: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not isinstance(item, dict):
        return []

    raw = item.get("substats", [])
    if not isinstance(raw, list):
        return []

    result: list[dict[str, Any]] = []
    for entry in raw:
        if isinstance(entry, dict) and "type" in entry:
            result.append({
                "type": str(entry.get("type")),
                "value": safe_float(entry.get("value", 0.0)),
            })
    return result


def get_substat_map(item: dict[str, Any] | None) -> dict[str, float]:
    result: dict[str, float] = {}
    for sub in get_substats(item):
        stat_type = str(sub.get("type", ""))
        result[stat_type] = result.get(stat_type, 0.0) + safe_float(sub.get("value", 0.0))
    return result


def format_single_stat(stat: dict[str, Any]) -> str:
    stat_type = str(stat.get("type", "unknown"))
    stat_value = safe_float(stat.get("value", 0.0))
    return f"{stat_type_label(stat_type)}: {format_stat_value(stat_type, stat_value)}"


def format_item_short(item: dict[str, Any] | None) -> str:
    if not isinstance(item, dict):
        return "None"

    name = str(item.get("name", "Unknown Item"))
    rarity = str(item.get("rarity", "common")).capitalize()
    tier = str(item.get("tier", "T1")).upper()
    slot = str(item.get("slot", "item")).capitalize()
    return f"{name} ({rarity} {tier} {slot})"


def format_item_detail(item: dict[str, Any] | None) -> str:
    if not isinstance(item, dict):
        return "None"

    lines: list[str] = [
        f"Name: {item.get('name', 'Unknown Item')}",
        f"Slot: {str(item.get('slot', 'item')).capitalize()}",
        f"Rarity: {str(item.get('rarity', 'common')).capitalize()}",
        f"Tier: {str(item.get('tier', 'T1')).upper()}",
    ]

    main_stat = get_main_stat(item)
    if main_stat is not None:
        lines.append(f"Main Stat: {format_single_stat(main_stat)}")

    substats = get_substats(item)
    if substats:
        lines.append("Substats:")
        for sub in substats:
            lines.append(f"- {format_single_stat(sub)}")
    else:
        lines.append("Substats: None")

    return "\n".join(lines)


def compare_item(old_item: dict[str, Any] | None, new_item: dict[str, Any] | None) -> dict[str, Any]:
    result: dict[str, Any] = {
        "main_stat": None,
        "substats": [],
        "summary": [],
    }

    if not isinstance(new_item, dict):
        return result

    old_main = get_main_stat(old_item)
    new_main = get_main_stat(new_item)

    if new_main is not None:
        new_type = str(new_main.get("type"))
        new_val = safe_float(new_main.get("value", 0.0))
        old_val = 0.0

        if old_main is not None and str(old_main.get("type")) == new_type:
            old_val = safe_float(old_main.get("value", 0.0))

        result["main_stat"] = {
            "type": new_type,
            "old": old_val,
            "new": new_val,
            "delta": new_val - old_val,
        }

    old_map = get_substat_map(old_item)
    new_map = get_substat_map(new_item)

    all_keys = sorted(set(old_map) | set(new_map))
    for key in all_keys:
        old_val = old_map.get(key, 0.0)
        new_val = new_map.get(key, 0.0)
        result["substats"].append({
            "type": key,
            "old": old_val,
            "new": new_val,
            "delta": new_val - old_val,
        })

    positive = 0
    negative = 0
    neutral = 0

    if result["main_stat"] is not None:
        delta = safe_float(result["main_stat"]["delta"])
        if delta > 0:
            positive += 1
        elif delta < 0:
            negative += 1
        else:
            neutral += 1

    for entry in result["substats"]:
        delta = safe_float(entry["delta"])
        if delta > 0:
            positive += 1
        elif delta < 0:
            negative += 1
        else:
            neutral += 1

    result["summary"] = [
        f"Better lines: {positive}",
        f"Worse lines: {negative}",
        f"Equal lines: {neutral}",
    ]
    return result


def choose_weighted(weights: dict[str, int]) -> str:
    keys = list(weights.keys())
    values = list(weights.values())
    return random.choices(keys, weights=values, k=1)[0]


def roll_item_rarity() -> str:
    return choose_weighted(RARITY_WEIGHTS)


def roll_item_tier(dungeon: str | None = None) -> str:
    dungeon = str(dungeon or "D1").upper()

    tier_weights_by_dungeon = {
        "D1": {"T1": 75, "T2": 25},
        "D2": {"T1": 35, "T2": 50, "T3": 15},
        "D3": {"T2": 35, "T3": 45, "T4": 1},
        "D4": {"T2": 25,"T3": 65, "T4": 10},
        "D5": {"T3":75, "T4": 25},
    }

    weights = tier_weights_by_dungeon.get(dungeon, {"T1": 100})
    return choose_weighted(weights)


def random_slot() -> str:
    return random.choice(ITEM_SLOTS)


def random_item_name(slot: str) -> str:
    slot = normalize_slot(slot)
    names = ITEM_NAMES_BY_SLOT.get(slot, ["Unknown Item"])
    return random.choice(names)


def roll_main_stat(slot: str, tier: str) -> dict[str, Any]:
    slot = normalize_slot(slot)
    tier = normalize_tier(tier)

    pool = SLOT_MAIN_STAT_POOL.get(slot)
    if not pool:
        return build_stat("hp", 10)

    stat_type, base_value = random.choice(pool)
    multiplier = TIER_MAIN_STAT_MULTIPLIER.get(tier, 1.0)
    return build_stat(stat_type, base_value * multiplier)


def roll_substats(slot: str, rarity: str, main_stat_type: str, tier: str) -> list[dict[str, Any]]:
    rarity = normalize_rarity(rarity)
    tier = normalize_tier(tier)

    substat_count = RARITY_SUBSTAT_COUNT.get(rarity, 0)
    if substat_count <= 0:
        return []

    multiplier = TIER_MAIN_STAT_MULTIPLIER.get(tier, 1.0)
    candidates = [(t, v) for (t, v) in SUBSTAT_POOL if t != main_stat_type]
    chosen = random.sample(candidates, k=min(substat_count, len(candidates)))

    return [build_stat(stat_type, base_value * multiplier) for stat_type, base_value in chosen]


def generate_random_item(slot: str | None = None, dungeon: str | None = None) -> dict[str, Any]:
    final_slot = normalize_slot(slot) if slot else random_slot()
    rarity = roll_item_rarity()
    tier = roll_item_tier(dungeon)
    main_stat = roll_main_stat(final_slot, tier)
    substats = roll_substats(final_slot, rarity, str(main_stat["type"]), tier)

    return {
        "name": random_item_name(final_slot),
        "slot": final_slot,
        "rarity": rarity,
        "tier": tier,
        "main_stat": main_stat,
        "substats": substats,
    }


# Alias để tránh vỡ import nếu file khác dùng tên khác
def generate_item(slot: str | None = None, dungeon: str | None = None) -> dict[str, Any]:
    return generate_random_item(slot=slot, dungeon=dungeon)