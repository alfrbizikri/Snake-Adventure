import pytest

from logika_ular import (
    FOOD_TYPES,
    Fruit,
    GRID_HEIGHT,
    GRID_WIDTH,
    GUARD_DURATION_MS,
    GuardItem,
    INITIAL_LIVES,
    Obstacles,
    Snake,
    get_level,
    get_move_interval,
    load_high_score,
    save_high_score,
)
from vektor import ATAS, BAWAH, KANAN, KIRI, Vektor2


def test_vektor_addition_and_wrap():
    v1 = Vektor2(GRID_WIDTH - 1, 0)
    v2 = v1 + KANAN
    assert v2 == Vektor2(GRID_WIDTH, 0)
    assert v2.wrap(GRID_WIDTH, GRID_HEIGHT) == Vektor2(0, 0)

    v3 = Vektor2(0, 0) + ATAS
    assert v3.wrap(GRID_WIDTH, GRID_HEIGHT) == Vektor2(0, GRID_HEIGHT - 1)


def test_snake_movement_uses_vector_addition_and_prevents_reverse():
    snake = Snake(start_x=5, start_y=10)
    assert snake.head == Vektor2(5, 10)
    assert len(snake.body) == 3

    # Tidak boleh langsung berbalik arah dari KANAN ke KIRI
    assert snake.change_direction(KIRI) is False
    assert snake.direction == KANAN

    # Boleh belok ke BAWAH
    assert snake.change_direction(BAWAH) is True
    snake.move()
    assert snake.head == Vektor2(5, 11)
    assert len(snake.body) == 3


def test_snake_growth_and_self_collision():
    snake = Snake(start_x=5, start_y=10)
    snake.grow()
    snake.move()
    assert len(snake.body) == 4
    assert snake.collides_with_self() is False

    # Buat ular memutar dan menabrak tubuhnya sendiri
    snake.grow()
    snake.change_direction(ATAS)
    snake.move()
    snake.change_direction(KIRI)
    snake.move()
    snake.change_direction(BAWAH)
    snake.move()
    assert snake.collides_with_self() is True


def test_fruit_randomize_avoids_occupied_cells_and_sets_food_type():
    snake = Snake(start_x=5, start_y=10)
    fruit = Fruit()
    pos = fruit.randomize(occupied=snake.body)
    assert pos not in list(snake.body)
    assert 0 <= pos.x < GRID_WIDTH
    assert 0 <= pos.y < GRID_HEIGHT
    assert fruit.food_type in FOOD_TYPES


def test_shaped_walls_avoid_safe_zone_and_change_on_regeneration():
    snake = Snake(start_x=5, start_y=10)
    safe_zone = [Vektor2(6, 10), Vektor2(7, 10), Vektor2(8, 10)]
    obstacles = Obstacles()
    created = obstacles.generate_walls(3, occupied=snake.body, safe_zone=safe_zone)

    # 3 dinding (horizontal, vertikal, L) menghasilkan minimal 9 kotak
    assert len(created) >= 9
    for obs in obstacles.positions:
        assert obs not in list(snake.body)
        assert obs not in safe_zone
        assert 0 <= obs.x < GRID_WIDTH
        assert 0 <= obs.y < GRID_HEIGHT

    first_layout = {(p.x, p.y) for p in obstacles.positions}
    obstacles.clear()
    obstacles.generate_walls(4, occupied=snake.body, safe_zone=safe_zone)
    second_layout = {(p.x, p.y) for p in obstacles.positions}
    assert len(second_layout) >= 12
    assert first_layout != second_layout


def test_obstacles_avoid_safe_zone_and_detect_collision():
    snake = Snake(start_x=5, start_y=10)
    safe_zone = [Vektor2(6, 10), Vektor2(7, 10), Vektor2(8, 10)]
    obstacles = Obstacles()
    created = obstacles.generate(10, occupied=snake.body, safe_zone=safe_zone)

    assert len(created) == 10
    for obs in obstacles.positions:
        assert obs not in list(snake.body)
        assert obs not in safe_zone

    assert obstacles.collides_with(obstacles.positions[0]) is True
    assert obstacles.collides_with(snake.head) is False


def test_guard_item_duration_10_seconds():
    snake = Snake(start_x=5, start_y=10)
    guard = GuardItem()
    guard.position = Vektor2(6, 10)

    snake.move()
    assert guard.is_collected_by(snake) is True

    snake.activate_guard(GUARD_DURATION_MS, now_ms=1000)
    guard.clear()

    assert snake.is_guard_active(now_ms=1000) is True
    assert snake.guard_remaining_seconds(now_ms=1000) == 10
    assert snake.is_guard_active(now_ms=10_999) is True
    assert snake.guard_remaining_seconds(now_ms=10_500) == 1
    assert snake.is_guard_active(now_ms=11_000) is False
    assert snake.guard_remaining_seconds(now_ms=11_000) == 0


def test_lives_and_reset_position_keeps_length():
    snake = Snake(start_x=5, start_y=10)
    assert snake.lives == INITIAL_LIVES == 3

    snake.grow()
    snake.move()
    snake.grow()
    snake.change_direction(BAWAH)
    snake.move()
    assert len(snake.body) == 5

    assert snake.lose_life() == 2
    snake.reset_position()

    assert snake.head == Vektor2(5, 10)
    # reset_position sengaja mempertahankan arah terakhir (BAWAH) agar kepala
    # tidak langsung berbalik ke tubuh.
    assert snake.direction == BAWAH
    assert len(snake.body) == 5
    assert snake.lives == 2

    assert snake.lose_life() == 1
    assert snake.lose_life() == 0
    assert snake.lose_life() == 0


def test_level_speed_and_high_score_persistence(tmp_path):
    assert get_level(0) == 1
    assert get_level(5) == 2
    assert get_move_interval(1) > get_move_interval(2)

    score_file = tmp_path / "high_score.txt"
    assert load_high_score(str(score_file)) == 0

    save_high_score(12, str(score_file))
    assert load_high_score(str(score_file)) == 12
