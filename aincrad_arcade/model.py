"""Независимая от графики игровая сессия: враги, бой, добыча и квесты."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from . import quests
from .character import Hero
from .combat import FREE, NORMAL, PATTERNS, Zone, direction, enemy_zone
from .data import (
    ARENA_SPAWN,
    BOSS_POS,
    CHESTS,
    ENEMIES,
    ENTRANCE_POS,
    FLOORS,
    GATE_POS,
    MINI_POS,
    MOB_POSITIONS,
    NPCS,
    SAVE_PATH,
    SPAWN,
    TILE,
    TRAINING_POS,
    TRAINING_TARGETS,
    WORLD_H,
    WORLD_W,
    distance,
)
from .items import ITEMS, SKILLS

__all__ = [
    "BOSS_POS",
    "CHESTS",
    "ENEMIES",
    "FLOORS",
    "GATE_POS",
    "MINI_POS",
    "MOB_POSITIONS",
    "NPCS",
    "SAVE_PATH",
    "SPAWN",
    "TILE",
    "WORLD_H",
    "WORLD_W",
    "Enemy",
    "Event",
    "Hero",
    "Session",
    "distance",
]


@dataclass
class Enemy:
    key: str
    x: float
    y: float
    hp: float
    home_x: float
    home_y: float
    max_health: float = 0
    timer: float = 0
    attack: float = 0
    flash: float = 0
    windup: float = 0
    facing: int = 0
    moving: bool = False
    dead: bool = False
    death: float = 0
    aim_x: float = 0
    aim_y: float = 0
    pattern: str = "circle"
    aim_angle: float = 0
    windup_total: float = 0
    phase: int = 1
    strikes: int = 0
    aggro: bool = False
    returning: bool = False
    stagger: float = 0
    phase_shift: float = 0

    @classmethod
    def spawn(cls, key, x, y, scale=1):
        hp = round(ENEMIES[key][1] * scale)
        return cls(key, x, y, hp, x, y, hp)

    @property
    def boss(self):
        return self.key in ("guardian", "cyclops")

    @property
    def mini(self):
        return self.key.startswith("mini_")

    @property
    def large(self):
        return self.boss or self.mini

    @property
    def pos(self):
        return self.x, self.y

    @property
    def max_hp(self):
        return self.max_health or ENEMIES[self.key][1]


@dataclass
class Event:
    text: str
    x: float = 0
    y: float = 0
    kind: str = "notice"
    effect: str = ""
    zone: Zone | None = None


@dataclass
class PendingStrike:
    zone: Zone
    remaining: float
    power: float
    effect: str


class Session:
    def __init__(self, hero=None, free_mode=False):
        self.hero = hero or Hero()
        self.free_mode = free_mode
        self.difficulty = FREE if free_mode else NORMAL
        self.events: list[Event] = []
        self.cooldowns = {
            "attack": 0.0,
            "skill": 0.0,
            "dash": 0.0,
            "ultimate": 0.0,
            "heal": 0.0,
            "parry": 0.0,
        }
        self.region = "field"
        self.field_state = None
        self.return_pos = SPAWN
        self.training_stats = None
        self.parry_time = 0.0
        self.counter_time = 0.0
        self.invincible = 0.0
        self.shield = 0.0
        self.ward_time = 0.0
        self.pending_strike: PendingStrike | None = None
        self.attack_zone = None
        self.attack_effect = "slash"
        self.swing = 0.0
        self.swing_kind = "attack"
        self.facing = 0
        self.moving = False
        self.time = 0.0
        self.combo = 0
        self.combo_timer = 0.0
        self.swing_duration = 0.3
        self.aim_angle = -math.pi / 2
        self.move_angle = self.aim_angle
        self.dash_time = 0.0
        self.dash_vector = (0, -1)
        self.hit_pause = 0.0
        self.rng = random.Random()
        self.respawn = {}
        self.defeated = False
        self.populate()

    @property
    def pos(self):
        return self.hero.x, self.hero.y

    @property
    def boss_level(self):
        return FLOORS[self.hero.floor]["free_level" if self.free_mode else "level"]

    def spawn_enemy(self, key, x, y):
        scale = self.difficulty.hp
        if key in ("guardian", "cyclops") and not self.free_mode:
            scale = 3.5
        if key in ("dummy", "sparring"):
            scale = 1
        return Enemy.spawn(key, x, y, scale)

    def populate(self):
        spec = FLOORS[self.hero.floor]
        self.enemies = [
            self.spawn_enemy(spec["enemies"][i % 3], (x + 0.5) * TILE, (y + 0.5) * TILE)
            for i, (x, y) in enumerate(MOB_POSITIONS)
        ]
        if self.hero.floor not in self.hero.minis:
            key = "mini_slime" if self.hero.floor == 1 else "mini_guard"
            self.enemies.append(self.spawn_enemy(key, *MINI_POS))
        self.respawn.clear()

    def _enter_room(self, region, return_pos):
        if self.region != "field":
            return False
        self.field_state = self.enemies, self.respawn
        self.return_pos = return_pos
        self.region = region
        self.hero.x, self.hero.y = ARENA_SPAWN
        self.enemies, self.respawn = [], {}
        self.dash_time = self.swing = self.parry_time = self.counter_time = 0
        self.moving = False
        self.pending_strike = None
        self.ward_time = self.shield = 0
        return True

    def enter_arena(self):
        if (
            self.hero.floor not in self.hero.cleared
            and self.hero.level < self.boss_level
        ):
            self.notify(f"Вход откроется на уровне {self.boss_level}.")
            return False
        if not self._enter_room("arena", ENTRANCE_POS):
            return False
        if self.hero.floor not in self.hero.cleared:
            self.enemies.append(
                self.spawn_enemy(FLOORS[self.hero.floor]["boss_key"], *BOSS_POS)
            )
        return True

    def enter_training(self):
        if not self._enter_room("training", TRAINING_POS):
            return False
        self.training_stats = (self.hero.hp, self.hero.energy, self.hero.potions)
        self.hero.hp, self.hero.energy = self.hero.max_hp, 100
        self.enemies = [
            self.spawn_enemy(key, *pos)
            for key, pos in zip(("dummy", "sparring"), TRAINING_TARGETS)
        ]
        return True

    def exit_room(self):
        if self.region == "field":
            return False
        if self.training_stats is not None:
            self.hero.hp, self.hero.energy, self.hero.potions = self.training_stats
            self.hero.hp = min(self.hero.hp, self.hero.max_hp)
            self.training_stats = None
        self.hero.x, self.hero.y = self.return_pos
        self.enemies, self.respawn = self.field_state
        self.region = "field"
        self.field_state = None
        self.dash_time = self.swing = self.shield = self.parry_time = (
            self.counter_time
        ) = 0
        self.moving = False
        self.pending_strike = None
        self.ward_time = 0
        return True

    def save_overrides(self):
        if self.region == "field":
            return {}
        result = {"x": self.return_pos[0], "y": self.return_pos[1]}
        if self.training_stats is not None:
            result.update(zip(("hp", "energy", "potions"), self.training_stats))
        return result

    def notify(self, text):
        self.events.append(Event(text))

    def change_floor(self, floor):
        if floor not in FLOORS or not (floor == 1 or 1 in self.hero.cleared):
            return False
        if self.region != "field":
            return False
        self.hero.floor = floor
        self.dash_time = 0
        self.swing = 0
        self.pending_strike = None
        self.ward_time = self.shield = 0
        self.hero.x, self.hero.y = SPAWN
        self.populate()
        self.notify(FLOORS[floor]["name"])
        return True

    def _walk(self, dx, dy, distance_, blocked):
        x = min(WORLD_W - 30, max(30, self.hero.x + dx * distance_))
        y = min(WORLD_H - 30, max(30, self.hero.y + dy * distance_))
        if not blocked(x, self.hero.y):
            self.hero.x = x
        if not blocked(self.hero.x, y):
            self.hero.y = y

    def move(self, dx, dy, dt, blocked=lambda x, y: False):
        if self.dash_time > 0:
            return
        self.moving = bool(dx or dy)
        if not self.moving:
            return
        length = math.hypot(dx, dy)
        self.move_angle = math.atan2(dy, dx)
        if self.swing <= 0:
            self.facing = direction(dx, dy)
            self.aim_angle = self.move_angle
        before = self.pos
        self._walk(
            dx / length,
            dy / length,
            self.hero.speed * dt * (0.7 if self.swing > 0 else 1),
            blocked,
        )
        self.moving = distance(before, self.pos) > 0.1

    def dash(self, blocked=lambda x, y: False, *, vector=None):
        cost = 15 if self.free_mode else 17
        if self.cooldowns["dash"] > 0 or self.hero.energy < cost or self.parry_time > 0:
            return False
        # Рывок следует текущему вводу, а не четырёхкадровому спрайту.
        # Без ввода сохраняем последний курс движения (включая диагональ).
        dx, dy = vector or (0, 0)
        length = math.hypot(dx, dy)
        if length:
            self.move_angle = math.atan2(dy, dx)
        dx, dy = math.cos(self.move_angle), math.sin(self.move_angle)
        self.dash_vector = (dx, dy)
        self.facing = direction(dx, dy)
        self.dash_time = 0.20
        self.hero.energy -= cost
        self.cooldowns["dash"] = (
            (1.25 if "swift" in self.hero.talents else 2.0)
            if not self.free_mode
            else (1.05 if "swift" in self.hero.talents else 1.65)
        )
        self.invincible = 0.40 if self.free_mode else 0.29
        self.events.append(Event("", *self.pos, "dash"))
        return True

    def parry(self):
        if (
            self.cooldowns["parry"] > 0
            or self.hero.energy < 12
            or self.dash_time > 0
            or self.swing > 0.10
        ):
            return False
        self.hero.energy -= 12
        self.parry_time = 0.45 if self.free_mode else 0.27
        self.cooldowns["parry"] = 1.4 if self.free_mode else 2.35
        self.events.append(Event("", *self.pos, "parry_ready"))
        return True

    def _path_end(self, angle, reach, blocked):
        """Прямой маршрут: проверяем короткие отрезки, не перескакиваем стены."""
        x, y = self.pos
        dx, dy = math.cos(angle), math.sin(angle)
        steps = max(1, math.ceil(reach / 10))
        end = self.pos
        for i in range(1, steps + 1):
            dist = reach * i / steps
            nx, ny = x + dx * dist, y + dy * dist
            if not (30 <= nx <= WORLD_W - 30 and 30 <= ny <= WORLD_H - 30) or blocked(
                nx, ny
            ):
                break
            end = nx, ny
        return end

    def strike(
        self, skill=False, *, ultimate=False, aim=None, blocked=lambda x, y: False
    ):
        key = "ultimate" if ultimate else "skill" if skill else "attack"
        special = skill or ultimate
        spec = SKILLS[self.hero.class_key][int(ultimate)] if special else None
        if ultimate and "storm" not in self.hero.talents:
            self.notify(f"Изучите «{spec.name}» в дереве навыков [K].")
            return False
        cost = spec.cost if special else 6
        if (
            self.cooldowns[key] > 0
            or self.hero.energy < cost
            or self.dash_time > 0
            or self.swing > 0.10
            or self.parry_time > 0
        ):
            return False

        x, y = self.pos
        angle = self.move_angle if self.moving else self.aim_angle
        if aim is not None and distance(self.pos, aim) > 1:
            angle = math.atan2(aim[1] - y, aim[0] - x)
        # При клавиатурном ударе не захватываем врага за спиной.
        mastery = "edge" in self.hero.talents
        role = self.hero.class_key
        reach = spec.reach if special else 96
        if skill and not ultimate and mastery and role == "duelist":
            reach += 20
        endpoint = None
        if ultimate and spec.effect == "comet":
            endpoint = self._path_end(angle, reach, blocked)
            reach = distance(self.pos, endpoint)
            if reach < 10:
                self.notify("Путь для рывка преграждён.")
                return False
        self.hero.energy -= cost
        self.combo = 0 if special else self.combo % 3 + 1 if self.combo_timer > 0 else 1
        if not special:
            self.combo_timer = 1.2
        self.cooldowns[key] = (
            spec.cooldown if special else (0.56 if self.combo == 3 else 0.34)
        )
        self.swing_duration = (
            spec.duration if special else (0.38 if self.combo == 3 else 0.25)
        )
        self.swing = self.swing_duration
        self.swing_kind = key
        self.aim_angle = angle
        self.facing = direction(math.cos(angle), math.sin(angle))
        self.attack_effect = spec.effect if special else f"slash{self.combo}"
        shape = spec.shape if special else ("circle" if self.combo == 3 else "cone")
        width = spec.width if special else 1.30
        zone = Zone(shape, x, y, reach, angle, width)
        multiplier = spec.power if special else (1, 1, 1.15, 1.45)[self.combo]
        if skill and not ultimate and mastery and role == "swordsman":
            multiplier *= 1.15

        if spec and spec.target_range:
            # Прицел можно задать мышью; с клавиатуры область впереди героя.
            dist = (
                spec.target_range
                if aim is None
                else min(spec.target_range, distance(self.pos, aim))
            )
            tx, ty = self._path_end(angle, dist, blocked)
            zone = Zone("circle", tx, ty, reach, angle)
        self.attack_zone = zone

        if spec and spec.shield:
            extra = 0.5 if mastery else 0
            self.shield = max(self.shield, spec.shield + extra)
        if spec and spec.ward:
            self.ward_time = spec.ward
            return True
        if spec and spec.delay:
            self.pending_strike = PendingStrike(
                zone, spec.delay, multiplier, spec.effect
            )
            return True
        if endpoint is not None:
            self.hero.x, self.hero.y = endpoint
            self.invincible = max(self.invincible, 0.20)

        single = (not special and self.combo != 3) or (
            special and role == "duelist" and not ultimate
        )
        self._resolve_strike(
            zone, multiplier, self.attack_effect, blocked, single=single
        )
        return True

    def _resolve_strike(self, zone, multiplier, effect, blocked, *, single=False):
        candidates = [
            e
            for e in self.enemies
            if not e.dead and zone.contains(e.pos, 27 if e.large else 0)
        ]
        if single:
            candidates = sorted(
                candidates, key=lambda e: distance((zone.x, zone.y), e.pos)
            )[:1]
        counter = self.counter_time > 0
        hit = False
        for enemy in candidates:
            if enemy.boss and self.hero.level < self.boss_level:
                self.notify(f"Страж доступен с уровня {self.boss_level}")
                continue
            if enemy.phase_shift > 0:
                self.events.append(
                    Event("Печать", enemy.x, enemy.y + 30, "notice_world")
                )
                continue
            armor = (
                0.70 if enemy.boss and not self.free_mode and enemy.stagger <= 0 else 1
            )
            damage = max(
                1,
                int(
                    self.hero.damage
                    * multiplier
                    * self.difficulty.hero_power
                    * armor
                    * (1.35 if counter else 1)
                ),
            )
            if enemy.boss and not self.free_mode and enemy.phase < 3:
                threshold = math.floor(
                    enemy.max_hp * (0.55 if enemy.phase == 1 else 0.25)
                )
                damage = min(damage, max(0, math.ceil(enemy.hp - threshold)))
            enemy.hp -= damage
            self.advance_boss_phase(enemy)
            enemy.aggro, enemy.returning = True, False
            enemy.flash = 0.20
            if not enemy.large and enemy.key not in ("dummy", "sparring"):
                dx, dy = enemy.x - zone.x, enemy.y - zone.y
                d = max(1, math.hypot(dx, dy))
                nx, ny = enemy.x + dx / d * 22, enemy.y + dy / d * 22
                if not blocked(nx, enemy.y):
                    enemy.x = nx
                if not blocked(enemy.x, ny):
                    enemy.y = ny
            self.events.append(
                Event(str(damage), enemy.x, enemy.y + 24, "damage", effect)
            )
            hit = True
            self.hit_pause = 0.035
            if enemy.hp <= 0:
                self.kill(enemy)
        if counter and hit:
            self.counter_time = 0
        return hit

    def loot(self, item, amount=1):
        self.hero.add_item(item, amount)
        self.notify(f"{ITEMS[item].name} ×{amount}")

    def chest(self, index):
        key = f"{self.hero.floor}:{index}"
        if (
            self.region != "field"
            or index not in range(len(CHESTS))
            or key in self.hero.opened
        ):
            return False
        self.hero.opened.append(key)
        self.hero.gold += 25
        self.hero.potions += 1
        self.loot("crystal" if self.hero.floor == 1 else "ember", 2)
        self.loot(
            "armor"
            if index == 0 and self.hero.floor == 1
            else "charm"
            if index == 1 and self.hero.floor == 2
            else "ore",
            1,
        )
        self.notify("Сундук открыт: +25 зол., +1 зелье")
        if quests.advance(self.hero):
            self.notify("Цель поручения выполнена.")
        return True

    def kill(self, enemy):
        if enemy.dead:
            return
        enemy.dead = True
        enemy.death = 0.65
        self.events.append(Event("", enemy.x, enemy.y, "death", enemy.key))
        if self.region == "training" or enemy.key in ("dummy", "sparring"):
            self.respawn[id(enemy)] = 1.8
            return
        _, _, _, xp, gold, _ = ENEMIES[enemy.key]
        self.hero.gold += self.hero.luck
        levels = self.hero.gain(xp, gold)
        self.events.append(
            Event(
                f"+{xp} XP  +{gold + self.hero.luck} зол.",
                enemy.x,
                enemy.y + 18,
                "loot",
            )
        )
        if levels:
            self.notify(
                f"Уровень {self.hero.level}! +{levels * 2} характеристик, +{levels} талантов"
            )
        if enemy.boss:
            if self.hero.floor not in self.hero.cleared:
                self.hero.cleared.append(self.hero.floor)
            self.loot("magic_sword" if self.hero.floor == 2 else "fine_sword")
            self.notify(
                "Страж побеждён! Межэтажные врата открыты."
                if self.hero.floor == 1
                else "Оба этажа пройдены. Победа!"
            )
        elif enemy.mini:
            if self.hero.floor not in self.hero.minis:
                self.hero.minis.append(self.hero.floor)
            self.loot("charm" if self.hero.floor == 1 else "gold_armor")
            self.loot("crystal" if self.hero.floor == 1 else "ember", 2)
            self.notify("Мини-босс побеждён!")
        else:
            self.loot(
                "ore"
                if self.rng.random() < 0.65
                else ("crystal" if self.hero.floor == 1 else "ember")
            )
            if self.rng.random() < 0.12 + min(0.12, self.hero.luck * 0.01):
                self.loot("fine_sword" if self.hero.floor == 1 else "armor")
            q = str(self.hero.floor)
            if self.hero.quest.get(q, 0) in (1, 2, 3):
                self.hero.quest[q] += 1
                if self.hero.quest[q] == 4:
                    self.notify("Поручение выполнено. Вернитесь к Каю.")
            self.respawn[id(enemy)] = 12.0

        if quests.advance(self.hero):
            self.notify("Цель поручения выполнена.")

    def quest(self):
        return quests.dialogue(self)

    def heal(self):
        if self.cooldowns["heal"] > 0:
            return False
        if self.hero.potion():
            self.cooldowns["heal"] = self.difficulty.heal_cooldown
            self.events.append(Event("+ здоровье", *self.pos, "skill"))
            return True
        return False

    def advance_boss_phase(self, enemy):
        if not enemy.boss or enemy.dead:
            return
        phase = (
            3
            if not self.free_mode and enemy.hp <= math.floor(enemy.max_hp * 0.25)
            else 2
            if enemy.hp <= math.floor(enemy.max_hp * 0.55)
            else 1
        )
        if phase <= enemy.phase:
            return
        enemy.phase = phase
        self.notify(f"{ENEMIES[enemy.key][0]}: фаза {phase}!")
        if not self.free_mode:
            enemy.phase_shift = 0.85
            enemy.stagger = enemy.windup = enemy.attack = 0
            self.events.append(Event("", enemy.x, enemy.y, "phase", enemy.key))

    def receive_damage(
        self, amount, source=None, parryable=False, blocked=lambda x, y: False
    ):
        if self.invincible > 0:
            if source is not None and self.dash_time > 0:
                self.events.append(Event("Уклонение", *self.pos, "dodge"))
            return
        if self.parry_time > 0 and parryable and source is not None:
            source.stagger = 1.25 if source.boss else 1.6
            source.windup = 0
            self.parry_time = 0
            self.counter_time = 1.65
            dx, dy = source.x - self.hero.x, source.y - self.hero.y
            if dx or dy:
                self.aim_angle = self.move_angle = math.atan2(dy, dx)
                self.facing = direction(dx, dy)
            self.hero.energy = min(100, self.hero.energy + 8)
            self.events.append(Event("Парирование!", *self.pos, "parry"))
            return
        ward_triggered = self.ward_time > 0
        if ward_triggered:
            self.ward_time = 0
            spec = SKILLS["warden"][1]
            zone = Zone("circle", *self.pos, spec.reach)
            self.events.append(
                Event("Эгида!", *self.pos, "skill_impact", "bastion", zone)
            )
            self._resolve_strike(zone, spec.power, "bastion", blocked)
        if self.region == "training":
            self.events.append(Event("Пропущен удар", *self.pos, "hurt"))
            self.invincible = 0.45
            return
        amount = max(
            1,
            round(
                (amount - self.hero.armor)
                * (0.20 if ward_triggered else 0.35 if self.shield > 0 else 1)
            ),
        )
        self.hero.hp = max(0, self.hero.hp - amount)
        self.invincible = 0.4
        self.events.append(Event(f"−{amount}", *self.pos, "hurt"))
        if self.hero.hp <= 0:
            self.defeated = True

    def revive(self):
        if self.region != "field":
            self.exit_room()
        self.hero.hp = self.hero.max_hp
        self.hero.energy = 100
        self.hero.x, self.hero.y = SPAWN
        self.hero.gold = max(0, self.hero.gold - 10)
        self.invincible = 2
        self.defeated = False
        self.dash_time = 0
        self.swing = 0
        self.shield = self.ward_time = 0
        self.pending_strike = None
        self.populate()

    def update(self, dt, blocked=lambda x, y: False):
        if self.defeated:
            return
        self.time += dt
        self.hero.energy = min(
            100,
            self.hero.energy
            + (self.difficulty.energy_regen + (3 if "flow" in self.hero.talents else 0))
            * dt,
        )
        self.combo_timer = max(0, self.combo_timer - dt)
        if self.combo_timer <= 0:
            self.combo = 0
        if self.dash_time > 0:
            travel = min(dt, self.dash_time) * 720
            steps = max(1, math.ceil(travel / 8))
            for _ in range(steps):
                self._walk(*self.dash_vector, travel / steps, blocked)
            self.dash_time = max(0, self.dash_time - dt)
        self.swing = max(0, self.swing - dt)
        self.invincible = max(0, self.invincible - dt)
        self.shield = max(0, self.shield - dt)
        self.ward_time = max(0, self.ward_time - dt)
        if self.pending_strike is not None:
            self.pending_strike.remaining -= dt
            if self.pending_strike.remaining <= 0:
                pending, self.pending_strike = self.pending_strike, None
                self.events.append(
                    Event(
                        "",
                        pending.zone.x,
                        pending.zone.y,
                        "skill_impact",
                        pending.effect,
                        pending.zone,
                    )
                )
                self._resolve_strike(
                    pending.zone, pending.power, pending.effect, blocked
                )
        self.parry_time = max(0, self.parry_time - dt)
        self.counter_time = max(0, self.counter_time - dt)
        for key in self.cooldowns:
            self.cooldowns[key] = max(0, self.cooldowns[key] - dt)
        for index, e in enumerate(self.enemies):
            if e.dead:
                e.death = max(0, e.death - dt)
                if id(e) in self.respawn:
                    self.respawn[id(e)] -= dt
                    if self.respawn[id(e)] <= 0 and (
                        self.region == "training"
                        or distance(self.pos, (e.home_x, e.home_y)) > 125
                    ):
                        self.respawn.pop(id(e))
                        self.enemies[index] = self.spawn_enemy(
                            e.key, e.home_x, e.home_y
                        )
                continue
            e.timer += dt
            e.flash = max(0, e.flash - dt)
            e.attack = max(0, e.attack - dt)
            d = distance(self.pos, e.pos)
            e.stagger = max(0, e.stagger - dt)
            if e.stagger > 0 or e.key == "dummy":
                e.moving = False
                continue
            if e.boss and self.hero.level < self.boss_level:
                e.moving = False
                continue
            self.advance_boss_phase(e)
            if e.phase_shift > 0:
                e.phase_shift = max(0, e.phase_shift - dt)
                e.moving = False
                continue
            leash = distance(e.pos, (e.home_x, e.home_y))
            if e.windup > 0:
                e.windup -= dt
                e.moving = False
                if e.windup <= 0:
                    zone = enemy_zone(e)
                    if zone.contains(self.pos):
                        self.receive_damage(
                            int(
                                ENEMIES[e.key][2]
                                * self.difficulty.damage
                                * (1 + 0.18 * (e.phase - 1))
                            ),
                            source=e,
                            parryable=e.pattern in ("cone", "line"),
                            blocked=blocked,
                        )
                    self.events.append(
                        Event("", zone.x, zone.y, "enemy_burst", e.key, zone)
                    )
                    e.attack = (
                        (1.25 if e.phase >= 2 else 1.85) if e.large else 1.35
                    ) * self.difficulty.attack_speed
                continue
            _, pattern, radius, _, windup = PATTERNS[e.key]
            reach = min(radius * 0.72, 125)
            aggro_range, leash_range = (
                (340, 900) if e.boss else (165, 250) if e.mini else (130, 195)
            )
            if self.free_mode and not e.boss:
                aggro_range += 15
            if e.key == "sparring":
                aggro_range, leash_range = 130, 200
            if (
                not e.boss
                and e.aggro
                and (
                    leash > leash_range
                    or distance(self.pos, (e.home_x, e.home_y)) > leash_range + 50
                )
            ):
                e.aggro, e.returning = False, True
            if e.returning and leash < 16:
                e.returning = False
                e.hp = e.max_hp
            if not e.returning and d < aggro_range:
                e.aggro = True
            if not e.returning and e.aggro and d < reach and e.attack <= 0:
                e.strikes += 1
                e.pattern = pattern
                if e.boss and e.key == "cyclops":
                    if not self.free_mode and e.phase == 3 and e.strikes % 3 == 0:
                        e.pattern = "line"
                    elif e.strikes % 3 == 2:
                        e.pattern = "cone"
                elif e.boss and e.key == "guardian" and e.phase >= 2:
                    if not self.free_mode and e.phase == 3 and e.strikes % 3 == 0:
                        e.pattern = "circle"
                    elif e.strikes % 2 == 0:
                        e.pattern = "target"
                e.aim_x, e.aim_y = self.pos
                e.aim_angle = math.atan2(self.hero.y - e.y, self.hero.x - e.x)
                e.facing = direction(self.hero.x - e.x, self.hero.y - e.y)
                e.windup = e.windup_total = (
                    windup * (1 - 0.12 * (e.phase - 1)) * self.difficulty.attack_speed
                )
                e.moving = False
                continue
            if e.key == "sparring" or (e.aggro and d < reach):
                e.moving = False
                continue
            if e.returning:
                target = (e.home_x, e.home_y)
            elif e.aggro:
                target = self.pos
            elif leash > 45:
                target = (e.home_x, e.home_y)
            elif not e.large:
                target = (
                    e.home_x + (2 * abs((e.timer * 0.16) % 2 - 1) - 1) * 32,
                    e.home_y,
                )
            else:
                e.moving = False
                continue
            dx, dy = target[0] - e.x, target[1] - e.y
            length = math.hypot(dx, dy)
            e.moving = length > 8
            if e.moving:
                e.facing = direction(dx, dy)
                before = e.pos
                step = min(length, ENEMIES[e.key][-1] * dt)
                nx, ny = e.x + dx / length * step, e.y + dy / length * step
                if not blocked(nx, e.y):
                    e.x = nx
                if not blocked(e.x, ny):
                    e.y = ny
                e.moving = distance(before, e.pos) > 0.1

    @staticmethod
    def attack_radius(enemy):
        return enemy_zone(enemy).reach
