"""Малые частицы боя; ограниченный пул, нет выделения текстур в игровом цикле."""

import math
import random
from dataclasses import dataclass

import arcade

from .battle_art import enemy_impact
from .combat import PATTERNS, Zone
from .theme import GOLD, RED, TEAL
from .vfx import SKILL_COLORS, ability_impact


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    total: float
    color: tuple
    size: float
    shard: bool = False
    angle: float = 0


class Effects:
    def __init__(self):
        self.particles = []
        self.impacts = []
        self.breaks = []
        self.rng = random.Random(741)

    def clear(self):
        self.particles.clear()
        self.impacts.clear()
        self.breaks.clear()

    def impact(self, effect, zone: Zone):
        duration = 0.62 if effect in ("starfall", "bastion") else 0.32
        self.impacts.append([effect, zone, duration, duration])
        self.impacts = self.impacts[-8:]

    def burst(self, x, y, kind, effect=""):
        color = {
            "damage": GOLD,
            "death": TEAL,
            "hurt": RED,
            "enemy_burst": RED,
            "dash": TEAL,
            "parry": (145, 225, 255),
            "parry_ready": (145, 225, 255),
            "dodge": TEAL,
            "phase": GOLD,
            "skill_impact": GOLD,
        }.get(kind, TEAL)
        if effect in SKILL_COLORS:
            color = SKILL_COLORS[effect]
        elif effect in PATTERNS:
            color = PATTERNS[effect][0]
        shattered = kind == "death"
        large = effect in ("guardian", "cyclops", "mini_guard", "mini_slime")
        n = (
            (46 if large else 28)
            if shattered
            else 24
            if kind == "skill_impact"
            else 18
            if kind == "parry"
            else 12
            if kind == "enemy_burst"
            else 6
        )
        if shattered:
            self.breaks.append([x, y, color, 0.65, 76 if large else 42])
            self.breaks = self.breaks[-8:]
        for _ in range(n):
            angle = self.rng.uniform(0, math.tau)
            speed = self.rng.uniform(45, 205 if shattered else 150)
            life = self.rng.uniform(0.25, 0.9 if shattered else 0.60)
            self.particles.append(
                Particle(
                    x,
                    y,
                    math.cos(angle) * speed,
                    math.sin(angle) * speed,
                    life,
                    life,
                    color,
                    self.rng.uniform(3, 7) if shattered else self.rng.uniform(2, 4),
                    shattered,
                    angle,
                )
            )
        self.particles = self.particles[-144:]

    def update(self, dt):
        for p in self.particles:
            p.life -= dt
            p.angle += dt * 4
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.vx *= max(0, 1 - 2 * dt)
            p.vy *= max(0, 1 - 2 * dt)
        self.particles = [p for p in self.particles if p.life > 0]
        for item in self.breaks:
            item[3] -= dt
        self.breaks = [item for item in self.breaks if item[3] > 0]
        for impact in self.impacts:
            impact[2] -= dt
        self.impacts = [impact for impact in self.impacts if impact[2] > 0]

    def draw(self, reduced=False):
        for effect, zone, life, total in self.impacts:
            progress = max(0.03, 1 - life / total)
            if effect in ("starfall", "bastion"):
                ability_impact(effect, zone, progress, reduced)
            elif effect in PATTERNS:
                enemy_impact(effect, zone, progress, reduced)
        for x, y, color, life, radius in self.breaks:
            t = 1 - life / 0.65
            arcade.draw_circle_outline(
                x,
                y,
                max(2, radius * t),
                (*color, int(185 * (1 - t))),
                2,
                num_segments=24,
            )
        for p in self.particles:
            if p.shard:
                points = [
                    (
                        p.x + math.cos(p.angle + i * math.pi / 2) * p.size,
                        p.y + math.sin(p.angle + i * math.pi / 2) * p.size,
                    )
                    for i in range(4)
                ]
                arcade.draw_polygon_filled(
                    points, (*p.color, int(255 * p.life / p.total))
                )
                continue
            arcade.draw_circle_filled(
                p.x,
                p.y,
                p.size,
                (*p.color, int(255 * p.life / p.total)),
                num_segments=6,
            )
