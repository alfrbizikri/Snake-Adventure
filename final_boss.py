"""Logika Final Boss Level 5 untuk Snake Adventure.

Final Boss memiliki dua pola serangan bergantian:
1. Danger Trail: kucing bergerak pada jalur dan meninggalkan sel berbahaya.
2. Danger Zone: balok 4x3 turun dari bagian atas arena dan menjadi area berbahaya.

Modul ini tidak bergantung pada Pygame sehingga logikanya dapat diuji terpisah.
"""

import random

from logika_ular import GRID_HEIGHT, GRID_WIDTH
from vektor import Vektor2, KANAN, KIRI, ATAS, BAWAH


class FinalBoss:
    """Mengatur fase, posisi kucing, dan area serangan Final Boss."""

    TRAIL_WARNING_MS = 900
    TRAIL_STEP_MS = 230
    TRAIL_LENGTH = 9
    TRAIL_CLEAR_MS = 1_300

    ZONE_WARNING_MS = 1_000
    ZONE_DROP_STEP_MS = 115
    ZONE_HOLD_MS = 1_500
    ZONE_WIDTH = 4
    ZONE_HEIGHT = 3

    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.reset()

    def reset(self):
        self.active = False
        self.phase = "inactive"
        self.phase_started_at = 0
        self.last_step_at = 0
        self.trail_path = []
        self.trail_index = 0
        self.danger_trail = []
        self.cat_position = Vektor2(GRID_WIDTH // 2, GRID_HEIGHT // 2)
        self.zone_x = 0
        self.zone_target_y = 0
        self.zone_y = -self.ZONE_HEIGHT
        self.completed_cycles = 0

    @staticmethod
    def _key(position):
        return position.x, position.y

    def start(self, now_ms, occupied=()):
        """Mengaktifkan Boss dan memulai pola Danger Trail."""
        self.active = True
        self.completed_cycles = 0
        self._begin_trail(now_ms, occupied)

    def stop(self):
        self.reset()

    def _create_trail_path(self, occupied=()):
        """Membuat jalur lurus acak dari salah satu sisi arena.

        Jalur diusahakan tidak melewati tubuh ular ketika serangan disiapkan.
        """
        occupied_cells = {
            self._key(pos) for pos in occupied if pos is not None
        }
        candidates = []

        # Jalur horizontal dari kiri ke kanan atau kanan ke kiri.
        for y in range(GRID_HEIGHT):
            for start_x, direction in ((0, KANAN), (GRID_WIDTH - 1, KIRI)):
                path = [Vektor2(start_x, y)]
                for _ in range(self.TRAIL_LENGTH - 1):
                    path.append((path[-1] + direction).wrap(GRID_WIDTH, GRID_HEIGHT))
                if len({self._key(pos) for pos in path}) == len(path):
                    conflicts = sum(self._key(pos) in occupied_cells for pos in path)
                    candidates.append((conflicts, path))

        # Jalur vertikal dari atas ke bawah atau bawah ke atas.
        for x in range(GRID_WIDTH):
            for start_y, direction in ((0, BAWAH), (GRID_HEIGHT - 1, ATAS)):
                path = [Vektor2(x, start_y)]
                for _ in range(self.TRAIL_LENGTH - 1):
                    path.append((path[-1] + direction).wrap(GRID_WIDTH, GRID_HEIGHT))
                if len({self._key(pos) for pos in path}) == len(path):
                    conflicts = sum(self._key(pos) in occupied_cells for pos in path)
                    candidates.append((conflicts, path))

        if not candidates:
            return [Vektor2(0, 0)]

        min_conflicts = min(item[0] for item in candidates)
        safest = [path for conflicts, path in candidates if conflicts == min_conflicts]
        return list(self.rng.choice(safest))

    def _begin_trail(self, now_ms, occupied=()):
        self.trail_path = self._create_trail_path(occupied)
        self.trail_index = 0
        self.cat_position = self.trail_path[0]
        self.danger_trail = []
        self.phase = "trail_warning"
        self.phase_started_at = now_ms
        self.last_step_at = now_ms

    def _begin_zone_warning(self, now_ms, occupied=()):
        self.phase = "zone_warning"
        self.phase_started_at = now_ms
        min_y = 4
        max_y = GRID_HEIGHT - self.ZONE_HEIGHT - 2

        occupied_cells = {self._key(pos) for pos in occupied if pos is not None}
        candidates = []
        for x in range(0, GRID_WIDTH - self.ZONE_WIDTH + 1):
            for y in range(min_y, max_y + 1):
                cells = {
                    (cx, cy)
                    for cx in range(x, x + self.ZONE_WIDTH)
                    for cy in range(y, y + self.ZONE_HEIGHT)
                }
                conflicts = len(cells & occupied_cells)
                candidates.append((conflicts, x, y))

        if candidates:
            min_conflicts = min(item[0] for item in candidates)
            safest = [(x, y) for conflicts, x, y in candidates if conflicts == min_conflicts]
            self.zone_x, self.zone_target_y = self.rng.choice(safest)
        else:
            self.zone_x = self.rng.randrange(0, GRID_WIDTH - self.ZONE_WIDTH + 1)
            self.zone_target_y = self.rng.randrange(min_y, max_y + 1)

        self.zone_y = -self.ZONE_HEIGHT

    def update(self, now_ms, occupied=()):
        """Memperbarui fase serangan berdasarkan waktu (milidetik)."""
        if not self.active:
            return

        if self.phase == "trail_warning":
            if now_ms - self.phase_started_at >= self.TRAIL_WARNING_MS:
                self.phase = "trail_active"
                self.phase_started_at = now_ms
                self.last_step_at = now_ms

        elif self.phase == "trail_active":
            while now_ms - self.last_step_at >= self.TRAIL_STEP_MS:
                self.last_step_at += self.TRAIL_STEP_MS
                if self.trail_index < len(self.trail_path) - 1:
                    passed = self.cat_position
                    if passed not in self.danger_trail:
                        self.danger_trail.append(passed)
                    self.trail_index += 1
                    self.cat_position = self.trail_path[self.trail_index]
                else:
                    if self.cat_position not in self.danger_trail:
                        self.danger_trail.append(self.cat_position)
                    self.phase = "trail_clear"
                    self.phase_started_at = now_ms
                    break

        elif self.phase == "trail_clear":
            if now_ms - self.phase_started_at >= self.TRAIL_CLEAR_MS:
                self._begin_zone_warning(now_ms, occupied=occupied)

        elif self.phase == "zone_warning":
            if now_ms - self.phase_started_at >= self.ZONE_WARNING_MS:
                self.phase = "zone_falling"
                self.phase_started_at = now_ms
                self.last_step_at = now_ms
                self.zone_y = -self.ZONE_HEIGHT

        elif self.phase == "zone_falling":
            while now_ms - self.last_step_at >= self.ZONE_DROP_STEP_MS:
                self.last_step_at += self.ZONE_DROP_STEP_MS
                self.zone_y += 1
                if self.zone_y >= self.zone_target_y:
                    self.zone_y = self.zone_target_y
                    self.phase = "zone_active"
                    self.phase_started_at = now_ms
                    break

        elif self.phase == "zone_active":
            if now_ms - self.phase_started_at >= self.ZONE_HOLD_MS:
                self.completed_cycles += 1
                self._begin_trail(now_ms, occupied)

    def warning_trail_cells(self):
        """Jalur yang akan dilalui kucing sebelum serangan aktif."""
        return list(self.trail_path) if self.phase == "trail_warning" else []

    def warning_zone(self):
        """Koordinat area yang akan terkena Danger Zone."""
        if self.phase == "zone_warning":
            return self.zone_x, self.zone_target_y, self.ZONE_WIDTH, self.ZONE_HEIGHT
        return None

    def current_zone_cells(self):
        """Sel-sel Danger Zone yang sedang turun atau sedang aktif."""
        if self.phase not in ("zone_falling", "zone_active"):
            return []

        cells = []
        for x in range(self.zone_x, self.zone_x + self.ZONE_WIDTH):
            for y in range(self.zone_y, self.zone_y + self.ZONE_HEIGHT):
                if 0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT:
                    cells.append(Vektor2(x, y))
        return cells

    def danger_cells(self):
        return list(self.danger_trail) + self.current_zone_cells()

    def is_dangerous(self, position):
        if not self.active or position is None:
            return False
        return position in self.danger_cells()

    def blocked_positions(self):
        """Posisi yang dihindari saat menempatkan buah atau item."""
        result = self.danger_cells()
        if self.active and self.cat_position is not None:
            result.append(self.cat_position)
        if self.phase == "trail_warning":
            result.extend(self.trail_path)
        elif self.phase == "trail_active":
            result.extend(self.trail_path[self.trail_index:])
        zone = self.warning_zone()
        if zone:
            x, y, width, height = zone
            result.extend(
                Vektor2(cx, cy)
                for cx in range(x, x + width)
                for cy in range(y, y + height)
            )
        elif self.phase in ("zone_falling", "zone_active"):
            # Kosongkan area pendaratan agar buah tidak muncul tepat di bawah balok.
            result.extend(
                Vektor2(cx, cy)
                for cx in range(self.zone_x, self.zone_x + self.ZONE_WIDTH)
                for cy in range(self.zone_target_y, self.zone_target_y + self.ZONE_HEIGHT)
            )
        return result

    def restart_after_hit(self, now_ms, occupied=()):
        """Mulai pola serangan baru setelah ular terkena serangan Boss."""
        if self.active:
            self._begin_trail(now_ms, occupied)

    def shift_time(self, delta_ms):
        """Membekukan seluruh timer Boss ketika permainan di-pause."""
        delta_ms = max(0, delta_ms)
        self.phase_started_at += delta_ms
        self.last_step_at += delta_ms
