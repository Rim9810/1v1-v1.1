from __future__ import annotations

import random
from typing import Any

from systems.item_generator import generate_item


BASE_EXP = 50
BASE_GOLD = 5

ITEM_DROP_RATE = 1.0
STONE_DROP_RATE = 0.05

STONE_RARITY_WEIGHTS = {
    "rare": 70,
    "epic": 25,
    "legend": 5,
}


def roll_chance(rate: float) -> bool:
    return random.random() < rate


def weighted_choice(weights: dict[str, int]) -> str:
    total = sum(weights.values())
    r = random.uniform(0, total)

    current = 0
    for key, weight in weights.items():
        current += weight
        if r <= current:
            return key

    return "rare"


def calculate_base_reward(dungeon: str) -> tuple[int, int]:
    return BASE_EXP, BASE_GOLD


def apply_result_modifier(exp: int, gold: int, win: bool) -> tuple[int, int]:
    if win:
        return exp, gold
    return int(exp * 0.1), int(gold * 0.1)


def roll_item_drop() -> bool:
    return roll_chance(ITEM_DROP_RATE)


def roll_stone_drop() -> bool:
    return roll_chance(STONE_DROP_RATE)


def roll_stone_rarity() -> str:
    return weighted_choice(STONE_RARITY_WEIGHTS)


def generate_battle_reward(dungeon: str, win: bool) -> dict[str, Any]:
    base_exp, base_gold = calculate_base_reward(dungeon)
    exp, gold = apply_result_modifier(base_exp, base_gold, win)

    reward: dict[str, Any] = {
        "exp": exp,
        "gold": gold,
        "item": None,
        "stone": None,
    }

    if not win:
        return reward

    if roll_item_drop():
        reward["item"] = generate_item(dungeon=dungeon)

    if roll_stone_drop():
        reward["stone"] = {
            "rarity": roll_stone_rarity()
        }

    return reward