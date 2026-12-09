"""Общие игровые данные Aincrad: характеристики героя и параметры противников."""

player = {
    "name": "Путник", "level": 1, "xp": 0, "hp": 100, "max_hp": 100,
    "stamina": 100, "max_stamina": 100, "gold": 30, "attack": 10,
    "potions": 2, "location": "Город Начал",
    "weapon": "Деревянный меч", "monsters_defeated": 0, "boss_defeated": False
}

MONSTERS = [
    {"name": "Лесной волк", "hp": 24, "attack": 6, "xp": 12, "gold": 8},
    {"name": "Слизень", "hp": 18, "attack": 4, "xp": 8, "gold": 5},
    {"name": "Гоблин-разведчик", "hp": 32, "attack": 8, "xp": 18, "gold": 12},
]

FLOOR_BOSS = {
    "name": "Илфанг, Повелитель кобольдов", "hp": 180,
    "attack": 10, "xp": 100, "gold": 100
}
