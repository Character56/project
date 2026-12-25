"""Каталог вещей, классов, рецептов и талантов."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    name: str
    rarity: str
    slot: str = ""
    damage: int = 0
    health: int = 0
    armor: int = 0
    icon: str = ""
    description: str = ""


ITEMS = {
    "sword": Item(
        "Клинок путника",
        "common",
        "weapon",
        icon="sword",
        description="Надёжный меч начинающего искателя.",
    ),
    "fine_sword": Item(
        "Лесной клинок",
        "uncommon",
        "weapon",
        8,
        icon="fine_sword",
        description="Закалённый клинок из зелёной долины.",
    ),
    "magic_sword": Item(
        "Клинок рассвета",
        "epic",
        "weapon",
        18,
        icon="magic_sword",
        description="Меч, пропитанный энергией стражей.",
    ),
    "armor": Item(
        "Стальные доспехи",
        "uncommon",
        "armor",
        health=20,
        armor=3,
        icon="armor",
        description="Защита от обычных ударов.",
    ),
    "gold_armor": Item(
        "Доспехи янтаря",
        "rare",
        "armor",
        health=35,
        armor=6,
        icon="gold_armor",
        description="Доспехи из затерянного храма.",
    ),
    "charm": Item(
        "Подвеска хранителя",
        "rare",
        "charm",
        damage=4,
        health=15,
        icon="charm",
        description="Талисман, усиливающий владельца.",
    ),
    "ore": Item("Железо", "common", icon="ore", description="Материал для кузнеца."),
    "crystal": Item(
        "Лесной кристалл",
        "uncommon",
        icon="crystal",
        description="Материал для ковки редких вещей.",
    ),
    "ember": Item(
        "Янтарное ядро",
        "rare",
        icon="ember",
        description="Добыча из янтарных пустошей.",
    ),
}

RARITIES = {
    "common": ("Обычный", (192, 202, 205)),
    "uncommon": ("Необычный", (111, 218, 157)),
    "rare": ("Редкий", (112, 184, 255)),
    "epic": ("Эпический", (199, 144, 255)),
}

RECIPES = {
    "fine_sword": ({"ore": 3, "crystal": 1}, 30),
    "armor": ({"ore": 4}, 35),
    "gold_armor": ({"ore": 4, "ember": 2}, 65),
    "magic_sword": ({"crystal": 3, "ember": 2}, 90),
}
CLASS_INFO = {
    "swordsman": {
        "name": "Мечник",
        "actor": "hero",
        "hp": 0,
        "speed": 0,
        "damage": 2,
        "armor": 0,
        "skill": "Лунный разрез",
        "detail": "Сбалансированный боец",
        "description": "Q — широкая дуга перед героем.",
    },
    "warden": {
        "name": "Страж",
        "actor": "warden",
        "hp": 32,
        "speed": -16,
        "damage": 0,
        "armor": 3,
        "skill": "Стальной заслон",
        "detail": "Защита и выносливость",
        "description": "Q — короткая ударная волна и защита.",
    },
    "duelist": {
        "name": "Дуэлянт",
        "actor": "duelist",
        "hp": -12,
        "speed": 16,
        "damage": 4,
        "armor": 0,
        "skill": "Игла ветра",
        "detail": "Скорость и точность",
        "description": "Q — точный направленный выпад.",
    },
}
# Название, описание, предшествующий талант, уровень.
TALENTS = {
    "edge": ("Мастерство", "Усиление навыка Q", "", 3),
    "vigor": ("Стойкость", "+20 к здоровью", "", 2),
    "flow": ("Поток энергии", "+3 энергии в секунду", "", 4),
    "storm": ("Специализация", "R — продвинутый приём", "edge", 6),
    "guard": ("Несокрушимость", "+3 к защите", "vigor", 7),
    "swift": ("Лёгкий шаг", "Рывок заряжается быстрее", "flow", 8),
}

TALENT_COST = {"edge": 1, "vigor": 1, "flow": 1, "storm": 2, "guard": 2, "swift": 2}


@dataclass(frozen=True)
class Skill:
    name: str
    short: str
    effect: str
    reach: float
    power: float
    cost: int
    cooldown: float
    duration: float
    shape: str = "circle"
    width: float = 0
    shield: float = 0
    delay: float = 0
    target_range: float = 0
    ward: float = 0


SKILLS = {
    "swordsman": (
        Skill(
            "Лунный разрез", "Лунный", "lunar", 130, 1.65, 22, 4.2, 0.42, "cone", 1.05
        ),
        Skill(
            "Падение звезды",
            "Звезда",
            "starfall",
            112,
            2.75,
            38,
            10.5,
            0.82,
            delay=0.42,
            target_range=150,
        ),
    ),
    "warden": (
        Skill(
            "Стальной заслон", "Заслон", "shield", 112, 1.35, 22, 5.0, 0.42, shield=2.0
        ),
        Skill(
            "Эгида рассвета", "Эгида", "bastion", 155, 2.45, 36, 12.0, 0.38, ward=3.2
        ),
    ),
    "duelist": (
        Skill("Игла ветра", "Игла", "pierce", 158, 2.0, 23, 4.0, 0.35, "line", 28),
        Skill("След кометы", "Комета", "comet", 205, 2.65, 34, 10.0, 0.55, "line", 38),
    ),
}

SKILL_DETAILS = {
    "lunar": "Широкая режущая дуга перед героем.",
    "shield": "Круговой удар и щит на 2 с.",
    "pierce": "Один точный удар по линии.",
    "starfall": "Через 0,42 с клинок падает в выбранную область.",
    "bastion": "3,2 с ожидания: первый удар ослаблен на 80%, ответная волна.",
    "comet": "Мгновенный рывок по линии с ударом по всем целям на пути.",
}

SPECIALIZATIONS = {
    "swordsman": ("Мастер Луны", "Q: +15% урона"),
    "warden": ("Стальная воля", "Q: +0,5 с защиты"),
    "duelist": ("Точность выпада", "Q: +20 дальности"),
}


def talents_for(class_key):
    first, first_desc = SPECIALIZATIONS[class_key]
    advanced = SKILLS[class_key][1]
    return {
        **TALENTS,
        "edge": (first, first_desc, "", 3),
        "storm": (advanced.name, SKILL_DETAILS[advanced.effect], "edge", 6),
    }
