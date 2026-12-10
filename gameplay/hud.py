"""HUD gameplay (versi awal bertema neon; dipoles lebih lanjut di Tahap 6)."""

import pygame

from core.config import (
    CYAN, GOLD, HEADER_HEIGHT, LEVEL_THEMES, MUTED, NAVY_PANEL, PINK, RED, WHITE, WIDTH,
)
from logika_ular import GUARD_DURATION_MS
from ui.text import blit_text, pixel_font

HEART = ["0110110", "1111111", "1111111", "0111110", "0011100", "0001000"]

PAUSE_BUTTON_RECT = pygame.Rect(WIDTH - 52, 14, 36, 36)


def draw_pixel_heart(surf, x, y, size, color):
    for row, line in enumerate(HEART):
        for col, ch in enumerate(line):
            if ch == "1":
                surf.fill(color, (x + col * size, y + row * size, size, size))


def draw_hud(surf, session, max_lives=3):
    theme = LEVEL_THEMES[session.level]
    accent = theme["accent"]
    pygame.draw.rect(surf, NAVY_PANEL, (0, 0, WIDTH, HEADER_HEIGHT))
    pygame.draw.line(surf, accent, (0, HEADER_HEIGHT - 2), (WIDTH, HEADER_HEIGHT - 2), 2)

    f8, f16 = pixel_font(8), pixel_font(16)
    blit_text(surf, f8, "SCORE", CYAN, (16, 14))
    blit_text(surf, f16, f"{session.score:03d}", WHITE, (16, 28))
    blit_text(surf, f8, "BEST", MUTED, (150, 14))
    blit_text(surf, f16, f"{session.high_score:03d}", GOLD, (150, 28))
    blit_text(surf, f8, f"LEVEL {session.level}", accent, (WIDTH // 2 + 40, 14))
    blit_text(surf, f8, f"LEN {len(session.snake.body):02d}", MUTED, (WIDTH // 2 + 40, 34))

    # Tombol pause
    pygame.draw.rect(surf, (18, 12, 52), PAUSE_BUTTON_RECT, border_radius=6)
    pygame.draw.rect(surf, accent, PAUSE_BUTTON_RECT, width=2, border_radius=6)
    cx, cy = PAUSE_BUTTON_RECT.center
    pygame.draw.rect(surf, WHITE, (cx - 7, cy - 8, 5, 16))
    pygame.draw.rect(surf, WHITE, (cx + 2, cy - 8, 5, 16))

    # Nyawa
    blit_text(surf, f8, "LIVES", PINK, (16, 62))
    for i in range(max_lives):
        color = RED if i < session.snake.lives else (50, 30, 60)
        draw_pixel_heart(surf, 16 + i * 30, 76, 3, color)

    # Nama level atau status Guard
    if session.guard_active:
        remaining = session.snake._guard_end_ms - session.now_int
        frac = max(0.0, min(1.0, remaining / GUARD_DURATION_MS))
        blit_text(surf, f8, "GUARD", (56, 189, 248), (150, 62))
        bar = pygame.Rect(150, 78, 150, 12)
        pygame.draw.rect(surf, (20, 30, 70), bar)
        pygame.draw.rect(surf, (56, 189, 248), (bar.x, bar.y, int(bar.width * frac), bar.height))
        pygame.draw.rect(surf, WHITE, bar, 1)
    else:
        blit_text(surf, f8, theme["name"], accent, (150, 62))

    if session.now_ms < session.notice_until and session.notice_text:
        blit_text(surf, f8, session.notice_text, session.notice_color,
                  (WIDTH // 2, HEADER_HEIGHT - 12), "center")
