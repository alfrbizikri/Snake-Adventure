"""Opening screen: logo animasi dan PRESS ANY KEY TO CONTINUE."""

import pygame

from core.anim import pulse
from core.config import GOLD, HEIGHT, MUTED, WHITE, WIDTH
from core.scene import Scene
from logika_ular import load_high_score
from core.config import HIGH_SCORE_PATH
from ui.text import blit_text, pixel_font
from ui.title import draw_title

PROMPT_AT_MS = 1900
INPUT_AFTER_MS = 500


class OpeningScene(Scene):
    def on_enter(self, app):
        super().on_enter(app)
        self.t = 0.0
        self.high_score = load_high_score(HIGH_SCORE_PATH)
        app.audio.play_music("gameplay")

    def update(self, dt_ms):
        self.t += dt_ms

    def handle_event(self, event):
        if self.t < INPUT_AFTER_MS:
            return
        if event.type == pygame.KEYDOWN or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1):
            from scenes.menu import MenuScene
            self.app.go(MenuScene())

    def draw(self, surf):
        self.app.background.draw(surf)
        blit_text(surf, pixel_font(16), "HI SCORE", GOLD, (WIDTH // 2, 26), "midtop")
        blit_text(surf, pixel_font(16), f"{self.high_score:05d}", WHITE, (WIDTH // 2, 52), "midtop")
        draw_title(surf, self.t, WIDTH // 2, 190, 285)
        self.app.background.draw_snake_banner(surf, HEIGHT - 120)
        if self.t >= PROMPT_AT_MS:
            a = int(90 + 165 * pulse(self.t, 1100))
            band = pygame.Surface((WIDTH, 44), pygame.SRCALPHA)
            band.fill((7, 9, 26, 215))
            surf.blit(band, (0, 363))
            blit_text(surf, pixel_font(16), "PRESS ANY KEY TO CONTINUE", WHITE,
                      (WIDTH // 2, 385), "center", alpha=a)
        blit_text(surf, pixel_font(8), "2026 SNAKE ADVENTURE", MUTED, (WIDTH // 2, HEIGHT - 24), "center")
