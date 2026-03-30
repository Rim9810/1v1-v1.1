from __future__ import annotations

import random
from copy import deepcopy
from typing import Any

from data.skills_data import get_skill
from systems.stat_system import calculate_monster_stats, calculate_player_stats


ACTION_GAUGE_THRESHOLD = 1000


# =========================
# Helpers
# =========================

def safe_int(value: Any, default: int = 0) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return int(round(value))
    return default


def safe_float(value: Any, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    return default


def clamp(value: float, min_value: float, max_value: float) -> float:
    return max(min_value, min(value, max_value))


def roll_crit(crit_rate: float) -> bool:
    return random.random() < crit_rate


def get_effect_name(effect: dict[str, Any] | None) -> str | None:
    if not isinstance(effect, dict):
        return None
    name = effect.get("name")
    if not isinstance(name, str):
        return None
    return name


# =========================
# Entity creation
# =========================

def create_battle_entity(
    *,
    name: str,
    combat_stats: dict[str, Any],
    equipped_skills: list[str] | None = None,
    entity_type: str,
) -> dict[str, Any]:
    skills = equipped_skills or []

    return {
        "name": name,
        "type": entity_type,
        "max_hp": safe_int(combat_stats.get("max_hp", combat_stats.get("hp", 0))),
        "hp": safe_int(combat_stats.get("hp", combat_stats.get("max_hp", 0))),
        "atk": safe_int(combat_stats.get("atk", 0)),
        "def": safe_int(combat_stats.get("def", 0)),
        "spd": safe_int(combat_stats.get("spd", 0)),
        "max_mp": safe_int(combat_stats.get("max_mp", combat_stats.get("mp", 0))),
        "mp": safe_int(combat_stats.get("mp", combat_stats.get("max_mp", 0))),
        "crit_rate": safe_float(combat_stats.get("crit_rate", 0.05)),
        "crit_damage": safe_float(combat_stats.get("crit_damage", 1.5)),
        "armor_pen": safe_float(combat_stats.get("armor_pen", 0.0)),
        "lifesteal": safe_float(combat_stats.get("lifesteal", 0.0)),
        "gauge": 0,
        "alive": True,
        "skills": list(skills),
        "cooldowns": {skill_name: 0 for skill_name in skills},
        "buffs": [],
        "debuffs": [],
        "dots": [],
    }


# =========================
# Status / Buff / Debuff
# =========================

def find_nonstack_status(status_list: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    for status in status_list:
        if status.get("name") == name:
            return status
    return None


def add_or_replace_status(
    status_list: list[dict[str, Any]],
    status_data: dict[str, Any],
) -> None:
    name = str(status_data.get("name", "")).strip()
    if not name:
        return

    stackable = bool(status_data.get("stackable", False))
    if stackable:
        status_list.append(deepcopy(status_data))
        return

    existing = find_nonstack_status(status_list, name)
    if existing is None:
        status_list.append(deepcopy(status_data))
        return

    old_duration = safe_int(existing.get("duration", 0))
    new_duration = safe_int(status_data.get("duration", 0))

    if new_duration >= old_duration:
        existing.clear()
        existing.update(deepcopy(status_data))


def apply_skill_effect(
    user: dict[str, Any],
    target: dict[str, Any],
    skill: dict[str, Any],
    battle_log: list[str],
) -> None:
    effect = skill.get("effect")
    if not isinstance(effect, dict):
        return

    effect_name = get_effect_name(effect)
    if effect_name is None:
        return

    target_type = skill.get("target", "enemy")

    if effect_name in {"atk_up", "def_up", "crit_rate_up", "crit_damage_up"}:
        receiver = user if target_type == "self" else target
        add_or_replace_status(
            receiver["buffs"],
            {
                "name": effect_name,
                "duration": safe_int(effect.get("duration", 0)),
                "value": safe_float(effect.get("value", 0.0)),
                "stackable": bool(effect.get("stackable", False)),
            },
        )
        battle_log.append(f"{receiver['name']} gains {effect_name}.")

    elif effect_name in {"def_down"}:
        receiver = target
        add_or_replace_status(
            receiver["debuffs"],
            {
                "name": effect_name,
                "duration": safe_int(effect.get("duration", 0)),
                "value": safe_float(effect.get("value", 0.0)),
                "stackable": bool(effect.get("stackable", False)),
            },
        )
        battle_log.append(f"{receiver['name']} is afflicted with {effect_name}.")

    elif effect_name in {"burn", "bleed", "poison"}:
        dot_data: dict[str, Any] = {
            "name": effect_name,
            "duration": safe_int(effect.get("duration", 0)),
            "stackable": bool(effect.get("stackable", True)),
            "snapshot_atk": user["atk"],
            "snapshot_armor_pen": user.get("armor_pen", 0.0),
        }

        if effect_name == "burn":
            dot_data["scaling"] = safe_float(effect.get("scaling", 0.7))
            dot_data["ignore_def"] = False
            dot_data["affected_by_armor_pen"] = True

        elif effect_name == "bleed":
            dot_data["scaling"] = safe_float(effect.get("scaling", 0.4))
            dot_data["ignore_def"] = True
            dot_data["affected_by_armor_pen"] = False

        elif effect_name == "poison":
            dot_data["hp_percent"] = safe_float(effect.get("hp_percent", 0.05))
            dot_data["atk_cap_multiplier"] = safe_float(effect.get("atk_cap_multiplier", 2.0))
            dot_data["ignore_def"] = True
            dot_data["affected_by_armor_pen"] = False

        add_or_replace_status(target["dots"], dot_data)
        battle_log.append(f"{target['name']} is afflicted with {effect_name}.")

    elif effect_name in {"lifesteal_skill", "self_hp_cost"}:
        # handled directly during skill resolution
        return


def tick_status_list(status_list: list[dict[str, Any]]) -> None:
    remaining: list[dict[str, Any]] = []

    for status in status_list:
        duration = safe_int(status.get("duration", 0)) - 1
        if duration > 0:
            status["duration"] = duration
            remaining.append(status)

    status_list.clear()
    status_list.extend(remaining)


def tick_cooldowns(entity: dict[str, Any]) -> None:
    for skill_name, turns in list(entity["cooldowns"].items()):
        if turns > 0:
            entity["cooldowns"][skill_name] = turns - 1


# =========================
# Effective combat stats
# =========================

def get_status_total(status_list: list[dict[str, Any]], status_name: str) -> float:
    total = 0.0
    for status in status_list:
        if status.get("name") == status_name:
            total += safe_float(status.get("value", 0.0))
    return total


def get_effective_stats(entity: dict[str, Any]) -> dict[str, float]:
    atk_up = get_status_total(entity["buffs"], "atk_up")
    def_up = get_status_total(entity["buffs"], "def_up")
    crit_rate_up = get_status_total(entity["buffs"], "crit_rate_up")
    crit_damage_up = get_status_total(entity["buffs"], "crit_damage_up")

    def_down = get_status_total(entity["debuffs"], "def_down")

    effective_atk = entity["atk"] * (1.0 + atk_up)
    effective_def = entity["def"] * (1.0 + def_up - def_down)
    effective_def = max(0.0, effective_def)

    effective_crit_rate = clamp(entity["crit_rate"] + crit_rate_up, 0.0, 1.0)
    effective_crit_damage = max(1.0, entity["crit_damage"] + crit_damage_up)

    return {
        "atk": effective_atk,
        "def": effective_def,
        "crit_rate": effective_crit_rate,
        "crit_damage": effective_crit_damage,
        "armor_pen": clamp(entity.get("armor_pen", 0.0), 0.0, 1.0),
        "lifesteal": max(0.0, entity.get("lifesteal", 0.0)),
    }


# =========================
# Damage / Heal
# =========================

def calculate_damage(
    attacker: dict[str, Any],
    defender: dict[str, Any],
    multiplier: float,
    *,
    ignore_def: bool = False,
    armor_pen_override: float | None = None,
    can_crit: bool = True,
) -> tuple[int, bool]:
    atk_stats = get_effective_stats(attacker)
    def_stats = get_effective_stats(defender)

    attack_value = atk_stats["atk"]
    armor_pen = atk_stats["armor_pen"] if armor_pen_override is None else clamp(armor_pen_override, 0.0, 1.0)

    effective_def = 0.0
    if not ignore_def:
        effective_def = def_stats["def"] * (1.0 - armor_pen)

    damage = attack_value * multiplier - effective_def
    damage = max(1.0, damage)

    did_crit = False
    if can_crit and roll_crit(atk_stats["crit_rate"]):
        damage *= atk_stats["crit_damage"]
        did_crit = True

    return int(round(damage)), did_crit


def apply_damage(target: dict[str, Any], damage: int) -> int:
    damage = max(0, damage)
    target["hp"] = max(0, target["hp"] - damage)

    if target["hp"] <= 0:
        target["alive"] = False

    return damage


def apply_heal(target: dict[str, Any], amount: int) -> int:
    amount = max(0, amount)
    if amount <= 0:
        return 0

    old_hp = target["hp"]
    target["hp"] = min(target["max_hp"], target["hp"] + amount)
    return target["hp"] - old_hp


# =========================
# DoT processing
# =========================

def process_dot_tick(
    dot: dict[str, Any],
    target: dict[str, Any],
) -> int:
    dot_name = str(dot.get("name", "")).strip().lower()

    if dot_name == "burn":
        snapshot_atk = safe_float(dot.get("snapshot_atk", 0))
        scaling = safe_float(dot.get("scaling", 0.7))
        armor_pen = safe_float(dot.get("snapshot_armor_pen", 0.0))
        effective_def = get_effective_stats(target)["def"] * (1.0 - armor_pen)
        damage = snapshot_atk * scaling - effective_def
        return max(1, int(round(damage)))

    if dot_name == "bleed":
        snapshot_atk = safe_float(dot.get("snapshot_atk", 0))
        scaling = safe_float(dot.get("scaling", 0.4))
        damage = snapshot_atk * scaling
        return max(1, int(round(damage)))

    if dot_name == "poison":
        target_max_hp = safe_float(target.get("max_hp", 0))
        hp_percent = safe_float(dot.get("hp_percent", 0.05))
        snapshot_atk = safe_float(dot.get("snapshot_atk", 0))
        atk_cap_multiplier = safe_float(dot.get("atk_cap_multiplier", 2.0))

        percent_damage = target_max_hp * hp_percent
        cap_damage = snapshot_atk * atk_cap_multiplier
        damage = min(percent_damage, cap_damage)
        return max(1, int(round(damage)))

    return 0


def process_dots(entity: dict[str, Any], battle_log: list[str]) -> None:
    if not entity["alive"]:
        return

    for dot in list(entity["dots"]):
        damage = process_dot_tick(dot, entity)
        if damage <= 0:
            continue

        apply_damage(entity, damage)
        battle_log.append(
            f"{entity['name']} takes {damage} damage from {dot['name']} "
            f"({entity['hp']}/{entity['max_hp']} HP)."
        )

        if not entity["alive"]:
            battle_log.append(f"{entity['name']} is defeated by {dot['name']}.")
            return


# =========================
# AI
# =========================

def target_has_status(target: dict[str, Any], status_name: str) -> bool:
    for group_name in ("buffs", "debuffs", "dots"):
        for status in target[group_name]:
            if status.get("name") == status_name:
                return True
    return False


def get_skill_priority(
    user: dict[str, Any],
    target: dict[str, Any],
    skill: dict[str, Any],
) -> int:
    name = skill.get("name", "")
    user_hp_ratio = user["hp"] / max(1, user["max_hp"])

    if name == "Life Drain":
        if user_hp_ratio <= 0.70:
            return 95
        return 72

    if name == "Guardian Stance":
        if user_hp_ratio <= 0.60:
            return 92
        if not target_has_status(user, "def_up"):
            return 90
        return 10

    if name == "Attack Stance":
        return 90 if not target_has_status(user, "atk_up") else 10

    if name == "Critical Focus":
        return 90 if not target_has_status(user, "crit_rate_up") else 10

    if name == "Armor Break":
        return 85 if not target_has_status(target, "def_down") else 40

    if name == "Burning Slash":
        return 80 if not target_has_status(target, "burn") else 45

    if name == "Bleeding Strike":
        return 80 if not target_has_status(target, "bleed") else 45

    if name == "Toxic Strike":
        return 80 if not target_has_status(target, "poison") else 45

    if name == "Berserk Slash":
        return 75 if user_hp_ratio > 0.35 else 5

    if name == "Power Strike":
        return 70

    return 50


def choose_skill(user: dict[str, Any], target: dict[str, Any]) -> dict[str, Any] | None:
    available: list[tuple[int, int, int, int, dict[str, Any]]] = []

    for index, skill_name in enumerate(user["skills"]):
        skill = get_skill(skill_name)
        if skill is None:
            continue

        mp_cost = safe_int(skill.get("mp_cost", 0))
        cooldown = safe_int(user["cooldowns"].get(skill_name, 0))

        if cooldown > 0:
            continue

        if user["mp"] < mp_cost:
            continue

        priority = get_skill_priority(user, target, skill)
        available.append((priority, -index, -mp_cost, -safe_int(skill.get("cooldown", 0)), skill))

    if not available:
        return None

    available.sort(reverse=True)
    return available[0][4]


# =========================
# Turns
# =========================

def do_basic_attack(
    attacker: dict[str, Any],
    defender: dict[str, Any],
    battle_log: list[str],
) -> None:
    damage, did_crit = calculate_damage(attacker, defender, 1.0)

    apply_damage(defender, damage)
    attacker["mp"] = min(attacker["max_mp"], attacker["mp"] + 10)

    crit_text = " CRIT!" if did_crit else ""
    battle_log.append(
        f"{attacker['name']} uses Basic Attack and deals {damage} damage to "
        f"{defender['name']}.{crit_text} "
        f"({defender['hp']}/{defender['max_hp']} HP)"
    )

    if not defender["alive"]:
        battle_log.append(f"{defender['name']} is defeated.")


def do_skill_action(
    user: dict[str, Any],
    target: dict[str, Any],
    skill: dict[str, Any],
    battle_log: list[str],
) -> None:
    skill_name = str(skill.get("name", "Unknown Skill"))
    mp_cost = safe_int(skill.get("mp_cost", 0))
    cooldown = safe_int(skill.get("cooldown", 0))
    multiplier = safe_float(skill.get("multiplier", 0.0))
    category = str(skill.get("category", ""))

    user["mp"] = max(0, user["mp"] - mp_cost)
    user["cooldowns"][skill_name] = cooldown

    dealt_damage = 0
    did_crit = False

    if multiplier > 0:
        dealt_damage, did_crit = calculate_damage(user, target, multiplier)
        apply_damage(target, dealt_damage)

    crit_text = " CRIT!" if did_crit else ""

    if multiplier > 0:
        battle_log.append(
            f"{user['name']} uses {skill_name} and deals {dealt_damage} damage to "
            f"{target['name']}.{crit_text} ({target['hp']}/{target['max_hp']} HP)"
        )
    else:
        battle_log.append(f"{user['name']} uses {skill_name}.")

    apply_skill_effect(user, target, skill, battle_log)

    effect = skill.get("effect")
    effect_name = get_effect_name(effect if isinstance(effect, dict) else None)

    if effect_name == "lifesteal_skill":
        heal_ratio = safe_float(effect.get("heal_ratio", 0.0))
        heal_amount = int(round(dealt_damage * heal_ratio))
        actual_heal = apply_heal(user, heal_amount)
        battle_log.append(
            f"{user['name']} heals for {actual_heal} HP "
            f"({user['hp']}/{user['max_hp']} HP)."
        )

    elif effect_name == "self_hp_cost":
        hp_cost_ratio = safe_float(effect.get("hp_cost_ratio", 0.10))
        hp_cost = max(1, int(round(user["hp"] * hp_cost_ratio)))
        apply_damage(user, hp_cost)
        battle_log.append(
            f"{user['name']} loses {hp_cost} HP from {skill_name} "
            f"({user['hp']}/{user['max_hp']} HP)."
        )

    if multiplier > 0 and user.get("lifesteal", 0.0) > 0:
        lifesteal_heal = int(round(dealt_damage * safe_float(user["lifesteal"])))
        actual_heal = apply_heal(user, lifesteal_heal)
        if actual_heal > 0:
            battle_log.append(
                f"{user['name']} restores {actual_heal} HP from lifesteal "
                f"({user['hp']}/{user['max_hp']} HP)."
            )

    if not target["alive"]:
        battle_log.append(f"{target['name']} is defeated.")

    if not user["alive"]:
        battle_log.append(f"{user['name']} is defeated.")


def start_turn(entity: dict[str, Any], battle_log: list[str]) -> None:
    process_dots(entity, battle_log)
    if not entity["alive"]:
        return

    tick_cooldowns(entity)
    tick_status_list(entity["buffs"])
    tick_status_list(entity["debuffs"])
    tick_status_list(entity["dots"])


def take_turn(
    attacker: dict[str, Any],
    defender: dict[str, Any],
    battle_log: list[str],
) -> None:
    if not attacker["alive"] or not defender["alive"]:
        return

    start_turn(attacker, battle_log)
    if not attacker["alive"] or not defender["alive"]:
        return

    skill = choose_skill(attacker, defender)
    if skill is None:
        do_basic_attack(attacker, defender, battle_log)
    else:
        do_skill_action(attacker, defender, skill, battle_log)


# =========================
# Public API
# =========================

def simulate_battle(
    player_data: dict[str, Any],
    monster_data: dict[str, Any],
    *,
    max_rounds: int = 200,
) -> dict[str, Any]:
    player_stats = calculate_player_stats(player_data)
    monster_stats = calculate_monster_stats(
        monster_data.get("base_stats", {}),
        monster_data.get("modifiers", {}),
    )

    player_name = str(player_data.get("name", "Player"))
    monster_name = str(monster_data.get("name", "Monster"))

    player = create_battle_entity(
        name=player_name,
        combat_stats=player_stats,
        equipped_skills=[str(skill) for skill in player_data.get("equipped_skills", [])],
        entity_type="player",
    )
    monster = create_battle_entity(
        name=monster_name,
        combat_stats=monster_stats,
        equipped_skills=[],
        entity_type="monster",
    )

    battle_log: list[str] = []
    rounds = 0

    while player["alive"] and monster["alive"] and rounds < max_rounds:
        rounds += 1

        player["gauge"] += player["spd"]
        monster["gauge"] += monster["spd"]

        acting_entities: list[tuple[str, dict[str, Any], dict[str, Any]]] = []

        if player["gauge"] >= ACTION_GAUGE_THRESHOLD:
            acting_entities.append(("player", player, monster))
        if monster["gauge"] >= ACTION_GAUGE_THRESHOLD:
            acting_entities.append(("monster", monster, player))

        if not acting_entities:
            continue

        acting_entities.sort(key=lambda item: item[1]["gauge"], reverse=True)

        for _, attacker, defender in acting_entities:
            if not attacker["alive"] or not defender["alive"]:
                continue

            if attacker["gauge"] < ACTION_GAUGE_THRESHOLD:
                continue

            attacker["gauge"] -= ACTION_GAUGE_THRESHOLD
            take_turn(attacker, defender, battle_log)

            if not player["alive"] or not monster["alive"]:
                break

    winner = "draw"
    if player["alive"] and not monster["alive"]:
        winner = "player"
    elif monster["alive"] and not player["alive"]:
        winner = "monster"

    return {
        "winner": winner,
        "player_won": winner == "player",
        "rounds": rounds,
        "log": battle_log,
        "player_final": {
            "hp": player["hp"],
            "max_hp": player["max_hp"],
            "mp": player["mp"],
            "max_mp": player["max_mp"],
            "alive": player["alive"],
        },
        "monster_final": {
            "hp": monster["hp"],
            "max_hp": monster["max_hp"],
            "mp": monster["mp"],
            "max_mp": monster["max_mp"],
            "alive": monster["alive"],
        },
    }