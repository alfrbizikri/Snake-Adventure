"""Scene gameplay: menghubungkan input, GameSession, renderer, dan HUD."""

import pygame

from core.config import HIGH_SCORE_PATH, MUTED, WHITE, WIDTH, HEIGHT, HEADER_HEIGHT, CYAN
from core.scene import Scene
from gameplay.hud import PAUSE_BUTTON_RECT, draw_hud
from gameplay.renderer import GameRenderer
from gameplay.session import GameSession
from ui.text import blit_text, pixel_font
from vektor import ATAS, BAWAH, KANAN, KIRI

# [PROSES: Pergerakan Arah Menggunakan Kontroler] Pemetaan tombol Panah & WASD ke vektor arah
DIRECTION_KEYS = {
    pygame.K_RIGHT: KANAN, pygame.K_d: KANAN,
    pygame.K_LEFT: KIRI, pygame.K_a: KIRI,
    pygame.K_UP: ATAS, pygame.K_w: ATAS,
    pygame.K_DOWN: BAWAH, pygame.K_s: BAWAH,
}

SFX_FOR_EVENT = {
    "fruit": "eat", "life_lost": "hit", "guard_on": "guard", "level_up": "level",
    "boss_start": "boss", "game_over": "gameover", "victory": "victory",
}
END_DELAY_MS = 700


class GameplayScene(Scene):
    def on_enter(self, app):
        super().on_enter(app)
        self.session = GameSession(HIGH_SCORE_PATH)
        self.renderer = GameRenderer()
        self.end_timer = None
        app.audio.play_music("gameplay")

    def restart(self):
        self.session.reset()
        self.end_timer = None
        if self.app is not None:
            self.app.audio.play_music("gameplay")

    # --- input -----------------------------------------------------------
    def handle_event(self, event):
        s = self.session
        if self.end_timer is not None:
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if s.started and PAUSE_BUTTON_RECT.collidepoint(event.pos):
                self.open_pause()
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_p, pygame.K_ESCAPE):
                if s.started:
                    self.open_pause()
                elif event.key == pygame.K_ESCAPE:
                    from scenes.menu import MenuScene
                    self.app.go(MenuScene())
            # [PROSES: Pergerakan Arah Menggunakan Kontroler] Meneruskan input tombol arah ke antrean ular
            elif not s.started:
                if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    s.start()
                elif event.key in DIRECTION_KEYS:
                    s.start()
                    s.queue_direction(DIRECTION_KEYS[event.key])
            elif event.key in DIRECTION_KEYS:
                s.queue_direction(DIRECTION_KEYS[event.key])

    def open_pause(self):
        from scenes.pause import PauseScene
        self.app.push(PauseScene(self))

    # --- update / draw -----------------------------------------------------
    def update(self, dt_ms):
        s = self.session
        if self.end_timer is not None:
            self.end_timer -= dt_ms
            if self.end_timer <= 0:
                self.end_timer = None
                from scenes.result import ResultScene
                self.app.push(ResultScene(self, won=s.game_won))
            return
        s.update(dt_ms)
        if s.game_over or s.game_won:
            self.app.audio.stop_music()
        for name, _data in s.events:
            sfx = SFX_FOR_EVENT.get(name)
            if sfx:
                self.app.audio.play_sfx(sfx)
        s.events.clear()
        if s.game_over or s.game_won:
            self.end_timer = END_DELAY_MS

    def draw(self, surf):
        s = self.session
        surf.fill((7, 9, 26))
        self.renderer.draw_world(surf, s)
        draw_hud(surf, s)
        if not s.started:
            self._draw_ready(surf)

    def _draw_ready(self, surf):
        veil = pygame.Surface((WIDTH, 64), pygame.SRCALPHA)
        veil.fill((7, 9, 26, 200))
        y = HEADER_HEIGHT + (HEIGHT - HEADER_HEIGHT) // 2 - 32
        surf.blit(veil, (0, y))
        blit_text(surf, pixel_font(16), "READY?", CYAN, (WIDTH // 2, y + 20), "center")
        blit_text(surf, pixel_font(8), "PRESS ARROW KEYS / WASD TO START", WHITE,
                  (WIDTH // 2, y + 46), "center")
