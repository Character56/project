"""Раздел персонажа: просмотр характеристик, смена имени и настройки."""
import tkinter as tk
from game_data import player

class CharacterMixin:
    def show_character(self):
        self.clear_content()
        self.title("Персонаж")
        self.text(f"Имя: {player['name']}    Уровень: {player['level']}    Опыт: {player['xp']}")
        self.text(f"Здоровье: {player['hp']}/{player['max_hp']}    Выносливость: {player['stamina']}/{player['max_stamina']}")
        self.text(f"Атака: {player['attack']}    Золото: {player['gold']}")
        self.text(f"Оружие: {player['weapon']}")
        self.text(f"Победы над монстрами: {player['monsters_defeated']}/5")
        self.button("Изменить имя", self.change_name)
        self.button("Настройки", self.show_settings)
        self.button("Назад", self.show_home)

    def change_name(self):
        self.clear_content()
        self.title("Изменение имени")
        entry = tk.Entry(self.content, font=("Arial", 12))
        entry.pack(anchor="w", pady=6)
        entry.insert(0, player["name"])
        def save():
            if entry.get().strip():
                player["name"] = entry.get().strip()[:16]
                self.show_character()
                self.refresh()
        self.button("Сохранить", save)
        self.button("Назад", self.show_character)

    def show_settings(self):
        self.clear_content()
        self.title("Настройки")
        self.text("Учебная версия: звук и сохранение пока отключены.")
        self.button("Назад", self.show_character)
