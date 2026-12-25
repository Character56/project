"""Модель героя: характеристики, классы, экипировка, таланты и JSON."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .data import FLOORS, SAVE_PATH, SPAWN, WORLD_H, WORLD_W
from .items import CLASS_INFO, ITEMS, RECIPES, TALENT_COST, TALENTS


@dataclass
class Hero:
    level: int = 1
    xp: int = 0
    hp: float = 100
    energy: float = 100
    gold: int = 30
    potions: int = 3
    points: int = 0
    strength: int = 0
    vitality: int = 0
    agility: int = 0
    luck: int = 0
    upgrade: int = 0
    floor: int = 1
    cleared: list[int] = field(default_factory=list)
    quest: dict[str, int] = field(default_factory=dict)
    x: float = SPAWN[0]
    y: float = SPAWN[1]
    class_key: str = "swordsman"
    inventory: dict[str, int] = field(default_factory=lambda: {"sword": 1, "ore": 1})
    equipment: dict[str, str] = field(default_factory=lambda: {"weapon": "sword"})
    skill_points: int = 0
    talents: list[str] = field(default_factory=list)
    opened: list[str] = field(default_factory=list)
    minis: list[int] = field(default_factory=list)
    talent_version: int = 2

    @property
    def role(self):
        return CLASS_INFO[self.class_key]

    def equip(self, item):
        if (
            item not in ITEMS
            or self.inventory.get(item, 0) <= 0
            or not ITEMS[item].slot
        ):
            return False
        self.equipment[ITEMS[item].slot] = item
        self.hp = min(self.hp, self.max_hp)
        return True

    def add_item(self, item, amount=1):
        self.inventory[item] = self.inventory.get(item, 0) + amount

    def gear_stat(self, stat):
        return sum(
            getattr(ITEMS[item], stat)
            for item in self.equipment.values()
            if item in ITEMS
        )

    @property
    def armor(self):
        return (
            self.role["armor"]
            + self.gear_stat("armor")
            + (3 if "guard" in self.talents else 0)
        )

    def can_craft(self, key):
        if key not in RECIPES:
            return False
        mats, gold = RECIPES[key]
        return self.gold >= gold and all(
            self.inventory.get(i, 0) >= n for i, n in mats.items()
        )

    def craft(self, key):
        if not self.can_craft(key):
            return False
        mats, gold = RECIPES[key]
        self.gold -= gold
        for item, amount in mats.items():
            self.inventory[item] -= amount
        self.add_item(key)
        return True

    def can_learn(self, key):
        if (
            key not in TALENTS
            or key in self.talents
            or self.skill_points < TALENT_COST.get(key, 1)
        ):
            return False
        _, _, parent, level = TALENTS[key]
        return self.level >= level and (not parent or parent in self.talents)

    def learn(self, key):
        if not self.can_learn(key):
            return False
        hp = self.max_hp
        self.talents.append(key)
        self.skill_points -= TALENT_COST[key]
        self.hp += self.max_hp - hp
        return True

    @property
    def max_hp(self):
        return (
            100
            + (self.level - 1) * 12
            + self.vitality * 8
            + self.role["hp"]
            + self.gear_stat("health")
            + (20 if "vigor" in self.talents else 0)
        )

    @property
    def next_xp(self):
        n = self.level - 1
        return 90 + n * 34 + n * n * 5

    @property
    def damage(self):
        return (
            18
            + self.strength * 2
            + min(5, self.upgrade) * 3
            + (self.level - 1) * 2
            + self.role["damage"]
            + self.gear_stat("damage")
        )

    @property
    def speed(self):
        # После 5 очков прибавка уменьшается; после 14 — предел.
        bonus = 4 * min(self.agility, 5) + 2 * min(max(self.agility - 5, 0), 9)
        return 192 + self.role["speed"] + bonus

    def gain(self, xp, gold=0):
        self.xp += xp
        self.gold += gold
        levels = 0
        while self.xp >= self.next_xp:
            self.xp -= self.next_xp
            self.level += 1
            self.points += 2
            self.skill_points += 1
            levels += 1
            self.hp = self.max_hp
        return levels

    def spend(self, stat):
        if stat not in ("strength", "vitality", "agility", "luck") or self.points <= 0:
            return False
        if stat == "agility" and self.agility >= 14:
            return False
        setattr(self, stat, getattr(self, stat) + 1)
        self.points -= 1
        if stat == "vitality":
            self.hp += 8
        return True

    def potion(self):
        if self.potions <= 0 or self.hp >= self.max_hp:
            return False
        self.potions -= 1
        self.hp = min(self.max_hp, self.hp + 45)
        return True

    def save(self, path=SAVE_PATH, overrides=None):
        path = Path(path)
        tmp = path.with_suffix(".tmp")
        data = asdict(self)
        if overrides:
            data.update(overrides)
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)

    @classmethod
    def load(cls, path=SAVE_PATH):
        try:
            values = json.loads(Path(path).read_text(encoding="utf-8"))
            hero = cls(**values)
            if (
                hero.floor not in FLOORS
                or hero.level < 1
                or hero.class_key not in CLASS_INFO
            ):
                return cls()
            hero.inventory = {
                i: max(0, int(n)) for i, n in hero.inventory.items() if i in ITEMS
            }
            hero.equipment = {
                slot: i
                for slot, i in hero.equipment.items()
                if i in ITEMS and ITEMS[i].slot == slot and hero.inventory.get(i, 0)
            }
            hero.talents = list(dict.fromkeys(i for i in hero.talents if i in TALENTS))
            if values.get("talent_version", 1) < 2:
                # Старая система расходовала только одно очко на каждый талант.
                # Возвращаем именно потраченные очки, сохраняя уровень и вещи.
                hero.skill_points += len(hero.talents)
                hero.talents.clear()
                hero.talent_version = 2
            hero.hp = max(1, min(hero.hp, hero.max_hp))
            hero.energy = max(0, min(100, hero.energy))
            hero.x = min(WORLD_W - 60, max(60, hero.x))
            hero.y = min(WORLD_H - 60, max(60, hero.y))
            return hero
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            return cls()

    @classmethod
    def free_hero(cls, floor=1, class_key="swordsman"):
        hero = cls(
            level=max(6, FLOORS[floor]["level"]),
            class_key=class_key,
            floor=floor,
            gold=150,
            potions=8,
            upgrade=2,
            points=4,
            skill_points=6,
            inventory={
                "sword": 1,
                "fine_sword": 1,
                "armor": 1,
                "ore": 5,
                "crystal": 3,
                "ember": 2,
            },
            equipment={"weapon": "fine_sword", "armor": "armor"},
            cleared=[1] if floor == 2 else [],
        )
        hero.hp = hero.max_hp
        return hero
