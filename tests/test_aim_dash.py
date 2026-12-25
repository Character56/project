"""Проверки направления навыков и диагонального уклонения."""

import math
import unittest

from aincrad_arcade.model import Enemy, Hero, Session


class DashTests(unittest.TestCase):
    def test_equal_dash_distance_for_eight_directions(self):
        for dx, dy in (
            (1, 0),
            (0, 1),
            (-1, 0),
            (0, -1),
            (1, 1),
            (-1, 1),
            (-1, -1),
            (1, -1),
        ):
            with self.subTest(vector=(dx, dy)):
                s = Session()
                s.enemies.clear()
                x, y = s.pos
                self.assertTrue(s.dash(vector=(dx, dy)))
                s.update(0.2)
                length = math.hypot(dx, dy)
                self.assertAlmostEqual(s.hero.x - x, 144 * dx / length)
                self.assertAlmostEqual(s.hero.y - y, 144 * dy / length)

    def test_stationary_dash_keeps_last_diagonal(self):
        s = Session()
        s.enemies.clear()
        s.move(-1, 1, 0.02)
        s.move(0, 0, 0.02)
        self.assertTrue(s.dash(vector=(0, 0)))
        self.assertAlmostEqual(s.dash_vector[0], -(2**-0.5))
        self.assertAlmostEqual(s.dash_vector[1], 2**-0.5)

    def test_dash_cannot_tunnel_through_wall(self):
        s = Session()
        s.enemies.clear()
        x, y = s.pos
        wall = lambda px, py: x + 24 <= px <= x + 40
        self.assertTrue(s.dash(wall, vector=(1, 0)))
        s.update(0.2, wall)
        self.assertLess(s.hero.x, x + 24)
        self.assertAlmostEqual(s.hero.y, y)

    def test_skill_independent_of_movement(self):
        s = Session(Hero(class_key="duelist"))
        s.move(1, 0, 0.02)
        x, y = s.pos
        front = Enemy.spawn("dummy", x, y + 100)
        right = Enemy.spawn("dummy", x + 100, y)
        s.enemies = [front, right]
        self.assertTrue(s.strike(True, aim=front.pos))
        self.assertAlmostEqual(s.attack_zone.angle, math.pi / 2)
        self.assertLess(front.hp, front.max_hp)
        self.assertEqual(right.hp, right.max_hp)
