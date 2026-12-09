"""Боевая система: ход игрока, ответ противника и результаты боя."""
import random
import tkinter as tk
from game_data import player, FLOOR_BOSS

class BattleMixin:
    def start_boss_battle(self):
        if not self.boss_unlocked() or player["boss_defeated"]:
            return
        self.enemy = FLOOR_BOSS.copy()
        self.enemy_hp = self.enemy["hp"]
        self.in_battle = True
        self.boss_fight = True
        self.boss_turns = 0
        self.show_battle("Илфанг выходит на бой! Будь осторожен.")

    def start_battle(self, monster):
        self.enemy = monster.copy()
        self.enemy_hp = self.enemy["hp"]
        self.in_battle = True
        self.boss_fight = False
        self.show_battle()

    def show_battle(self, message="Выбери действие."):
        self.clear_content()
        self.title(f"Сражение: {self.enemy['name']}")
        self.text(f"{self.enemy['name']}: {self.enemy_hp}/{self.enemy['hp']} HP")
        self.text(f"Твоё здоровье: {player['hp']}/{player['max_hp']}")
        self.text(message)
        self.button("Атаковать", self.attack_enemy)
        self.button("Сильный удар", self.strong_attack)
        self.button("Зелье", self.use_potion_in_battle)
        self.button("Побег", self.run_away)

    def attack_enemy(self):
        damage = max(1, player["attack"] + random.randint(-2, 3))
        self.enemy_hp -= damage
        if self.enemy_hp <= 0:
            self.win_battle()
        else:
            self.enemy_turn(f"Ты нанёс {damage} урона.")

    def strong_attack(self):
        if player["stamina"] < 20:
            self.show_battle("Недостаточно выносливости для сильного удара.")
            return
        player["stamina"] -= 20
        damage = player["attack"] * 2
        self.enemy_hp -= damage
        if self.enemy_hp <= 0:
            self.win_battle()
        else:
            self.enemy_turn(f"Сильный удар! Нанесено {damage} урона.")

    def enemy_turn(self, message):
        if self.boss_fight:
            self.boss_turns += 1
            if self.boss_turns % 3 == 0:
                damage = self.enemy["attack"] + 8
                enemy_message = "Илфанг проводит мощную атаку!"
            else:
                damage = self.enemy["attack"]
                enemy_message = "Илфанг атакует в ответ."
        else:
            damage = max(1, self.enemy["attack"])
            enemy_message = "Противник атакует в ответ."
        player["hp"] = max(0, player["hp"] - damage)
        if player["hp"] == 0:
            player["hp"] = 1
            self.in_battle = False
            self.boss_fight = False
            player["location"] = "Город Начал"
            self.clear_content()
            self.title("Поражение")
            self.text("Ты потерял сознание и очнулся в Городе Начал.")
            self.button("Продолжить", self.show_home)
        else:
            self.show_battle(f"{message} {enemy_message} Получено {damage} урона.")
        self.refresh()

    def use_potion_in_battle(self):
        if player["potions"] > 0 and player["hp"] < player["max_hp"]:
            player["potions"] -= 1
            player["hp"] = min(player["max_hp"], player["hp"] + 35)
            self.enemy_turn("Ты использовал зелье здоровья.")
        else:
            self.show_battle("Нельзя использовать зелье: проверь здоровье и запас зелий.")

    def run_away(self):
        self.in_battle = False
        if self.boss_fight:
            player["location"] = "Охотничьи поля"
        self.boss_fight = False
        self.clear_content()
        self.title("Отступление")
        self.text("Тебе удалось оторваться от противника.")
        self.button("Продолжить", self.show_home)
        self.refresh()

    def win_battle(self):
        player["xp"] += self.enemy["xp"]
        player["gold"] += self.enemy["gold"]
        self.in_battle = False
        if self.boss_fight:
            self.boss_fight = False
            player["boss_defeated"] = True
            self.clear_content()
            self.title("Победа над Илфангом!")
            self.text("Илфанг, Повелитель кобольдов, повержен!")
            self.text("Ты завершил главное испытание первого этажа Айнкрада.")
            self.text(f"Награда: {self.enemy['xp']} опыта и {self.enemy['gold']} золота.")
            self.button("Завершить первый этаж", self.show_floor_complete)
            self.refresh()
            return

        player["monsters_defeated"] += 1
        if player["xp"] >= player["level"] * 30:
            player["xp"] -= player["level"] * 30
            player["level"] += 1
            player["max_hp"] += 10
            player["hp"] = player["max_hp"]
            player["attack"] += 2
            result = "Новый уровень! Здоровье и атака увеличены."
        else:
            result = "Ты получил опыт и золото за победу."
        self.clear_content()
        self.title("Победа!")
        self.text(f"Побеждён противник: {self.enemy['name']}.")
        self.text(f"Награда: {self.enemy['xp']} опыта и {self.enemy['gold']} золота.")
        self.text(result)
        self.text(f"Победы над монстрами: {player['monsters_defeated']}/5.")
        self.button("Продолжить исследование", self.show_home)
        self.refresh()

    def show_floor_complete(self):
        self.clear_content()
        self.title("ПЕРВЫЙ ЭТАЖ ПРОЙДЕН!")
        self.text(f"{player['name']}, ты победил Илфанга и завершил своё первое испытание в Айнкраде.")
        self.text("На этом заканчивается альфа-версия приключения. Второй этаж появится в будущих обновлениях.")
        self.text("Спасибо за игру!")
        self.refresh()
