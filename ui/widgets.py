"""Widget UI arcade: daftar tombol dengan hover, seleksi, dan animasi tekan."""

import math

import pygame

from core.anim import clamp, ease_out_cubic
from core.config import CYAN, MUTED, WHITE
from ui.text import blit_text, pixel_font

PRESS_FLASH_MS = 160


class ButtonList:
    """Menu vertikal yang bisa dinavigasi dengan keyboard dan mouse.

    items: daftar (action, label, accent_color).
    update() mengembalikan action setelah animasi tekan selesai.
    """

    def __init__(self, items, center_x, top, width=330, height=50, gap=14, stagger_ms=70):
        self.items = list(items)
        self.rects = [
            pygame.Rect(center_x - width // 2, top + i * (height + gap), width, height)
            for i in range(len(self.items))
        ]
        self.index = 0
        self.t = 0.0
        self.stagger_ms = stagger_ms
        self.sel_anim = [1.0 if i == 0 else 0.0 for i in range(len(self.items))]
        self._pending = None          # (action, sisa_ms)
        self._pressed_index = None

    # --- input -----------------------------------------------------
    def move(self, step):
        if self._pending:
            return
        self.index = (self.index + step) % len(self.items)

    def handle_event(self, event):
        if self._pending:
            return
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.move(-1)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.move(1)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                self.activate(self.index)
        elif event.type == pygame.MOUSEMOTION:
            for i, rect in enumerate(self.rects):
                if rect.collidepoint(event.pos) and self._visible(i):
                    self.index = i
                    break
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, rect in enumerate(self.rects):
                if rect.collidepoint(event.pos) and self._visible(i):
                    self.index = i
                    self.activate(i)
                    break

    def activate(self, i):
        if self._pending or not self._visible(i):
            return
        self._pending = (self.items[i][0], PRESS_FLASH_MS)
        self._pressed_index = i

    def _visible(self, i):
        return self.t >= i * self.stagger_ms + 120

    # --- update / draw --------------------------------------------
    def update(self, dt_ms):
        self.t += dt_ms
        for i in range(len(self.items)):
            target = 1.0 if i == self.index else 0.0
            self.sel_anim[i] += (target - self.sel_anim[i]) * min(1.0, dt_ms / 90.0)
        if self._pending:
            action, left = self._pending
            left -= dt_ms
            if left <= 0:
                self._pending = None
                self._pressed_index = None
                return action
            self._pending = (action, left)
        return None

    def draw(self, surf):
        for i, ((_, label, accent), rect) in enumerate(zip(self.items, self.rects)):
            p = clamp((self.t - i * self.stagger_ms) / 380.0)
            if p <= 0:
                continue
            slide = (1 - ease_out_cubic(p)) * (260 if i % 2 == 0 else -260)
            sel = self.sel_anim[i]
            pressed = self._pressed_index == i
            r = rect.move(int(slide + 10 * sel), 0)
            layer = pygame.Surface((r.width + 24, r.height + 24), pygame.SRCALPHA)
            lr = pygame.Rect(12, 12, r.width, r.height)

            if sel > 0.05:   # glow di sekitar tombol terpilih
                for k in range(5, 0, -1):
                    a = int(26 * sel * (1 - k / 6))
                    pygame.draw.rect(layer, (*accent, a), lr.inflate(k * 4, k * 4), border_radius=8 + k)
            if pressed:
                fill = (255, 255, 255, 235)
            else:
                base = (24, 14, 66, 245) if sel > 0.5 else (9, 12, 32, 245)
                fill = base
            pygame.draw.rect(layer, fill, lr, border_radius=6)
            border = accent if sel > 0.5 else (58, 66, 125)
            pygame.draw.rect(layer, (*border, 255), lr, width=2 if sel > 0.5 else 1, border_radius=6)
            layer.set_alpha(int(255 * p))
            surf.blit(layer, (r.x - 12, r.y - 12))

            color = (12, 14, 30) if pressed else (WHITE if sel > 0.5 else MUTED)
            blit_text(surf, pixel_font(16), label, color, r.center, "center", alpha=int(255 * p))
            if sel > 0.5 and not pressed:    # penanda segitiga yang bergerak
                bob = int(math.sin(self.t / 130.0) * 3)
                cx, cy = r.left + 16 + bob, r.centery
                pygame.draw.polygon(surf, accent, [(cx, cy - 6), (cx, cy + 6), (cx + 8, cy)])
