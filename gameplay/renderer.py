"""Menggambar arena, ular, buah, rintangan, dan boss (dipindahkan dari versi lama).

Hanya menggambar; tidak mengubah state permainan. Tema arena mengikuti level.
"""

import colorsys
import math
import os
from collections import deque

import pygame

from core.config import (
    CAT_BOSS_IMAGE_PATH, CELL_SIZE, HEADER_HEIGHT, HEIGHT, LEVEL_THEMES, WIDTH,
)
from logika_ular import GRID_HEIGHT, GRID_WIDTH
from vektor import Vektor2

GUARD_AURA = (56, 189, 248)
GUARD_COLOR = (59, 130, 246)
GUARD_CORE = (147, 197, 253)
FRUIT_COLOR = (239, 68, 68)
FRUIT_HIGHLIGHT = (254, 202, 202)
FRUIT_LEAF = (34, 139, 34)
OBSTACLE_COLOR = (100, 116, 139)
OBSTACLE_INNER = (148, 163, 184)
OBSTACLE_BORDER = (51, 65, 85)
BOSS_ORANGE = (249, 115, 22)
BOSS_CREAM = (255, 237, 213)
BOSS_DANGER = (220, 38, 38)
BOSS_WARNING = (250, 204, 21)


def cell_rect(pos, padding=0):
    return pygame.Rect(
        pos.x * CELL_SIZE + padding,
        HEADER_HEIGHT + pos.y * CELL_SIZE + padding,
        CELL_SIZE - padding * 2,
        CELL_SIZE - padding * 2,
    )


def cell_center(pos):
    return (
        pos.x * CELL_SIZE + CELL_SIZE // 2,
        HEADER_HEIGHT + pos.y * CELL_SIZE + CELL_SIZE // 2,
    )


def _load_cat_boss_sprite(image_path, size=CELL_SIZE + 8):
    """Memuat sprite kucing Final Boss dan menghapus latar putih di tepi."""
    if not os.path.exists(image_path):
        return None
    try:
        raw = pygame.image.load(image_path).convert_alpha()
        sprite = pygame.transform.scale(raw, (size, size))
        width, height = sprite.get_size()
        visited = set()
        queue = deque()
        for x in range(width):
            queue.append((x, 0))
            queue.append((x, height - 1))
        for y in range(height):
            queue.append((0, y))
            queue.append((width - 1, y))
        sprite.lock()
        try:
            while queue:
                px, py = queue.popleft()
                if (px, py) in visited or not (0 <= px < width and 0 <= py < height):
                    continue
                visited.add((px, py))
                r, g, b, a = sprite.get_at((px, py))
                if a > 0 and r >= 235 and g >= 235 and b >= 235:
                    sprite.set_at((px, py), (r, g, b, 0))
                    queue.extend(((px + 1, py), (px - 1, py), (px, py + 1), (px, py - 1)))
        finally:
            sprite.unlock()
        return sprite
    except pygame.error:
        return None


