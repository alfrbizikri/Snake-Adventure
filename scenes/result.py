"""Layar hasil sementara untuk Game Over dan Victory (dipoles di Tahap 8)."""

import pygame

from core.config import CYAN, GOLD, GREEN, HEIGHT, MUTED, PINK, RED, WHITE, WIDTH
from core.scene import Scene
from ui.text import blit_text, pixel_font
from ui.widgets import ButtonList


class ResultScene(Scene):
    transparent = True

    def __init__(self, gameplay, won):
        super().__init__()
        self.gameplay = gameplay
        self.won = won

    def on_enter(self, app):
        super().on_enter(app)
        retry = "PLAY AGAIN" if self.won else "RETRY"
        self.buttons = ButtonList(
            [("retry", retry, CYAN), ("menu", "MAIN MENU", PINK)],
            center_x=WIDTH // 2, top=440, width=300, height=46, gap=12,
        )

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
            self.buttons.activate(0)
            return
        self.buttons.handle_event(event)

    def update(self, dt_ms):
        action = self.buttons.update(dt_ms)
        if action == "retry":
            self.gameplay.restart()
            self.app.pop()
        elif action == "menu":
            from scenes.menu import MenuScene
            self.app.go(MenuScene())

    def draw(self, surf):
        s = self.gameplay.session
        veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        veil.fill((4, 5, 16, 200))
        surf.blit(veil, (0, 0))
        title, color = ("YOU WIN!", GREEN) if self.won else ("GAME OVER", RED)
        blit_text(surf, pixel_font(40), title, color, (WIDTH // 2, 170), "center")
        blit_text(surf, pixel_font(16), f"SCORE {s.score}", WHITE, (WIDTH // 2, 250), "center")
        blit_text(surf, pixel_font(16), f"BEST {s.high_score}", GOLD, (WIDTH // 2, 290), "center")
        blit_text(surf, pixel_font(8), f"LEVEL REACHED {s.level}", MUTED, (WIDTH // 2, 335), "center")
        if s.new_record:
            blit_text(surf, pixel_font(8), "NEW HIGH SCORE!", GOLD, (WIDTH // 2, 360), "center")
        elif not self.won and s.game_over_reason:
            blit_text(surf, pixel_font(8), s.game_over_reason.upper(), MUTED, (WIDTH // 2, 360), "center")
        self.buttons.draw(surf)
