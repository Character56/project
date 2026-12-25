"""Оригинальные пиксельные врата, один кэш текстур на всю игру."""

import math
from functools import lru_cache

import arcade
from PIL import Image, ImageDraw

from .theme import GOLD, TEXT, rounded

# Палитры намеренно согласованы с камнем и деревом существующей карты.
STONE = ((52, 48, 47), (103, 91, 82), (154, 132, 108), (205, 179, 144))
BLUE = ((36, 44, 54), (70, 87, 100), (107, 133, 142), (171, 194, 193))
WOOD = ((66, 45, 37), (126, 78, 46), (174, 115, 64), (224, 172, 103))


@lru_cache(maxsize=8)
def transition_texture(kind, active):
    """Текстуры создаются только при первом использовании состояния."""
    image = Image.new("RGBA", (56, 52))
    d = ImageDraw.Draw(image)
    if kind == "exit":
        # Вид сверху: каменная лестница с удаляющимися вглубь ступенями.
        d.polygon(
            [(8, 39), (16, 23), (40, 23), (48, 39), (48, 49), (8, 49)],
            fill=(37, 45, 53),
            outline=(25, 30, 37),
        )
        for i in range(5):
            y = 25 + i * 4
            x = 16 - i * 2
            d.rectangle(
                (x, y, 55 - x, y + 3),
                fill=(83 + i * 15, 103 + i * 12, 111 + i * 10),
                outline=(45, 56, 65),
            )
        d.polygon(
            [(25, 30), (30, 30), (30, 39), (35, 39), (27, 46), (20, 39), (25, 39)],
            fill=(224, 240, 213),
            outline=(46, 74, 69),
        )
        for x in (9, 43):
            d.rectangle((x, 32, x + 3, 43), fill=(125, 172, 171))
        return arcade.Texture(image)

    palette = WOOD if kind == "training" else BLUE if kind == "gate" else STONE
    dark, shade, mid, light = palette
    # Цоколь и порог, тёмное углубление арки.
    d.polygon([(4, 45), (9, 40), (46, 40), (52, 45), (52, 49), (4, 49)], fill=dark)
    d.rectangle((5, 44, 51, 46), fill=mid)
    d.rectangle((8, 41, 48, 43), fill=light)
    d.polygon(
        [(9, 42), (9, 20), (12, 11), (20, 5), (35, 5), (44, 11), (47, 20), (47, 42)],
        fill=dark,
    )
    # Градиент внутри проёма: небольшие горизонтальные полосы.
    glow = (62, 165, 170) if kind != "arena" else (178, 107, 63)
    if kind == "training":
        glow = (111, 159, 107)
    for y in range(13, 43):
        x1 = 17 + max(0, 20 - y)
        value = (y - 13) / 29
        col = (
            tuple(round(v * (0.30 + 0.38 * value)) for v in glow)
            if active
            else (30, 34, 39)
        )
        d.line((x1, y, 55 - x1, y), fill=col)
    if kind in ("gate", "arena") and not active:
        # Запечатанные створки и металлическая перемычка.
        for x in range(19, 38, 5):
            d.rectangle((x, 17, x + 3, 41), fill=shade if x % 2 else dark)
        d.rectangle((18, 30, 37, 33), fill=light, outline=dark)
        d.polygon(
            [(28, 24), (33, 29), (28, 34), (23, 29)], fill=(240, 186, 99), outline=dark
        )
        d.rectangle((26, 28, 30, 30), fill=dark)
    elif kind == "training":
        # Приоткрытые створки деревянных ворот.
        d.polygon([(14, 15), (21, 19), (21, 42), (14, 39)], fill=shade, outline=dark)
        d.polygon([(41, 15), (34, 19), (34, 42), (41, 39)], fill=shade, outline=dark)
        d.line((16, 22, 19, 38), fill=light, width=1)
        d.line((39, 22, 36, 38), fill=light, width=1)
    else:
        d.polygon([(21, 40), (24, 38), (31, 38), (34, 40)], fill=glow)
        for x, y in ((23, 23), (33, 16), (29, 30), (19, 35), (36, 37)):
            d.point((x, y), fill=(180, 232, 223) if kind == "gate" else (255, 207, 122))
    # Две колонны: боковая тень, разделы камня, блики и пьедесталы.
    for x in (8, 40):
        d.rectangle((x, 18, x + 8, 42), fill=shade, outline=dark)
        d.rectangle((x + 1, 18, x + 3, 40), fill=mid)
        d.line((x + 2, 20, x + 2, 40), fill=light)
        for y in (24, 32, 39):
            d.line((x, y, x + 8, y), fill=dark)
        d.rectangle((x - 2, 39, x + 10, 43), fill=mid, outline=dark)
        d.line((x - 1, 39, x + 9, 39), fill=light)
    # Клинчатая арка с оригинальным силуэтом.
    d.polygon(
        [
            (7, 20),
            (9, 12),
            (18, 4),
            (24, 2),
            (31, 2),
            (37, 4),
            (46, 12),
            (49, 20),
            (40, 20),
            (37, 13),
            (31, 10),
            (24, 10),
            (18, 13),
            (15, 20),
        ],
        fill=mid,
        outline=dark,
    )
    d.line(
        [(8, 18), (11, 12), (19, 5), (24, 3), (31, 3), (36, 5), (44, 12), (47, 18)],
        fill=light,
        width=2,
    )
    for a, b in [
        ((12, 10), (19, 15)),
        ((19, 4), (24, 10)),
        ((28, 2), (28, 10)),
        ((36, 4), (32, 10)),
        ((44, 10), (37, 15)),
    ]:
        d.line([a, b], fill=shade)
    if kind == "training":
        d.polygon(
            [(3, 12), (14, 3), (41, 3), (53, 12), (53, 15), (3, 15)],
            fill=(137, 73, 45),
            outline=dark,
        )
        d.line((5, 12, 51, 12), fill=(234, 157, 83), width=2)
        d.rectangle((19, 8, 36, 14), fill=dark, outline=light)
        d.line((23, 11, 32, 11), fill=(231, 216, 169), width=2)
    else:
        accent = (114, 218, 206) if kind == "gate" and active else (239, 187, 94)
        d.polygon([(28, 1), (33, 6), (28, 12), (23, 6)], fill=accent, outline=dark)
        d.point((28, 4), fill=(252, 246, 222))
        for x in (12, 44):
            d.rectangle((x - 2, 27, x + 2, 33), fill=dark)
            d.rectangle((x - 1, 26, x + 1, 30), fill=accent)
            d.point((x, 25), fill=(255, 244, 208))
    return arcade.Texture(image)


