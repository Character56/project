"""Мир: слои спрайтов, видимые объекты, предвестники удара и эффекты."""

import math

import arcade

from .battle_art import (
    draw_shield,
    draw_weapon,
    enemy_warning,
    parry_visual,
)
from .combat import enemy_zone
from .data import ARENA_EXIT, ENTRANCE_POS, TRAINING_POS
from .items import ITEMS
from .model import CHESTS, ENEMIES, GATE_POS, distance
from .theme import CH, CW, GOLD, RED, TEAL, TEXT, H, W, box, rounded
from .transitions import draw_transition, transition_label
from .vfx import ability_effect as hero_effect


class Renderer:
    def draw_actor(
        self,
        kind,
        x,
        y,
        direction,
        frame,
        moving=True,
        attack=False,
        hit=False,
        alpha=255,
    ):
        if kind in ("dummy", "sparring"):
            self.draw_training_target(kind, x, y, hit, alpha)
            return
        tex, scale = self.art.actor(kind, direction, frame, moving, attack, hit)
        width, height = tex.width * scale, tex.height * scale
        anchor = 14
        shadow_width = width * 0.64
        if kind in ("guardian", "mini_guard"):
            shadow_width = width * 0.40
            if attack:
                anchor += 9 * scale
        arcade.draw_ellipse_filled(
            x, y - 5, shadow_width, 12 if width < 100 else 20, (14, 30, 31, 100)
        )
        tint = arcade.color.LIGHT_SALMON if hit else arcade.color.WHITE
        arcade.draw_texture_rect(
            tex,
            arcade.LBWH(x - width / 2, y - anchor, width, height),
            pixelated=True,
            alpha=alpha,
            color=tint,
        )

    def draw_training_target(self, kind, x, y, hit, alpha):
        # Оригинальный деревянный манекен; щит отличает спарринговую цель.
        wood = (219, 170, 114, alpha) if hit else (160, 111, 67, alpha)
        arcade.draw_ellipse_filled(x, y - 4, 38, 12, (12, 18, 23, 100))
        arcade.draw_rect_filled(arcade.LBWH(x - 5, y - 7, 10, 42), wood)
        arcade.draw_rect_filled(
            arcade.LBWH(x - 22, y + 21, 44, 9), (111, 75, 47, alpha)
        )
        arcade.draw_rect_filled(arcade.LBWH(x - 12, y + 30, 24, 17), wood)
        arcade.draw_circle_filled(
            x,
            y + 21,
            15,
            (58, 85, 96, alpha) if kind == "sparring" else (196, 136, 68, alpha),
            num_segments=12,
        )
        arcade.draw_circle_outline(
            x, y + 21, 12, (235, 208, 158, alpha), 2, num_segments=12
        )
        arcade.draw_circle_filled(x, y + 21, 4, (238, 214, 162, alpha), num_segments=8)

    def render_world(self, menu=False):
        self.world.draw_ground(0 if self.reduced else self.clock)
        cam = self.menu_camera if menu else self.camera
        cx, cy = cam.position
        halfw, halfh = (W / 2, H / 2) if menu else (CW / 2, CH / 2)

        def visible(x, y, pad=180):
            return abs(x - cx) < halfw + pad and abs(y - cy) < halfh + pad

        field = self.session.region == "field" or menu
        transitions = []
        if not menu:
            if field:
                active = self.hero.floor in self.hero.cleared or self.hero.floor == 2
                arena_open = self.hero.level >= self.session.boss_level
                transitions = [
                    (
                        "gate",
                        GATE_POS,
                        active,
                        ("На этаж 2" if self.hero.floor == 1 else "На этаж 1")
                        if active
                        else "Врата запечатаны",
                    ),
                    (
                        "arena",
                        ENTRANCE_POS,
                        arena_open,
                        "Зал стража"
                        if arena_open
                        else f"Зал • ур. {self.session.boss_level}",
                    ),
                    ("training", TRAINING_POS, True, "Учебный двор"),
                ]
            else:
                transitions = [("exit", ARENA_EXIT, True, "Выход")]
            for e in self.session.enemies:
                if not e.dead and e.windup > 0 and visible(e.x, e.y):
                    enemy_warning(e, enemy_zone(e))
        actors = [
            (pos[1] + 13, "transition", (kind, pos, active, label))
            for kind, pos, active, label in transitions
            if visible(*pos)
        ]
        if not menu:
            actors.append((self.hero.y, "hero", self.hero))
        actors += [
            (e.y, "enemy", e)
            for e in self.session.enemies
            if (not e.dead or e.death > 0)
            and visible(e.x, e.y)
            and not (menu and e.large)
        ]
        actors += [
            (pose[4], "npc", pose)
            for pose in self.world.npc_poses(self.clock)
            if visible(pose[3], pose[4])
        ]
        actors += [
            (p.y, "prop", p)
            for p in self.world.props
            if abs(p.x - cx) < halfw + p.width / 2 + 20
            and p.y - 20 < cy + halfh
            and p.y + p.height > cy - halfh
        ]
        for i, (x, y) in enumerate(CHESTS if field else ()):
            if visible(x, y):
                actors.append((y, "chest", (i, x, y)))
        for _, kind, obj in sorted(actors, key=lambda item: -item[0]):
            if kind == "transition":
                gate_kind, pos, active, name = obj
                draw_transition(gate_kind, *pos, self.clock, active, self.reduced)
                transition_label(self, pos, active, name)
            elif kind == "prop":
                obj.draw(self.clock)
            elif kind == "chest":
                i, x, y = obj
                opened = f"{self.hero.floor}:{i}" in self.hero.opened
                tex = self.art.chest(opened)
                if not opened:
                    arcade.draw_ellipse_filled(x, y, 43, 17, (233, 195, 99, 55))
                    glow = math.sin(self.clock * 3 + i) * 3
                    arcade.draw_circle_filled(
                        x + 10, y + 38 + glow, 3, GOLD, num_segments=4
                    )
                arcade.draw_texture_rect(
                    tex, arcade.LBWH(x - 24, y - 6, 48, 42), pixelated=True
                )
            elif kind == "hero":
                s = self.session
                arcade.draw_ellipse_outline(
                    obj.x, obj.y - 4, 38, 15, (230, 202, 130, 200), 2
                )
                if s.dash_time > 0:
                    for i in range(1, 4):
                        tx = obj.x - s.dash_vector[0] * i * 21
                        ty = obj.y - s.dash_vector[1] * i * 21
                        self.draw_actor(
                            obj.role["actor"],
                            tx,
                            ty,
                            s.facing,
                            int(self.clock * 10),
                            True,
                            alpha=80 - i * 15,
                        )
                if (
                    not self.reduced
                    and s.swing > 0
                    and s.attack_effect == "comet"
                    and s.attack_zone
                ):
                    z = s.attack_zone
                    alpha = round(135 * s.swing / s.swing_duration)
                    for i in range(1, 4):
                        d = z.reach * i / 4
                        self.draw_actor(
                            obj.role["actor"],
                            z.x + math.cos(z.angle) * d,
                            z.y + math.sin(z.angle) * d,
                            s.facing,
                            0,
                            True,
                            alpha=max(0, alpha - i * 18),
                        )
                frame = (
                    int((1 - s.swing / s.swing_duration) * 4)
                    if s.swing > 0
                    else int(self.clock * 10)
                )
                weapon = ITEMS.get(obj.equipment.get("weapon", "sword"), ITEMS["sword"])
                if s.facing == 3:
                    draw_weapon(self.art.item(weapon.icon), s, obj.x, obj.y, self.clock)
                self.draw_actor(
                    obj.role["actor"],
                    obj.x,
                    obj.y,
                    s.facing,
                    frame,
                    s.moving or s.dash_time > 0,
                    s.swing > 0,
                )
                if s.facing != 3:
                    draw_weapon(self.art.item(weapon.icon), s, obj.x, obj.y, self.clock)
                if s.parry_time > 0 or s.counter_time > 0:
                    parry_visual(s)
                if s.shield > 0:
                    draw_shield(obj.x, obj.y, self.clock, s.shield)
                elif s.invincible > 0:
                    arcade.draw_circle_outline(
                        obj.x, obj.y + 8, 26, (*TEAL, 150), 2, num_segments=28
                    )
            elif kind == "enemy":
                if obj.dead:
                    alpha = int(255 * obj.death / 0.65)
                    self.draw_actor(
                        obj.key,
                        obj.x,
                        obj.y,
                        obj.facing,
                        0,
                        False,
                        hit=True,
                        alpha=max(0, min(255, alpha)),
                    )
                    continue
                self.draw_actor(
                    obj.key,
                    obj.x,
                    obj.y,
                    obj.facing,
                    min(3, int((1 - obj.windup / max(0.01, obj.windup_total)) * 4))
                    if obj.windup > 0
                    else int(self.clock * 6),
                    obj.moving,
                    obj.large and obj.windup > 0,
                    obj.flash > 0,
                )
                if obj.windup > 0 and obj.pattern in ("line", "cone"):
                    mark_y = obj.y + (105 if obj.large else 43)
                    points = (
                        (obj.x, mark_y + 8),
                        (obj.x + 7, mark_y),
                        (obj.x, mark_y - 8),
                        (obj.x - 7, mark_y),
                    )
                    arcade.draw_polygon_filled(points, (119, 218, 250, 230))
                    arcade.draw_polygon_outline(points, (230, 250, 255, 255), 1)
                if obj.phase_shift > 0:
                    radius = 75 + 15 * math.sin(self.clock * 9)
                    arcade.draw_circle_outline(
                        obj.x,
                        obj.y + 20,
                        radius,
                        (242, 204, 120, 190),
                        4,
                        num_segments=36,
                    )
                    self.label(
                        "Печать", obj.x, obj.y + 115, 11, GOLD, center=True, bold=True
                    )
                elif obj.stagger > 0:
                    arcade.draw_ellipse_outline(
                        obj.x, obj.y + 4, 56, 22, (139, 224, 255, 190), 2
                    )
                if not menu and (
                    distance(self.session.pos, obj.pos) < 175 or obj.large or not field
                ):
                    y = obj.y + (135 if obj.boss else 105 if obj.mini else 43)
                    w = 90 if obj.large else 42
                    box(obj.x - w / 2, y, w, 6, (24, 32, 31))
                    box(
                        obj.x - w / 2 + 1,
                        y + 1,
                        (w - 2) * max(0, obj.hp / obj.max_hp),
                        4,
                        RED,
                    )
                    if (
                        obj.key in ("dummy", "sparring")
                        or obj.mini
                        or (obj.boss and distance(self.session.pos, obj.pos) >= 340)
                    ):
                        name = ENEMIES[obj.key][0]
                        width = max(102, len(name) * 9 + 20)
                        rounded(
                            obj.x - width / 2, y + 8, width, 23, (12, 25, 30, 215), r=5
                        )
                        self.label(
                            name, obj.x, y + 19, 11, TEXT, center=True, bold=True
                        )
                        if obj.boss and self.hero.level < self.session.boss_level:
                            self.label(
                                f"Ур. {self.session.boss_level}",
                                obj.x,
                                y + 34,
                                11,
                                GOLD,
                                center=True,
                            )
            else:
                key, name, _role, x, y, direction, moving = obj
                self.draw_actor(key, x, y, direction, int(self.clock * 6), moving)
                if not menu:
                    label_width = max(40, len(name) * 7 + 12)
                    rounded(
                        x - label_width / 2,
                        y + 32,
                        label_width,
                        22,
                        (14, 30, 34, 205),
                        r=5,
                    )
                    self.label(name, x, y + 43, 11, TEXT, center=True, bold=True)
                    if key == "kai" and self.hero.quest.get(
                        str(self.hero.floor), 0
                    ) in (0, 4, 5, 7, 9, 11):
                        self.label("!", x, y + 65, 20, GOLD, center=True, bold=True)
        if self.world.water is not None and visible(*self.world.water):
            wx, wy = self.world.water
            for i in range(4):
                t = (self.clock * 0.45 + i * 0.25) % 1
                arcade.draw_ellipse_outline(
                    wx + (i % 2 - 0.5) * 35,
                    wy + 43 + 12 * i,
                    20 + 32 * t,
                    6 + 9 * t,
                    (225, 255, 255, int(115 * (1 - t))),
                    1,
                    num_segments=24,
                )
        if not menu:
            s = self.session
            hero_effect(s, self.reduced)
            self.effects.draw(self.reduced)
            for f in self.floaters:
                self.label(
                    f.text,
                    f.x,
                    f.y + f.age * 42 + 20,
                    15 if f.kind != "loot" else 12,
                    RED
                    if f.kind == "hurt"
                    else GOLD
                    if f.kind in ("damage", "loot")
                    else TEAL,
                    center=True,
                    bold=True,
                )
        # Падающие листья / пыль и светлячки — не видео, а лёгкие частицы мира.
        for i in range(
            (5 if self.reduced else 12) if field else (0 if self.reduced else 8)
        ):
            x = (
                cx
                - halfw
                + (i * 91 + self.clock * (15 if self.world.floor == 2 else 8))
                % (halfw * 2)
            )
            y = (
                cy
                - halfh
                + (i * 79 + math.sin(self.clock * 0.7 + i) * 27 - self.clock * 5)
                % (halfh * 2)
            )
            color = (
                (245, 217, 154, 95) if self.world.floor == 2 else (248, 241, 172, 110)
            )
            arcade.draw_circle_filled(x, y, 2 if i % 4 else 3, color, num_segments=4)
        if field and not menu and self.night > 0:
            box(
                cx - halfw,
                cy - halfh,
                halfw * 2,
                halfh * 2,
                (12, 24, 64, int(self.night * 100)),
            )
            for x, y in self.world.lanterns:
                if visible(x, y):
                    for radius, alpha in ((46, 13), (30, 24), (12, 90)):
                        arcade.draw_circle_filled(
                            x,
                            y + 15,
                            radius,
                            (255, 177, 73, int(alpha * self.night)),
                            num_segments=24,
                        )
