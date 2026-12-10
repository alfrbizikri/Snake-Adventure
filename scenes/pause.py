"""Overlay pause (versi awal; dipoles di Tahap 8). Gameplay berhenti karena
scene di bawahnya tidak di-update selama overlay ini aktif."""

import pygame

from core.config import BLUE, CYAN, HEIGHT, PINK, WIDTH, WHITE
from core.scene import Scene
from ui.text import blit_text, pixel_font
from ui.widgets import ButtonList


class PauseScene(Scene):
    transparent = True

    def __init__(self, gameplay):
        super().__init__()
        self.gameplay = gameplay

    def on_enter(self, app):
        super().on_enter(app)
        self.t = 0.0
        self.buttons = ButtonList(
            [("resume", "RESUME", CYAN), ("restart", "RESTART", BLUE),
             ("menu", "MAIN MENU", PINK)],
            center_x=WIDTH // 2, top=260, width=300, height=46, gap=14, stagger_ms=50,
        )

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_p, pygame.K_ESCAPE):
            self.app.pop()
            return
        self.buttons.handle_event(event)

    def update(self, dt_ms):
        self.t += dt_ms
        action = self.buttons.update(dt_ms)
        if not action:
            return
        if action == "resume":
            self.app.pop()
        elif action == "restart":
            self.gameplay.restart()
            self.app.pop()
        elif action == "menu":
            from scenes.menu import MenuScene
            self.app.go(MenuScene())

    def draw(self, surf):
        veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        veil.fill((4, 5, 16, 185))
        surf.blit(veil, (0, 0))
        blit_text(surf, pixel_font(24), "GAME PAUSED", WHITE, (WIDTH // 2, 190), "center")
        self.buttons.draw(surf)
