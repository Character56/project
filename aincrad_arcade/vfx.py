"""Авторские световые текстуры навыков. Генерация один раз, анимация спрайтами."""

import math
from functools import lru_cache

import arcade
from PIL import Image, ImageDraw, ImageFilter

SKILL_COLORS = {
    "lunar": (77, 215, 241),
    "starfall": (117, 192, 255),
    "shield": (244, 181, 78),
    "bastion": (255, 207, 100),
    "pierce": (170, 139, 255),
    "comet": (197, 115, 255),
    "slash1": (240, 216, 151),
    "slash2": (240, 216, 151),
    "slash3": (255, 184, 90),
}
DASH_COLOR = (111, 215, 190)
SIZE = 256
CENTER = SIZE // 2


def polar_pixel(r, angle):
    return CENTER + r * math.cos(angle), CENTER - r * math.sin(angle)


def arc_points(radius, start, span, steps=48):
    return [
        polar_pixel(radius, math.radians(start + span * i / steps))
        for i in range(steps + 1)
    ]


def diamond(x, y, w, h):
    return [(x, y - h), (x + w, y), (x, y + h), (x - w, y)]


def star(d, x, y, color, size=6):
    d.polygon(
        [
            (x, y - size),
            (x + size * 0.22, y - size * 0.22),
            (x + size, y),
            (x + size * 0.22, y + size * 0.22),
            (x, y + size),
            (x - size * 0.22, y + size * 0.22),
            (x - size, y),
            (x - size * 0.22, y - size * 0.22),
        ],
        fill=(*color, 240),
    )


def texture_with_glow(im):
    # Две мягкие ореольные маски плюс резкое ядро. Никаких фильтров в кадре.
    glow = im.filter(ImageFilter.GaussianBlur(10))
    glow = Image.alpha_composite(glow, im.filter(ImageFilter.GaussianBlur(3)))
    return arcade.Texture(Image.alpha_composite(glow, im))


