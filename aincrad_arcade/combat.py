"""Параметры сложности и геометрия атак. Не зависят от Arcade."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Difficulty:
    hp: float
    damage: float
    energy_regen: float
    attack_speed: float
    heal_cooldown: float
    hero_power: float


NORMAL = Difficulty(1.65, 1.55, 9, 0.94, 4.2, 1.0)
FREE = Difficulty(0.78, 0.55, 19, 1.35, 0.9, 1.18)


@dataclass(frozen=True)
class Zone:
    """Общая форма для расчёта попадания и визуального предвестника."""

    kind: str
    x: float
    y: float
    reach: float
    angle: float = 0
    width: float = 0

    def contains(self, point, margin=0):
        dx, dy = point[0] - self.x, point[1] - self.y
        if self.kind == "circle":
            return math.hypot(dx, dy) <= self.reach + margin
        forward = dx * math.cos(self.angle) + dy * math.sin(self.angle)
        lateral = -dx * math.sin(self.angle) + dy * math.cos(self.angle)
        if self.kind == "line":
            return (
                -margin <= forward <= self.reach + margin
                and abs(lateral) <= self.width + margin
            )
        if math.hypot(dx, dy) <= margin + 10:
            return True
        return (
            math.hypot(dx, dy) <= self.reach + margin
            and abs(math.atan2(lateral, forward)) <= self.width
        )


# Цвет, геометрия, дальность, полуширина (линия: пиксели; сектор: радианы), задержка.
PATTERNS = {
    "slime": ((102, 222, 164), "circle", 65, 0, 0.56),
    "fungus": ((181, 220, 91), "target", 70, 0, 0.83),
    "bat": ((173, 151, 247), "cone", 92, 0.63, 0.49),
    "snake": ((235, 206, 103), "line", 123, 23, 0.62),
    "eye": ((231, 139, 236), "target", 83, 0, 0.77),
    "spider": ((155, 201, 255), "circle", 77, 0, 0.63),
    "guardian": ((239, 117, 97), "cone", 161, 1.05, 0.91),
    "cyclops": ((255, 158, 90), "target", 108, 0, 0.93),
    "mini_slime": ((106, 226, 189), "circle", 105, 0, 0.79),
    "mini_guard": ((115, 193, 252), "line", 150, 42, 0.78),
    "sparring": ((118, 216, 225), "cone", 110, 0.95, 0.9),
    "dummy": ((188, 148, 97), "circle", 0, 0, 1),
}


def enemy_zone(enemy):
    _, shape, reach, width, _ = PATTERNS[enemy.key]
    boost = 1.0 + 0.12 * (enemy.phase - 1)
    if enemy.pattern == "target":
        return Zone("circle", enemy.aim_x, enemy.aim_y, reach * boost)
    return Zone(
        enemy.pattern if enemy.pattern in ("line", "cone", "circle") else shape,
        enemy.x,
        enemy.y,
        reach * boost,
        enemy.aim_angle,
        width or (0.95 if enemy.pattern == "cone" else 32),
    )


def direction(dx, dy):
    return (2 if dx > 0 else 1) if abs(dx) > abs(dy) else (3 if dy > 0 else 0)
