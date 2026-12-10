import random

from final_boss import FinalBoss
from vektor import Vektor2


def test_boss_starts_with_trail_warning():
    boss = FinalBoss(rng=random.Random(7))
    boss.start(1000, occupied=[])
    assert boss.active is True
    assert boss.phase == "trail_warning"
    assert len(boss.warning_trail_cells()) == boss.TRAIL_LENGTH


def test_trail_becomes_dangerous_after_cat_moves():
    boss = FinalBoss(rng=random.Random(7))
    boss.start(1000, occupied=[])
    first = boss.cat_position
    boss.update(1000 + boss.TRAIL_WARNING_MS)
    assert boss.phase == "trail_active"
    boss.update(1000 + boss.TRAIL_WARNING_MS + boss.TRAIL_STEP_MS)
    assert first in boss.danger_trail
    assert boss.is_dangerous(first)


def test_trail_finishes_and_zone_warning_starts():
    boss = FinalBoss(rng=random.Random(7))
    boss.start(0, occupied=[])
    t = boss.TRAIL_WARNING_MS
    boss.update(t)
    for _ in range(boss.TRAIL_LENGTH):
        t += boss.TRAIL_STEP_MS
        boss.update(t)
    assert boss.phase == "trail_clear"
    t += boss.TRAIL_CLEAR_MS
    boss.update(t)
    assert boss.phase == "zone_warning"
    assert boss.warning_zone() is not None


def test_zone_falls_and_becomes_dangerous():
    boss = FinalBoss(rng=random.Random(11))
    boss.start(0, occupied=[])
    t = boss.TRAIL_WARNING_MS
    boss.update(t)
    for _ in range(boss.TRAIL_LENGTH):
        t += boss.TRAIL_STEP_MS
        boss.update(t)
    t += boss.TRAIL_CLEAR_MS
    boss.update(t)
    t += boss.ZONE_WARNING_MS
    boss.update(t)
    assert boss.phase == "zone_falling"

    # Percepat simulasi sampai zona mencapai target.
    for _ in range(boss.zone_target_y + boss.ZONE_HEIGHT + 2):
        t += boss.ZONE_DROP_STEP_MS
        boss.update(t)
        if boss.phase == "zone_active":
            break

    assert boss.phase == "zone_active"
    cells = boss.current_zone_cells()
    assert len(cells) == boss.ZONE_WIDTH * boss.ZONE_HEIGHT
    assert boss.is_dangerous(cells[0])


def test_pause_shifts_boss_timers():
    boss = FinalBoss(rng=random.Random(3))
    boss.start(500, occupied=[])
    old_phase_start = boss.phase_started_at
    old_last_step = boss.last_step_at
    boss.shift_time(2000)
    assert boss.phase_started_at == old_phase_start + 2000
    assert boss.last_step_at == old_last_step + 2000


def test_restart_after_hit_clears_previous_trail():
    boss = FinalBoss(rng=random.Random(5))
    boss.start(0, occupied=[])
    boss.danger_trail.append(Vektor2(2, 2))
    boss.restart_after_hit(100, occupied=[])
    assert boss.phase == "trail_warning"
    assert boss.danger_trail == []


def test_level_progress_is_capped_at_five():
    from logika_ular import get_level

    assert get_level(0) == 1
    assert get_level(5) == 2
    assert get_level(20) == 5
    assert get_level(25) == 5


def test_respawn_preserves_long_snake_length_and_shape():
    from collections import deque
    from logika_ular import Snake

    snake = Snake()
    # Buat contoh badan panjang yang tidak bertumpuk pada grid.
    snake.body = deque(Vektor2(i % 20, i // 20) for i in range(28))
    original_length = len(snake.body)
    original_direction = snake.direction

    snake.reset_position(5, 10)

    positions = {(part.x, part.y) for part in snake.body}
    assert len(snake.body) == original_length
    assert len(positions) == original_length
    assert snake.head == Vektor2(5, 10)
    assert snake.direction == original_direction


def test_life_counter_starts_at_three_and_decreases():
    from logika_ular import INITIAL_LIVES, Snake

    snake = Snake()
    assert snake.lives == INITIAL_LIVES == 3
    assert snake.lose_life() == 2
    assert snake.lose_life() == 1
    assert snake.lose_life() == 0
