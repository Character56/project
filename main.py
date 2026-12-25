"""Точка входа игры."""

import arcade

from aincrad_arcade.theme import H, W
from aincrad_arcade.view import Game


class GameWindow(arcade.Window):
    def on_close(self):
        if isinstance(self.current_view, Game) and self.current_view.mode == "game":
            self.current_view.save(quiet=True)
        if isinstance(self.current_view, Game):
            self.current_view.sound.stop()
        super().on_close()

    def on_deactivate(self):
        if isinstance(self.current_view, Game):
            self.current_view.keys.clear()


def main():
    window = GameWindow(
        W,
        H,
        "AINCRAD — Путь мечника | Arcade Alpha 0.6",
        resizable=True,
        vsync=True,
        antialiasing=False,
        samples=0,
    )
    window.set_minimum_size(800, 450)
    window.show_view(Game())
    arcade.run()


if __name__ == "__main__":
    main()
