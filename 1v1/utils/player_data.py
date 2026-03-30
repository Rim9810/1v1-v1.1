from __future__ import annotations

import json
from pathlib import Path
from typing import Any


DATA_DIR = Path("data/players")
DATA_DIR.mkdir(parents=True, exist_ok=True)


def get_player_path(user_id: int) -> Path:
    return DATA_DIR / f"{user_id}.json"


def player_exists(user_id: int) -> bool:
    return get_player_path(user_id).exists()


def create_new_player(user_id: int) -> dict[str, Any]:
    return {
        "user_id": str(user_id),
        "level": 1,
        "exp": 0,
        "gold": 0,
        "base_stats": {
            "hp": 500,
            "atk": 100,
            "def": 50,
            "spd": 100,
            "mp": 100,
        },
        "equipment": {
            "weapon": None,
            "armor": None,
            "gloves": None,
            "pants": None,
            "ring": None,
            "necklace": None,
        },
        "owned_skills": [],
        "equipped_skills": [],
        "skill_stones": {
            "rare": 0,
            "epic": 0,
            "legend": 0,
        },
        "dungeon_progress": {
            "highest_unlocked": "D1",
        },
    }


def load_player(user_id: int) -> dict[str, Any] | None:
    path = get_player_path(user_id)
    if not path.exists():
        return None

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_player(user_id: int, data: dict[str, Any]) -> None:
    path = get_player_path(user_id)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def ensure_player(user_id: int) -> dict[str, Any]:
    player = load_player(user_id)
    if player is not None:
        return player

    player = create_new_player(user_id)
    save_player(user_id, player)
    return player


def update_player_fields(user_id: int, **fields: Any) -> dict[str, Any] | None:
    player = load_player(user_id)
    if player is None:
        return None

    player.update(fields)
    save_player(user_id, player)
    return player


def add_gold(user_id: int, amount: int) -> dict[str, Any] | None:
    player = load_player(user_id)
    if player is None:
        return None

    player["gold"] = player.get("gold", 0) + amount
    save_player(user_id, player)
    return player


def add_exp(user_id: int, amount: int) -> dict[str, Any] | None:
    player = load_player(user_id)
    if player is None:
        return None

    player["exp"] = player.get("exp", 0) + amount
    save_player(user_id, player)
    return player