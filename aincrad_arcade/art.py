"""Загрузка и кэширование пиксельных текстур. Один атлас на весь сеанс."""

from pathlib import Path

import arcade
import pyglet
from PIL import Image

ASSETS = Path(__file__).resolve().parents[1] / "assets"


class Art:
    def __init__(self):
        self.sheets = {}
        self.textures = {}
        self.mirrors = {}
        for name in ("body", "bold", "title"):
            pyglet.font.add_file((ASSETS / "fonts" / f"{name}.ttf").read_bytes())

    def cut(self, filename, x, y, w, h):
        key = (filename, x, y, w, h)
        if key not in self.textures:
            if filename not in self.sheets:
                self.sheets[filename] = arcade.load_spritesheet(ASSETS / filename)
            self.textures[key] = self.sheets[filename].get_texture(
                arcade.LBWH(x, y, w, h)
            )
        return self.textures[key]

    def tile(self, sheet, x, y, w=16, h=16):
        return self.cut(f"tiles/{sheet}.png", x, y, w, h)

    def portrait(self, kind):
        key = kind + "_portrait"
        if key not in self.textures:
            self.textures[key] = arcade.load_texture(
                ASSETS / "actors" / f"{kind}_face.png"
            )
        return self.textures[key]

    def dialogue_portrait(self, kind):
        """Сглаженный квадратный портрет, кадрируется один раз из исходника."""
        key = ("dialogue", kind)
        if key not in self.textures:
            filename = f"portraits/{kind}.png"
            if not (ASSETS / filename).is_file():
                return self.portrait(kind)
            with Image.open(ASSETS / filename) as image:
                l, t, r, b = image.convert("RGBA").getchannel("A").getbbox()
                side = min(image.width, image.height, max(r - l, round((b - t) * 0.66)))
                x = max(0, min(image.width - side, (l + r - side) // 2))
                y = max(0, min(image.height - side, t - 8))
            self.textures[key] = self.cut(filename, x, y, side, side)
        return self.textures[key]

    def face_portrait(self, kind):
        """Крупный план для компактного HUD, без растягивания рисунка."""
        key = ("face", kind)
        if key not in self.textures:
            filename = f"portraits/{kind}.png"
            if not (ASSETS / filename).is_file():
                return self.portrait(kind)
            with Image.open(ASSETS / filename) as image:
                l, t, r, b = image.convert("RGBA").getchannel("A").getbbox()
                side = min(image.width, image.height, max(120, round((b - t) * 0.30)))
                # Центр головы определяем по верхней части непрозрачного силуэта.
                head = (
                    image.convert("RGBA")
                    .getchannel("A")
                    .crop((0, t, image.width, min(image.height, t + side // 2)))
                    .getbbox()
                )
                center = (head[0] + head[2]) / 2 if head else (l + r) / 2
                x = max(0, min(image.width - side, round(center - side / 2)))
                y = max(0, min(image.height - side, t - 6))
            self.textures[key] = self.cut(filename, x, y, side, side)
        return self.textures[key]

    def draw_bust(self, kind, x, y, w, h):
        texture = self.dialogue_portrait(kind)
        # Сохраняем пропорции, даже если исходник не квадратный.
        scale = min(w / texture.width, h / texture.height)
        tw, th = texture.width * scale, texture.height * scale
        arcade.draw_texture_rect(
            texture,
            arcade.LBWH(x + (w - tw) / 2, y + (h - th) / 2, tw, th),
            pixelated=False,
        )

    def item(self, kind):
        key = "item_" + kind
        if key not in self.textures:
            self.textures[key] = arcade.load_texture(ASSETS / "items" / f"{kind}.png")
        return self.textures[key]

    def chest(self, opened):
        return self.cut("items/chest.png", 16 if opened else 0, 0, 16, 14)

    def mirror(self, texture, direction):
        if direction != 1:
            return texture
        key = id(texture)
        if key not in self.mirrors:
            self.mirrors[key] = texture.flip_left_right()
        return self.mirrors[key]

    def actor(self, kind, direction, frame, moving=True, attack=False, hit=False):
        if kind in ("guardian", "mini_guard"):
            # У рыцарей кадр целиком 96×48 (не две части 48×48).
            # Для атаки существует отдельный кадр 96×96 на каждую сторону.
            scale = 3.1 if kind == "guardian" else 2.1
            if attack:
                side = "Left" if direction == 1 else "Right"
                return self.cut(
                    f"actors/{kind}/Attack{side}.png", (frame % 4) * 96, 0, 96, 96
                ), scale
            name = "Hit" if hit else "Walk" if moving else "Idle"
            count = 4 if hit else 6
            tex = self.cut(f"actors/{kind}/{name}.png", (frame % count) * 96, 0, 96, 48)
            # У крупного рыцаря нет отдельных спрайтов спины; сохраняем
            # вид спереди, вместо вращения целого изображения.
            return self.mirror(tex, direction), scale
        if kind == "mini_slime":
            name = "Hit" if hit else "Jump" if moving else "Idle"
            count = 13 if moving and not hit else 5
            tex = self.cut(
                f"actors/mini_slime/{name}.png", (frame % count) * 62, 0, 62, 52
            )
            return self.mirror(tex, direction), 2.25
        if kind == "cyclops":
            name = "Hit" if hit else "Walk" if moving else "Idle"
            count = 3 if hit else 6 if moving else 5
            tex = self.cut(
                f"actors/cyclops/{name}.png", (frame % count) * 50, 0, 50, 50
            )
            return self.mirror(tex, direction), 3.5
        # Ninja Adventure: столбцы — вниз, вверх, влево, вправо.
        # Строки 0–3 — кадры ходьбы. Направление не зависит от времени.
        col = (0, 2, 3, 1)[direction]
        row = frame % 4 if moving else 0
        if kind in ("hero", "duelist", "warden") and attack:
            row = 4 + min(1, max(0, frame) // 2)
        return self.cut(f"actors/{kind}.png", col * 16, row * 16, 16, 16), 3.0
