"""Цвета и компактный кэш UI-компонентов с градиентом."""

from functools import lru_cache

import arcade
from PIL import Image, ImageDraw

W, H = 1280, 720
VX, VY, VW, VH = 0, 0, W, H
CW, CH = 1120, 630
BG = (19, 14, 25)
PANEL = (31, 24, 40, 246)
CARD = (42, 32, 52, 247)
BORDER = (112, 88, 124)
TEXT = (244, 236, 228)
MUTED = (196, 180, 193)
GOLD = (239, 191, 131)
TEAL = (111, 215, 190)
RED = (225, 105, 104)


def box(x, y, w, h, color, edge=None):
    if w <= 0 or h <= 0:
        return
    arcade.draw_rect_filled(arcade.LBWH(x, y, w, h), color)
    if edge:
        arcade.draw_rect_outline(arcade.LBWH(x + 0.5, y + 0.5, w - 1, h - 1), edge, 1)


@lru_cache(maxsize=192)
def panel_texture(w, h, color, edge, r, shadow):
    """Рисуем собственную форму интерфейса один раз, не треангулируем каждый кадр."""
    padding = 5 if shadow else 0
    img = Image.new("RGBA", (w + padding * 2, h + padding * 2))
    draw = ImageDraw.Draw(img)
    if shadow:
        draw.rounded_rectangle((2, 6, w + 7, h + 8), r + 1, fill=(4, 10, 14, 100))
    rgba = tuple(color) + (255,) if len(color) == 3 else tuple(color)
    # Градиент внутри маски скруглённого прямоугольника.
    base = Image.new("RGBA", (w, h))
    bd = ImageDraw.Draw(base)
    mask = Image.new("L", (w, h))
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    for yy in range(h):
        top = 1 - yy / max(1, h - 1)
        tint = tuple(min(255, int(c + top * 9)) for c in rgba[:3]) + (rgba[3],)
        bd.line((0, yy, w - 1, yy), fill=tint)
    base.putalpha(Image.eval(mask, lambda x: round(x * rgba[3] / 255)))
    if edge:
        bd = ImageDraw.Draw(base)
        bd.rounded_rectangle(
            (0, 0, w - 1, h - 1),
            r,
            outline=tuple(edge) + (255,) if len(edge) == 3 else tuple(edge),
            width=1,
        )
    img.alpha_composite(base, (padding, padding))
    return arcade.Texture(img)


def rounded(x, y, w, h, color, edge=None, r=8, shadow=False):
    if w <= 0 or h <= 0:
        return
    iw, ih = max(1, round(w)), max(1, round(h))
    radius = min(r, iw // 2, ih // 2)
    tex = panel_texture(
        iw, ih, tuple(color), tuple(edge) if edge else None, radius, shadow
    )
    pad = 5 if shadow else 0
    arcade.draw_texture_rect(
        tex, arcade.LBWH(x - pad, y - pad, w + pad * 2, h + pad * 2), pixelated=False
    )


@lru_cache(maxsize=180)
def button_texture(w, h, style, state):
    """Фаска, мягкий градиент и акцент — одна текстура на состояние."""
    colors = {
        "normal": ((66, 49, 79), (30, 23, 40), (132, 105, 145)),
        "primary": ((112, 71, 54), (57, 35, 44), (224, 172, 115)),
        "slot": ((61, 43, 74), (25, 19, 35), (131, 98, 147)),
    }
    top, bottom, edge = colors[style]
    if state == "hover":
        top, bottom, edge = (111, 78, 99), (64, 40, 60), (255, 213, 147)
    elif state == "disabled":
        top, bottom, edge = (51, 42, 58), (29, 25, 36), (84, 70, 94)
    cut = min(6, max(3, h // 5), max(3, w // 5))
    shape = [
        (cut, 0),
        (w - cut - 1, 0),
        (w - 1, cut),
        (w - 1, h - cut - 1),
        (w - cut - 1, h - 1),
        (cut, h - 1),
        (0, h - cut - 1),
        (0, cut),
    ]
    mask = Image.new("L", (w, h))
    ImageDraw.Draw(mask).polygon(shape, fill=255)
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    for yy in range(h):
        t = yy / max(1, h - 1)
        rgb = tuple(round(a * (1 - t) + b * t) for a, b in zip(top, bottom))
        d.line((0, yy, w - 1, yy), fill=(*rgb, 255))
    img.putalpha(mask)
    d = ImageDraw.Draw(img)
    d.line(shape + [shape[0]], fill=(*edge, 255), width=1)
    if w >= 35:
        d.line((cut + 2, 2, w - cut - 3, 2), fill=(*edge, 160))
        d.line((cut + 3, h - 3, w - cut - 4, h - 3), fill=(18, 12, 24, 170))
        if style != "slot" and state != "disabled":
            d.rounded_rectangle(
                (4, max(5, h // 3), 6, min(h - 6, 2 * h // 3)),
                1,
                fill=(*edge, 235),
            )
    return arcade.Texture(img)


def action_button(x, y, w, h, style="normal", state="normal"):
    tex = button_texture(max(1, round(w)), max(1, round(h)), style, state)
    arcade.draw_texture_rect(tex, arcade.LBWH(x, y, w, h), pixelated=False)
