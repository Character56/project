"""Проверка настоящего рендера в headless OpenGL (без окна)."""

import os

os.environ.setdefault("ARCADE_HEADLESS", "true")
os.environ.setdefault("ALSOFT_DRIVERS", "null")
import unittest

import arcade

from aincrad_arcade.model import Hero
from aincrad_arcade.view import Game


class ViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.window = arcade.Window(
            1280, 720, visible=False, antialiasing=False, samples=0
        )
        cls.game = Game()
        cls.window.show_view(cls.game)

    @classmethod
    def tearDownClass(cls):
        cls.window.close()

    def test_draw_menu_and_both_worlds(self):
        self.game.go_menu()
        self.game.on_draw()
        for floor in (1, 2):
            self.game.start(Hero.free_hero(floor), True)
            self.game.jump_boss()
            self.game.on_update(0.016)
            self.game.on_draw()
            # Проверка отрисовки боковой панели вне scissor камеры.
            pixel = arcade.get_image().getpixel((960, 100))
            self.assertNotEqual(pixel[:3], (13, 23, 29))

    def test_modal_screens_and_controls(self):
        self.game.start(Hero.free_hero(), True)
        for modal in (
            "character",
            "inventory",
            "map",
            "settings",
            "pause",
            "reset",
            "new",
            "defeat",
            "class",
            "talents",
            "guide",
            "craft",
            "victory",
        ):
            self.game.open(modal)
            self.game.on_draw()
            self.assertTrue(self.game.buttons)
        self.game.npc = "kai"
        self.game.dialogue = "Проверка диалога"
        self.game.open("npc")
        self.game.on_draw()
        self.game.close()
        self.game.on_key_press(arcade.key.D, 0)
        before = self.game.hero.x
        self.game.on_update(0.05)
        self.game.on_key_release(arcade.key.D, 0)
        self.assertGreater(self.game.hero.x, before)

    def test_all_direction_frames_and_effects(self):
        from aincrad_arcade.combat import PATTERNS, enemy_zone
        from aincrad_arcade.items import SKILLS
        from aincrad_arcade.model import Enemy

        art = self.game.art
        for kind in ("hero", "kai", "slime", "snake", "bat"):
            for direction, col in enumerate((0, 2, 3, 1)):
                for frame in range(4):
                    self.assertIs(
                        art.actor(kind, direction, frame)[0],
                        art.cut(f"actors/{kind}.png", col * 16, frame * 16, 16, 16),
                    )
        self.assertEqual(art.actor("guardian", 0, 0)[0].width, 96)
        for role in SKILLS:
            h = Hero.free_hero(1, role)
            h.learn("edge")
            h.learn("storm")
            self.game.start(h, True)
            self.game.jump_boss()
            self.assertTrue(self.game.session.strike(True))
            self.game.on_draw()
            self.game.session.update(5)
            self.game.hero.energy = 100
            self.assertTrue(self.game.session.strike(ultimate=True))
            self.game.on_draw()
        self.game.start(Hero.free_hero(), True)
        x, y = self.game.session.pos
        for i, key in enumerate(PATTERNS):
            enemy = Enemy.spawn(key, x + 80, y + 40)
            enemy.pattern = PATTERNS[key][1]
            enemy.windup = enemy.windup_total = 0.5
            enemy.aim_x, enemy.aim_y = x, y
            self.game.session.enemies = [enemy]
            self.game.effects.clear()
            self.game.effects.impact(key, enemy_zone(enemy))
            self.game.effects.update(0.1)
            self.game.on_draw()

    def test_expanded_map_points(self):
        from collections import deque

        from aincrad_arcade.data import ENTRANCE_POS, TRAINING_POS
        from aincrad_arcade.model import (
            CHESTS,
            GATE_POS,
            MINI_POS,
            SPAWN,
            WORLD_H,
            WORLD_W,
        )

        self.assertEqual((WORLD_W, WORLD_H), (42 * 48, 28 * 48))
        for floor in (1, 2):
            self.game.start(Hero.free_hero(floor), True)
            world = self.game.world
            points = [
                SPAWN,
                ENTRANCE_POS,
                TRAINING_POS,
                GATE_POS,
                MINI_POS,
                *CHESTS,
                *(e.pos for e in self.game.session.enemies),
                *(p[3:5] for p in world.npc_positions(0)),
            ]
            self.assertFalse(any(world.blocked(*p) for p in points))
            cell = lambda p: (round(p[0] / 24), round(p[1] / 24))
            todo = deque([cell(SPAWN)])
            seen = set(todo)
            while todo:
                x, y = todo.popleft()
                for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    q = (x + dx, y + dy)
                    if (
                        q not in seen
                        and 30 <= q[0] * 24 < WORLD_W - 30
                        and 30 <= q[1] * 24 < WORLD_H - 30
                        and not world.blocked(q[0] * 24, q[1] * 24)
                    ):
                        seen.add(q)
                        todo.append(q)
            for p in points:
                q = cell(p)
                self.assertTrue(
                    any(
                        (q[0] + dx, q[1] + dy) in seen
                        for dx, dy in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0))
                    ),
                    p,
                )

    def test_training_and_arena_render_and_cache(self):
        from aincrad_arcade.data import ARENA_EXIT, ENTRANCE_POS, TRAINING_POS

        self.game.start(Hero.free_hero(1), True)
        field = self.game.world
        self.game.hero.x, self.game.hero.y = TRAINING_POS
        self.game.interact()
        self.assertEqual(self.game.session.region, "training")
        room = self.game.world
        for e in self.game.session.enemies:
            self.assertFalse(room.blocked(*e.pos))
        self.game.session.kill(self.game.session.enemies[0])
        self.game.on_update(0.02)
        self.assertTrue(any(p.shard for p in self.game.effects.particles))
        self.game.on_draw()
        self.game.open("map")
        self.game.on_draw()
        self.game.close()
        self.game.hero.x, self.game.hero.y = ARENA_EXIT
        self.game.interact()
        self.assertIs(self.game.world, field)
        self.game.hero.x, self.game.hero.y = TRAINING_POS
        self.game.interact()
        self.assertIs(self.game.world, room)
        self.game.hero.x, self.game.hero.y = ARENA_EXIT
        self.game.interact()
        self.game.hero.x, self.game.hero.y = ENTRANCE_POS
        self.game.interact()
        self.assertEqual(self.game.session.region, "arena")
        self.game.on_draw()
        self.game.open("guide")
        self.game.on_draw()
        self.game.close()

    def test_new_portraits_gates_and_transition_states(self):
        from aincrad_arcade.data import ENTRANCE_POS, TRAINING_POS
        from aincrad_arcade.theme import button_texture
        from aincrad_arcade.transitions import transition_texture

        self.game.start(Hero.free_hero(1), True)
        portraits = [
            self.game.art.dialogue_portrait(k)
            for k in ("kai", "mira", "orn", "traveler")
        ]
        self.assertEqual(len({id(t) for t in portraits}), 4)
        self.assertTrue(all(t.width >= 300 for t in portraits))
        self.assertIs(portraits[0], self.game.art.dialogue_portrait("kai"))
        self.assertIsNot(
            transition_texture("gate", True), transition_texture("gate", False)
        )
        self.assertIs(
            transition_texture("gate", False), transition_texture("gate", False)
        )
        self.assertIs(
            button_texture(120, 42, "normal", "hover"),
            button_texture(120, 42, "normal", "hover"),
        )
        for pos in (ENTRANCE_POS, TRAINING_POS):
            self.game.hero.x, self.game.hero.y = pos
            self.game.camera_now = self.game.clamp_camera(pos)
            self.game.on_draw()
        for kind in ("kai", "mira", "orn", "traveler"):
            self.game.npc = kind
            self.game.dialogue = "Добро пожаловать! Исследуй окрестности поселения."
            self.game.open("npc")
            self.game.on_draw()
            self.assertTrue(self.game.buttons)
            self.game.close()

    def test_music_fades_between_scenes(self):
        self.game.start(Hero.free_hero(1), True)
        sound = self.game.sound
        self.assertEqual(sound.target, "peace")
        self.assertIn("arena", sound.tracks)
        self.game.jump_boss()
        self.assertEqual(sound.target, "arena")
        for _ in range(25):
            sound.update(0.05)
        if not sound.failed:
            self.assertEqual(sound.current, "arena")
            self.assertAlmostEqual(sound.gain, 1)
        self.game.go_menu()
        self.assertEqual(sound.target, "peace")
        for _ in range(25):
            sound.update(0.05)
        if not sound.failed:
            self.assertEqual(sound.current, "peace")
            self.assertAlmostEqual(sound.gain, 1)

    def test_cursor_skills_and_diagonal_dash_from_keys(self):
        import math

        from aincrad_arcade.display import Viewport
        from aincrad_arcade.theme import CH, CW, H, W

        for fullscreen in (False, True):
            with self.subTest(fullscreen=fullscreen):
                if self.window.fullscreen != fullscreen:
                    self.game.fs_debounce = 0
                    self.game.toggle_fullscreen()
                for role, key in (
                    ("duelist", arcade.key.Q),
                    ("swordsman", arcade.key.R),
                ):
                    hero = Hero.free_hero(1, role)
                    hero.learn("edge")
                    hero.learn("storm")
                    self.game.start(hero, True)
                    self.game.session.enemies.clear()
                    self.game.on_draw()
                    x, y = self.game.session.pos
                    cx, cy = self.game.camera_now
                    lx = W / 2 + (x - cx) * W / CW
                    ly = H / 2 + (y + 100 - cy) * H / CH
                    fw, fh = self.window.get_framebuffer_size()
                    ww, wh = self.window.get_size()
                    vp = Viewport.fit(fw, fh)
                    px = (vp.x + lx * vp.w / W) * ww / fw
                    py = (vp.y + ly * vp.h / H) * wh / fh
                    self.game.on_mouse_motion(px, py, 0, 0)
                    self.game.on_key_press(arcade.key.D, 0)
                    self.game.on_key_press(key, 0)
                    self.assertAlmostEqual(self.game.session.aim_angle, math.pi / 2)
                    if key == arcade.key.R:
                        self.assertAlmostEqual(self.game.session.attack_zone.x, x)
                        self.assertGreater(self.game.session.attack_zone.y, y)
                    self.game.on_key_release(key, 0)
                    self.game.on_key_press(arcade.key.W, 0)
                    # Shift сразу после W, без промежуточного кадра игры.
                    self.game.on_key_press(arcade.key.LSHIFT, 0)
                    self.assertAlmostEqual(self.game.session.dash_vector[0], 2**-0.5)
                    self.assertAlmostEqual(self.game.session.dash_vector[1], 2**-0.5)
                    self.game.keys.clear()
        if self.window.fullscreen:
            self.game.fs_debounce = 0
            self.game.toggle_fullscreen()

    def test_fullscreen_cycles_and_click(self):
        self.game.start(Hero.free_hero(), True)
        original = self.game.display.target
        before = self.window.get_framebuffer_size()
        for _ in range(3):
            self.game.fs_debounce = 0
            self.game.toggle_fullscreen()
            self.assertTrue(self.window.fullscreen)
            self.game.on_draw()
            # Clicking on the hero button using physical fullscreen coordinates.
            from aincrad_arcade.display import Viewport
            from aincrad_arcade.theme import H, W

            fw, fh = self.window.get_framebuffer_size()
            ww, wh = self.window.get_size()
            vp = Viewport.fit(fw, fh)
            lx, ly = 1065, 383
            xx = (vp.x + lx * vp.w / W) * ww / fw
            yy = (vp.y + ly * vp.h / H) * wh / fh
            self.game.on_mouse_press(xx, yy, arcade.MOUSE_BUTTON_LEFT, 0)
            self.assertEqual(self.game.modal, "character")
            self.game.close()
            self.game.fs_debounce = 0
            self.game.toggle_fullscreen()
            self.assertFalse(self.window.fullscreen)
            self.game.on_draw()
            self.assertIs(self.game.display.target, original)
        self.assertEqual(self.window.get_framebuffer_size(), before)


if __name__ == "__main__":
    unittest.main()
