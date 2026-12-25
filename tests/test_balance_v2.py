"""Проверки классов, геометрии, ограничений и разных режимов."""

import unittest

from aincrad_arcade.combat import Zone, enemy_zone
from aincrad_arcade.items import SKILLS, talents_for
from aincrad_arcade.model import BOSS_POS, Enemy, Hero, Session


class BalanceTests(unittest.TestCase):
    def test_speed_soft_cap(self):
        for role in SKILLS:
            h = Hero(class_key=role, points=100)
            base = h.speed
            for _ in range(5):
                self.assertTrue(h.spend("agility"))
            self.assertEqual(h.speed - base, 20)
            for _ in range(9):
                self.assertTrue(h.spend("agility"))
            self.assertEqual(h.speed - base, 38)
            self.assertFalse(h.spend("agility"))
            h.agility = 100
            self.assertEqual(h.speed - base, 38)

    def test_normal_free_mode_separate(self):
        normal = Session(Hero.free_hero())
        normal.hero.level = 3
        free_mode = Session(Hero.free_hero(), free_mode=True)
        self.assertGreater(normal.boss_level, free_mode.boss_level)
        self.assertFalse(normal.enter_arena())
        normal.hero.level = normal.boss_level
        self.assertTrue(normal.enter_arena())
        self.assertTrue(free_mode.enter_arena())
        self.assertGreater(normal.enemies[-1].max_hp, free_mode.enemies[-1].max_hp)
        for s in (normal, free_mode):
            s.hero.x, s.hero.y = BOSS_POS
            self.assertTrue(s.strike(True))
        self.assertLess(free_mode.enemies[-1].hp, free_mode.enemies[-1].max_hp)
        self.assertGreater(
            normal.enemies[-1].hp / normal.enemies[-1].max_hp,
            free_mode.enemies[-1].hp / free_mode.enemies[-1].max_hp,
        )

    def test_skill_tree_names_and_power(self):
        self.assertEqual(len({talents_for(role)["storm"][0] for role in SKILLS}), 3)
        for role, (basic, advanced) in SKILLS.items():
            self.assertGreater(advanced.power, basic.power)
            self.assertGreater(advanced.cooldown, basic.cooldown)
            self.assertGreater(advanced.cost, basic.cost)
            h = Hero.free_hero(1, role)
            s = Session(h, free_mode=True)
            self.assertFalse(s.strike(ultimate=True))
            self.assertTrue(h.learn("edge"))
            self.assertTrue(h.learn("storm"))
            self.assertTrue(s.strike(ultimate=True))
            self.assertEqual(s.attack_effect, advanced.effect)

    def test_duelist_line_not_circle(self):
        s = Session(Hero.free_hero(1, "duelist"), free_mode=True)
        s.hero.learn("edge")
        s.hero.learn("storm")
        x, y = s.pos
        a, b, side = [
            Enemy.spawn("spider", *p) for p in [(x + 70, y), (x + 130, y), (x, y + 90)]
        ]
        s.enemies = [a, b, side]
        s.strike(ultimate=True, aim=(x + 200, y))
        self.assertLess(a.hp, a.max_hp)
        self.assertLess(b.hp, b.max_hp)
        self.assertEqual(side.hp, side.max_hp)

    def test_warden_shield_not_full_invincibility(self):
        s = Session(Hero(class_key="warden"))
        s.hero.hp = s.hero.max_hp
        s.strike(True)
        before = s.hero.hp
        s.receive_damage(30)
        self.assertGreater(before - s.hero.hp, 0)
        self.assertLess(before - s.hero.hp, 15)

    def test_potion_cooldown(self):
        for mode in (False, True):
            s = Session(free_mode=mode)
            s.hero.hp = 5
            self.assertTrue(s.heal())
            self.assertFalse(s.heal())
            s.hero.hp = 5
            s.update(s.difficulty.heal_cooldown + 0.01)
            self.assertTrue(s.heal())

    def test_zone_shapes(self):
        line = Zone("line", 0, 0, 100, 0, 20)
        self.assertTrue(line.contains((90, 15)))
        self.assertFalse(line.contains((90, 30)))
        self.assertFalse(line.contains((-10, 0)))
        self.assertTrue(Zone("cone", 0, 0, 100, 0, 0.7).contains((50, 10)))
        self.assertFalse(Zone("cone", 0, 0, 100, 0, 0.7).contains((0, 50)))
        e = Enemy.spawn("cyclops", 50, 50)
        e.pattern = "target"
        e.aim_x, e.aim_y = 120, 100
        self.assertEqual((enemy_zone(e).x, enemy_zone(e).y), (120, 100))
