"""Раздел магазина: просмотр товаров и покупки."""
import tkinter as tk
from tkinter import messagebox
from game_data import player

class ShopMixin:
    def show_shop(self):
        self.clear_content()
        self.title("Магазин Города Начал")
        if player["location"] != "Город Начал":
            self.text("Торговец находится только в городе.")
            self.button("Назад", self.show_home)
            return
        self.text("Зелье здоровья — 15 золота. Восстанавливает 35 HP.")
        self.button("Купить зелье", self.buy_potion)
        self.text("Железный меч — 50 золота. Увеличивает атаку на 3.")
        self.button("Купить меч", self.buy_sword)
        self.button("Назад", self.show_home)

    def buy_potion(self):
        if player["gold"] >= 15:
            player["gold"] -= 15
            player["potions"] += 1
            self.show_shop()
            self.refresh()
        else:
            messagebox.showinfo("Магазин", "Недостаточно золота.")

    def buy_sword(self):
        if player["gold"] >= 50 and player["weapon"] != "Железный меч":
            player["gold"] -= 50
            player["attack"] += 3
            player["weapon"] = "Железный меч"
            self.show_shop()
            self.refresh()
        else:
            messagebox.showinfo("Магазин", "Не хватает золота или меч уже куплен.")
