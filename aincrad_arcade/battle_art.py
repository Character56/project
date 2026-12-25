"""Лёгкие геометрические эффекты: та же зона, что используется моделью."""

import math

import arcade

from .combat import PATTERNS
from .vfx import sprite as effect_sprite


def rgba(color, alpha):
    return (*color, max(0, min(255, int(alpha))))


def polar(x, y, r, a):
    return x + math.cos(a) * r, y + math.sin(a) * r


def zone_outline(zone, color, progress=1.0, impact=False):
    """Рисуем круг, сектор или линию именно той формы, в которой есть урон."""
    x, y, r, a, w = zone.x, zone.y, zone.reach, zone.angle, zone.width
    fill = rgba(color, 76 if impact else 44)
    edge = rgba(color, 220 if not impact else 170)
    if zone.kind == "circle":
        arcade.draw_circle_filled(x, y, r, fill, num_segments=36)
        arcade.draw_circle_outline(x, y, r, edge, 2, num_segments=36)
        arcade.draw_circle_outline(
            x, y, max(2, r * progress), rgba(color, 200), 3, num_segments=32
        )
    elif zone.kind == "line":
        points = [polar(x, y, w, a + math.pi / 2), polar(x, y, w, a - math.pi / 2)]
        end = polar(x, y, r, a)
        points += [polar(*end, w, a - math.pi / 2), polar(*end, w, a + math.pi / 2)]
        arcade.draw_polygon_filled(points, fill)
        arcade.draw_polygon_outline(points, edge, 2)
        arcade.draw_line(x, y, *polar(x, y, r * progress, a), rgba(color, 220), 3)
    else:
        points = [(x, y)] + [polar(x, y, r, a - w + i * w / 10) for i in range(21)]
        arcade.draw_polygon_filled(points, fill)
        arcade.draw_polygon_outline(points, edge, 2)
        arcade.draw_arc_outline(
            x,
            y,
            r * 2 * progress,
            r * 2 * progress,
            edge,
            math.degrees(a - w),
            math.degrees(a + w),
            3,
            num_segments=24,
        )


def ring(x, y, radius, color, alpha, width=3):
    arcade.draw_circle_outline(x, y, radius, rgba(color, alpha), width, num_segments=36)


def draw_shield(x, y, clock, strength):
    r = 30 + math.sin(clock * 5) * 2
    pts = [polar(x, y + 9, r, math.tau * i / 6) for i in range(6)]
    arcade.draw_polygon_filled(pts, (235, 190, 92, 32))
    arcade.draw_polygon_outline(pts, (255, 219, 145, 190), 2)
    if strength > 2:
        ring(x, y + 9, r + 6, (255, 219, 145), 110)


def enemy_warning(enemy, zone):
    color = PATTERNS[enemy.key][0]
    t = 1 - max(0, enemy.windup) / max(0.01, enemy.windup_total)
    zone_outline(zone, color, max(0.05, t))
    # Красная точка предупреждает независимо от цветовой гаммы способности.
    # Голубая метка означает, что прямую атаку можно парировать.
    mark = (
        (128, 229, 255, 230)
        if enemy.pattern in ("line", "cone")
        else (255, 101, 100, 220)
    )
    arcade.draw_circle_filled(zone.x, zone.y, 5, mark, num_segments=8)
    if enemy.pattern in ("line", "cone"):
        arcade.draw_circle_outline(zone.x, zone.y, 12, mark, 2, num_segments=16)


