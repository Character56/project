import os

os.environ.setdefault("ARCADE_HEADLESS", "true")
os.environ.setdefault("ALSOFT_DRIVERS", "null")

import tempfile
import unittest
from pathlib import Path

from aincrad_arcade.display import Viewport
from aincrad_arcade.model import Hero, Session
from aincrad_arcade.theme import H, W


class ExtensionTests(unittest.TestCase):
    def test_letterbox_and_input(self):
        for size in [(1920, 1080), (1024, 768), (2560, 1080), (800, 450)]:
            v = Viewport.fit(*size)
            self.assertAlmostEqual(v.w / v.h, W / H, places=2)
            self.assertEqual(v.logical(v.x + v.w / 2, v.y + v.h / 2), (640, 360))
        v = Viewport.fit(1024, 768)
        self.assertLess(v.logical(50, 10)[1], 0)

    def test_chest_one_time_and_save(self):
        s = Session()
        self.assertTrue(s.chest(0))
        self.assertFalse(s.chest(0))
        self.assertEqual(s.hero.inventory["armor"], 1)
        self.assertEqual(s.hero.gold, 55)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "save.json"
            s.hero.save(path)
            reopened = Session(Hero.load(path))
            self.assertFalse(reopened.chest(0))

    def test_crafting_and_equipping(self):
        h = Hero.free_hero(1)
        old = h.damage
        self.assertTrue(h.craft("magic_sword"))
        self.assertEqual(h.inventory["ember"], 0)
        self.assertFalse(h.craft("magic_sword"))
        self.assertTrue(h.equip("magic_sword"))
        self.assertGreater(h.damage, old)
        self.assertFalse(h.equip("gold_armor"))

    def test_talent_requirements(self):
        h = Hero.free_hero(1)
        self.assertFalse(h.learn("storm"))
        self.assertTrue(h.learn("edge"))
        self.assertTrue(h.learn("storm"))
        self.assertFalse(h.learn("edge"))
        self.assertEqual(h.skill_points, 3)
        s = Session(h)
        self.assertTrue(s.strike(ultimate=True))

    def test_classes_and_abilities(self):
        a, b, c = Hero(), Hero(class_key="warden"), Hero(class_key="duelist")
        self.assertGreater(b.max_hp, a.max_hp)
        self.assertGreater(c.speed, a.speed)
        s = Session(b)
        self.assertTrue(s.strike(True))
        self.assertGreater(s.shield, 1.9)

    def test_combo_and_energy(self):
        s = Session(Hero.free_hero())
        e = s.enemies[0]
        s.hero.x, s.hero.y = e.x - 30, e.y
        self.assertTrue(s.strike())
        self.assertEqual(s.combo, 1)
        self.assertFalse(s.strike())
        s.update(0.4)
        self.assertTrue(s.strike())
        self.assertEqual(s.combo, 2)
        s.update(0.4)
        self.assertTrue(s.strike())
        self.assertEqual(s.combo, 3)
        s.update(1.3)
        self.assertEqual(s.combo, 0)

    def test_mini_boss_reward(self):
        s = Session(Hero.free_hero())
        mini = next(x for x in s.enemies if x.mini)
        s.kill(mini)
        self.assertIn(1, s.hero.minis)
        self.assertEqual(s.hero.inventory["charm"], 1)
        s.populate()
        self.assertFalse(any(x.mini for x in s.enemies))

    def test_phase_and_telegraph(self):
        s = Session(Hero.free_hero(2), free_mode=True)
        s.enter_arena()
        boss = next(x for x in s.enemies if x.boss)
        boss.hp = boss.max_hp * 0.45
        s.hero.x, s.hero.y = boss.x - 50, boss.y
        s.update(0.016)
        self.assertEqual(boss.phase, 2)
        self.assertEqual(boss.pattern, "target")
        self.assertGreater(boss.windup, 0)
        s.hero.x -= 300
        health = s.hero.hp
        s.update(1.5)
        self.assertEqual(s.hero.hp, health)

    def test_free_mode_can_defeat_both_guardians(self):
        for floor in (1, 2):
            s = Session(Hero.free_hero(floor), free_mode=True)
            s.enter_arena()
            boss = next(x for x in s.enemies if x.boss)
            # Оставляем арену и самого босса; бой без телепорта/внешнего урона.
            s.enemies = [boss]
            s.hero.x, s.hero.y = boss.x - 70, boss.y
            for _ in range(260):
                if s.hero.hp < s.hero.max_hp * 0.7:
                    s.heal()
                if not s.strike(True, aim=boss.pos):
                    s.strike(aim=boss.pos)
                s.update(0.05)
                if boss.dead:
                    break
            self.assertTrue(boss.dead, f"Boss {floor} not defeated")
            self.assertFalse(s.defeated)
            self.assertIn(floor, s.hero.cleared)


if __name__ == "__main__":
    unittest.main()
