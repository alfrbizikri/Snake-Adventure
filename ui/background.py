"""Background animasi bertema arcade: bintang, grid perspektif neon, partikel."""

import colorsys
import math
import random

import pygame

from core.config import CYAN, NAVY_BG, PINK, PURPLE


class Background:
    def __init__(self, width, height, seed=7):
        self.w, self.h = width, height
        self.horizon = int(height * 0.50)
        self.t = 0.0
        rng = random.Random(seed)
        self.stars = [
            (rng.uniform(0, width), rng.uniform(0, self.horizon - 6),
             rng.uniform(0, math.tau), rng.choice((1, 1, 2)))
            for _ in range(70)
        ]
        # Partikel melayang (debu cahaya) dengan warna aksen.
        self.motes = [
            dict(x=rng.uniform(0, width), y=rng.uniform(0, height),
                 vy=rng.uniform(-18, -6), vx=rng.uniform(-6, 6),
                 size=rng.choice((2, 2, 3)), color=rng.choice((CYAN, PINK, PURPLE, (255, 255, 255))),
                 phase=rng.uniform(0, math.tau))
            for _ in range(26)
        ]
        self._base = self._build_base()

    def _build_base(self):
        surf = pygame.Surface((self.w, self.h))
        top = NAVY_BG
        mid = (44, 14, 76)      # ungu pekat di dekat horizon
        bottom = (12, 8, 32)
        for y in range(self.h):
            if y < self.horizon:
                t = (y / self.horizon) ** 1.8
                c = tuple(int(top[i] + (mid[i] - top[i]) * t) for i in range(3))
            else:
                t = min(1.0, (y - self.horizon) / (self.h - self.horizon))
                c = tuple(int(mid[i] + (bottom[i] - mid[i]) * min(1.0, t * 1.6)) for i in range(3))
            pygame.draw.line(surf, c, (0, y), (self.w, y))
        return surf

    def update(self, dt_ms):
        dt = dt_ms / 1000.0
        self.t += dt
        for m in self.motes:
            m["y"] += m["vy"] * dt
            m["x"] += m["vx"] * dt
            if m["y"] < -4:
                m["y"] = self.h + 4
            if m["x"] < -4:
                m["x"] = self.w + 4
            elif m["x"] > self.w + 4:
                m["x"] = -4

    def draw(self, surf, intensity=1.0):
        surf.blit(self._base, (0, 0))
        self._draw_stars(surf)
        self._draw_grid(surf, intensity)
        self._draw_motes(surf)

    def _draw_stars(self, surf):
        for x, y, ph, size in self.stars:
            tw = 0.5 + 0.5 * math.sin(self.t * 2.2 + ph)
            v = int(90 + 165 * tw)
            surf.fill((v, v, min(255, v + 30)), (int(x), int(y), size, size))

    def _draw_grid(self, surf, intensity):
        w, h, hz = self.w, self.h, self.horizon
        glow = pygame.Surface((w, 6), pygame.SRCALPHA)
        for i in range(6):
            a = int(90 * (1 - i / 6) * intensity)
            pygame.draw.line(glow, (*PINK, a), (0, i), (w, i))
        surf.blit(glow, (0, hz - 3))
        pygame.draw.line(surf, PINK, (0, hz), (w, hz), 2)

        cx = w / 2
        span = h - hz
        # Garis horizontal bergerak mendekat (efek perspektif).
        rows = 14
        scroll = (self.t * 0.35) % 1.0
        for k in range(rows):
            p = (k + scroll) / rows
            y = hz + span * (p ** 2.2)
            fade = min(1.0, p * 2.4) * intensity
            c = (int(255 * fade), int(45 * fade), int(180 * fade))
            pygame.draw.line(surf, c, (0, int(y)), (w, int(y)), 1 if p < 0.6 else 2)
        # Garis vertikal menyatu di titik hilang.
        for i in range(-12, 13):
            bx = cx + i * 78
            p_edge = abs(i) / 12
            fade = (0.55 + 0.45 * (1 - p_edge)) * intensity
            c = (int(200 * fade), int(40 * fade), int(170 * fade))
            pygame.draw.line(surf, c, (int(cx + (bx - cx) * 0.02), hz), (int(bx), h), 1)

    def _draw_motes(self, surf):
        for m in self.motes:
            tw = 0.4 + 0.6 * (0.5 + 0.5 * math.sin(self.t * 1.6 + m["phase"]))
            c = tuple(int(v * tw) for v in m["color"])
            s = m["size"]
            surf.fill(c, (int(m["x"]), int(m["y"]), s, s))

    def draw_snake_banner(self, surf, y, scale=1.0, speed=95.0, length=14):
        """Ular pelangi yang meliuk sebagai motif identitas Snake Adventure."""
        seg = 16 * scale
        head_x = (self.t * speed) % (self.w + length * seg * 2) - length * seg
        for i in range(length - 1, -1, -1):
            x = head_x - i * seg * 0.92
            yy = y + math.sin(x * 0.028 + self.t * 3.2) * 14 * scale
            hue = (i * 0.07 - self.t * 0.25) % 1.0
            r, g, b = colorsys.hsv_to_rgb(hue, 0.85, 1.0)
            rect = pygame.Rect(0, 0, int(seg), int(seg))
            rect.center = (int(x), int(yy))
            pygame.draw.rect(surf, (int(r * 255), int(g * 255), int(b * 255)), rect, border_radius=4)
            if i == 0:
                for ey in (-3, 3):
                    pygame.draw.rect(surf, (10, 12, 30), (rect.centerx + 1, rect.centery + ey - 1, 3, 3))
