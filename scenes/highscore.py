"""Layar High Score."""

import pygame

from core.anim import pulse
from core.config import GOLD, HEIGHT, HIGH_SCORE_PATH, MUTED, PINK, WHITE, WIDTH
from core.scene import Scene
from logika_ular import load_high_score
from ui.text import blit_glow, blit_text, pixel_font, render


class HighScoreScene(Scene):
    def on_enter(self, app):
        super().on_enter(app)
        self.t = 0.0
        self.score = load_high_score(HIGH_SCORE_PATH)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (
            pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE, pygame.K_BACKSPACE
        ) or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1):
            from scenes.menu import MenuScene
            self.app.go(MenuScene())

    def update(self, dt_ms):
        self.t += dt_ms

    def draw(self, surf):
        self.app.background.draw(surf, intensity=0.8)
        blit_text(surf, pixel_font(24), "HIGH SCORE", PINK, (WIDTH // 2, 120), "center")
        img = render(pixel_font(64), f"{self.score:03d}", GOLD)
        blit_glow(surf, img, (WIDTH // 2, 280), GOLD, radius=12, key=("hs", self.score),
                  alpha=int(90 + 90 * pulse(self.t, 1400)))
        surf.blit(img, img.get_rect(center=(WIDTH // 2, 280)))
        blit_text(surf, pixel_font(8), "EAT 25 FRUITS TO CLEAR ALL 5 LEVELS", MUTED,
                  (WIDTH // 2, 370), "center")
        if int(self.t / 500) % 2 == 0:
            blit_text(surf, pixel_font(8), "PRESS ANY KEY TO GO BACK", WHITE,
                      (WIDTH // 2, HEIGHT - 60), "center")
