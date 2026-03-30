from __future__ import annotations

from typing import Any


SKILLS: dict[str, dict[str, Any]] = {
    "Power Strike": {
        "name": "Power Strike",
        "rarity": "rare",
        "type": "standard",
        "int_cost": 4,
        "mp_cost": 20,
        "cooldown": 2,
        "category": "damage",
        "multiplier": 1.8,
        "effect": None,
        "effect_chance": 0,
        "target": "enemy",
        "description": "Deal 180% ATK damage.",
    },
    "Burning Slash": {
        "name": "Burning Slash",
        "rarity": "rare",
        "type": "standard",
        "int_cost": 4,
        "mp_cost": 25,
        "cooldown": 3,
        "category": "damage_dot",
        "multiplier": 1.2,
        "effect": {
            "name": "burn",
            "duration": 3,
            "scaling": 0.7,
            "ignore_def": False,
            "affected_by_armor_pen": True,
            "snapshot": True,
            "stackable": True,
        },
        "effect_chance": 100,
        "target": "enemy",
        "description": "Deal 120% ATK damage and apply Burn for 3 turns.",
    },
    "Attack Stance": {
        "name": "Attack Stance",
        "rarity": "rare",
        "type": "standard",
        "int_cost": 4,
        "mp_cost": 20,
        "cooldown": 4,
        "category": "buff",
        "multiplier": 0,
        "effect": {
            "name": "atk_up",
            "duration": 3,
            "value": 0.20,
            "stackable": False,
        },
        "effect_chance": 100,
        "target": "self",
        "description": "Increase ATK by 20% for 3 turns.",
    },
    "Armor Break": {
        "name": "Armor Break",
        "rarity": "rare",
        "type": "standard",
        "int_cost": 4,
        "mp_cost": 20,
        "cooldown": 3,
        "category": "damage_debuff",
        "multiplier": 1.0,
        "effect": {
            "name": "def_down",
            "duration": 3,
            "value": 0.20,
            "stackable": False,
        },
        "effect_chance": 100,
        "target": "enemy",
        "description": "Deal 100% ATK damage and reduce enemy DEF by 20% for 3 turns.",
    },
    "Bleeding Strike": {
        "name": "Bleeding Strike",
        "rarity": "epic",
        "type": "standard",
        "int_cost": 4,
        "mp_cost": 25,
        "cooldown": 3,
        "category": "damage_dot",
        "multiplier": 1.1,
        "effect": {
            "name": "bleed",
            "duration": 2,
            "scaling": 0.4,
            "ignore_def": True,
            "affected_by_armor_pen": False,
            "snapshot": True,
            "stackable": True,
        },
        "effect_chance": 100,
        "target": "enemy",
        "description": "Deal 110% ATK damage and apply Bleed for 2 turns.",
    },
    "Toxic Strike": {
        "name": "Toxic Strike",
        "rarity": "epic",
        "type": "standard",
        "int_cost": 4,
        "mp_cost": 30,
        "cooldown": 4,
        "category": "damage_dot",
        "multiplier": 0.9,
        "effect": {
            "name": "poison",
            "duration": 3,
            "hp_percent": 0.05,
            "atk_cap_multiplier": 2.0,
            "ignore_def": True,
            "affected_by_armor_pen": False,
            "snapshot": True,
            "stackable": True,
        },
        "effect_chance": 100,
        "target": "enemy",
        "description": "Deal 90% ATK damage and apply Poison for 3 turns.",
    },
    "Critical Focus": {
        "name": "Critical Focus",
        "rarity": "epic",
        "type": "standard",
        "int_cost": 1,
        "mp_cost": 20,
        "cooldown": 6,
        "category": "buff",
        "multiplier": 0,
        "effect": {
            "name": "crit_rate_up",
            "duration": 4,
            "value": 0.30,
            "stackable": False,
        },
        "effect_chance": 100,
        "target": "self",
        "description": "Increase Crit Rate by 30% for 3 turns.",
    },
    "Life Drain": {
        "name": "Life Drain",
        "rarity": "legend",
        "type": "standard",
        "int_cost": 4,
        "mp_cost": 30,
        "cooldown": 3,
        "category": "damage_heal",
        "multiplier": 1.2,
        "effect": {
            "name": "lifesteal_skill",
            "heal_ratio": 0.30,
        },
        "effect_chance": 100,
        "target": "enemy",
        "description": "Deal 120% ATK damage and heal 30% of damage dealt.",
    },
    "Berserk Slash": {
        "name": "Berserk Slash",
        "rarity": "legend",
        "type": "standard",
        "int_cost": 4,
        "mp_cost": 35,
        "cooldown": 3,
        "category": "damage_self_cost",
        "multiplier": 2.2,
        "effect": {
            "name": "self_hp_cost",
            "hp_cost_ratio": 0.10,
        },
        "effect_chance": 100,
        "target": "enemy",
        "description": "Deal 220% ATK damage and lose 10% of current/max HP based on your battle rule.",
    },
    "Guardian Stance": {
        "name": "Guardian Stance",
        "rarity": "legend",
        "type": "standard",
        "int_cost": 2,
        "mp_cost": 30,
        "cooldown": 4,
        "category": "buff",
        "multiplier": 0,
        "effect": {
            "name": "def_up",
            "duration": 3,
            "value": 0.40,
            "stackable": False,
        },
        "effect_chance": 100,
        "target": "self",
        "description": "Increase DEF by 40% for 3 turns.",
    },
}


RARITY_ORDER: dict[str, int] = {
    "rare": 1,
    "epic": 2,
    "legend": 3,
}


def get_skill(skill_name: str) -> dict[str, Any] | None:
    return SKILLS.get(skill_name)


def get_all_skills() -> list[dict[str, Any]]:
    return list(SKILLS.values())


def get_skills_by_rarity(rarity: str) -> list[dict[str, Any]]:
    rarity = rarity.lower()
    return [skill for skill in SKILLS.values() if skill["rarity"] == rarity]


def skill_exists(skill_name: str) -> bool:
    return skill_name in SKILLS


def get_skill_names() -> list[str]:
    return list(SKILLS.keys())


def get_skill_int_cost(skill_name: str) -> int:
    skill = get_skill(skill_name)
    if skill is None:
        return 0
    return int(skill.get("int_cost", 0))


def calculate_total_int(skill_names: list[str]) -> int:
    total = 0
    for skill_name in skill_names:
        total += get_skill_int_cost(skill_name)
    return total