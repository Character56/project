"""Два авторских уровня, построенных из свободных тайлов."""

import math
import random
from collections import defaultdict
from dataclasses import dataclass

import arcade
from PIL import Image, ImageDraw

from .data import MAP_COLS, MAP_ROWS, NPCS, TILE, TRAINING_POS


@dataclass
class Prop:
    texture: arcade.Texture
    x: float
    y: float
    width: float
    height: float
    obstacle: bool = False
    sway: bool = False

    def draw(self, clock=0):
        if self.sway:
            arcade.draw_ellipse_filled(
                self.x + 10, self.y - 4, self.width * 0.82, 19, (27, 42, 37, 85)
            )
        arcade.draw_texture_rect(
            self.texture,
            arcade.LBWH(self.x - self.width / 2, self.y - 8, self.width, self.height),
            pixelated=True,
            angle=math.sin(clock * 1.5 + self.x * 0.025) * 1.6 if self.sway else 0,
        )


class World:
    def __init__(self, art, floor):
        self.floor = floor
        self.region = "field"
        self.map_bounds = (0, MAP_COLS * TILE, 0, MAP_ROWS * TILE)
        self.ground = arcade.SpriteList()
        self.details = arcade.SpriteList()
        self.patches = arcade.SpriteList()
        self.props = []
        self.water = (5.5 * TILE, 15 * TILE)
        self.lanterns = [
            (4.0 * TILE, 7.8 * TILE),
            (9.0 * TILE, 8 * TILE),
            (33.3 * TILE, 20 * TILE),
            (39.7 * TILE, 20 * TILE),
            (33.3 * TILE, 24 * TILE),
            (39.7 * TILE, 24 * TILE),
        ]
        self.arena = {(x, y) for x in range(33, 40) for y in range(19, 24)}
        rng = random.Random(137 + floor)
        # Основная дорога от безопасного поселения к арене.
        self.paths = set()
        for x in range(2, 34):
            for y in range(5, 8):
                if x <= 14 or x >= 21:
                    self.paths.add((x, y if x <= 14 else y + 11))
        for x in range(13, 17):
            for y in range(6, 14):
                self.paths.add((x, y))
        for x in range(14, 24):
            for y in range(12, 15):
                self.paths.add((x, y))
        for x in range(21, 25):
            for y in range(13, 19):
                self.paths.add((x, y))
        for x in range(3, 10):
            for y in range(4, 9):
                self.paths.add((x, y))
        for x in range(27, 34):
            for y in range(16, 21):
                self.paths.add((x, y))
        # Северная площадь поселения, новый маршрут к дальним руинам.
        self.paths.update((x, y) for x in range(3, 12) for y in range(8, 13))
        self.paths.update((x, y) for x in range(10, 14) for y in range(7, 11))
        self.paths.update((x, y) for x in range(25, 34) for y in range(17, 20))
        self.paths.update((x, y) for x in range(30, 34) for y in range(18, 22))
        self.paths.update(self.arena)
        self.paths.update((x, y) for x in range(26, 34) for y in range(10, 12))
        self.paths.update((x, y) for x in range(32, 35) for y in range(10, 18))
        self.paths.update((x, y) for x in range(24, 27) for y in range(11, 14))
        # Мини-карта — одна закэшированная текстура вместо десятков прямоугольников.
        mm = Image.new(
            "RGBA",
            (MAP_COLS * 4, MAP_ROWS * 4),
            (50, 79, 59) if floor == 1 else (126, 90, 54),
        )
        draw = ImageDraw.Draw(mm)
        for x, y in self.paths:
            draw.rectangle(
                (x * 4, (MAP_ROWS - y - 1) * 4, x * 4 + 3, (MAP_ROWS - y) * 4 - 1),
                fill=(153, 132, 88) if floor == 1 else (196, 146, 101),
            )
        for y in range(-7, MAP_ROWS + 7):
            for x in range(-12, MAP_COLS + 12):
                inside = 0 <= x < MAP_COLS and 0 <= y < MAP_ROWS
                if not inside:
                    tex = art.tile("TilesetField", 16, 64 if floor == 1 else 16)
                elif (x, y) in self.arena:
                    tex = art.tile("TilesetTemple", 96 if (x + y) % 3 else 112, 16)
                elif 3 <= x <= 9 and 5 <= y <= 8 or 4 <= x <= 10 and 10 <= y <= 12:
                    tex = (
                        art.tile("TilesetTemple", 96, 16)
                        if floor == 1
                        else art.tile("TilesetField", 16, 160)
                    )
                elif (x, y) in self.paths:
                    # Окрашенные тропы, отдельные края и небольшие детали.
                    if floor == 1:
                        # Autotile: мягкие травяные края дороги.
                        tx = (
                            0
                            if (x - 1, y) not in self.paths
                            else 32
                            if (x + 1, y) not in self.paths
                            else 16
                        )
                        ty = (
                            112
                            if (x, y + 1) not in self.paths
                            else 144
                            if (x, y - 1) not in self.paths
                            else 128
                        )
                        tex = art.tile("TilesetFloor", tx, ty)
                    else:
                        tx = (
                            0
                            if (x - 1, y) not in self.paths
                            else 32
                            if (x + 1, y) not in self.paths
                            else 16
                        )
                        ty = (
                            0
                            if (x, y + 1) not in self.paths
                            else 32
                            if (x, y - 1) not in self.paths
                            else 16
                        )
                        tex = art.tile("TilesetFloor", tx, ty)
                else:
                    if floor == 1:
                        tex = art.tile(
                            "TilesetFloor", rng.choice([0, 0, 0, 16, 32, 48, 64]), 192
                        )
                    else:
                        tex = art.tile("TilesetField", 16, 16)
                self.ground.append(
                    arcade.Sprite(
                        tex,
                        scale=3,
                        center_x=(x + 0.5) * TILE,
                        center_y=(y + 0.5) * TILE,
                    )
                )
                if inside and (x, y) not in self.paths and rng.random() < 0.14:
                    if floor == 1:
                        tex = art.tile(
                            "TilesetNature", rng.choice([0, 16, 32, 48, 64, 80]), 176
                        )
                    else:
                        tex = art.tile(
                            "TilesetNature", rng.choice([256, 272, 288, 304]), 288
                        )
                    spr = arcade.Sprite(
                        tex,
                        scale=2.2,
                        center_x=(x + 0.5) * TILE,
                        center_y=(y + 0.5) * TILE,
                    )
                    self.details.append(spr)

        if floor == 1:
            for x, y in [
                (2.4, 2.1),
                (8.2, 2.1),
                (16.4, 3.2),
                (21.8, 3),
                (29.2, 7.8),
                (22.5, 8.5),
                (7, 14),
                (4, 18.5),
                (10, 21),
                (18, 21),
                (30, 12),
            ]:
                tex = art.tile("TilesetField", 0, 96, 48, 48)
                self.patches.append(
                    arcade.Sprite(tex, scale=3, center_x=x * TILE, center_y=y * TILE)
                )

        def prop(sheet, crop, x, y, scale=3, block=False, sway=False):
            tex = art.tile(sheet, *crop)
            self.props.append(
                Prop(
                    tex,
                    x * TILE,
                    y * TILE,
                    crop[2] * scale,
                    crop[3] * scale,
                    block,
                    sway,
                )
            )

        # Небольшой город: дома, кузница, рыночная площадь.
        if floor == 1:
            for crop, x, y in [
                ((0, 0, 64, 48), 4, 9.3),
                ((128, 0, 64, 48), 8, 9.3),
                ((256, 0, 48, 48), 10.4, 4.0),
                ((192, 0, 64, 48), 3, 3.8),
                ((64, 0, 64, 48), 5, 13.2),
                ((128, 0, 64, 48), 10, 13.4),
            ]:
                prop("TilesetHouse", crop, x, y, 2.4, True)
            for x, y in [
                (2, 11),
                (11, 11),
                (12, 3),
                (17, 4),
                (20, 2),
                (23, 4),
                (27, 3),
                (29, 8),
                (32, 5),
                (11, 19),
                (14, 20),
                (17, 17),
                (17, 22),
                (3, 17),
                (5, 19),
                (7, 22),
                (10, 22),
                (25, 9),
                (28, 12),
                (33, 12),
                (35, 8),
                (2, 4),
                (1.5, 7),
                (1.5, 14),
                (33, 22),
                (29, 23),
                (24, 22),
                (34, 3),
                (38, 6),
                (30, 7),
                (38, 9),
                (39, 18),
                (37, 17),
                (31, 24),
                (40, 12),
                (35, 25),
                (26, 25),
                (15, 25),
                (3, 24),
            ]:
                prop(
                    "TilesetNature",
                    rng.choice(
                        [
                            (0, 0, 32, 32),
                            (32, 0, 32, 32),
                            (32, 0, 32, 32),
                            (96, 0, 32, 32),
                        ]
                    ),
                    x,
                    y,
                    3,
                    True,
                    True,
                )
            for x, y in [
                (12, 9),
                (16, 16),
                (23, 11),
                (18, 9),
                (28, 14),
                (32, 15),
                (9, 17),
                (4, 15),
            ]:
                prop("TilesetNature", (192, 96, 32, 32), x, y, 2.4, True)
            prop("TilesetWater", (0, 80, 48, 48), 5.5, 15, 4, True)
        else:
            for crop, x, y in [
                ((96, 0, 64, 48), 4, 9.3),
                ((160, 0, 96, 64), 8, 9.3),
                ((256, 0, 64, 64), 10.5, 4),
                ((48, 0, 48, 80), 3, 3.8),
                ((96, 0, 64, 48), 5, 13.3),
                ((256, 0, 64, 64), 10, 13.2),
            ]:
                prop("TilesetDesert", crop, x, y, 1.8 if crop[2] == 96 else 2.0, True)
            for x, y in [
                (2, 10),
                (10, 14),
                (13, 3),
                (19, 3),
                (23, 4),
                (28, 5),
                (32, 8),
                (11, 18),
                (14, 20),
                (17, 17),
                (3, 17),
                (5, 20),
                (9, 22),
                (24, 9),
                (28, 12),
                (34, 13),
                (34, 23),
                (28, 23),
                (24, 22),
                (18, 22),
                (38, 6),
                (30, 7),
                (38, 9),
                (39, 18),
                (37, 17),
                (31, 24),
                (40, 12),
                (35, 25),
                (26, 25),
                (15, 25),
                (3, 24),
            ]:
                prop(
                    "TilesetDesert",
                    rng.choice([(160, 64, 64, 48), (160, 112, 64, 48)]),
                    x,
                    y,
                    2,
                    True,
                    True,
                )
            for x, y in [
                (12, 9),
                (16, 16),
                (23, 11),
                (18, 9),
                (28, 14),
                (32, 15),
                (9, 17),
            ]:
                prop("TilesetNature", (256, 128, 32, 32), x, y, 2.4, True)
            prop("TilesetDesert", (272, 112, 48, 48), 5.5, 15, 3, True)
        # Линия кромки мира, не перекрывающая проходы.
        for x in range(1, MAP_COLS, 3):
            prop(
                "TilesetNature",
                (0, 0, 32, 32) if floor == 1 else (256, 128, 32, 32),
                x,
                MAP_ROWS - 1,
                2.7,
                True,
            )

        for x, y in (
            [(x, -1.2) for x in range(-10, MAP_COLS + 12, 3)]
            + [(x, MAP_ROWS + 0.5) for x in range(-10, MAP_COLS + 12, 3)]
            + [(-1.5, y) for y in range(1, MAP_ROWS, 3)]
            + [(MAP_COLS + 1.5, y) for y in range(1, MAP_ROWS, 3)]
        ):
            if floor == 1:
                prop(
                    "TilesetNature",
                    rng.choice([(0, 0, 32, 32), (32, 0, 32, 32), (96, 0, 32, 32)]),
                    x,
                    y,
                    3.8,
                    False,
                    True,
                )
            else:
                prop("TilesetDesert", (160, 64, 64, 48), x, y, 2, False, True)
        # Архитектурные акценты: ворота арены, колонны, ящики рынка.
        for x, y in [(33.3, 20), (39.7, 20), (33.3, 24), (39.7, 24)]:
            prop("TilesetTemple", (0, 0, 16, 48), x, y, 2.4, True)
        for x, y in [(3.3, 7.7), (9.5, 7.7), (9.5, 4.7), (5.4, 4.2)]:
            prop("TilesetElement", (0, 0, 16, 16), x, y, 2, True)
        for x, y in [(3.1, 8.5), (9.7, 8.5), (10.2, 6.6)]:
            prop("TilesetElement", (16, 0, 16, 16), x, y, 2, True)
        if floor == 1:
            for x, y in [
                (10.5, 10.4),
                (12.2, 14.4),
                (18.1, 17.4),
                (23.6, 20.0),
                (29.2, 10.9),
                (5.6, 19.5),
                (7.7, 17.7),
                (18, 3.8),
                (2.7, 15.8),
                (32.4, 11.0),
            ]:
                prop("TilesetNature", (32, 160, 16, 16), x, y, 3, False, True)
        else:
            for x, y in [(13, 11), (18, 17), (24, 19), (31, 12), (6, 20), (11, 3)]:
                prop("TilesetTemple", (0, 0, 16, 48), x, y, 2, True)
        # Мелкие камни, цветы и веточки вдоль троп.
        for x, y in sorted(self.paths):
            if (x, y) not in self.arena and rng.random() < 0.12:
                crop = (0, 0, 16, 16) if floor == 1 else (128, 0, 16, 16)
                tex = art.tile("TilesetFloorDetail", *crop)
                self.details.append(
                    arcade.Sprite(
                        tex,
                        scale=1.5,
                        center_x=(x + 0.5) * TILE,
                        center_y=(y + 0.5) * TILE,
                    )
                )

        # У входа в учебный двор освобождаем сам подход от листьев и веток.
        self.props = [
            p
            for p in self.props
            if not (
                p.sway
                and abs(p.x - TRAINING_POS[0]) < 66
                and TRAINING_POS[1] - 34 < p.y < TRAINING_POS[1] + 35
            )
        ]
        # Пространственный индекс: проверяем только препятствия у нужной клетки.
        self.obstacles = defaultdict(list)
        for p in self.props:
            if p.obstacle:
                tx, ty = round(p.x / TILE * 4), round((MAP_ROWS - p.y / TILE) * 4)
                draw.rectangle(
                    (tx - 1, ty - 1, tx + 1, ty + 1),
                    fill=(31, 56, 46, 255) if floor == 1 else (99, 68, 43, 255),
                )
                for ix in range(int((p.x - 45) // TILE), int((p.x + 45) // TILE) + 1):
                    for iy in range(
                        int((p.y - 20) // TILE), int((p.y + 34) // TILE) + 1
                    ):
                        self.obstacles[ix, iy].append(p)
        self.map_texture = arcade.Texture(mm)

    def npc_poses(self, clock):
        # Торговцы стоят на месте, наставник и путник ходят по прямым участкам,
        # меняя направление только в конце маршрута.
        for kind, name, role, x, y in NPCS:
            if kind == "kai":
                offset, facing = self.patrol(clock, 25, 12)
                yield kind, name, role, x * TILE + offset, y * TILE, facing, True
            else:
                yield kind, name, role, x * TILE, y * TILE, 0, False
        offset, facing = self.patrol(clock + 2, 70, 18)
        yield (
            "traveler",
            "Путник",
            "Житель",
            7.3 * TILE + offset,
            11.4 * TILE,
            facing,
            True,
        )

    @staticmethod
    def patrol(clock, half, speed):
        phase = clock * speed % (4 * half)
        if phase < 2 * half:
            return phase - half, 2
        return 3 * half - phase, 1

    def npc_positions(self, clock):
        return [pose[:5] for pose in self.npc_poses(clock)]

    def blocked(self, x, y):
        if abs(x - self.water[0]) < 62 and self.water[1] + 15 < y < self.water[1] + 112:
            return True
        return any(
            abs(x - p.x) < min(p.width * 0.32, 45)
            and p.y - 20 < y < p.y + min(p.height * 0.25, 34)
            for p in self.obstacles.get((int(x // TILE), int(y // TILE)), ())
        )

    def draw_ground(self, clock=0):
        self.ground.draw(pixelated=True)
        self.patches.draw(pixelated=True)
        # Пульсация листвы оставлена на больших видимых объектах.
        # Мелкие детали — статический батч, без обновления десятков углов за кадр.
        self.details.draw(pixelated=True)