class GameRenderer:
    def __init__(self):
        self.cat_sprite = _load_cat_boss_sprite(CAT_BOSS_IMAGE_PATH)
        self._arena_cache = {}

    # --- arena -------------------------------------------------------
    def _arena(self, level):
        surf = self._arena_cache.get(level)
        if surf is None:
            theme = LEVEL_THEMES[level]
            surf = pygame.Surface((WIDTH, HEIGHT - HEADER_HEIGHT))
            for x in range(GRID_WIDTH):
                for y in range(GRID_HEIGHT):
                    color = theme["tile_a"] if (x + y) % 2 == 0 else theme["tile_b"]
                    surf.fill(color, (x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE))
            pygame.draw.rect(surf, theme["border"], surf.get_rect(), 2)
            self._arena_cache[level] = surf
        return surf

    def draw_arena(self, surf, level):
        surf.blit(self._arena(level), (0, HEADER_HEIGHT))

    # --- objek ---------------------------------------------------------
    def draw_obstacles(self, surf, session):
        for pos in session.obstacles.positions:
            outer = cell_rect(pos, 1)
            inner = cell_rect(pos, 6)
            pygame.draw.rect(surf, OBSTACLE_COLOR, outer, border_radius=4)
            pygame.draw.rect(surf, OBSTACLE_BORDER, outer, width=2, border_radius=4)
            pygame.draw.rect(surf, OBSTACLE_INNER, inner, border_radius=2)

    def _cell_overlay(self, surf, pos, color, alpha=120, outline=False):
        rect = cell_rect(pos, 1)
        overlay = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        overlay.fill((*color, alpha))
        surf.blit(overlay, rect.topleft)
        if outline:
            pygame.draw.rect(surf, color, rect, width=2, border_radius=4)

    def draw_boss(self, surf, session):
        boss = session.boss
        if not boss.active:
            return
        now = session.now_int

        if boss.phase == "trail_warning":
            for pos in boss.warning_trail_cells():
                self._cell_overlay(surf, pos, BOSS_WARNING, 65, True)
        for pos in boss.danger_trail:
            self._cell_overlay(surf, pos, BOSS_DANGER, 145, True)

        warning = boss.warning_zone()
        if warning:
            x, y, w, h = warning
            color = BOSS_WARNING if (now // 160) % 2 == 0 else BOSS_DANGER
            for cx in range(x, x + w):
                for cy in range(y, y + h):
                    self._cell_overlay(surf, Vektor2(cx, cy), color, 55, True)
        for pos in boss.current_zone_cells():
            self._cell_overlay(surf, pos, BOSS_DANGER, 165, True)

        cx, cy = cell_center(boss.cat_position)
        bob = int(math.sin(now * 0.012) * 1.5)
        if self.cat_sprite is not None:
            surf.blit(self.cat_sprite, self.cat_sprite.get_rect(center=(cx, cy + bob)))
            return
        body = pygame.Rect(cx - 10, cy - 2 + bob, 20, 14)
        face = pygame.Rect(cx - 10, cy - 10 + bob, 20, 17)
        pygame.draw.ellipse(surf, BOSS_ORANGE, body)
        pygame.draw.ellipse(surf, BOSS_CREAM, face)
        pygame.draw.circle(surf, (30, 41, 59), (cx - 4, cy - 3 + bob), 2)
        pygame.draw.circle(surf, (30, 41, 59), (cx + 4, cy - 3 + bob), 2)

    def draw_fruit(self, surf, session):
        fruit = session.fruit
        if fruit.position is None:
            return
        cx, cy = cell_center(fruit.position)
        # Animasi idle sederhana: melayang naik-turun halus.
        cy += int(math.sin(session.now_ms * 0.006) * 2)
        radius = CELL_SIZE // 2 - 4
        kind = fruit.food_type
        if kind == "banana":
            pygame.draw.arc(surf, (250, 204, 21), pygame.Rect(cx - 10, cy - 6, 20, 14),
                            math.pi * 0.15, math.pi * 0.95, 6)
            pygame.draw.circle(surf, (120, 53, 15), (cx - 8, cy + 1), 2)
            pygame.draw.circle(surf, (120, 53, 15), (cx + 8, cy - 1), 2)
        elif kind == "berry":
            for bx, by in ((cx - 4, cy + 2), (cx + 4, cy + 2), (cx, cy - 4)):
                pygame.draw.circle(surf, (124, 58, 237), (bx, by), 5)
                pygame.draw.circle(surf, (196, 181, 253), (bx - 1, by - 2), 1)
            pygame.draw.rect(surf, FRUIT_LEAF, pygame.Rect(cx - 1, cy - 11, 4, 4), border_radius=2)
        elif kind == "watermelon":
            pygame.draw.circle(surf, (22, 163, 74), (cx, cy + 2), radius)
            pygame.draw.circle(surf, (239, 68, 68), (cx, cy + 2), radius - 3)
            for sx, sy in ((cx - 3, cy), (cx + 3, cy + 1), (cx, cy + 5)):
                pygame.draw.circle(surf, (15, 23, 42), (sx, sy), 1)
        elif kind == "cherry":
            pygame.draw.line(surf, FRUIT_LEAF, (cx - 4, cy + 2), (cx + 1, cy - 8), 2)
            pygame.draw.line(surf, FRUIT_LEAF, (cx + 5, cy + 3), (cx + 1, cy - 8), 2)
            pygame.draw.circle(surf, (220, 38, 38), (cx - 4, cy + 4), 5)
            pygame.draw.circle(surf, (220, 38, 38), (cx + 5, cy + 4), 5)
            pygame.draw.circle(surf, FRUIT_HIGHLIGHT, (cx - 5, cy + 2), 1)
            pygame.draw.circle(surf, FRUIT_HIGHLIGHT, (cx + 4, cy + 2), 1)
        elif kind == "orange":
            pygame.draw.circle(surf, (249, 115, 22), (cx, cy + 1), radius)
            pygame.draw.circle(surf, (254, 215, 170), (cx - 3, cy - 3), 3)
            pygame.draw.rect(surf, FRUIT_LEAF, pygame.Rect(cx - 1, cy - radius - 2, 4, 5), border_radius=2)
        else:
            pygame.draw.circle(surf, FRUIT_COLOR, (cx, cy + 1), radius)
            pygame.draw.circle(surf, FRUIT_HIGHLIGHT, (cx - 3, cy - 3), 3)
            pygame.draw.rect(surf, FRUIT_LEAF, pygame.Rect(cx - 1, cy - radius - 2, 4, 5), border_radius=2)

    def draw_guard_item(self, surf, session):
        guard = session.guard_item
        if guard.position is None:
            return
        cx, cy = cell_center(guard.position)
        pulse = 1.5 * math.sin(session.now_ms * 0.006)
        r = int(CELL_SIZE // 2 - 4 + pulse)
        pygame.draw.circle(surf, GUARD_COLOR, (cx, cy), max(6, r))
        pygame.draw.circle(surf, GUARD_CORE, (cx, cy), max(4, r - 4))
        pygame.draw.circle(surf, (240, 244, 255), (cx - 2, cy - 2), 2)

    # --- ular ----------------------------------------------------------
    @staticmethod
    def _interp(prev_seg, curr_seg, alpha):
        dx = curr_seg.x - prev_seg.x
        if dx > 1:
            dx -= GRID_WIDTH
        elif dx < -1:
            dx += GRID_WIDTH
        dy = curr_seg.y - prev_seg.y
        if dy > 1:
            dy -= GRID_HEIGHT
        elif dy < -1:
            dy += GRID_HEIGHT
        return ((prev_seg.x + dx * alpha) % GRID_WIDTH, (prev_seg.y + dy * alpha) % GRID_HEIGHT)

    @staticmethod
    def _rainbow(index, now_ms):
        hue = (index * 0.09 - now_ms * 0.00025) % 1.0
        r, g, b = colorsys.hsv_to_rgb(hue, 0.85, 0.95)
        return (int(r * 255), int(g * 255), int(b * 255))

    def _segment(self, surf, session, gx, gy, color, guard, is_head):
        rect = pygame.Rect(
            round(gx * CELL_SIZE) + 2, HEADER_HEIGHT + round(gy * CELL_SIZE) + 2,
            CELL_SIZE - 4, CELL_SIZE - 4,
        )
        pygame.draw.rect(surf, color, rect, border_radius=6)
        if guard:
            pygame.draw.rect(surf, GUARD_AURA, rect, width=2, border_radius=6)
        if is_head:
            self._eyes(surf, session, rect)

    @staticmethod
    def _eyes(surf, session, head_rect):
        dx, dy = session.snake.direction.x, session.snake.direction.y
        cx, cy = head_rect.center
        if dx != 0:
            eyes = [(cx + dx * 4, cy - 5), (cx + dx * 4, cy + 5)]
        else:
            eyes = [(cx - 5, cy + dy * 4), (cx + 5, cy + dy * 4)]
        for ex, ey in eyes:
            pygame.draw.circle(surf, (255, 255, 255), (ex, ey), 3)
            pygame.draw.circle(surf, (12, 18, 32), (ex + dx, ey + dy), 1)

    def draw_snake(self, surf, session):
        snake = session.snake
        alpha = session.alpha
        guard = session.guard_active
        surf.set_clip(pygame.Rect(0, HEADER_HEIGHT, WIDTH, HEIGHT - HEADER_HEIGHT))
        prev_body = session.prev_body
        for index, curr in enumerate(snake.body):
            color = self._rainbow(index, session.now_ms)
            prev = prev_body[index] if index < len(prev_body) else prev_body[-1]
            gx, gy = self._interp(prev, curr, alpha)
            x_offsets = [0.0, -GRID_WIDTH] if gx > GRID_WIDTH - 1 else [0.0]
            y_offsets = [0.0, -GRID_HEIGHT] if gy > GRID_HEIGHT - 1 else [0.0]
            for ox in x_offsets:
                for oy in y_offsets:
                    self._segment(surf, session, gx + ox, gy + oy, color, guard, index == 0)
        surf.set_clip(None)

    def draw_world(self, surf, session):
        self.draw_arena(surf, session.level)
        self.draw_obstacles(surf, session)
        self.draw_boss(surf, session)
        self.draw_fruit(surf, session)
        self.draw_guard_item(surf, session)
        self.draw_snake(surf, session)
