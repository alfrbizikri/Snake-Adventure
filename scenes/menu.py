"""Main Menu: PLAY GAME, HIGH SCORE, EXIT GAME."""

import pygame

from core.config import BLUE, HEIGHT, MUTED, PINK, RED, WIDTH
from core.scene import Scene
from ui.text import blit_text, pixel_font
from ui.title import draw_title
from ui.widgets import ButtonList


class MenuScene(Scene):
    def on_enter(self, app):
        super().on_enter(app)
        self.t = 0.0
        self.buttons = ButtonList(
            [
                ("play", "PLAY GAME", PINK),
                ("highscore", "HIGH SCORE", BLUE),
                ("exit", "EXIT GAME", RED),
            ],
            center_x=WIDTH // 2, top=235, width=330, height=50, gap=18,
        )
        app.audio.play_music("gameplay")

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.buttons.index = len(self.buttons.items) - 1   # ESC menyorot EXIT GAME
            return
        self.buttons.handle_event(event)

    def update(self, dt_ms):
        self.t += dt_ms
        action = self.buttons.update(dt_ms)
        if action:
            self._run(action)

    def _run(self, action):
        from scenes.gameplay import GameplayScene
        from scenes.highscore import HighScoreScene
        if action == "play":
            self.app.go(GameplayScene())
        elif action == "highscore":
            self.app.go(HighScoreScene())
        elif action == "exit":
            self.app.quit()

    def draw(self, surf):
        self.app.background.draw(surf, intensity=0.85)
        draw_title(surf, self.t + 2400, WIDTH // 2, 70, 124, size_snake=48, size_adv=24, animate=False)
        self.buttons.draw(surf)
        self.app.background.draw_snake_banner(surf, HEIGHT - 64, scale=0.8, length=12)
        blit_text(surf, pixel_font(8), "UP/DOWN SELECT   ENTER CONFIRM", MUTED,
                  (WIDTH // 2, HEIGHT - 20), "center")
