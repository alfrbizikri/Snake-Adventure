"""Logo SNAKE ADVENTURE dengan animasi masuk dan glow berdenyut."""

import math

from core.anim import clamp, ease_out_bounce
from core.config import PINK, CYAN
from ui.text import blit_glow, gradient_text, pixel_font


def draw_title(surf, t_ms, cx, y_snake, y_adv, size_snake=72, size_adv=40, animate=True):
    parts = (
        ("SNAKE", size_snake, y_snake, 0, (255, 190, 245), (255, 45, 149), (52, 10, 92), PINK),
        ("ADVENTURE", size_adv, y_adv, 500, (170, 255, 255), (0, 150, 255), (10, 30, 100), CYAN),
    )
    for text, size, y, delay, top, bottom, extrude, glow_color in parts:
        p = clamp((t_ms - delay) / 900.0) if animate else 1.0
        if p <= 0:
            continue
        drop = (1.0 - ease_out_bounce(p)) * -360 if animate else 0
        img = gradient_text(pixel_font(size), text, top, bottom, extrude, max(2, size // 14))
        pulse = 0.55 + 0.45 * math.sin(t_ms / 420.0 + delay)
        center = (cx, int(y + drop))
        blit_glow(surf, img, center, glow_color, radius=10, strength=1,
                  key=("title", text, size), alpha=int(150 * pulse * clamp(p * 3)))
        shown = img
        if p < 0.35:
            shown = img.copy()
            shown.set_alpha(int(255 * p / 0.35))
        surf.blit(shown, shown.get_rect(center=center))
