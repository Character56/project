"""Главное меню, компактный HUD и повторно используемые компоненты."""

from dataclasses import dataclass

import arcade

from .data import ARENA_EXIT, ENTRANCE_POS, TRAINING_POS
from .items import SKILLS
from .model import (
    CHESTS,
    ENEMIES,
    FLOORS,
    GATE_POS,
    SAVE_PATH,
    Hero,
    distance,
)
from .quests import status as quest_status
from .theme import (
    BORDER,
    GOLD,
    MUTED,
    RED,
    TEAL,
    TEXT,
    H,
    W,
    action_button,
    box,
    rounded,
)
from .vfx import SKILL_COLORS, ability_icon


@dataclass
class Button:
    x: float
    y: float
    w: float
    h: float
    callback: object
    enabled: bool = True

    def contains(self, x, y):
        return self.x <= x <= self.x + self.w and self.y <= y <= self.y + self.h


class Interface:
    def label(
        self,
        txt,
        x,
        y,
        size=14,
        color=TEXT,
        *,
        center=False,
        bold=False,
        title=False,
        right=False,
    ):
        if self.world_layer:
            self.world_labels.append(
                (
                    txt,
                    x,
                    y,
                    size,
                    color,
                    {"center": center, "bold": bold, "title": title, "right": right},
                )
            )
            return
        txt = str(txt)
        font = "Inter"
        anchor = "center" if center else "right" if right else "left"
        scale = self.text_scale
        key = (txt, round(size * scale, 2), color, anchor, bold, font)
        if key not in self.cache:
            self.cache[key] = arcade.Text(
                txt,
                x * scale,
                y * scale,
                color,
                size * scale,
                font_name=font,
                bold=bold,
                anchor_x=anchor,
                anchor_y="center",
            )
            if len(self.cache) > 900:
                self.cache.popitem(last=False)
        self.draw_native_text(key, x, y)

    def draw_native_text(self, key, x, y):
        text = self.cache[key]
        self.cache.move_to_end(key)
        text.x = round(x * self.text_scale)
        text.y = round(y * self.text_scale)
        # Native physical glyphs; no nearest-neighbor enlargement.
        if self.text_scale == 1:
            text.draw()
        else:
            self.text_camera.use()
            text.draw()
            self.ui_camera.use()

    def paragraph(self, txt, x, y, w, size=14, color=MUTED):
        scale = self.text_scale
        key = ("paragraph", txt, round(size * scale, 2), color, int(w * scale))
        if key not in self.cache:
            self.cache[key] = arcade.Text(
                txt,
                x * scale,
                y * scale,
                color,
                size * scale,
                font_name="Inter",
                width=int(w * scale),
                multiline=True,
                anchor_y="top",
            )
            if len(self.cache) > 900:
                self.cache.popitem(last=False)
        self.draw_native_text(key, x, y)

    def button(
        self, txt, x, y, w, h, callback, *, primary=False, enabled=True, icon=None
    ):
        b = Button(x, y, w, h, callback, enabled)
        self.buttons.append(b)
        hover = b.contains(*self.mouse) and enabled
        state = "disabled" if not enabled else "hover" if hover else "normal"
        action_button(x, y, w, h, "primary" if primary else "normal", state)
        if icon:
            self.icon(icon, x + 14, y + (h - 26) / 2, 26)
        self.label(
            txt,
            x + w / 2 + (9 if icon else 0),
            y + h / 2,
            13 if h < 43 else 14,
            GOLD if hover else TEXT if enabled else MUTED,
            center=True,
            bold=False,
        )

    def icon(self, kind, x, y, size=32):
        tex = self.art.item(kind)
        scale = min(size / tex.width, size / tex.height)
        ww, hh = tex.width * scale, tex.height * scale
        arcade.draw_texture_rect(
            tex,
            arcade.LBWH(x + (size - ww) / 2, y + (size - hh) / 2, ww, hh),
            pixelated=True,
        )

    def meter(self, label, value, mx, x, y, w, col):
        self.label(label, x, y + 14, 11, MUTED)
        self.label(f"{int(value)}/{int(mx)}", x + w, y + 14, 11, TEXT, right=True)
        box(x, y, w, 7, (42, 57, 62))
        filled = w * max(0, min(1, value / max(1, mx)))
        if filled > 0:
            box(x, y, filled, 7, col)
            box(x + 1, y + 5, max(0, filled - 2), 1, (255, 255, 255, 100))

    def mini_map(self, x, y, w, h, large=False):
        # Оригинальная схема создана из фактической карты, не статическая картинка.
        box(x, y, w, h, (50, 79, 59) if self.hero.floor == 1 else (126, 90, 54), BORDER)
        arcade.draw_texture_rect(
            self.world.map_texture, arcade.LBWH(x, y, w, h), pixelated=True
        )

        l, r, b, t = self.world.map_bounds

        def xy(wx, wy):
            return x + (wx - l) / (r - l) * w, y + (wy - b) / (t - b) * h

        def point(wx, wy, col, radius):
            arcade.draw_circle_filled(*xy(wx, wy), radius, col, num_segments=12)

        for _, _, _, px, py in self.world.npc_positions(self.clock):
            point(px, py, GOLD, 3 if large else 2)
        for e in self.session.enemies:
            if not e.dead:
                point(
                    e.x,
                    e.y,
                    RED if e.boss else (223, 145, 100) if e.mini else (208, 103, 103),
                    5 if e.large else 2.3,
                )
        if self.session.region == "field":
            for i, (cx, cy) in enumerate(CHESTS):
                if f"{self.hero.floor}:{i}" not in self.hero.opened:
                    point(cx, cy, (255, 229, 146), 4 if large else 3)
            point(*GATE_POS, TEAL, 5 if large else 3)
            point(*ENTRANCE_POS, (238, 155, 100), 5 if large else 4)
            point(*TRAINING_POS, (142, 201, 245), 5 if large else 3)
        else:
            point(*ARENA_EXIT, TEAL, 5 if large else 3)
        point(*self.session.pos, TEXT, 5 if large else 4)
        arcade.draw_circle_outline(
            *xy(*self.session.pos),
            7 if large else 5,
            TEAL,
            1,
        )

    def draw_menu(self):
        box(0, 0, W, H, (8, 18, 24, 85))
        rounded(32, 26, 438, 668, (27, 20, 35, 247), BORDER, 13, True)
        box(56, 663, 75, 3, GOLD)
        self.label("AINCRAD", 56, 606, 41, GOLD, title=True)
        self.label("Путь мечника", 59, 550, 20, TEXT)
        self.label("Arcade  •  Alpha 0.6", 59, 517, 11, MUTED)
        arcade.draw_line(58, 492, 444, 492, BORDER)
        self.button(
            "Продолжить игру",
            56,
            428,
            390,
            51,
            lambda: self.start(Hero.load()),
            primary=True,
            enabled=SAVE_PATH.exists(),
        )
        self.button(
            "Новая игра",
            56,
            366,
            390,
            49,
            lambda: self.open("new") if SAVE_PATH.exists() else self.open("class"),
            icon="sword",
        )
        self.label("Свободный режим", 58, 326, 12, GOLD, bold=True)
        self.button(
            "Этаж 1",
            56,
            267,
            189,
            44,
            lambda: self.choose_free(1),
            primary=True,
        )
        self.button(
            "Этаж 2",
            257,
            267,
            189,
            44,
            lambda: self.choose_free(2),
            primary=True,
        )
        self.button("Настройки", 56, 204, 390, 44, lambda: self.open("settings"))
        self.button("Выход", 56, 148, 390, 44, self.window.close)
        self.button("Справочник", 56, 68, 390, 44, lambda: self.open("guide"))
        rounded(943, 28, 305, 69, (26, 19, 34, 230), BORDER, 8)
        self.label(FLOORS[self.world.floor]["name"], 962, 73, 18, GOLD, title=True)
        self.label(FLOORS[self.world.floor]["subtitle"], 962, 48, 12, TEXT)

    def skill_slot(
        self, key, name, icon, x, y, action, cool=0, enabled=True, amount=None
    ):
        w, h = 116, 70
        button = Button(x, y, w, h, action, enabled and cool <= 0)
        self.buttons.append(button)
        hover = button.contains(*self.mouse) and button.enabled
        state = "disabled" if not button.enabled else "hover" if hover else "normal"
        action_button(x, y, w, h, "slot", state)
        if icon in SKILL_COLORS:
            ability_icon(icon, x + 6, y + 27, 36)
        else:
            self.icon(icon, x + 9, y + 29, 31)
        self.label(key, x + 46, y + 48, 11, GOLD, bold=True)
        self.label(
            name,
            x + w / 2,
            y + 15,
            10,
            TEXT if enabled else MUTED,
            center=True,
            bold=True,
        )
        if amount is not None:
            self.label(f"×{amount}", x + w - 7, y + 49, 10, TEXT, right=True)
        if cool > 0:
            rounded(x + 4, y + 4, w - 8, h - 8, (8, 16, 24, 180), r=6)
            self.label(
                f"{cool:.1f} c", x + w / 2, y + h / 2, 17, TEXT, center=True, bold=True
            )
        elif not enabled:
            rounded(x + 4, y + 4, w - 8, h - 8, (8, 16, 24, 160), r=6)
            self.label("Не изучен", x + w / 2, y + 39, 10, MUTED, center=True)

    def draw_game(self):
        # Герой. Большая карта остаётся в центре, HUD закреплён по краям.
        rounded(16, 538, 305, 166, (30, 23, 39, 239), BORDER, 10, True)
        rounded(27, 632, 61, 61, (56, 41, 66), GOLD, 8)
        arcade.draw_texture_rect(
            self.art.face_portrait(self.hero.role["actor"]),
            arcade.LBWH(31, 636, 53, 53),
            pixelated=False,
        )
        self.label(self.hero.role["name"], 100, 677, 18, TEXT, bold=True)
        self.label(f"Уровень {self.hero.level}", 100, 653, 12, GOLD)
        self.icon("gold", 233, 648, 19)
        self.label(self.hero.gold, 305, 657, 12, GOLD, right=True, bold=True)
        self.meter("Здоровье", self.hero.hp, self.hero.max_hp, 30, 614, 277, RED)
        self.meter("Энергия", self.hero.energy, 100, 30, 582, 277, TEAL)
        self.meter("Опыт", self.hero.xp, self.hero.next_xp, 30, 550, 277, GOLD)
        # Название области и время суток.
        rounded(416, 657, 448, 47, (34, 25, 44, 237), BORDER, 9, True)
        self.label(
            f"ЭТАЖ {self.hero.floor}  /  {FLOORS[self.hero.floor]['name']}",
            640,
            686,
            15,
            TEXT,
            center=True,
            bold=True,
        )
        self.label(self.zone_name(), 640, 666, 10, GOLD, center=True)
        # Миникарта, поручение, меню.
        rounded(1021, 521, 243, 183, (30, 23, 39, 238), BORDER, 10, True)
        self.label("КАРТА", 1035, 687, 12, GOLD, bold=True)
        night = self.night > 0.45
        self.icon("moon" if night else "sun", 1219, 674, 23)
        self.mini_map(1035, 545, 215, 119)
        self.label("Карта области", 1035, 533, 10, MUTED)
        count = sum(
            f"{self.hero.floor}:{i}" in self.hero.opened for i in range(len(CHESTS))
        )
        if self.session.region == "field":
            self.label(f"Сундуки {count}/2", 1250, 533, 10, GOLD, right=True)
        rounded(1021, 410, 243, 101, (30, 23, 39, 238), BORDER, 10, True)
        self.label("ПОРУЧЕНИЕ", 1035, 493, 11, GOLD, bold=True)
        quest = (
            quest_status(self.hero)
            if self.session.region != "training"
            else "Без потери ресурсов"
        )
        self.label(quest, 1035, 471, 12, TEXT)
        self.label("СТРАЖ ЭТАЖА", 1035, 447, 10, GOLD, bold=True)
        self.label(
            "Побеждён"
            if self.hero.floor in self.hero.cleared
            else f"Уровень {self.session.boss_level}  •  дальние врата",
            1035,
            426,
            11,
            MUTED,
        )
        self.button(
            "Герой" + (" +" if self.hero.points else ""),
            1021,
            366,
            117,
            35,
            lambda: self.open("character"),
        )
        self.button("Рюкзак", 1147, 366, 117, 35, lambda: self.open("inventory"))
        self.button(
            "Навыки" + (" +" if self.hero.skill_points else ""),
            1021,
            323,
            117,
            35,
            lambda: self.open("talents"),
        )
        self.button("Меню", 1147, 323, 117, 35, lambda: self.open("pause"))
        # Полоса босса видна только рядом с ареной (или мини-боссом).
        boss = next(
            (
                e
                for e in self.session.enemies
                if not e.dead
                and e.large
                and (
                    self.session.region == "arena"
                    or distance(e.pos, self.session.pos) < 240
                )
            ),
            None,
        )
        if boss:
            rounded(
                355,
                588,
                570,
                59,
                (28, 25, 31, 241),
                GOLD if boss.phase == 2 else BORDER,
                9,
                True,
            )
            self.label(ENEMIES[boss.key][0], 640, 630, 18, TEXT, center=True, bold=True)
            self.label(
                f"Фаза {boss.phase}" if boss.boss else "Мини-босс",
                911,
                630,
                10,
                GOLD,
                right=True,
            )
            box(371, 600, 538, 13, (65, 48, 51))
            box(371, 600, 538 * max(0, boss.hp / boss.max_hp), 13, RED)
            self.label(
                f"{int(max(0, boss.hp))} / {boss.max_hp}",
                640,
                606,
                10,
                TEXT,
                center=True,
                bold=True,
            )
        # Небольшие уведомления, не заслоняют центр арены.
        for i, (notice, remaining) in enumerate(self.notices[-3:]):
            y = 502 - i * 32
            rounded(16, y, 305, 29, (32, 24, 42, 224), BORDER, 6)
            short = notice if len(notice) < 44 else notice[:41] + "…"
            self.label(short, 27, y + 14, 10, TEAL)
        near = self.nearby()
        if near:
            prompt = (
                "Открыть сундук"
                if near.startswith("chest:")
                else {
                    "gate": "Переход между этажами",
                    "arena": "Войти в зал",
                    "training": "Учебный двор",
                    "exit_room": "Выйти из двора"
                    if self.session.region == "training"
                    else "Выйти из зала",
                }.get(near, "Поговорить")
            )
            rounded(480, 103, 320, 38, (31, 23, 40, 240), TEAL, 8, True)
            self.label(f"E  •  {prompt}", 640, 122, 13, TEXT, center=True, bold=True)
        if self.session.combo and self.session.combo_timer > 0:
            self.label(
                f"КОМБО  ×{self.session.combo}",
                640,
                155,
                15,
                GOLD,
                center=True,
                bold=True,
            )
        # Панель способностей.
        rounded(261, 13, 758, 85, (26, 19, 35, 230), BORDER, 10, True)
        slots = [
            (
                "ПРОБЕЛ",
                "Удар",
                "sword",
                lambda: self.attack(),
                self.session.cooldowns["attack"],
                True,
                None,
            ),
            (
                "Q",
                SKILLS[self.hero.class_key][0].short,
                SKILLS[self.hero.class_key][0].effect,
                lambda: self.attack(True),
                self.session.cooldowns["skill"],
                True,
                None,
            ),
            (
                "R",
                SKILLS[self.hero.class_key][1].short,
                SKILLS[self.hero.class_key][1].effect,
                lambda: self.attack(ultimate=True),
                self.session.cooldowns["ultimate"],
                "storm" in self.hero.talents,
                None,
            ),
            (
                "SHIFT",
                "Уклонение",
                "dash",
                self.dash,
                self.session.cooldowns["dash"],
                True,
                None,
            ),
            (
                "F",
                "Парирование",
                "guard",
                self.parry,
                self.session.cooldowns["parry"],
                True,
                None,
            ),
            (
                "H",
                "Зелье",
                "potion",
                self.heal,
                self.session.cooldowns["heal"],
                self.hero.potions > 0,
                self.hero.potions,
            ),
        ]
        for i, (key, name, ic, callback, cool, enabled, amount) in enumerate(slots):
            self.skill_slot(
                key, name, ic, 269 + i * 124, 21, callback, cool, enabled, amount
            )
        self.button("Справочник", 16, 21, 205, 46, lambda: self.open("guide"))
        self.button("Сохранить", 1040, 21, 224, 46, self.save)
        if self.free_mode:
            self.label("Свободный режим", 18, 83, 10, MUTED)
