"""Изолированные помещения: зал стража и учебный двор."""

import math

import arcade
from PIL import Image, ImageDraw

from .data import ARENA_BOUNDS, BOSS_POS, TILE
from .world import Prop


class RoomWorld:
    """Совместим с World, но содержит только локальную сцену без полевых NPC."""

    def __init__(self, art, floor, region):
        self.floor, self.region = floor, region
        self.ground = arcade.SpriteList()
        self.props = []
        self.water = None
        self.map_bounds = ARENA_BOUNDS
        left, right, bottom, top = self.map_bounds
        cols, rows = int((right - left) / TILE), int((top - bottom) / TILE)
        training = region == "training"
        self.lanterns = [
            (left + 65, bottom + 80),
            (right - 65, bottom + 80),
            (left + 65, top - 100),
            (right - 65, top - 100),
        ]
        for row in range(rows):
            for col in range(cols):
                border = row in (0, rows - 1) or col in (0, cols - 1)
                tex = art.tile("TilesetTemple", 96 if (row + col) % 3 else 112, 16)
                sprite = arcade.Sprite(
                    tex,
                    scale=3,
                    center_x=left + (col + 0.5) * TILE,
                    center_y=bottom + (row + 0.5) * TILE,
                )
                sprite.color = (
                    ((108, 91, 73) if border else (194, 169, 132))
                    if training
                    else (
                        (64, 69, 83)
                        if border
                        else (123, 143, 151)
                        if floor == 1
                        else (154, 112, 92)
                    )
                )
                self.ground.append(sprite)
        # Архитектурная рамка за пределами прохода; не мешает дуэли.
        for x in (left + 24, right - 24):
            for y in (bottom + 20, bottom + TILE * 5, bottom + TILE * 10, top - 50):
                tex = art.tile("TilesetTemple", 0, 0, 16, 48)
                self.props.append(Prop(tex, x, y, 40, 120, False, False))
        if not training:
            tex = art.tile("TilesetTemple", 192, 96, 80, 80)
            self.props.append(
                Prop(tex, (left + right) / 2, top - 24, 180, 180, False, False)
            )
        mm = Image.new(
            "RGBA",
            (cols * 6, rows * 6),
            (82, 99, 105) if not training else (148, 119, 76),
        )
        draw = ImageDraw.Draw(mm)
        draw.rectangle(
            (0, 0, mm.width - 1, mm.height - 1), outline=(35, 46, 54), width=3
        )
        if not training:
            cx = (BOSS_POS[0] - left) / (right - left) * mm.width
            cy = (top - BOSS_POS[1]) / (top - bottom) * mm.height
            draw.ellipse(
                (cx - 14, cy - 14, cx + 14, cy + 14), outline=(196, 167, 105), width=1
            )
        self.map_texture = arcade.Texture(mm)

    def npc_poses(self, clock):
        return ()

    def npc_positions(self, clock):
        return ()

    def blocked(self, x, y):
        left, right, bottom, top = self.map_bounds
        return not (left + 35 < x < right - 35 and bottom + 28 < y < top - 48)

    def draw_ground(self, clock=0):
        self.ground.draw(pixelated=True)
        l, r, b, t = self.map_bounds
        accent = (194, 155, 90, 160) if self.region == "arena" else (160, 116, 69, 150)
        arcade.draw_rect_outline(
            arcade.LBWH(l + 42, b + 35, r - l - 84, t - b - 88), accent, 3
        )
        if self.region == "arena":
            x, y = BOSS_POS
            for radius in (168, 190):
                arcade.draw_circle_outline(x, y, radius, accent, 2, num_segments=64)
            for i in range(8):
                a = i * math.tau / 8
                px, py = x + 177 * math.cos(a), y + 177 * math.sin(a)
                arcade.draw_polygon_filled(
                    ((px, py + 6), (px + 6, py), (px, py - 6), (px - 6, py)), accent
                )
        else:
            from .data import TRAINING_TARGETS

            for x, y in TRAINING_TARGETS:
                arcade.draw_circle_outline(x, y, 82, accent, 2, num_segments=32)
                arcade.draw_circle_outline(x, y, 92, accent, 1, num_segments=32)
