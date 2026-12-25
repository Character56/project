import tempfile
import unittest
from pathlib import Path

from aincrad_arcade.model import Hero, Session


class ModelTests(unittest.TestCase):
    def test_level_up_and_points(self):
        hero = Hero()
        hero.gain(hero.next_xp)
        self.assertEqual((hero.level, hero.points), (2, 2))
        self.assertTrue(hero.spend("vitality"))
        self.assertEqual(hero.hp, hero.max_hp)

    def test_quest(self):
        s = Session()
        s.quest()
        for enemy in s.enemies[:3]:
            s.kill(enemy)
        self.assertEqual(s.hero.quest["1"], 4)
        s.quest()
        self.assertEqual(s.hero.quest["1"], 5)
        gold = s.hero.gold
        s.quest()
        self.assertEqual(s.hero.gold, gold)

    def test_boss_gate(self):
        s = Session()
        self.assertFalse(any(e.boss for e in s.enemies))
        self.assertFalse(s.enter_arena())
        self.assertFalse(s.change_floor(2))
        s.hero.level = s.boss_level
        self.assertTrue(s.enter_arena())
        boss = next(e for e in s.enemies if e.boss)
        s.kill(boss)
        self.assertTrue(s.exit_room())
        self.assertTrue(s.change_floor(2))
        self.assertEqual(s.hero.floor, 2)

    def test_combat_cooldown(self):
        s = Session(Hero.free_hero())
        e = s.enemies[0]
        s.hero.x, s.hero.y = e.pos
        self.assertTrue(s.strike())
        self.assertLess(e.hp, e.max_hp)
        self.assertFalse(s.strike())

    def test_dodge(self):
        s = Session()
        old = s.hero.hp
        self.assertTrue(s.dash())
        s.receive_damage(20)
        self.assertEqual(s.hero.hp, old)
        self.assertFalse(s.dash())

    def test_save_roundtrip(self):
        hero = Hero.free_hero(2)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "save.json"
            hero.save(path)
            self.assertEqual(Hero.load(path), hero)
            path.write_text("invalid json")
            self.assertEqual(Hero.load(path).level, 1)

    def test_revive(self):
        s = Session()
        s.receive_damage(100)
        self.assertTrue(s.defeated)
        s.revive()
        self.assertFalse(s.defeated)
        self.assertEqual(s.hero.hp, s.hero.max_hp)


if __name__ == "__main__":
    unittest.main()
