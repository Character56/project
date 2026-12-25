"""Регрессии направлений, трёх новых механик и развития."""

import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from aincrad_arcade.items import SKILLS
from aincrad_arcade.model import Enemy, Hero, Session


class SpecializationTests(unittest.TestCase):
    def unlocked(self, role):
        hero = Hero(level=6, class_key=role, talents=["edge", "storm"])
        return Session(hero)

    def test_all_attack_directions(self):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            with self.subTest(direction=(dx, dy)):
                s = Session()
                s.move(dx, dy, 0.02)
                x, y = s.pos
                front = Enemy.spawn("slime", x + dx * 70, y + dy * 70)
                behind = Enemy.spawn("slime", x - dx * 35, y - dy * 35)
                s.enemies = [behind, front]
                self.assertTrue(s.strike())
                self.assertLess(front.hp, front.max_hp)
                self.assertEqual(behind.hp, behind.max_hp)
                self.assertAlmostEqual(math.cos(s.attack_zone.angle), dx)
                self.assertAlmostEqual(math.sin(s.attack_zone.angle), dy)

    def test_render_rotation_sign(self):
        from aincrad_arcade.vfx import sprite

        for angle in (0, 90, 180, -90):
            with (
                patch("aincrad_arcade.vfx.effect_texture"),
                patch("aincrad_arcade.vfx.arcade.draw_texture_rect") as draw,
            ):
                sprite("lunar", (255, 255, 255), 50, 50, 100, 100, angle)
                self.assertEqual(draw.call_args.kwargs["angle"], -angle)

    def test_starfall_delayed_target(self):
        s = self.unlocked("swordsman")
        x, y = s.pos
        target = Enemy.spawn("dummy", x + 150, y)
        behind = Enemy.spawn("dummy", x - 70, y)
        s.enemies = [target, behind]
        self.assertTrue(s.strike(ultimate=True, aim=target.pos))
        self.assertEqual(target.hp, target.max_hp)
        self.assertIsNotNone(s.pending_strike)
        s.update(0.21)
        self.assertEqual(target.hp, target.max_hp)
        s.update(0.22)
        self.assertLess(target.hp, target.max_hp)
        self.assertEqual(behind.hp, behind.max_hp)
        self.assertIsNone(s.pending_strike)
        remaining = target.hp
        s.update(0.1)
        self.assertEqual(target.hp, remaining)

    def test_bastion_waits_and_counters_once(self):
        s = self.unlocked("warden")
        x, y = s.pos
        enemy = Enemy.spawn("dummy", x + 50, y)
        s.enemies = [enemy]
        self.assertTrue(s.strike(ultimate=True))
        self.assertEqual(enemy.hp, enemy.max_hp)
        before = s.hero.hp
        s.receive_damage(50, source=enemy)
        self.assertLess(before - s.hero.hp, 12)
        self.assertGreater(before - s.hero.hp, 0)
        self.assertLess(enemy.hp, enemy.max_hp)
        self.assertEqual(s.ward_time, 0)
        remaining = enemy.hp
        s.invincible = 0
        s.receive_damage(30, source=enemy)
        self.assertEqual(enemy.hp, remaining)

    def test_comet_stops_at_wall(self):
        s = self.unlocked("duelist")
        x, y = s.pos
        front = Enemy.spawn("dummy", x + 45, y)
        far = Enemy.spawn("dummy", x + 130, y)
        s.enemies = [front, far]
        self.assertTrue(
            s.strike(
                ultimate=True, aim=(x + 205, y), blocked=lambda px, py: px >= x + 80
            )
        )
        self.assertGreater(s.hero.x, x + 60)
        self.assertLess(s.hero.x, x + 80)
        self.assertLess(front.hp, front.max_hp)
        self.assertEqual(far.hp, far.max_hp)

    def test_level_and_point_gates(self):
        h = Hero(level=3, skill_points=10)
        self.assertTrue(h.learn("edge"))
        self.assertFalse(h.learn("storm"))
        self.assertFalse(h.learn("flow"))
        h.level = 6
        h.skill_points = 1
        self.assertFalse(h.learn("storm"))
        h.skill_points = 2
        self.assertTrue(h.learn("storm"))
        self.assertEqual(h.skill_points, 0)
        self.assertEqual(SKILLS[h.class_key][1].effect, "starfall")

    def test_natural_progression_without_respawns(self):
        session = Session()
        for floor, required in ((1, 5), (2, 8)):
            self.assertEqual(session.hero.floor, floor)
            session.quest()
            for enemy in tuple(session.enemies):
                session.kill(enemy)
            session.quest()
            session.quest()
            session.chest(0)
            session.quest()
            session.quest()
            self.assertGreaterEqual(session.hero.level, required)
            self.assertTrue(session.enter_arena())
            session.kill(session.enemies[0])
            session.exit_room()
            session.quest()
            if floor == 1:
                self.assertTrue(session.change_floor(2))

    def test_old_save_refund(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "old.json"
            h = Hero(level=5, gold=321, talents=["edge", "storm"], skill_points=1)
            h.save(path)
            data = json.loads(path.read_text(encoding="utf-8"))
            data.pop("talent_version")
            path.write_text(json.dumps(data), encoding="utf-8")
            recovered = Hero.load(path)
            self.assertEqual((recovered.level, recovered.gold), (5, 321))
            self.assertEqual(recovered.talents, [])
            self.assertEqual(recovered.skill_points, 3)
