"""Aincrad — alpha.
"""
import tkinter as tk
from tkinter import messagebox
from pathlib import Path
from PIL import Image, ImageTk

from game_data import player
from character import CharacterMixin
from inventory import InventoryMixin
from shop import ShopMixin
from game_map import MapMixin
from battle import BattleMixin

BASE = Path(__file__).parent
ASSETS = BASE / "assets"


class AincradGame(CharacterMixin, InventoryMixin, ShopMixin, MapMixin, BattleMixin):
    def __init__(self, window):
        self.root = window
        self.root.title("AINCRAD — Первый этаж")
        self.root.geometry("1100x720")
        self.root.minsize(850, 600)
        self.root.configure(bg="#0b1425")
        self.enemy = None
        self.enemy_hp = 0
        self.in_battle = False
        self.boss_fight = False
        self.boss_turns = 0
        self.images = {}
        self.build_interface()
        self.show_creation()

    def build_interface(self):
        self.header = tk.Frame(self.root, bg="#101e34", padx=14, pady=10)
        self.header.pack(fill="x")
        tk.Label(self.header, text="AINCRAD", fg="white", bg="#101e34",
                 font=("Arial", 22, "bold")).pack(side="left")
        self.stats = tk.Label(self.header, fg="#dcecff", bg="#101e34",
                              font=("Arial", 11, "bold"))
        self.stats.pack(side="right", padx=8)

        self.scene = tk.Frame(self.root, bg="#142943")
        self.scene.pack(fill="both", expand=True, padx=14, pady=12)
        self.scene_image = tk.Label(self.scene, bg="#142943")
        self.scene_image.pack(fill="both", expand=True, padx=8, pady=8)
        self.content = tk.Frame(self.scene, bg="#102039", padx=18, pady=14)
        self.content.place(relx=0.5, rely=0.78, anchor="center", relwidth=0.94)

        self.nav = tk.Frame(self.root, bg="#101e34", padx=10, pady=9)
        self.nav.pack(fill="x", padx=14, pady=(0, 12))
        self.buttons = {}
        for label, action in [
            ("Исследовать", self.explore), ("Персонаж", self.show_character),
            ("Инвентарь", self.show_inventory), ("Магазин", self.show_shop),
            ("Карта", self.show_map),
        ]:
            btn = tk.Button(self.nav, text=label, command=action, bg="#294565",
                            fg="white", activebackground="#3c628b", relief="flat",
                            padx=12, pady=8, font=("Arial", 10, "bold"))
            btn.pack(side="left", padx=4)
            self.buttons[label] = btn
        self.refresh()

    def load_scene(self):
        filename = "aincrad_city.png" if player["location"] == "Город Начал" else "hunting_fields.jpg"
        path = ASSETS / filename
        try:
            image = Image.open(path)
            width = max(600, self.root.winfo_width() - 70)
            height = max(330, self.root.winfo_height() - 280)
            image.thumbnail((width, height))
            self.images["scene"] = ImageTk.PhotoImage(image)
            self.scene_image.configure(image=self.images["scene"], text="")
        except Exception:
            self.scene_image.configure(image="", text=player["location"], fg="white",
                                       font=("Arial", 24, "bold"))

    def refresh(self):
        self.stats.configure(text=(f"{player['name']}  |  Ур. {player['level']}  |  "
                                   f"HP {player['hp']}/{player['max_hp']}  |  "
                                   f"Выносливость {player['stamina']}  |  "
                                   f"Золото {player['gold']}  |  Опыт {player['xp']}"))
        self.buttons["Магазин"].configure(state="normal" if player["location"] == "Город Начал" else "disabled")
        self.buttons["Исследовать"].configure(
            state="normal" if player["location"] == "Охотничьи поля" and not self.in_battle else "disabled")
        self.load_scene()

    def clear_content(self):
        for child in self.content.winfo_children():
            child.destroy()

    def title(self, text):
        tk.Label(self.content, text=text, fg="#7bc8ff", bg="#102039",
                 font=("Arial", 15, "bold")).pack(anchor="w", pady=(0, 7))

    def text(self, value):
        tk.Label(self.content, text=value, fg="white", bg="#102039",
                 font=("Arial", 11), justify="left", wraplength=850).pack(anchor="w", pady=3)

    def button(self, label, action):
        tk.Button(self.content, text=label, command=action, bg="#31577d", fg="white",
                  activebackground="#4779a8", relief="flat", padx=12, pady=6,
                  anchor="center").pack(fill="x", padx=4, pady=4)

    def show_creation(self):
        self.overlay = tk.Frame(self.root, bg="#0b1425", padx=30, pady=25)
        self.overlay.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.48)
        tk.Label(self.overlay, text="Добро пожаловать в Айнкрад", bg="#0b1425",
                 fg="white", font=("Arial", 18, "bold")).pack(pady=12)
        tk.Label(self.overlay, text="Придумай имя своему мечнику:", bg="#0b1425",
                 fg="#b9d8f5", font=("Arial", 11)).pack()
        self.name_entry = tk.Entry(self.overlay, font=("Arial", 13), justify="center")
        self.name_entry.pack(fill="x", pady=12)
        self.name_entry.insert(0, "Рэн")
        tk.Button(self.overlay, text="Начать приключение", command=self.start_game,
                  bg="#2677a8", fg="white", font=("Arial", 12, "bold"),
                  relief="flat", padx=18, pady=10).pack(anchor="center", pady=10)
        self.name_entry.focus_set()

    def start_game(self):
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showwarning("Имя персонажа", "Введи имя перед началом игры.")
            return
        player["name"] = name[:16]
        self.overlay.destroy()
        self.show_guide()

    def show_guide(self):
        self.clear_content()
        self.title("Гид первого этажа")
        self.text("Добро пожаловать на первый этаж Айнкрада, мечник!")
        self.text("Город Начал — безопасное место. Здесь можно покупать зелья и отдыхать.")
        self.text("На Охотничьих полях обитают монстры. Побеждай их, получай опыт и золото.")
        self.text("Повышай уровень и готовься к главному испытанию — битве с Илфангом, Повелителем кобольдов.")
        self.text("Чтобы открыть комнату босса, достигни 3-го уровня и победи не менее 5 обычных монстров.")
        self.text("Удачи, мечник. Твой путь начинается сейчас!")
        self.button("Начать приключение", self.show_home)

    def show_home(self):
        self.in_battle = False
        self.clear_content()
        self.title(player["location"])
        self.text("Ты находишься в Айнкраде. Выбери действие в нижнем меню.")
        self.refresh()

def main():
    window = tk.Tk()
    AincradGame(window)
    window.mainloop()


if __name__ == "__main__":
    main()