def enemy_impact(effect, zone, t, reduced=False):
    color = PATTERNS[effect][0]
    x, y, r, a = zone.x, zone.y, zone.reach, zone.angle
    alpha = 220 * (1 - t)
    if not reduced and effect in ("guardian", "cyclops"):
        if zone.kind == "line":
            ex, ey = polar(x, y, r * 0.50, a)
            effect_sprite(
                "beam",
                color,
                ex,
                ey,
                r * 1.06,
                zone.width * 2.3,
                math.degrees(a),
                alpha,
            )
        elif zone.kind == "cone":
            effect_sprite(
                "slash", color, x, y, r * 2.25, r * 2.25, math.degrees(a), alpha
            )
        else:
            effect_sprite("sigil", color, x, y, r * 2.1 * t, r * 2.1 * t, 35 * t, alpha)
    if effect in ("slime", "mini_slime"):
        # Расходящиеся капли слизи, у мини-босса дополнительное кольцо.
        ring(x, y, max(3, r * t), color, alpha, 6)
        if effect == "mini_slime":
            ring(x, y, max(3, r * t * 0.7), color, alpha, 3)
        for i in range(8):
            px, py = polar(x, y, r * t, math.tau * i / 8)
            arcade.draw_ellipse_filled(px, py, 7, 11, rgba(color, alpha))
    elif effect == "fungus":
        # Споры — отдельные облака, а не мечевые дуги.
        for i in range(7):
            px, py = polar(x, y, r * 0.65 * t, i * math.tau / 7)
            arcade.draw_circle_filled(
                px, py, 12 + 12 * t, rgba(color, alpha * 0.35), num_segments=12
            )
        ring(x, y, r * t, color, alpha, 2)
    elif effect == "eye":
        ring(x, y, max(3, r * (1 - t * 0.5)), color, alpha, 5)
        for i in range(4):
            q = i * math.pi / 2
            arcade.draw_line(
                *polar(x, y, r * 0.4, q), *polar(x, y, r, q), rgba(color, alpha), 3
            )
    elif effect == "spider":
        # Шёлковая сеть с радиальными нитями.
        for i in range(8):
            q = i * math.tau / 8
            arcade.draw_line(x, y, *polar(x, y, r * t, q), rgba(color, alpha), 2)
        for factor in (0.4, 0.75, 1):
            arcade.draw_polygon_outline(
                [polar(x, y, r * t * factor, i * math.tau / 8) for i in range(8)],
                rgba(color, alpha),
                1,
            )
    elif effect == "bat":
        for i in range(1, 3):
            radius = max(3, r * t * i / 2)
            arcade.draw_arc_outline(
                x,
                y,
                radius * 2,
                radius * 2,
                rgba(color, alpha),
                math.degrees(a - 0.63),
                math.degrees(a + 0.63),
                4,
                num_segments=18,
            )
    elif effect in ("snake", "mini_guard"):
        end = polar(x, y, r, a)
        arcade.draw_line(
            x, y, *end, rgba(color, alpha), 8 if effect == "mini_guard" else 4
        )
        for i in range(1, 4):
            px, py = polar(x, y, r * i / 4, a)
            arcade.draw_polygon_outline(
                [polar(px, py, 9, i * math.pi / 2 + a) for i in range(4)],
                rgba(color, alpha),
                2,
            )
    elif effect in ("guardian", "sparring"):
        if zone.kind == "circle":
            ring(x, y, r * t, color, alpha, 6)
        else:
            arcade.draw_arc_outline(
                x,
                y,
                r * 2,
                r * 2,
                rgba(color, alpha),
                math.degrees(a - zone.width),
                math.degrees(a + zone.width),
                9,
                num_segments=32,
            )
        ring(x, y, max(3, r * 0.4 * t), color, alpha, 3)
    elif effect == "cyclops" and zone.kind == "line":
        end = polar(x, y, r, a)
        arcade.draw_line(x, y, *end, rgba(color, alpha), 19)
        arcade.draw_line(x, y, *end, rgba((255, 235, 156), alpha), 5)
    elif effect == "cyclops" and zone.kind == "cone":
        for radius in (r * 0.7, r):
            arcade.draw_arc_outline(
                x,
                y,
                radius * 2,
                radius * 2,
                rgba(color, alpha),
                math.degrees(a - zone.width),
                math.degrees(a + zone.width),
                6,
                num_segments=24,
            )
    else:
        # Циклоп: огненная волна, вспышки в пределах целевой области.
        ring(x, y, max(3, r * t), color, alpha, 7)
        ring(x, y, max(3, r * t * 0.7), (255, 216, 119), alpha, 3)
        for i in range(8):
            px, py = polar(x, y, r * t * 0.85, i * math.tau / 8)
            arcade.draw_triangle_filled(
                px - 5, py - 4, px + 5, py - 4, px, py + 15, rgba(color, alpha)
            )


def draw_weapon(texture, session, x, y, clock):
    # Иконка оружия содержит рукоять снизу слева и остриё сверху справа.
    # Поворот применяется только к оружию; спрайт героя не вращается.
    angles = (-72, 165, 15, 76)
    angle = math.radians(angles[session.facing])
    if session.swing > 0:
        t = 1 - session.swing / session.swing_duration
        angle = session.aim_angle + (t - 0.5) * 1.8
        if session.attack_effect in ("slash3",):
            angle = session.aim_angle + t * math.tau
    elif session.parry_time > 0:
        angle = math.radians(65 if session.facing in (0, 2) else 120)
    bob = math.sin(clock * 12) * 1.5 if session.moving else 0
    hx = x + (-13 if session.facing == 1 else 13 if session.facing == 2 else 11)
    hy = y + 11 + bob
    size = 36
    cx, cy = polar(hx, hy, size * 0.30, angle)
    arcade.draw_texture_rect(
        texture,
        arcade.LBWH(cx - size / 2, cy - size / 2, size, size),
        angle=45 - math.degrees(angle),
        pixelated=True,
    )


def parry_visual(session):
    x, y = session.pos
    if session.parry_time > 0:
        arcade.draw_arc_outline(
            x, y + 7, 80, 80, (142, 225, 255, 190), 20, 160, 6, num_segments=28
        )
        arcade.draw_arc_outline(
            x, y + 7, 72, 72, (232, 249, 255, 230), 20, 160, 2, num_segments=28
        )
    if session.counter_time > 0:
        ring(x, y + 4, 30, (152, 229, 255), min(220, session.counter_time * 180), 3)
        for i in range(4):
            px, py = polar(x, y, 39, math.pi / 2 * i)
            arcade.draw_polygon_filled(
                ((px, py + 4), (px + 3, py), (px, py - 4), (px - 3, py)),
                (220, 244, 255, 180),
            )
