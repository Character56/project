"""Окна персонажа, предметов, талантов, диалогов и настроек."""

import arcade

from .interface import Button
from .items import (
    CLASS_INFO,
    ITEMS,
    RARITIES,
    RECIPES,
    SKILLS,
    TALENT_COST,
    talents_for,
)
from .model import NPCS, Hero
from .theme import BORDER, CARD, GOLD, MUTED, RED, TEAL, TEXT, H, W, box, rounded


class Panels:
    def panel(self, title, w=640, h=540):
        self.buttons.clear()
        progress = min(1, self.modal_age / 0.15)
        ease = 1 - (1 - progress) ** 3
        box(0, 0, W, H, (5, 12, 17, int(180 * ease)))
        x, y = (W - w) / 2, (H - h) / 2 + 12 * (1 - ease)
        rounded(x, y, w, h, (31, 24, 40, 253), BORDER, 12, True)
        box(x + 24, y + h - 5, w - 48, 2, GOLD)
        self.label(title, x + 26, y + h - 36, 30, GOLD, title=True)
        arcade.draw_line(x + 26, y + h - 65, x + w - 26, y + h - 65, BORDER)
        return x, y, w, h

    def close_button(self, x, y, w):
        self.button("Закрыть", x + 26, y + 16, w - 52, 39, self.close, primary=True)

    def draw_modal(self):
        modal = self.modal
        if modal == "pause":
            x, y, w, _h = self.panel("Пауза", 420, 445)
            self.button(
                "Продолжить", x + 28, y + 300, w - 56, 47, self.close, primary=True
            )
            self.button(
                "Настройки", x + 28, y + 241, w - 56, 47, lambda: self.open("settings")
            )
            self.button(
                "Справочник", x + 28, y + 182, w - 56, 47, lambda: self.open("guide")
            )
            self.button("Сохранить", x + 28, y + 123, w - 56, 47, self.save)
            self.button("Главное меню", x + 28, y + 63, w - 56, 47, self.go_menu)
        elif modal == "guide":
            self.draw_guide()
        elif modal == "settings":
            self.draw_settings()
        elif modal in ("reset", "new"):
            x, y, w, _h = self.panel("Подтверждение", 550, 265)
            self.label(
                "Текущий прогресс будет стёрт.", x + 28, y + 142, 16, RED, bold=True
            )
            self.label("Действие нельзя отменить.", x + 28, y + 112, 13, MUTED)
            self.button("Отмена", x + 28, y + 26, 237, 48, self.close, primary=True)
            self.button(
                "Подтвердить",
                x + 282,
                y + 26,
                240,
                48,
                self.reset if modal == "reset" else lambda: self.open("class"),
            )
        elif modal in ("class", "free_class"):
            self.draw_classes()
        elif modal == "character":
            self.draw_character()
        elif modal == "inventory":
            self.draw_inventory()
        elif modal == "talents":
            self.draw_talents()
        elif modal == "craft":
            self.draw_craft()
        elif modal == "map":
            field = self.session.region == "field"
            x, y, w, _h = self.panel(
                "Карта этажа" if field else "Карта области", 820, 610
            )
            self.mini_map(x + 28, y + 106, w - 56, 420, True)
            if field:
                self.label(
                    "Белый — герой · красный — враги · золото — NPC / сундук · бирюзовый — переход",
                    x + 28,
                    y + 91,
                    10,
                    MUTED,
                )
                self.label(
                    "Голубой — тренировка · оранжевый — врата стража",
                    x + 28,
                    y + 73,
                    10,
                    MUTED,
                )
            else:
                self.label(
                    "Белый — герой · красный — цель · бирюзовый — выход",
                    x + 28,
                    y + 83,
                    11,
                    MUTED,
                )
            if self.free_mode:
                self.button(
                    "Этаж 1",
                    x + 28,
                    y + 20,
                    175,
                    44,
                    lambda: self.change_floor(1),
                    enabled=field and self.hero.floor != 1,
                )
                self.button(
                    "Этаж 2",
                    x + 213,
                    y + 20,
                    175,
                    44,
                    lambda: self.change_floor(2),
                    enabled=field and self.hero.floor != 2 and 1 in self.hero.cleared,
                )
                self.button(
                    "К стражу", x + 398, y + 20, 175, 44, self.jump_boss, primary=True
                )
                self.button("Закрыть", x + 583, y + 20, 209, 44, self.close)
            else:
                self.button(
                    "Закрыть", x + 28, y + 20, w - 56, 44, self.close, primary=True
                )
        elif modal == "npc":
            self.draw_npc()
        elif modal == "defeat":
            x, y, w, _h = self.panel("Вы потерпели поражение", 590, 270)
            self.label(
                "Возвращение в поселение. Потеря: до 10 золота.",
                x + 28,
                y + 144,
                13,
                MUTED,
            )
            self.button(
                "Вернуться в поселение",
                x + 28,
                y + 30,
                w - 56,
                52,
                self.revive,
                primary=True,
            )
        elif modal == "victory":
            x, y, w, _h = self.panel("Победа!", 560, 330)
            self.label(
                "Оба стража побеждены",
                x + w / 2,
                y + 205,
                22,
                GOLD,
                center=True,
                bold=True,
            )
            self.label(
                "Вы прошли оба этажа альфа-версии.",
                x + w / 2,
                y + 162,
                13,
                TEXT,
                center=True,
            )
            self.button(
                "Продолжить исследование",
                x + 28,
                y + 83,
                w - 56,
                45,
                self.close,
                primary=True,
            )
            self.button("Главное меню", x + 28, y + 27, w - 56, 45, self.go_menu)

    def draw_guide(self):
        x, y, w, _h = self.panel("Справочник искателя", 930, 610)
        columns = (
            (
                "Управление",
                [
                    ("WASD / стрелки", "Перемещение"),
                    ("E", "Разговор, сундук, вход и выход"),
                    ("Пробел / ЛКМ", "Удар по направлению / курсору"),
                    ("Q / R", "Классовые приёмы по курсору"),
                    ("Shift", "Рывок по движению, в том числе диагонально"),
                    ("F / ПКМ", "Парирование прямой атаки"),
                    ("H", "Выпить зелье здоровья"),
                    ("C / I / K / M", "Герой / рюкзак / навыки / карта"),
                    ("F11 / F1 / Esc", "Экран / справочник / пауза"),
                ],
            ),
            (
                "Бой и исследование",
                [
                    (
                        "Парирование",
                        "Голубая метка на враге: нажмите F перед попаданием. Успех оглушает врага и усиливает следующий удар.",
                    ),
                    (
                        "Уклонение",
                        "Круги и атаки по земле нельзя парировать. Покиньте зону или используйте Shift.",
                    ),
                    (
                        "Зал стража",
                        "Войдите через дальние врата. Победа открывает межэтажные врата. Можно отступить через выход.",
                    ),
                    (
                        "Учебный двор",
                        "Деревянные ворота в поселении. Манекен и учебный страж восстанавливаются; здоровье и ресурсы сохраняются.",
                    ),
                    (
                        "Путь искателя",
                        "Поручения Кая ведут к сундуку, мини-боссу и стражу.",
                    ),
                ],
            ),
        )
        for i, (title, rows) in enumerate(columns):
            cx = x + 28 + i * 450
            rounded(cx, y + 70, 424, 451, CARD, BORDER, 9)
            self.label(title, cx + 17, y + 498, 17, GOLD)
            sy = y + 461
            for key, desc in rows:
                self.label(key, cx + 17, sy, 12, TEXT, bold=True)
                self.paragraph(desc, cx + 17, sy - 13, 390, 10, MUTED)
                sy -= 43 if i == 0 else (81 if key != "Путь искателя" else 45)
        self.close_button(x, y, w)

    def draw_settings(self):
        x, y, w, h = self.panel("Настройки", 650, 530)
        self.label("Звук", x + 28, y + h - 95, 16, TEXT, bold=True)
        for i, (name, volume, change) in enumerate(
            (
                ("Фоновая музыка", self.sound.volume, self.sound.change),
                ("Эффекты", self.sound.effects, self.sound.change_effects),
            )
        ):
            sy = y + h - 145 - i * 61
            self.label(name, x + 28, sy + 18, 13, MUTED)
            self.button("−", x + 248, sy, 45, 36, lambda f=change: f(-0.1))
            self.label(
                f"{round(volume * 100)}%", x + 330, sy + 18, 14, GOLD, center=True
            )
            self.button("+", x + 368, sy, 45, 36, lambda f=change: f(0.1))
        self.label(
            "Аудио недоступно" if self.sound.failed else "Звук подключён",
            x + 439,
            y + h - 127,
            11,
            RED if self.sound.failed else TEAL,
        )
        self.button(
            "Проверить",
            x + 439,
            y + h - 206,
            183,
            36,
            lambda: self.sound.play("victory"),
            enabled=not self.sound.failed,
        )
        arcade.draw_line(x + 28, y + h - 231, x + w - 28, y + h - 231, BORDER)
        self.label("Экран", x + 28, y + h - 260, 16, TEXT, bold=True)
        self.button(
            "Полноэкранный: " + ("вкл." if self.window.fullscreen else "выкл."),
            x + 28,
            y + h - 322,
            w - 56,
            42,
            self.toggle_fullscreen,
            primary=True,
        )
        self.button(
            "Графические эффекты: " + ("экономные" if self.reduced else "полные"),
            x + 28,
            y + h - 376,
            w - 56,
            39,
            self.toggle_effects,
        )
        if self.display_message:
            self.label(self.display_message, x + 28, y + 129, 11, RED)
        self.button(
            "Стереть все данные", x + 28, y + 70, w - 56, 39, lambda: self.open("reset")
        )
        self.close_button(x, y, w)

    def draw_classes(self):
        x, y, w, _h = self.panel(
            "Класс для свободного режима"
            if self.modal == "free_class"
            else "Выберите класс",
            1010,
            606,
        )
        colors = ((104, 189, 224), (238, 191, 116), (190, 151, 247))
        descriptions = (
            ("Урон по широкой дуге", "Клинок падает в выбранную область"),
            ("Круговой удар и щит", "Защитная стойка с ответным ударом"),
            ("Точный выпад по линии", "Рывок сквозь цепочку противников"),
        )
        for i, (key, data) in enumerate(CLASS_INFO.items()):
            bx = x + 24 + i * 324
            bw = 314
            accent = colors[i]
            rounded(bx, y + 74, bw, 453, CARD, BORDER, 9)
            rounded(bx + 12, y + 287, bw - 24, 228, (32, 24, 43), accent, 8)
            self.art.draw_bust(data["actor"], bx + 18, y + 293, bw - 36, 216)
            self.label(
                data["name"], bx + bw / 2, y + 266, 21, accent, center=True, bold=True
            )
            self.label(data["detail"], bx + bw / 2, y + 240, 12, TEXT, center=True)
            arcade.draw_line(bx + 18, y + 222, bx + bw - 18, y + 222, BORDER)
            for index, (skill, desc) in enumerate(zip(SKILLS[key], descriptions[i])):
                sy = y + 207 - index * 48
                self.label(
                    ("Q  " if index == 0 else "R  ") + skill.name,
                    bx + 18,
                    sy,
                    13,
                    accent,
                    bold=True,
                )
                self.paragraph(desc, bx + 18, sy - 12, bw - 36, 10, MUTED)
            self.button(
                "Выбрать",
                bx + 15,
                y + 84,
                bw - 30,
                36,
                lambda k=key: (
                    self.start(Hero.free_hero(self.free_floor, k), True)
                    if self.modal == "free_class"
                    else self.new_game(k)
                ),
                primary=True,
            )
        self.button("Назад", x + 26, y + 20, w - 52, 40, self.close)

    def draw_character(self):
        x, y, w, _h = self.panel("Персонаж", 740, 570)
        rounded(x + 27, y + 388, w - 54, 99, CARD, BORDER, 9)
        arcade.draw_texture_rect(
            self.art.face_portrait(self.hero.role["actor"]),
            arcade.LBWH(x + 40, y + 402, 72, 72),
            pixelated=False,
        )
        self.label(
            f"{self.hero.role['name']}  •  уровень {self.hero.level}",
            x + 127,
            y + 458,
            19,
            TEXT,
            bold=True,
        )
        self.label(
            f"Урон {self.hero.damage}    Защита {self.hero.armor}    Здоровье {self.hero.max_hp}",
            x + 127,
            y + 427,
            12,
            MUTED,
        )
        self.label(f"Свободные очки: {self.hero.points}", x + 28, y + 368, 14, GOLD)
        for i, (key, name, detail) in enumerate(
            (
                ("strength", "Сила", "Повышает урон клинка"),
                ("vitality", "Выносливость", "Повышает максимальное здоровье"),
                (
                    "agility",
                    "Ловкость",
                    f"Скорость {self.hero.speed}; после 5 очков бонус меньше, предел 14",
                ),
                ("luck", "Удача", "Золото и шанс добычи"),
            )
        ):
            sy = y + 295 - i * 57
            rounded(x + 28, sy, w - 56, 49, CARD, BORDER, 7)
            self.label(name, x + 40, sy + 32, 14, TEXT, bold=True)
            self.label(detail, x + 40, sy + 13, 11, MUTED)
            self.label(
                getattr(self.hero, key), x + w - 120, sy + 24, 18, GOLD, center=True
            )
            self.button(
                "+",
                x + w - 75,
                sy + 6,
                39,
                36,
                lambda k=key: self.hero.spend(k),
                enabled=self.hero.points > 0
                and (key != "agility" or self.hero.agility < 14),
            )
        self.close_button(x, y, w)

    def draw_inventory(self):
        x, y, w, _h = self.panel("Инвентарь и экипировка", 900, 570)
        items = [i for i in ITEMS if self.hero.inventory.get(i, 0) > 0]
        if self.selected_item not in items:
            self.selected_item = items[0] if items else None
        self.label("РЮКЗАК", x + 28, y + 479, 12, GOLD, bold=True)
        for k in range(12):
            bx = x + 28 + (k % 4) * 98
            by = y + 370 - (k // 4) * 102
            key = items[k] if k < len(items) else None
            col = RARITIES[ITEMS[key].rarity][1] if key else BORDER
            selected = key and key == self.selected_item
            rounded(
                bx,
                by,
                91,
                92,
                (42, 63, 70) if selected else CARD,
                GOLD if selected else col,
                8,
            )
            box(bx + 9, by + 7, 73, 3, col)
            if key:
                self.icon(ITEMS[key].icon, bx + 19, by + 25, 52)
                self.label(
                    f"×{self.hero.inventory[key]}",
                    bx + 81,
                    by + 79,
                    10,
                    TEXT,
                    right=True,
                )
                if key in self.hero.equipment.values():
                    self.label("✓", bx + 12, by + 79, 13, TEAL)
                self.buttons.append(
                    Button(
                        bx, by, 91, 92, lambda i=key: setattr(self, "selected_item", i)
                    )
                )
        self.label("ЭКИПИРОВКА", x + 442, y + 479, 12, GOLD, bold=True)
        for i, (slot, name) in enumerate(
            (("weapon", "Оружие"), ("armor", "Доспех"), ("charm", "Талисман"))
        ):
            bx = x + 442 + i * 141
            item = self.hero.equipment.get(slot)
            rounded(
                bx,
                y + 392,
                132,
                72,
                CARD,
                RARITIES[ITEMS[item].rarity][1] if item else BORDER,
                8,
            )
            if item:
                self.icon(ITEMS[item].icon, bx + 9, y + 408, 40)
            self.label(name, bx + 78, y + 434, 11, TEXT, center=True)
            self.label(
                "Надето" if item else "Пусто", bx + 78, y + 412, 10, MUTED, center=True
            )
        key = self.selected_item
        if key:
            item = ITEMS[key]
            rarity, col = RARITIES[item.rarity]
            rounded(x + 442, y + 119, w - 470, 257, CARD, col, 9)
            self.icon(item.icon, x + 459, y + 301, 48)
            self.label(item.name, x + 518, y + 346, 18, TEXT, bold=True)
            self.label(rarity, x + 518, y + 319, 12, col)
            self.paragraph(item.description, x + 459, y + 288, w - 504, 13, MUTED)
            stats = "    ".join(
                v
                for v in (
                    f"Урон +{item.damage}" if item.damage else "",
                    f"Здоровье +{item.health}" if item.health else "",
                    f"Защита +{item.armor}" if item.armor else "",
                )
                if v
            )
            self.label(
                stats
                or ("Базовая экипировка" if item.slot else "Материал для изготовления"),
                x + 459,
                y + 217,
                12,
                TEXT,
            )
            if item.slot:
                self.button(
                    "Надеть"
                    if key not in self.hero.equipment.values()
                    else "Уже надето",
                    x + 459,
                    y + 136,
                    w - 504,
                    48,
                    lambda: self.hero.equip(key),
                    primary=True,
                    enabled=key not in self.hero.equipment.values(),
                )
            else:
                self.label("Используется у кузнеца Орна.", x + 459, y + 155, 12, MUTED)
        self.icon("potion", x + 28, y + 108, 27)
        self.label(f"Зелья ×{self.hero.potions}", x + 65, y + 121, 13, TEXT)
        self.icon("gold", x + 204, y + 108, 27)
        self.label(f"Золото {self.hero.gold}", x + 236, y + 121, 13, GOLD)
        self.close_button(x, y, w)

    def draw_talents(self):
        x, y, w, h = self.panel("Дерево навыков", 990, 580)
        basic, advanced = SKILLS[self.hero.class_key]
        talents = talents_for(self.hero.class_key)
        self.label(
            f"{self.hero.role['name']}  ·  Очки талантов: {self.hero.skill_points}",
            x + 27,
            y + h - 89,
            15,
            GOLD,
            bold=True,
        )
        self.label(
            f"Q: {basic.name} · {round(basic.power * 100)}% · {basic.cost} энергии · {basic.cooldown:g} с",
            x + 27,
            y + h - 113,
            12,
            MUTED,
        )
        for i, (first, second) in enumerate(
            (("edge", "storm"), ("vigor", "guard"), ("flow", "swift"))
        ):
            bx = x + 27 + i * 316
            color = TEAL if first in self.hero.talents else BORDER
            arcade.draw_line(bx + 150, y + 280, bx + 150, y + 250, color, 2)
            arcade.draw_triangle_filled(
                bx + 145, y + 257, bx + 155, y + 257, bx + 150, y + 250, color
            )
            for k, sy in ((first, y + 280), (second, y + 86)):
                name, desc, parent, level = talents[k]
                learned = k in self.hero.talents
                cost = TALENT_COST[k]
                ready = self.hero.can_learn(k)
                rounded(
                    bx,
                    sy,
                    300,
                    160,
                    CARD,
                    TEAL if learned else GOLD if ready else BORDER,
                    8,
                )
                self.label(
                    name,
                    bx + 14,
                    sy + 138,
                    14,
                    GOLD if learned or ready else TEXT,
                    bold=True,
                )
                if k == "storm":
                    self.label(
                        f"R · {round(advanced.power * 100)}% · {advanced.cost} эн. · {advanced.cooldown:g} с",
                        bx + 14,
                        sy + 115,
                        11,
                        GOLD,
                    )
                    self.paragraph(desc, bx + 14, sy + 101, 272, 11, MUTED)
                else:
                    self.paragraph(desc, bx + 14, sy + 112, 272, 12, MUTED)
                    if parent:
                        self.label(
                            "Нужен: " + talents[parent][0], bx + 14, sy + 64, 10, MUTED
                        )
                label = (
                    "Изучен"
                    if learned
                    else f"Ур. {level}  ·  {cost} оч.  ·  "
                    + ("Изучить" if ready else "Закрыто")
                )
                self.button(
                    label,
                    bx + 13,
                    sy + 10,
                    274,
                    33,
                    lambda key=k: self.hero.learn(key),
                    primary=learned or ready,
                    enabled=ready,
                )
        self.close_button(x, y, w)

    def draw_craft(self):
        x, y, w, _h = self.panel("Кузница Орна", 780, 560)
        self.label(f"Золото: {self.hero.gold}", x + 28, y + 474, 14, GOLD)
        arcade.draw_texture_rect(
            self.art.dialogue_portrait("orn"),
            arcade.LBWH(x + w - 82, y + 442, 54, 54),
            pixelated=False,
        )
        self.label(self.craft_message, x + w - 95, y + 474, 12, TEAL, right=True)
        for i, (key, (mats, price)) in enumerate(RECIPES.items()):
            item = ITEMS[key]
            sy = y + 360 - i * 82
            rounded(x + 28, sy, w - 56, 72, CARD, RARITIES[item.rarity][1], 8)
            self.icon(item.icon, x + 40, sy + 15, 42)
            self.label(item.name, x + 92, sy + 49, 15, TEXT, bold=True)
            desc = "  •  ".join(
                f"{ITEMS[k].name} {self.hero.inventory.get(k, 0)}/{n}"
                for k, n in mats.items()
            )
            self.label(desc, x + 92, sy + 23, 11, MUTED)
            self.button(
                f"Создать  {price} зол.",
                x + w - 210,
                sy + 15,
                168,
                42,
                lambda k=key: self.craft(k),
                primary=True,
                enabled=self.hero.can_craft(key),
            )
        self.close_button(x, y, w)

    def draw_npc(self):
        x, y, w, h = self.panel("Диалог", 880, 490)
        info = next(
            (n for n in NPCS if n[0] == self.npc), ("traveler", "Путник", "Житель")
        )
        _, name, role, *_ = info
        # Большой, сглаженный портрет и самостоятельная область разговора.
        rounded(x + 27, y + 106, 272, 272, (25, 18, 35), GOLD, 9)
        arcade.draw_texture_rect(
            self.art.dialogue_portrait(self.npc),
            arcade.LBWH(x + 33, y + 112, 260, 260),
            pixelated=False,
        )
        self.label(name, x + 325, y + h - 103, 24, TEXT, bold=True)
        self.label(role, x + 325, y + h - 137, 13, GOLD)
        arcade.draw_line(x + 325, y + h - 156, x + w - 26, y + h - 156, BORDER)
        self.paragraph(self.dialogue, x + 325, y + h - 180, w - 355, 15, TEXT)
        if self.npc == "mira":
            self.icon("gold", x + 325, y + 177, 22)
            self.label(f"{self.hero.gold}  золота", x + 353, y + 188, 13, GOLD)
            self.icon("potion", x + 510, y + 177, 22)
            self.label(f"Зелий: {self.hero.potions}", x + 538, y + 188, 13, MUTED)
        elif self.npc == "orn":
            self.icon("gold", x + 325, y + 177, 22)
            self.label(f"{self.hero.gold}  золота", x + 353, y + 188, 13, GOLD)
            self.label(f"Клинок +{self.hero.upgrade}", x + 540, y + 188, 13, MUTED)
        if self.npc != "traveler":
            action = {
                "kai": "Поручение / награда",
                "mira": "Купить зелье — 15 зол.",
                "orn": "Улучшение +5 (предел)"
                if self.hero.upgrade >= 5
                else f"Улучшить клинок — {35 + 20 * self.hero.upgrade} зол.",
            }[self.npc]
            self.button(
                action,
                x + 325,
                y + 117,
                w - 351,
                43,
                self.action_npc,
                primary=True,
                enabled=self.npc != "orn" or self.hero.upgrade < 5,
            )
            if self.npc == "orn":
                self.button(
                    "Создать предмет",
                    x + 325,
                    y + 67,
                    w - 351,
                    40,
                    lambda: self.open("craft"),
                    icon="craft",
                )
        self.button("Уйти", x + 27, y + 18, w - 54, 40, self.close)