def draw_transition(kind, x, y, clock, active, reduced=False):
    """Точка взаимодействия совпадает с порогом, а не с центром рисунка."""
    tex = transition_texture(kind, active)
    w, h = (117, 109) if kind == "gate" else (140, 130)
    if kind == "exit":
        w, h = 138, 128
    arcade.draw_texture_rect(tex, arcade.LBWH(x - w / 2, y - 15, w, h), pixelated=True)
    if active and kind in ("gate", "arena") and not reduced:
        color = (155, 244, 224) if kind == "gate" else (255, 213, 144)
        for i in range(4):
            t = (clock * 0.62 + i * 0.25) % 1
            px = x + math.sin(i * 2.7 + clock) * 14
            py = y + 14 + 52 * t
            arcade.draw_rect_filled(
                arcade.LBWH(px, py, 2.8, 3.8),
                (*color, int(160 * math.sin(math.pi * t))),
            )


def transition_label(interface, pos, active, name):
    """Небольшая табличка под порогом, не перекрывающая силуэт ворот."""
    x, y = pos
    width = max(96, len(name) * 7 + 15)
    color = (119, 215, 203) if active else GOLD
    rounded(x - width / 2, y - 31, width, 22, (14, 26, 34, 220), color, 4)
    interface.label(name, x, y - 20, 10, TEXT, center=True, bold=True)
