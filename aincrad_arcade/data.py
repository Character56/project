"""Баланс противников, точки карты, этажи и сохранение."""

import math
from pathlib import Path

TILE = 48
MAP_COLS, MAP_ROWS = 42, 28
WORLD_W, WORLD_H = MAP_COLS * TILE, MAP_ROWS * TILE
SAVE_PATH = Path(__file__).resolve().parents[1] / "arcade_save.json"

FLOORS = {
    1: {
        "name": "Зелёная долина",
        "subtitle": "Луга и каменные леса",
        "boss": "Багровый страж",
        "boss_key": "guardian",
        "level": 5,
        "free_level": 3,
        "enemies": ("slime", "fungus", "bat"),
    },
    2: {
        "name": "Янтарные пустоши",
        "subtitle": "Пески затерянного храма",
        "boss": "Пламенный циклоп",
        "boss_key": "cyclops",
        "level": 8,
        "free_level": 5,
        "enemies": ("snake", "eye", "spider"),
    },
}

# Название, здоровье, урон, опыт, золото, скорость.
ENEMIES = {
    "slime": ("Лесной слизень", 38, 6, 32, 8, 80),
    "fungus": ("Шипастый гриб", 49, 8, 38, 11, 72),
    "bat": ("Сумеречная мышь", 30, 7, 34, 9, 115),
    "snake": ("Песчаный змей", 75, 12, 56, 16, 104),
    "eye": ("Пепельный глаз", 60, 13, 54, 15, 112),
    "spider": ("Кристальный паук", 88, 14, 64, 18, 88),
    "guardian": ("Багровый страж", 240, 24, 125, 64, 80),
    "cyclops": ("Пламенный циклоп", 360, 32, 180, 90, 85),
    "mini_slime": ("Король слизней", 130, 13, 70, 32, 67),
    "mini_guard": ("Лазурный рыцарь", 210, 20, 100, 48, 82),
    "dummy": ("Манекен", 220, 0, 0, 0, 0),
    "sparring": ("Учебный страж", 260, 12, 0, 0, 0),
}
NPCS = (
    ("kai", "Кай", "Наставник", 6.5, 7.5),
    ("mira", "Мира", "Торговка", 4.8, 6.1),
    ("orn", "Орн", "Кузнец", 8.5, 5.5),
)
SPAWN = (6.5 * TILE, 5.5 * TILE)
ENTRANCE_POS = (36.5 * TILE, 23.0 * TILE)
TRAINING_POS = (10.4 * TILE, 11.5 * TILE)
ARENA_BOUNDS = (12 * TILE, 30 * TILE, 7 * TILE, 22 * TILE)
ARENA_SPAWN = (21 * TILE, 10.1 * TILE)
ARENA_EXIT = (21 * TILE, 8.0 * TILE)
BOSS_POS = (21 * TILE, 16 * TILE)
TRAINING_TARGETS = ((18 * TILE, 13.7 * TILE), (24 * TILE, 13.7 * TILE))
GATE_POS = (39.0 * TILE, 23.5 * TILE)
CHESTS = ((11.5 * TILE, 10.2 * TILE), (20.5 * TILE, 17.4 * TILE))
MINI_POS = (19.5 * TILE, 15.5 * TILE)
MOB_POSITIONS = (
    (13, 5),
    (16, 7),
    (20, 5),
    (24, 7),
    (15, 12),
    (21, 12),
    (25, 14),
    (12, 17),
    (19, 19),
    (25, 20),
    (31, 16),
    (35, 10),
    (38, 15),
)


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])
