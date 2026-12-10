"""Font, teks bergradasi, dan efek glow. Semua hasil render di-cache."""

import os

import pygame

from core.config import ASSETS_DIR

PIXEL_FONT_PATH = os.path.join(ASSETS_DIR, "fonts", "PressStart2P-Regular.ttf")

_fonts = {}
_text_cache = {}


def clear_caches():
    """Wajib dipanggil setelah pygame.init() ulang: Font lama menjadi tidak valid."""
    _fonts.clear()
    _text_cache.clear()


def pixel_font(size):
    """Font arcade (Press Start 2P). Fallback ke font sistem jika file hilang."""
    key = ("pixel", size)
    if key not in _fonts:
        if os.path.exists(PIXEL_FONT_PATH):
            try:
                _fonts[key] = pygame.font.Font(PIXEL_FONT_PATH, size)
            except (pygame.error, OSError):
                _fonts[key] = pygame.font.SysFont("couriernew,consolas,monospace", size, bold=True)
        else:
            _fonts[key] = pygame.font.SysFont("couriernew,consolas,monospace", size, bold=True)
    return _fonts[key]


def ui_font(size, bold=True):
    """Font yang mudah dibaca untuk informasi gameplay."""
    key = ("ui", size, bold)
    if key not in _fonts:
        _fonts[key] = pygame.font.SysFont("segoeui,arial,dejavusans,liberationsans", size, bold=bold)
    return _fonts[key]


def render(font, text, color, antialias=False):
    key = ("t", id(font), text, color, antialias)
    img = _text_cache.get(key)
    if img is None:
        img = font.render(text, antialias, color).convert_alpha()
        if len(_text_cache) > 600:
            _text_cache.clear()
        _text_cache[key] = img
    return img


def blit_text(surf, font, text, color, pos, anchor="topleft", alpha=255, antialias=False):
    img = render(font, text, color, antialias)
    rect = img.get_rect(**{anchor: pos})
    if alpha < 255:
        img = img.copy()
        img.set_alpha(alpha)
    surf.blit(img, rect)
    return rect


def _silhouette(img):
    sil = img.copy()
    sil.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)
    return sil


def glow_of(img, color, radius=8, key=None):
    """Membuat lapisan glow berwarna dari bentuk gambar (di-cache)."""
    ck = ("g", key, color, radius) if key else None
    if ck and ck in _text_cache:
        return _text_cache[ck]
    w, h = img.get_size()
    pad = radius * 2
    big = pygame.Surface((w + pad * 2, h + pad * 2), pygame.SRCALPHA)
    big.blit(_silhouette(img), (pad, pad))
    small = pygame.transform.smoothscale(big, (max(1, big.get_width() // 4), max(1, big.get_height() // 4)))
    blur = pygame.transform.smoothscale(small, big.get_size())
    blur.fill((*color, 255), special_flags=pygame.BLEND_RGBA_MULT)
    if ck:
        _text_cache[ck] = blur
    return blur


def blit_glow(surf, img, center, color, radius=8, strength=1, key=None, alpha=255):
    glow = glow_of(img, color, radius, key)
    if alpha < 255:
        glow = glow.copy()
        glow.set_alpha(alpha)
    rect = glow.get_rect(center=center)
    for _ in range(strength):
        surf.blit(glow, rect)


def gradient_text(font, text, top_color, bottom_color, extrude=None, extrude_depth=0):
    """Teks dengan gradasi vertikal dan (opsional) ekstrusi 3D gaya arcade."""
    key = ("grad", id(font), text, top_color, bottom_color, extrude, extrude_depth)
    cached = _text_cache.get(key)
    if cached is not None:
        return cached
    mask = font.render(text, False, (255, 255, 255)).convert_alpha()
    w, h = mask.get_size()
    grad = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(int(top_color[i] + (bottom_color[i] - top_color[i]) * t) for i in range(3))
        pygame.draw.line(grad, (*c, 255), (0, y), (w, y))
    grad.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    if not extrude_depth:
        _text_cache[key] = grad
        return grad
    out = pygame.Surface((w + extrude_depth, h + extrude_depth), pygame.SRCALPHA)
    shade = mask.copy()
    shade.fill((*extrude, 0), special_flags=pygame.BLEND_RGBA_MAX)
    shade.fill((*extrude, 255), special_flags=pygame.BLEND_RGBA_MIN)
    shade_col = pygame.Surface(mask.get_size(), pygame.SRCALPHA)
    shade_col.fill((*extrude, 255))
    shade_col.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    for d in range(extrude_depth, 0, -1):
        out.blit(shade_col, (d, d))
    out.blit(grad, (0, 0))
    _text_cache[key] = out
    return out
