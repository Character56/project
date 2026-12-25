"""Игровой экран: обработка ввода, связь модели, камеры и интерфейса."""

from __future__ import annotations

import math
from collections import OrderedDict
from dataclasses import dataclass

import arcade

from .art import Art
from .audio import Sound
from .data import ARENA_EXIT, ENTRANCE_POS, TRAINING_POS
from .display import Display
from .effects import Effects
from .interface import Interface
from .items import ITEMS
from .model import (
    BOSS_POS,
    CHESTS,
    GATE_POS,
    SAVE_PATH,
    SPAWN,
    WORLD_H,
    WORLD_W,
    Hero,
    Session,
    distance,
)
from .panels import Panels
from .renderer import Renderer
from .rooms import RoomWorld
from .theme import BG, CH, CW, H, W, box
from .vfx import warm_effects
from .world import World


@dataclass
class Floating:
    text: str
    x: float
    y: float
    kind: str
    age: float = 0


class Game(Panels, Interface, Renderer, arcade.View):
    def __init__(self):
        super().__init__()
        self.art = Art()
        warm_effects()
        self.sound = Sound()
        self.display = Display(self.window)
        self.effects = Effects()
        self.session = Session()
        self.world = World(self.art, 1)
        self.world_cache = {(1, "field"): self.world}
        self.camera = arcade.Camera2D(
            viewport=arcade.LBWH(0, 0, W, H),
            projection=arcade.LRBT(-CW / 2, CW / 2, -CH / 2, CH / 2),
            position=SPAWN,
            render_target=self.display.target,
        )
        self.ui_camera = arcade.Camera2D(
            viewport=arcade.LBWH(0, 0, W, H),
            projection=arcade.LRBT(-W / 2, W / 2, -H / 2, H / 2),
            position=(W / 2, H / 2),
        )
        self.text_camera = arcade.Camera2D()
        self.text_scale = 1.0
        self.world_layer = False
        self.world_labels = []
        self.free_floor = 0
        self.menu_camera = arcade.Camera2D(
            viewport=arcade.LBWH(0, 0, W, H),
            projection=arcade.LRBT(-W / 2, W / 2, -H / 2, H / 2),
            position=(640, 440),
            render_target=self.display.target,
        )
        self.buttons = []
        self.mouse = (0, 0)
        self.aim_mouse = None
        self.keys = set()
        self.modal = None
        self.modal_age = 1.0
        self.scene_fade = 0.0
        self.mode = "menu"
        self.free_mode = False
        self.npc = None
        self.dialogue = ""
        self.clock = 0.0
        self.floaters = []
        self.notices = []
        self.cache = OrderedDict()
        self.camera_now = self.clamp_camera(SPAWN)
        self.autosave = 0.0
        self.selected_item = None
        self.craft_message = ""
        self.reduced = False
        self.fs_debounce = 0.0
        self.display_message = ""
        self.victory_delay = -1.0

    @property
    def hero(self):
        return self.session.hero

    @property
    def night(self):
        return max(0, -math.cos(self.session.time * math.tau / 150))

    def zone_name(self):
        x, y = self.session.pos
        if self.session.region == "arena":
            return "Зал стража"
        if self.session.region == "training":
            return "Учебный двор"
        if distance((x, y), ENTRANCE_POS) < 220:
            return "Врата стража"
        if x < 595 and y < 665:
            return "Поселение"
        return "Зона исследования"

    def clamp_camera(self, pos):
        if self.session.region != "field":
            l, r, b, t = self.world.map_bounds
            return ((l + r) / 2, max(b + CH * 0.32, min(t - CH * 0.40, pos[1])))
        return (max(30, min(WORLD_W - 30, pos[0])), max(30, min(WORLD_H - 30, pos[1])))

    def toggle_fullscreen(self):
        if self.fs_debounce > 0:
            return
        self.fs_debounce = 0.45
        self.keys.clear()
        self.mouse = (-1, -1)
        self.aim_mouse = None
        try:
            self.display.toggle()
            self.display_message = ""
        except Exception as exc:  # noqa: BLE001
            self.display_message = "Не удалось переключить режим окна."
            self.notice(self.display_message)
            print("Fullscreen:", exc)

    def toggle_effects(self):
        self.reduced = not self.reduced
        self.effects.clear()

    def save(self, quiet=False):
        if self.free_mode or self.session.defeated:
            if not quiet:
                self.notice("Свободный режим не изменяет основной прогресс.")
            return
        try:
            self.hero.save(overrides=self.session.save_overrides())
            if not quiet:
                self.notice("Прогресс сохранён.")
        except OSError:
            self.notice("Не удалось сохранить файл.")

    def notice(self, txt):
        self.notices.append([txt, 4.0])
        self.notices = self.notices[-3:]

    def start(self, hero, free_mode=False):
        self.free_mode = free_mode
        self.session = Session(hero, free_mode=free_mode)
        self.sync_world()
        if self.world.blocked(hero.x, hero.y):
            hero.x, hero.y = SPAWN
        self.mode = "game"
        self.modal = None
        self.keys.clear()
        self.floaters.clear()
        self.effects.clear()
        self.notices.clear()
        self.camera_now = self.clamp_camera(self.session.pos)
        self.camera.position = self.camera_now
        self.aim_mouse = None
        self.scene_fade = 0.0
        self.selected_item = None
        self.victory_delay = -1
        self.autosave = 0
        self.sound.select("peace")
        self.save(quiet=True)

    def go_menu(self):
        if self.mode == "game":
            self.save(quiet=True)
        if self.session.region != "field":
            self.session.exit_room()
            self.sync_world()
        self.modal = None
        self.mode = "menu"
        self.sound.select("peace")
        self.keys.clear()
        self.buttons.clear()

    def open(self, modal):
        self.modal = modal
        if modal == "craft":
            self.craft_message = ""
        self.modal_age = 0
        self.keys.clear()
        self.buttons.clear()

    def close(self):
        self.modal = None
        self.keys.clear()
        self.buttons.clear()

    def sync_world(self):
        key = (self.hero.floor, self.session.region)
        if key not in self.world_cache:
            self.world_cache[key] = (
                World(self.art, key[0])
                if key[1] == "field"
                else RoomWorld(self.art, *key)
            )
        self.world = self.world_cache[key]

    def scene_changed(self):
        self.sync_world()
        self.update_music()
        self.scene_fade = 0.28
        self.camera_now = self.clamp_camera(self.session.pos)
        self.camera.position = self.camera_now
        self.floaters.clear()
        self.effects.clear()
        self.notices.clear()
        self.close()

    def change_floor(self, floor):
        if self.session.change_floor(floor):
            self.scene_changed()
            self.save(quiet=True)

    def update_music(self):
        in_battle = (
            self.session.region == "arena" and self.hero.floor not in self.hero.cleared
        )
        self.sound.select("arena" if in_battle else "peace")

    def on_hide_view(self):
        if self.mode == "game":
            self.save(quiet=True)
        self.sound.stop()

    def on_show_view(self):
        self.sound.start()

    def on_update(self, dt):
        dt = min(dt, 0.05)
        self.clock += dt
        self.modal_age += dt
        self.sound.update(dt)
        self.scene_fade = max(0.0, self.scene_fade - dt)
        self.fs_debounce = max(0, self.fs_debounce - dt)
        for n in self.notices:
            n[1] -= dt
        self.notices = [n for n in self.notices if n[1] > 0]
        if self.mode != "game" or self.modal:
            return
        dx, dy = self.movement_vector()
        # Маленький hit-stop только в симуляции; цикл отрисовки не блокируется.
        step = dt
        if self.session.hit_pause > 0:
            self.session.hit_pause = max(0, self.session.hit_pause - dt)
            step = dt * 0.25
        self.session.move(dx, dy, step, self.world.blocked)
        self.session.update(step, self.world.blocked)
        for e in self.session.events:
            if e.kind == "notice":
                self.notice(e.text)
                if "побеждён" in e.text or "Победа" in e.text:
                    self.sound.play("victory")
                    self.update_music()
                    self.save(quiet=True)
                if "Оба этажа пройдены" in e.text:
                    self.victory_delay = 1.5
            else:
                if e.text:
                    self.floaters.append(Floating(e.text, e.x, e.y, e.kind))
                if not self.reduced and e.kind in (
                    "damage",
                    "hurt",
                    "death",
                    "enemy_burst",
                    "dash",
                    "parry_ready",
                    "parry",
                    "dodge",
                    "phase",
                    "skill_impact",
                ):
                    self.effects.burst(e.x, e.y, e.kind, e.effect)
                if e.zone is not None:
                    self.effects.impact(e.effect, e.zone)
        self.session.events.clear()
        self.effects.update(dt)
        for f in self.floaters:
            f.age += dt
        self.floaters = [f for f in self.floaters if f.age < 1.2]
        if self.session.defeated:
            self.open("defeat")
        elif self.victory_delay >= 0:
            self.victory_delay -= dt
            if self.victory_delay <= 0:
                self.victory_delay = -1
                self.open("victory")
        cx, cy = self.clamp_camera(self.session.pos)
        ox, oy = self.camera_now
        factor = 1 - math.exp(-dt * 9)
        self.camera_now = (ox + (cx - ox) * factor, oy + (cy - oy) * factor)
        self.autosave += dt
        if self.autosave > 25:
            self.save(quiet=True)
            self.autosave = 0

    def movement_vector(self):
        key = arcade.key
        return (
            int(key.D in self.keys or key.RIGHT in self.keys)
            - int(key.A in self.keys or key.LEFT in self.keys),
            int(key.W in self.keys or key.UP in self.keys)
            - int(key.S in self.keys or key.DOWN in self.keys),
        )

    def on_key_press(self, symbol, modifiers):
        k = arcade.key
        if symbol == k.F11:
            self.toggle_fullscreen()
            return
        if symbol == k.F1 and self.modal != "defeat":
            if self.modal == "guide":
                self.close()
            else:
                self.open("guide")
            return
        if symbol == k.ESCAPE:
            if self.modal == "defeat":
                return
            if self.modal:
                self.close()
            elif self.mode == "game":
                self.open("pause")
            return
        if self.modal or self.mode != "game":
            return
        if symbol in self.keys:
            return
        self.keys.add(symbol)
        if symbol == k.SPACE:
            self.attack()
        elif symbol == k.Q:
            self.attack(True)
        elif symbol == k.R:
            self.attack(ultimate=True)
        elif symbol in (k.LSHIFT, k.RSHIFT):
            self.dash()
        elif symbol == k.F:
            self.parry()
        elif symbol == k.E:
            self.interact()
        elif symbol == k.H:
            self.heal()
        elif symbol == k.C:
            self.open("character")
        elif symbol == k.I:
            self.open("inventory")
        elif symbol == k.M:
            self.open("map")
        elif symbol == k.K:
            self.open("talents")

    def on_key_release(self, symbol, modifiers):
        self.keys.discard(symbol)

    @staticmethod
    def in_world_view(x, y):
        """Игровая область без HUD и полей letterbox."""
        return (
            0 <= x <= W
            and 0 <= y <= H
            and not (
                (x < 330 and y > 535)
                or (x > 1010 and y > 310)
                or y < 101
                or (410 < x < 870 and y > 650)
            )
        )

    def update_pointer(self, x, y):
        self.mouse = self.display.input(x, y)
        if self.mode == "game" and not self.modal and self.in_world_view(*self.mouse):
            self.aim_mouse = self.mouse

    def on_mouse_motion(self, x, y, dx, dy):
        self.update_pointer(x, y)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        self.update_pointer(x, y)

    def cursor_target(self):
        point = self.mouse if self.in_world_view(*self.mouse) else self.aim_mouse
        if point is None:
            return None
        x, y = point
        cx, cy = self.camera.position
        return (cx + (x - W / 2) * CW / W, cy + (y - H / 2) * CH / H)

    def dash(self):
        return self.session.dash(self.world.blocked, vector=self.movement_vector())

    def on_mouse_press(self, x, y, button, modifiers):
        if (
            button == arcade.MOUSE_BUTTON_RIGHT
            and self.mode == "game"
            and not self.modal
        ):
            self.parry()
            return
        if button != arcade.MOUSE_BUTTON_LEFT:
            return
        self.update_pointer(x, y)
        x, y = self.mouse
        # Чёрные поля не являются игровым миром.
        if not (0 <= x <= W and 0 <= y <= H):
            return
        for b in reversed(self.buttons):
            if b.contains(x, y):
                if b.enabled:
                    self.sound.play("click")
                    b.callback()
                return
        if self.mode == "game" and not self.modal and self.in_world_view(x, y):
            self.attack(aim=self.cursor_target())

    def attack(self, skill=False, *, ultimate=False, aim=None):
        # Q/R наводятся по курсору; пробел сохраняет привычный удар по ходу.
        # При щелчке на HUD используется последняя позиция курсора в мире.
        if aim is None and (skill or ultimate):
            aim = self.cursor_target()
        if aim is None:
            dx, dy = self.movement_vector()
            if dx or dy:
                aim = (self.hero.x + dx * 500, self.hero.y + dy * 500)
        if self.session.strike(
            skill, ultimate=ultimate, aim=aim, blocked=self.world.blocked
        ):
            self.sound.play("hit")
            if any(e.dead and e.boss for e in self.session.enemies):
                self.save(quiet=True)

    def parry(self):
        if self.session.parry():
            self.sound.play("click")

    def heal(self):
        if not self.session.heal():
            if self.session.cooldowns["heal"] > 0:
                self.notice("Зелье ещё восстанавливается.")
            else:
                self.notice("Нет зелий или здоровье полное.")

    def nearby(self):
        if self.session.region != "field":
            candidates = [("exit_room", ARENA_EXIT)]
        else:
            candidates = [
                (kind, (x, y))
                for kind, _, _, x, y in self.world.npc_positions(self.clock)
            ]
            candidates.extend(
                (
                    ("gate", GATE_POS),
                    ("arena", ENTRANCE_POS),
                    ("training", TRAINING_POS),
                )
            )
            candidates += [
                (f"chest:{i}", pos)
                for i, pos in enumerate(CHESTS)
                if f"{self.hero.floor}:{i}" not in self.hero.opened
            ]
        name, pos = min(
            candidates, key=lambda item: distance(self.session.pos, item[1])
        )
        return name if distance(self.session.pos, pos) < 95 else None

    def interact(self):
        kind = self.nearby()
        if kind == "arena":
            if self.session.enter_arena():
                self.scene_changed()
                self.notice(
                    "Зал стража"
                    if self.hero.floor not in self.hero.cleared
                    else "Страж повержен."
                )
        elif kind == "training":
            if self.session.enter_training():
                self.scene_changed()
                self.notice("Учебный двор: ресурсы сохранятся.")
        elif kind == "exit_room":
            retreat = (
                self.session.region == "arena"
                and self.hero.floor not in self.hero.cleared
            )
            self.session.exit_room()
            self.scene_changed()
            if retreat:
                self.notice("Вы покинули зал. Страж восстановит силы.")
            self.save(quiet=True)
        elif kind == "gate":
            if self.hero.floor == 1:
                if 1 in self.hero.cleared:
                    self.change_floor(2)
                else:
                    self.notice("Врата откроются после победы над стражем.")
            else:
                self.change_floor(1)
        elif kind and kind.startswith("chest:"):
            if self.session.chest(int(kind.split(":")[1])):
                self.effects.burst(*self.session.pos, "death")
                self.sound.play("victory")
                self.save(quiet=True)
        elif kind:
            self.npc = kind
            self.dialogue = {
                "traveler": "Сундуки спрятаны у лесной тропы. Ищи старые каменные руины.",
                "kai": "Путник! В окрестностях поселения слишком много чудовищ.",
                "mira": "Зелье восстанавливает 45 здоровья. Цена — 15 золота.",
                "orn": "Я могу усилить твой клинок или изготовить предметы из добытых материалов.",
            }[kind]
            self.open("npc")
        else:
            self.notice("Подойдите к жителю, сундуку или вратам.")

    def action_npc(self):
        if self.npc == "kai":
            self.dialogue = self.session.quest()
        elif self.npc == "mira":
            if self.hero.gold >= 15:
                self.hero.gold -= 15
                self.hero.potions += 1
                self.dialogue = "Зелье добавлено в инвентарь."
            else:
                self.dialogue = "Недостаточно золота."
        else:
            price = 35 + 20 * self.hero.upgrade
            if self.hero.upgrade >= 5:
                self.dialogue = "Клинок уже улучшен до предела (+5)."
            elif self.hero.gold >= price:
                self.hero.gold -= price
                self.hero.upgrade += 1
                self.dialogue = "Оружие стало сильнее!"
            else:
                self.dialogue = "Недостаточно золота для ковки."
        self.save(quiet=True)

    def craft(self, key):
        if self.hero.craft(key):
            self.craft_message = "Создан: " + ITEMS[key].name
            self.notice(self.craft_message)
            self.sound.play("click")
            self.selected_item = key
            self.save(quiet=True)

    def jump_boss(self):
        if self.free_mode:
            if self.session.region == "training":
                self.session.exit_room()
            if self.session.region == "field" and not self.session.enter_arena():
                return
            self.hero.x, self.hero.y = BOSS_POS[0] - 120, BOSS_POS[1] - 30
            self.scene_changed()

    def choose_free(self, floor):
        self.free_floor = floor
        self.open("free_class")

    def new_game(self, class_key="swordsman"):
        hero = Hero(class_key=class_key)
        hero.hp = hero.max_hp
        self.start(hero)

    def reset(self):
        try:
            SAVE_PATH.unlink(missing_ok=True)
        except OSError:
            self.notice("Не удалось удалить сохранение.")
            self.close()
            return
        self.mode = "menu"
        self.modal = None
        self.free_mode = False
        self.session = Session()
        self.sync_world()
        self.sound.select("peace")

    def revive(self):
        self.session.revive()
        self.scene_changed()
        self.save(quiet=True)

    def on_draw(self):
        self.display.begin(BG)
        self.buttons.clear()
        self.world_layer = True
        self.world_labels.clear()
        if self.mode == "menu":
            self.menu_camera.position = (
                320 + math.sin(self.clock * 0.18) * 110,
                420 + math.cos(self.clock * 0.15) * 44,
            )
            self.menu_camera.use()
            self.render_world(menu=True)
        else:
            self.camera.position = self.camera_now
            self.camera.use()
            self.render_world()
        self.world_layer = False
        vp = self.display.present()
        if vp is None:
            return
        viewport = arcade.LBWH(vp.x, vp.y, vp.w, vp.h)
        self.ui_camera.viewport = viewport
        self.ui_camera.scissor = viewport
        self.text_camera.viewport = viewport
        self.text_camera.scissor = viewport
        self.text_camera.position = (vp.w / 2, vp.h / 2)
        self.text_camera.projection = arcade.LRBT(
            -vp.w / 2, vp.w / 2, -vp.h / 2, vp.h / 2
        )
        self.text_scale = vp.w / W
        self.ui_camera.use()
        if self.mode == "menu":
            self.draw_menu()
        else:
            cx, cy = self.camera_now
            for txt, x, y, size, color, kwargs in self.world_labels:
                lx, ly = (x - cx) * W / CW + W / 2, (y - cy) * H / CH + H / 2
                if 0 <= lx <= W and 0 <= ly <= H:
                    self.label(txt, lx, ly, size * W / CW, color, **kwargs)
            if self.scene_fade > 0:
                box(0, 0, W, H, (9, 16, 24, round(155 * self.scene_fade / 0.28)))
            self.draw_game()
        if self.modal:
            self.draw_modal()
        self.display.ctx.scissor = None