@lru_cache(maxsize=96)
def effect_texture(shape, color):
    im = Image.new("RGBA", (SIZE, SIZE))
    d = ImageDraw.Draw(im)
    white = tuple(min(255, round(c * 0.18 + 255 * 0.82)) for c in color)
    if shape in ("slash", "vortex", "lunar"):
        span = 150 if shape == "slash" else 120 if shape == "lunar" else 230
        a0 = -span / 2
        # Широкая асимметричная лента: внутренняя кромка сужается к хвостам.
        n = 64
        angles = [math.radians(a0 + span * i / n) for i in range(n + 1)]
        outer = [polar_pixel(110, a) for a in angles]
        inner = [
            polar_pixel(
                110 - (4 + 36 * math.sin(math.pi * i / n) ** 0.8) * (0.5 + 0.5 * i / n),
                a,
            )
            for i, a in enumerate(angles)
        ]
        d.polygon(outer + list(reversed(inner)), fill=(*color, 184))
        inner2 = [
            polar_pixel(
                110 - (2 + 17 * math.sin(math.pi * i / n)) * (0.5 + 0.5 * i / n), a
            )
            for i, a in enumerate(angles)
        ]
        d.polygon(outer + list(reversed(inner2)), fill=(*white, 226))
        d.line(arc_points(109, a0 + 7, span - 16), fill=(255, 255, 255, 247), width=3)
        # Вторичная тонкая траектория и разлетающиеся осколки света.
        d.line(arc_points(82, a0 + 23, span * 0.66), fill=(*color, 175), width=3)
        d.line(
            arc_points(120, a0 + span * 0.43, span * 0.45), fill=(*white, 130), width=2
        )
        for i in range(6):
            a = math.radians(a0 + span * (0.21 + 0.12 * i))
            x, y = polar_pixel(85 + (i % 3) * 15, a)
            star(d, x, y, white, 3 + i % 3)
    elif shape == "sigil":
        for radius, width, alpha in (
            (109, 3, 200),
            (98, 2, 160),
            (77, 3, 208),
            (68, 1, 125),
        ):
            d.ellipse(
                (CENTER - radius, CENTER - radius, CENTER + radius, CENTER + radius),
                outline=(*color, alpha),
                width=width,
            )
        vertices = [polar_pixel(78, math.tau * i / 6 + math.pi / 6) for i in range(6)]
        d.polygon(vertices, fill=(*color, 36), outline=(*white, 218), width=3)
        for i in range(8):
            a = math.tau * i / 8
            x, y = polar_pixel(103, a)
            d.polygon(
                diamond(x, y, 5, 8), fill=(*white, 235), outline=(*color, 250), width=1
            )
            d.line(
                [polar_pixel(84, a), polar_pixel(94, a)], fill=(*color, 200), width=2
            )
        for i in range(6):
            a = math.tau * i / 6 + math.pi / 6
            d.line([polar_pixel(29, a), polar_pixel(77, a)], fill=(*color, 94), width=2)
        d.polygon(
            diamond(CENTER, CENTER, 21, 34),
            fill=(*color, 122),
            outline=(*white, 225),
            width=2,
        )
        d.polygon(diamond(CENTER, CENTER, 7, 11), fill=(255, 255, 244, 235))
    elif shape == "beam":
        cy = CENTER
        # Стреловидная энергия, белая режущая кромка и пустые хвосты.
        d.polygon(
            [
                (4, cy),
                (60, cy - 24),
                (164, cy - 30),
                (248, cy),
                (164, cy + 30),
                (60, cy + 24),
            ],
            fill=(*color, 145),
        )
        d.polygon(
            [
                (4, cy),
                (73, cy - 14),
                (186, cy - 13),
                (248, cy),
                (186, cy + 13),
                (73, cy + 14),
            ],
            fill=(*color, 235),
        )
        d.polygon(
            [
                (17, cy),
                (90, cy - 6),
                (218, cy - 5),
                (248, cy),
                (218, cy + 5),
                (90, cy + 6),
            ],
            fill=(*white, 245),
        )
        d.line((25, cy - 28, 121, cy - 38, 220, cy - 13), fill=(*white, 155), width=2)
        d.line((38, cy + 25, 142, cy + 39, 218, cy + 15), fill=(*color, 183), width=3)
        star(d, 218, cy, white, 18)
        for i in range(4):
            star(d, 40 + i * 44, cy + (-1) ** i * (16 + i * 3), white, 4)
    elif shape == "fallblade":
        # Вертикальный клинок, остриё направлено вниз, не требует поворота.
        d.polygon(
            [(119, 13), (137, 13), (141, 45), (153, 62), (103, 62), (115, 45)],
            fill=(*color, 208),
            outline=(*white, 240),
        )
        d.polygon(
            [
                (84, 67),
                (110, 53),
                (128, 59),
                (146, 53),
                (172, 67),
                (167, 81),
                (141, 77),
                (128, 90),
                (115, 77),
                (89, 81),
            ],
            fill=(*color, 235),
            outline=(*white, 255),
            width=2,
        )
        d.polygon(
            [(105, 81), (151, 81), (143, 193), (128, 246), (113, 193)],
            fill=(*color, 225),
            outline=(*white, 255),
            width=3,
        )
        d.polygon(
            [(128, 89), (143, 99), (136, 194), (128, 238)], fill=(232, 250, 255, 255)
        )
        d.polygon([(128, 89), (113, 99), (120, 194), (128, 238)], fill=(*white, 180))
        d.line((128, 91, 128, 231), fill=(255, 255, 255, 250), width=3)
        for pos in [(73, 105), (184, 129), (91, 177), (166, 191)]:
            star(d, *pos, white, 8)
        d.line((88, 19, 88, 154), fill=(*color, 140), width=3)
        d.line((167, 7, 167, 168), fill=(*color, 160), width=5)
    elif shape == "target":
        for i in range(8):
            start = i * 45 + 4
            d.line(arc_points(109, start, 32, 12), fill=(*white, 218), width=3)
            d.line(arc_points(96, start + 6, 23, 10), fill=(*color, 200), width=2)
            a = math.radians(start + 16)
            d.polygon(
                [
                    polar_pixel(104, a - 0.07),
                    polar_pixel(84, a),
                    polar_pixel(104, a + 0.07),
                ],
                fill=(*color, 185),
            )
        d.polygon(diamond(CENTER, CENTER, 13, 13), outline=(*white, 230), width=2)
        for i in range(4):
            a = math.pi / 2 * i
            d.line(
                [polar_pixel(23, a), polar_pixel(77, a)], fill=(*color, 155), width=1
            )
    elif shape == "crater":
        # Осколки и трещины вокруг точки падения.
        for i in range(10):
            a = i * math.tau / 10
            points = [
                polar_pixel(13, a),
                polar_pixel(44, a + 0.12),
                polar_pixel(70, a - 0.08),
                polar_pixel(111, a + 0.06),
            ]
            d.line(points, fill=(*color, 202), width=5)
            d.line(points, fill=(*white, 195), width=2)
            x, y = polar_pixel(76, a + 0.16)
            d.polygon(diamond(x, y, 4 + i % 3, 8 + i % 4), fill=(*white, 180))
        d.line(arc_points(112, 0, 360, 64), fill=(*color, 175), width=3)
        d.ellipse((111, 111, 145, 145), fill=(*white, 242))
    elif shape == "bulwark":
        # Щит-грань: острая верхняя кромка, треугольная вершина снизу.
        outer = [
            (128, 12),
            (222, 45),
            (211, 130),
            (181, 184),
            (128, 234),
            (75, 184),
            (45, 130),
            (34, 45),
        ]
        d.polygon(outer, fill=(*color, 65), outline=(*white, 230), width=5)
        inner = [
            (128, 28),
            (207, 55),
            (195, 130),
            (172, 174),
            (128, 218),
            (84, 174),
            (61, 130),
            (49, 55),
        ]
        d.polygon(inner, outline=(*color, 246), width=4)
        d.line([(128, 29), (128, 217)], fill=(*color, 126), width=3)
        d.polygon(
            diamond(128, 111, 40, 49),
            fill=(*color, 120),
            outline=(*white, 230),
            width=4,
        )
        d.polygon(diamond(128, 111, 13, 22), fill=(*white, 255))
        for x, y in [(80, 66), (176, 66), (97, 155), (159, 155)]:
            star(d, x, y, white, 7)
    elif shape == "comet":
        cy = CENTER
        # Хвост кометы — три неправильные ленты, резкое ядро впереди.
        for i in range(3):
            offset = (i - 1) * 25
            pts = [
                (3, cy + offset * 1.6),
                (61, cy + offset + 8),
                (139, cy + offset - 8),
                (232, cy),
                (140, cy + offset + 10),
                (61, cy + offset + 22),
            ]
            d.polygon(pts, fill=(*color, 110 + i * 34))
            d.line(pts[:4], fill=(*white, 144 + i * 26), width=3)
        d.polygon(
            [
                (16, cy),
                (95, cy - 7),
                (228, cy - 12),
                (252, cy),
                (228, cy + 12),
                (95, cy + 7),
            ],
            fill=(*white, 238),
        )
        star(d, 230, cy, white, 22)
        for i in range(6):
            star(d, 25 + i * 30, cy + (-1) ** i * (28 + i % 3 * 5), white, 4)
    elif shape == "ripple":
        # Пара тонких разорванных колец, читается поверх светлой травы.
        for i in range(8):
            start = i * 45 + 6
            d.line(arc_points(112, start, 32, 12), fill=(*color, 210), width=4)
            d.line(arc_points(111, start + 5, 23, 12), fill=(*white, 245), width=2)
            d.line(arc_points(91, start + 10, 17, 8), fill=(*color, 128), width=2)
            px, py = polar_pixel(104, math.radians(start + 36))
            star(d, px, py, white, 5)
    elif shape == "speedlines":
        # Линии движения: тонкие хвосты, белые острия и пустой центр.
        for i in range(8):
            y = CENTER + (-1) ** i * (17 + (i // 2) * 23)
            start = 5 + (i % 3) * 19
            end = 190 + (i % 4) * 11
            d.polygon(
                [
                    (start, y),
                    (end, y - 3),
                    (246, CENTER + (y - CENTER) * 0.46),
                    (end, y + 3),
                ],
                fill=(*color, 150),
            )
            d.line(
                [(start + 20, y), (end, y), (246, CENTER + (y - CENTER) * 0.46)],
                fill=(*white, 205),
                width=2,
            )
    elif shape == "crest":
        # Световой барьер: ромбовидный орнамент и шесть граней.
        for radius, alpha, width in ((112, 218, 4), (94, 135, 2), (78, 195, 3)):
            verts = [polar_pixel(radius, i * math.tau / 6) for i in range(6)]
            d.line(verts + [verts[0]], fill=(*color, alpha), width=width)
        for i in range(6):
            a = i * math.tau / 6
            x, y = polar_pixel(95, a)
            d.polygon(diamond(x, y, 5, 8), fill=(*white, 230))
        d.polygon(
            diamond(CENTER, CENTER, 35, 54),
            fill=(*color, 65),
            outline=(*white, 235),
            width=4,
        )
        d.polygon(diamond(CENTER, CENTER, 14, 23), fill=(*white, 210))
    elif shape == "starburst":
        # Изломанные лучи и кристаллические осколки вокруг точки падения.
        for i in range(12):
            a = i * math.tau / 12
            out = 115 if i % 2 == 0 else 76
            d.polygon(
                [
                    polar_pixel(9, a - 0.12),
                    polar_pixel(48, a - 0.08),
                    polar_pixel(out, a),
                    polar_pixel(34, a + 0.12),
                ],
                fill=(*color, 205),
            )
            d.line(
                [polar_pixel(10, a), polar_pixel(out * 0.83, a)],
                fill=(*white, 220),
                width=2,
            )
            px, py = polar_pixel(94, a + 0.17)
            d.polygon(diamond(px, py, 3 + i % 3, 5 + i % 4), fill=(*white, 200))
        star(d, CENTER, CENTER, white, 24)
    elif shape == "flash":
        for i in range(8):
            a = math.tau * i / 8
            p1 = polar_pixel(16, a - 0.06)
            p2 = polar_pixel(112 if i % 2 == 0 else 76, a)
            p3 = polar_pixel(16, a + 0.06)
            d.polygon([p1, p2, p3], fill=(*color, 230))
        d.ellipse((109, 109, 147, 147), fill=(*white, 230))
        d.ellipse((119, 119, 137, 137), fill=(255, 255, 255, 250))
    return texture_with_glow(im)


def sprite(shape, color, x, y, w, h, angle=0, opacity=255):
    tex = effect_texture(shape, color)
    arcade.draw_texture_rect(
        tex,
        arcade.LBWH(x - w / 2, y - h / 2, w, h),
        # Arcade использует положительный угол по часовой стрелке.
        angle=-angle,
        alpha=max(0, min(255, round(opacity))),
    )


def point(x, y, r, angle):
    return x + r * math.cos(angle), y + r * math.sin(angle)


def ability_effect(session, reduced=False):
    """Форма и дальность берутся из той же зоны, что и урон."""
    # Тонкие полосы света следуют пройденному пути уклонения.
    if session.dash_time > 0 and not reduced:
        dx, dy = session.dash_vector
        x, y = session.pos
        remaining = session.dash_time / 0.2
        sprite(
            "speedlines",
            DASH_COLOR,
            x - dx * 36,
            y - dy * 36 + 8,
            96,
            58,
            math.degrees(math.atan2(dy, dx)),
            145 * remaining,
        )
    # Ожидание удара и защитная стойка существуют независимо от взмаха.
    pending = session.pending_strike
    if pending is not None and pending.effect == "starfall":
        z = pending.zone
        c = SKILL_COLORS["starfall"]
        t = 1 - max(0, pending.remaining) / 0.42
        sprite("target", c, z.x, z.y, z.reach * 2.35, z.reach * 2.35, 0, 160 + 95 * t)
        if not reduced:
            # Стягивающиеся печати и вертикальный след предупреждают об ударе.
            sprite(
                "ripple",
                c,
                z.x,
                z.y,
                z.reach * (3.05 - 0.8 * t),
                z.reach * (3.05 - 0.8 * t),
                60 * t,
                155,
            )
            blade_y = z.y + 56 + 140 * (1 - t * t)
            sprite("speedlines", c, z.x, blade_y + 47, 150, 100, -90, 150 * t)
            sprite("fallblade", c, z.x, blade_y, 112, 190, 0, 240)
    if session.ward_time > 0:
        x, y = session.pos
        c = SKILL_COLORS["bastion"]
        alpha = min(235, 100 + session.ward_time * 60)
        sprite("sigil", c, x, y, 124, 80, 0, alpha * 0.65)
        if reduced:
            sprite("bulwark", c, x, y + 12, 82, 92, 0, alpha)
        else:
            sprite("crest", c, x, y + 10, 136, 108, session.time * 38, alpha * 0.65)
            for i in range(3):
                a = session.time * 1.6 + i * math.tau / 3
                px, py = point(x, y, 51, a)
                sprite("bulwark", c, px, y + (py - y) * 0.57 + 18, 57, 74, 0, alpha)
    if session.swing <= 0 or session.attack_zone is None:
        return
    z = session.attack_zone
    x, y, r = z.x, z.y, z.reach
    t = 1 - session.swing / session.swing_duration
    kind = session.attack_effect
    c = SKILL_COLORS.get(kind, SKILL_COLORS["slash1"])
    a = math.degrees(z.angle)
    opacity = 255 * (1 - t**1.5)
    size = 2.28 * r
    if kind in ("starfall", "bastion"):
        # После каста эффекты рисуются отдельно из событий попадания.
        return
    if kind == "comet":
        bx, by = point(x, y, r * 0.50, z.angle)
        sprite("comet", c, bx, by, r * 1.05, 125, a, opacity)
        ex, ey = point(x, y, r, z.angle)
        if not reduced:
            sprite("speedlines", c, bx, by, r * 1.11, 132, a, opacity * 0.85)
            sprite("ripple", c, x, y, 82 + 94 * t, 82 + 94 * t, t * 65, opacity * 0.55)
            sprite(
                "flash",
                c,
                ex,
                ey,
                110 * (0.68 + 0.32 * t),
                110 * (0.68 + 0.32 * t),
                a,
                opacity,
            )
    elif kind == "slash3":
        sprite("vortex", c, x, y, size, size, a + t * 180, opacity)
        if not reduced:
            sprite("flash", c, x, y, 70, 70, a, opacity * max(0, 1 - t * 2.5))
    elif kind == "shield":
        exp = 0.55 + 0.45 * min(1, t * 2)
        sprite("sigil", c, x, y, size * exp, size * exp, t * 42, opacity)
        if not reduced:
            diameter = size * (0.36 + 0.64 * min(1, t * 2.8))
            sprite("crest", c, x, y + 12, diameter, diameter, -42 * t, opacity * 0.82)
            sprite("ripple", c, x, y, size * exp, size * exp, 0, opacity * 0.8)
    elif kind == "pierce":
        dist = r * (0.8 + 0.2 * min(1, t * 3))
        bx, by = point(x, y, dist * 0.51, z.angle)
        sprite("beam", c, bx, by, dist * 1.07, 80, a, opacity)
        if not reduced:
            sprite("speedlines", c, bx, by, dist * 1.05, 93, a, opacity * 0.9)
            px, py = point(x, y, r * 0.94, z.angle)
            sprite("flash", c, px, py, 65, 65, a, opacity * 0.7)
    else:
        shape = "lunar" if kind == "lunar" else "slash"
        # Центр ленты всегда совпадает с направлением зоны попадания.
        sprite(shape, c, x, y, size, size, a - 7 + t * 14, opacity)
        if not reduced:
            if kind == "lunar":
                echo_size = size * (0.76 + 0.2 * t)
                sprite(
                    "lunar",
                    c,
                    x,
                    y,
                    echo_size,
                    echo_size,
                    a - 22 + t * 30,
                    opacity * 0.44,
                )
                sprite(
                    "speedlines",
                    c,
                    *point(x, y, r * 0.46, z.angle),
                    r * 1.1,
                    100,
                    a,
                    opacity * 0.48,
                )
            px, py = point(x, y, r * 0.90, z.angle)
            sprite("flash", c, px, py, 55, 55, a, opacity * max(0, 1 - t * 2.5))


def ability_impact(kind, zone, t, reduced=False):
    c = SKILL_COLORS[kind]
    x, y, r = zone.x, zone.y, zone.reach
    alpha = 255 * (1 - t)
    if kind == "starfall":
        sprite("crater", c, x, y, r * 2.25, r * 2.25, 8, alpha)
        if not reduced:
            sprite("fallblade", c, x, y + 75, 106, 180, 0, alpha * max(0, 1 - t * 2))
            size = r * (0.48 + 1.73 * min(1, t * 2.6))
            sprite("starburst", c, x, y, size, size, 15 + t * 35, alpha)
            sprite(
                "ripple",
                c,
                x,
                y,
                r * (0.9 + 1.45 * t),
                r * (0.9 + 1.45 * t),
                -t * 60,
                alpha * 0.85,
            )
    elif kind == "bastion":
        sprite(
            "crater",
            c,
            x,
            y,
            r * 2.25 * (0.4 + 0.6 * t),
            r * 2.25 * (0.4 + 0.6 * t),
            t * 22,
            alpha,
        )
        if not reduced:
            size = r * (0.55 + 1.65 * t)
            sprite("crest", c, x, y, size, size, t * 30, alpha)
            sprite("ripple", c, x, y, size, size, -t * 35, alpha)
            for i in range(4):
                a = math.tau * i / 4
                px, py = point(x, y, r * t, a)
                sprite("bulwark", c, px, py, 48, 64, math.degrees(a) - 90, alpha * 0.8)


ICONS = {
    "lunar": "lunar",
    "starfall": "fallblade",
    "shield": "sigil",
    "bastion": "bulwark",
    "pierce": "beam",
    "comet": "comet",
}


def ability_icon(kind, x, y, size=34):
    shape = ICONS.get(kind, "slash")
    sprite(
        shape,
        SKILL_COLORS[kind],
        x + size / 2,
        y + size / 2,
        size,
        size,
        27 if shape in ("beam", "comet") else 0,
    )


def warm_effects():
    """Подготовка текстур до первого сражения."""
    for kind, color in SKILL_COLORS.items():
        effect_texture(
            ICONS.get(kind, "vortex" if kind == "slash3" else "slash"), color
        )
        effect_texture("flash", color)
    for shape in ("target", "crater"):
        effect_texture(shape, SKILL_COLORS["starfall"])
    for shape in ("sigil", "crater"):
        effect_texture(shape, SKILL_COLORS["bastion"])
    effect_texture("speedlines", DASH_COLOR)
    for kind, shapes in EXTRA_SHAPES.items():
        for shape in shapes:
            effect_texture(shape, SKILL_COLORS[kind])


# Все дополнительные текстуры также прогреваются при загрузке, а не в бою.
EXTRA_SHAPES = {
    "lunar": ("speedlines",),
    "starfall": ("ripple", "speedlines", "starburst"),
    "shield": ("crest", "ripple"),
    "bastion": ("crest", "ripple"),
    "pierce": ("speedlines",),
    "comet": ("speedlines", "ripple"),
}
