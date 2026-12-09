"""Раздел карты и исследования локаций."""
import random
import tkinter as tk
from game_data import player, MONSTERS

class MapMixin:
    def show_map(self):
        self.clear_content()
        self.title("Карта первого этажа")
        self.text("Город Начал — безопасная зона. Охотничьи поля — территория монстров.")
        self.button("Перейти в город", self.go_city)
        self.button("Перейти на поля", self.go_fields)
        self.text(f"Победы над монстрами: {player['monsters_defeated']}/5. Необходимый уровень: 3.")
        if player["boss_defeated"]:
            self.text("Первый этаж уже пройден!")
        elif self.boss_unlocked():
            self.button("Комната босса", self.enter_boss_room)
        else:
            self.text("Комната босса пока закрыта. Продолжай тренироваться на охотничьих полях.")

    def boss_unlocked(self):
        return player["level"] >= 3 and player["monsters_defeated"] >= 5

    def enter_boss_room(self):
        if not self.boss_unlocked() or player["boss_defeated"]:
            return
        player["location"] = "Комната босса"
        self.clear_content()
        self.title("Комната босса первого этажа")
        self.text("Перед тобой Илфанг, Повелитель кобольдов — главный противник первого этажа.")
        self.text("Проверь здоровье и запас зелий. После начала боя отступить будет непросто.")
        self.button("Начать битву", self.start_boss_battle)
        self.button("Вернуться на поля", self.go_fields)
        self.refresh()

    def go_city(self):
        if self.in_battle:
            return
        player["location"] = "Город Начал"
        player["stamina"] = player["max_stamina"]
        self.show_home()

    def go_fields(self):
        if self.in_battle:
            return
        player["location"] = "Охотничьи поля"
        self.show_home()

    def explore(self):
        if player["location"] != "Охотничьи поля" or self.in_battle:
            return
        if player["stamina"] < 10:
            self.clear_content()
            self.title("Нужно отдохнуть")
            self.text("Выносливость закончилась. Вернись в город или восстанови силы.")
            self.button("Отдохнуть", self.rest)
            return
        player["stamina"] -= 10
        event = random.choice(["monster", "monster", "gold", "quiet"])
        if event == "monster":
            self.start_battle(random.choice(MONSTERS))
        elif event == "gold":
            coins = random.randint(5, 15)
            player["gold"] += coins
            self.clear_content()
            self.title("Находка!")
            self.text(f"Ты нашёл {coins} золотых монет.")
            self.button("Продолжить", self.show_home)
        else:
            player["stamina"] = min(player["max_stamina"], player["stamina"] + 5)
            self.clear_content()
            self.title("Тихая прогулка")
            self.text("На этот раз монстры не встретились. Ты немного передохнул.")
            self.button("Продолжить", self.show_home)
        self.refresh()

    def rest(self):
        player["stamina"] = player["max_stamina"]
        self.show_home()
        self.refresh()
