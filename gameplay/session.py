"""Logika sesi permainan (tanpa menggambar).

Dipindahkan dari snake_pygame.py lama. Aturan permainan tidak diubah:
5 buah per level, 25 buah untuk menang, Guard hanya di Level 1-4, boss di Level 5.

Perubahan teknis: waktu memakai *jam gameplay* (now_ms) yang hanya maju saat
update() dipanggil. Selama pause atau transisi, Guard, Boss, dan notifikasi
otomatis berhenti tanpa perlu menggeser timer secara manual.
"""

from collections import deque

from final_boss import FinalBoss
from logika_ular import (
    Fruit,
    GRID_HEIGHT,
    GRID_WIDTH,
    GUARD_DURATION_MS,
    GuardItem,
    Obstacles,
    Snake,
    get_level,
    get_move_interval,
    load_high_score,
    save_high_score,
)
from vektor import Vektor2

INITIAL_WALLS = 3
GUARD_RESPAWN_FRUITS = 3
BOSS_HIT_COOLDOWN_MS = 1_500
BOSS_RESPAWN_X = 5
BOSS_RESPAWN_Y = 10
WIN_SCORE = 25


class GameSession:
    def __init__(self, high_score_path):
        self.high_score_path = high_score_path
        self.snake = Snake()
        self.fruit = Fruit()
        self.obstacles = Obstacles()
        self.guard_item = GuardItem()
        self.boss = FinalBoss()
        self.direction_queue = deque(maxlen=2)
        self.high_score = load_high_score(high_score_path)
        self.reset()

    # ------------------------------------------------------------------
    def reset(self):
        self.snake.reset()
        self.obstacles.clear()
        self.guard_item.clear()
        self.boss.reset()
        self.direction_queue.clear()
        self.prev_body = list(self.snake.body)

        self.now_ms = 0.0
        self.move_elapsed_ms = 0.0
        self.boss_hit_cooldown_until = 0
        self.score = 0
        self.new_record = False
        self.level = 1
        self.fruits_since_guard = 0
        self.notice_text = ""
        self.notice_color = (255, 214, 10)
        self.notice_until = 0

        self.started = False
        self.game_over = False
        self.game_won = False
        self.game_over_reason = ""
        self.events = []          # (nama, data) untuk efek visual/audio

        # Statistik untuk layar Game Over / Victory
        self.stats = dict(fruits=0, lives_lost=0, boss_hits=0, max_length=len(self.snake.body))

        safe_zone = self._safe_zone_around(self.snake.head, radius=3)
        self.obstacles.generate_walls(INITIAL_WALLS, occupied=self.snake.body, safe_zone=safe_zone)
        self.fruit.randomize(self._all_occupied(include_fruit=False, include_guard=False))
        self.guard_item.randomize(self._all_occupied(include_fruit=True, include_guard=False))
        self.move_interval_ms = get_move_interval(self.level)

    # ------------------------------------------------------------------
    @staticmethod
    def _safe_zone_around(pos, radius=3):
        zone = []
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                zone.append((pos + Vektor2(dx, dy)).wrap(GRID_WIDTH, GRID_HEIGHT))
        return zone

    def _all_occupied(self, include_fruit=True, include_guard=True):
        occupied = list(self.snake.body) + list(self.obstacles.positions)
        if include_fruit and self.fruit.position is not None:
            occupied.append(self.fruit.position)
        if include_guard and self.guard_item.position is not None:
            occupied.append(self.guard_item.position)
        if self.boss.active:
            occupied.extend(self.boss.blocked_positions())
        return occupied

    def _boss_occupied(self):
        return list(self.snake.body) + ([self.fruit.position] if self.fruit.position is not None else [])

    def _emit(self, name, data=None):
        self.events.append((name, data))

    def set_notice(self, text, color, duration_ms=1400):
        self.notice_text = text
        self.notice_color = color
        self.notice_until = self.now_ms + duration_ms

    @property
    def now_int(self):
        return int(self.now_ms)

    @property
    def alpha(self):
        """Faktor interpolasi 0..1 untuk gerak ular yang halus."""
        if not self.started or self.game_over or self.game_won:
            return 0.0
        return min(1.0, max(0.0, self.move_elapsed_ms / self.move_interval_ms))

    @property
    def guard_active(self):
        return self.snake.is_guard_active(self.now_int)

    # ------------------------------------------------------------------
    def start(self):
        self.started = True

    # [PROSES: Pergerakan Arah Menggunakan Kontroler] Menyimpan input arah agar tidak langsung berbalik
    def queue_direction(self, new_dir):
        last = self.direction_queue[-1] if self.direction_queue else self.snake.direction
        opposite = Vektor2(-last.x, -last.y)
        if new_dir != last and new_dir != opposite:
            self.direction_queue.append(new_dir)

    def update(self, dt_ms):
        """Memajukan jam gameplay dan menjalankan langkah ular sesuai interval."""
        if not self.started or self.game_over or self.game_won:
            return
        self.now_ms += dt_ms
        if self.level == 5 and self.boss.active:
            self.boss.update(self.now_int, occupied=self._boss_occupied())
        self.move_elapsed_ms += dt_ms
        while self.move_elapsed_ms >= self.move_interval_ms:
            self.move_elapsed_ms -= self.move_interval_ms
            self.prev_body = list(self.snake.body)
            self.step()
            if self.game_over or self.game_won:
                self.prev_body = list(self.snake.body)
                self.move_elapsed_ms = 0.0
                break

    # ------------------------------------------------------------------
    def _respawn_after_hit(self, x=5, y=10):
        self.snake.reset_position(x, y)
        self.direction_queue.clear()
        self.prev_body = list(self.snake.body)
        self.move_elapsed_ms = 0.0

    def step(self):
        snake, fruit, obstacles, boss = self.snake, self.fruit, self.obstacles, self.boss
        now_ms = self.now_int

        # [PROSES: Pergerakan Arah Menggunakan Kontroler] Ambil arah berikutnya dari antrean kontroler
        if self.direction_queue:
            snake.change_direction(self.direction_queue.popleft())

        # [PROSES: Penjumlahan Vektor] Hitung posisi kepala berikutnya: snake.head + snake.direction
        next_head = (snake.head + snake.direction).wrap(GRID_WIDTH, GRID_HEIGHT)

        # [PROSES: Memakan Buah] Cek apakah posisi kepala berikutnya tepat di posisi buah
        ate_fruit = next_head == fruit.position
        if ate_fruit:
            snake.grow()
        snake.move()
        self.stats["max_length"] = max(self.stats["max_length"], len(snake.body) + snake.growth_pending)

        # Menabrak tubuh sendiri selalu langsung Game Over, termasuk saat Boss.
        if snake.collides_with_self():
            self.game_over = True
            self.game_over_reason = "Self-collision!"
            self._emit("game_over", self.game_over_reason)
            return

        # [PROSES: Menabrak Obstacle] Rintangan statis hanya pada Level 1-4.
        if self.level < 5 and obstacles.collides_with(snake.head):
            if snake.is_guard_active(now_ms):
                self.set_notice("GUARD PROTECTED!", (56, 189, 248), 900)
                self._emit("guard_protected", snake.head)
            else:
                remaining = snake.lose_life()
                self.stats["lives_lost"] += 1
                if remaining > 0:
                    self._emit("life_lost", ("wall", snake.head))
                    self._respawn_after_hit()
                    obstacles.positions = [p for p in obstacles.positions if p not in snake.body]
                    self.set_notice(f"HIT WALL! {remaining} LIVES LEFT", (255, 70, 90))
                else:
                    self.game_over = True
                    self.game_over_reason = "Out of lives!"
                    self._emit("game_over", self.game_over_reason)
                return

        # Serangan Boss Level 5 mengurangi nyawa (Guard tidak berlaku di sini).
        if self.level == 5 and boss.is_dangerous(snake.head) and now_ms >= self.boss_hit_cooldown_until:
            remaining = snake.lose_life()
            self.stats["lives_lost"] += 1
            self.stats["boss_hits"] += 1
            if remaining <= 0:
                self.game_over = True
                self.game_over_reason = "Defeated by Cat Boss!"
                self._emit("game_over", self.game_over_reason)
                return
            self._emit("life_lost", ("boss", snake.head))
            self._respawn_after_hit(BOSS_RESPAWN_X, BOSS_RESPAWN_Y)
            self.boss_hit_cooldown_until = now_ms + BOSS_HIT_COOLDOWN_MS
            boss.restart_after_hit(now_ms, occupied=self._boss_occupied())
            self.set_notice(f"BOSS HIT! {remaining} LIVES LEFT", (255, 70, 90))
            return

        if self.guard_item.is_collected_by(snake) and self.level < 5:
            snake.activate_guard(GUARD_DURATION_MS, now_ms=now_ms)
            self.guard_item.clear()
            self.fruits_since_guard = 0
            self.set_notice("GUARD ACTIVE (10s)!", (56, 189, 248))
            self._emit("guard_on", None)

        # [PROSES: Memakan Buah] Eksekusi efek setelah buah dimakan (skor, level, respawn buah)
        if ate_fruit:
            self._on_fruit_eaten(now_ms)

    def _on_fruit_eaten(self, now_ms):
        snake, fruit = self.snake, self.fruit
        eaten_at = fruit.position
        self.score += 1
        self.stats["fruits"] += 1
        self._emit("fruit", (eaten_at, fruit.food_type))
        if self.score > self.high_score:
            self.high_score = self.score
            self.new_record = True
            save_high_score(self.high_score, self.high_score_path)

        # Total 25 buah berarti lima level (5 buah per level) selesai.
        if self.score >= WIN_SCORE:
            self.game_won = True
            self.boss.stop()
            self.set_notice("FINAL BOSS DEFEATED!", (57, 255, 140))
            self._emit("victory", None)
            return

        new_level = get_level(self.score)
        if new_level > self.level:
            self._on_level_up(new_level, now_ms)

        if self.level < 5:
            if not snake.is_guard_active(now_ms) and self.guard_item.position is None:
                self.fruits_since_guard += 1
                if self.fruits_since_guard >= GUARD_RESPAWN_FRUITS:
                    self.guard_item.randomize(self._all_occupied(include_fruit=True, include_guard=False))
                    self.fruits_since_guard = 0

        try:
            fruit.randomize(self._all_occupied(include_fruit=False, include_guard=True))
        except RuntimeError:
            self.game_won = True     # papan penuh = kemenangan cadangan
            self._emit("victory", None)

    def _on_level_up(self, new_level, now_ms):
        snake = self.snake
        self.level = new_level
        self.move_interval_ms = get_move_interval(self.level)
        self._emit("level_up", new_level)
        if self.level == 5:
            # Arena Final Boss: tanpa dinding statis dan item Guard.
            self.obstacles.clear()
            self.guard_item.clear()
            snake.clear_guard()
            self.boss_hit_cooldown_until = 0
            self.boss.start(now_ms, occupied=self._boss_occupied())
            self.set_notice("FINAL BOSS: CAT ATTACKS!", (250, 204, 21), 2400)
            self._emit("boss_start", None)
        else:
            self.obstacles.clear()
            safe_zone = (
                self._safe_zone_around(snake.head, radius=3)
                + self._safe_zone_around(Vektor2(5, 10), radius=3)
            )
            self.obstacles.generate_walls(
                min(INITIAL_WALLS + self.level - 1, 7),
                occupied=self._all_occupied(),
                safe_zone=safe_zone,
            )
            self.set_notice(f"LEVEL {self.level} - NEW WALLS!", (255, 214, 10))
