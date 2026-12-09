"""Раздел инвентаря: просмотр и использование зелий."""
import tkinter as tk
from tkinter import messagebox
from game_data import player

class InventoryMixin:
    def show_inventory(self):
        self.clear_content()
        self.title("Инвентарь")
        self.text(f"Зелья здоровья: {player['potions']}")
        self.button("Использовать зелье", self.use_potion)
        self.button("Назад", self.show_home)

    def use_potion(self):
        if player["potions"] < 1:
            messagebox.showinfo("Инвентарь", "Зелий больше нет.")
        elif player["hp"] == player["max_hp"]:
            messagebox.showinfo("Инвентарь", "Здоровье уже полностью восстановлено.")
        else:
            player["potions"] -= 1
            player["hp"] = min(player["max_hp"], player["hp"] + 35)
            self.refresh()
            self.show_inventory()
