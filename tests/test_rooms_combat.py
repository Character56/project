"""Проверка изоляции зон, парирования, агрессии и цепочки поручений."""

import tempfile
import unittest
from pathlib import Path

from aincrad_arcade.data import ENTRANCE_POS, TRAINING_POS
from aincrad_arcade.model import Enemy, Hero, Session
from aincrad_arcade.quests import stage


class RoomCombatTests(unittest.TestCase):
    def test_training_no_rewards_and_restore(self):
        h = Hero()
        h.hp, h.energy, h.potions = 46, 34, 2
        s = Session(h)
        original = (h.hp, h.energy, h.potions, h.gold, h.xp, h.level)
        self.assertTrue(s.enter_training())
        self.assertEqual(len(s.enemies), 2)
        self.assertFalse(s.enter_arena())
        self.assertFalse(s.chest(0))
        self.assertFalse(s.change_floor(2))
        d = s.enemies[0]
        s.kill(d)
        s.receive_damage(999)
        s.hero.energy = 12
        self.assertFalse(s.defeated)
        s.update(2)
        self.assertFalse(s.enemies[0].dead)
        self.assertEqual(s.save_overrides()["hp"], original[0])
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "save.json"
            h.save(p, overrides=s.save_overrides())
            restored = Hero.load(p)
            self.assertEqual((restored.x, restored.y), TRAINING_POS)
            self.assertEqual(
                (restored.hp, restored.energy, restored.potions), original[:3]
            )
        self.assertTrue(s.exit_room())
        self.assertEqual((h.hp, h.energy, h.potions, h.gold, h.xp, h.level), original)
        self.assertEqual(s.pos, TRAINING_POS)

    def test_room_retreat_and_reset(self):
        h = Hero(level=5)
        s = Session(h)
        field = s.enemies
        self.assertTrue(s.enter_arena())
        boss = s.enemies[0]
        self.assertTrue(boss.boss)
        boss.hp = 1
        self.assertFalse(s.change_floor(2))
        self.assertTrue(s.exit_room())
        self.assertIs(s.enemies, field)
        self.assertEqual(s.pos, ENTRANCE_POS)
        s.enter_arena()
        self.assertEqual(s.enemies[0].hp, s.enemies[0].max_hp)
        self.assertNotEqual(s.enemies[0], boss)

    def test_parry_counters_only_direct_attacks(self):
        s = Session()
        e = Enemy.spawn("bat", s.hero.x + 30, s.hero.y)
        hp = s.hero.hp
        self.assertTrue(s.parry())
        s.receive_damage(40, source=e, parryable=True)
        self.assertEqual(s.hero.hp, hp)
        self.assertGreater(e.stagger, 0)
        self.assertGreater(s.counter_time, 0)
        self.assertFalse(s.parry())
        s.enemies = [e]
        start = e.hp
        self.assertTrue(s.strike())
        self.assertLess(e.hp, start)
        self.assertEqual(s.counter_time, 0)
        self.assertTrue(any(event.kind == "parry" for event in s.events))
        s = Session()
        self.assertTrue(s.parry())
        s.receive_damage(40, source=e, parryable=False)
        self.assertLess(s.hero.hp, hp)

    def test_parry_miss_and_dodge(self):
        s = Session()
        e = Enemy.spawn("bat", s.hero.x + 30, s.hero.y)
        self.assertTrue(s.parry())
        s.update(0.35)
        s.receive_damage(30, source=e, parryable=True)
        self.assertLess(s.hero.hp, s.hero.max_hp)
        s = Session()
        self.assertTrue(s.dash())
        start = s.hero.hp
        s.receive_damage(50, source=e, parryable=False)
        self.assertEqual(s.hero.hp, start)
        self.assertTrue(any(event.kind == "dodge" for event in s.events))

    def test_smaller_aggro_and_leash(self):
        s = Session()
        x, y = s.pos
        e = Enemy.spawn("slime", x + 200, y)
        s.enemies = [e]
        s.update(0.016)
        self.assertFalse(e.aggro)
        s.hero.x = x + 90
        s.update(0.016)
        self.assertTrue(e.aggro)
        s.hero.x = x - 180
        s.update(0.016)
        self.assertTrue(e.returning or not e.aggro)

    def test_boss_phase_cannot_skip(self):
        h = Hero(level=5, strength=500, talents=["edge", "storm"])
        s = Session(h)
        s.enter_arena()
        e = s.enemies[0]
        h.x, h.y = e.pos
        self.assertTrue(s.strike(ultimate=True, aim=e.pos))
        s.update(0.43)
        self.assertEqual(e.phase, 2)
        self.assertGreater(e.hp, 0)
        self.assertGreater(e.phase_shift, 0)
        before = e.hp
        s.swing = 0
        self.assertTrue(s.strike())
        self.assertEqual(e.hp, before)

    def test_quest_chain_early_objectives(self):
        s = Session(Hero(level=5))
        s.quest()
        for e in s.enemies[:3]:
            s.kill(e)
        s.quest()
        self.assertEqual(stage(s.hero), 5)
        s.chest(0)
        s.quest()
        self.assertEqual(stage(s.hero), 7)
        mini = next(e for e in s.enemies if e.mini)
        s.kill(mini)
        s.quest()
        self.assertEqual(stage(s.hero), 9)
        s.quest()
        self.assertEqual(stage(s.hero), 10)
        s.enter_arena()
        s.kill(s.enemies[0])
        self.assertEqual(stage(s.hero), 11)
        s.exit_room()
        s.quest()
        self.assertEqual(stage(s.hero), 12)
        gold = s.hero.gold
        s.quest()
        self.assertEqual(s.hero.gold, gold)
