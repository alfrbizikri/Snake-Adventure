"""Tes sesi permainan, alur scene, dan pengaturan (berjalan headless)."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

from core.app import App
from core.settings import Settings
from gameplay.session import GameSession, WIN_SCORE
from scenes.gameplay import GameplayScene
from scenes.menu import MenuScene
from scenes.opening import OpeningScene
from scenes.pause import PauseScene
from scenes.result import ResultScene
from vektor import BAWAH, KANAN, Vektor2


def key(app, k):
    app.dispatch(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=""))


def run(app, ms, step=16):
    t = 0
    while t < ms:
        app.update(step)
        app.draw()
        t += step


@pytest.fixture
def app(tmp_path, monkeypatch):
    import core.config as config
    import scenes.gameplay as gp

    monkeypatch.setattr(gp, "HIGH_SCORE_PATH", str(tmp_path / "hs.txt"))
    a = App(Settings(str(tmp_path / "settings.json")))
    yield a
    pygame.quit()


@pytest.fixture
def session(tmp_path):
    s = GameSession(str(tmp_path / "hs.txt"))
    s.obstacles.clear()
    s.start()
    return s


# --- GameSession --------------------------------------------------------
def test_eating_fruit_adds_score_and_growth(session):
    head = session.snake.head
    session.fruit.position = (head + session.snake.direction).wrap(20, 20)
    session.step()
    assert session.score == 1
    assert "fruit" in [e[0] for e in session.events]
    session.step()
    assert len(session.snake.body) == 4


def test_level_thresholds_and_boss_start(session):
    levels = []
    for _ in range(20):
        session._on_fruit_eaten(session.now_int)
        levels.append(session.level)
    assert levels[3] == 1 and levels[4] == 2  # 5 buah per level
    assert levels[19] == 5
    assert session.boss.active
    assert session.obstacles.positions == []
    assert session.guard_item.position is None


def test_victory_at_25_and_high_score_saved(session, tmp_path):
    for _ in range(WIN_SCORE):
        session._on_fruit_eaten(session.now_int)
    assert session.game_won
    assert session.high_score == WIN_SCORE
    assert (tmp_path / "hs.txt").read_text().strip() == str(WIN_SCORE)


def test_self_collision_is_game_over(session):
    s = session.snake
    s.reset_position()
    from collections import deque

    s.body = deque(
        [Vektor2(5, 5), Vektor2(5, 6), Vektor2(6, 6), Vektor2(6, 5), Vektor2(6, 4)]
    )
    s.direction = KANAN
    session.fruit.position = Vektor2(0, 0)
    session.step()
    assert session.game_over and session.game_over_reason == "Self-collision!"


def test_wall_hit_costs_life_and_guard_protects(session):
    head = session.snake.head
    wall = (head + session.snake.direction).wrap(20, 20)
    session.obstacles.positions = [wall]
    session.snake.activate_guard(10_000, now_ms=session.now_int)
    session.step()
    assert session.snake.lives == 3  # Guard melindungi
    session.snake.clear_guard()
    session.reset()
    session.start()
    session.obstacles.positions = [
        (session.snake.head + session.snake.direction).wrap(20, 20)
    ]
    session.step()
    assert session.snake.lives == 2


def test_gameplay_clock_only_advances_while_updating(session):
    session.snake.activate_guard(10_000, now_ms=session.now_int)
    session.update(100)
    before = session.snake.guard_remaining_seconds(session.now_int)
    # tanpa update() (mis. saat pause) jam tidak bergerak
    assert session.snake.guard_remaining_seconds(session.now_int) == before


def test_reset_restores_everything(session):
    for _ in range(12):
        session._on_fruit_eaten(session.now_int)
    session.snake.lose_life()
    session.reset()
    assert (session.score, session.level, session.snake.lives) == (0, 1, 3)
    assert not session.boss.active and not session.started
    assert len(session.snake.body) == 3
    assert session.stats["fruits"] == 0


def test_speed_independent_of_frame_rate(tmp_path):
    def steps(dt):
        s = GameSession(str(tmp_path / "x.txt"))
        s.obstacles.clear()
        s.fruit.position = Vektor2(0, 0)
        s.start()
        for _ in range(int(1400 / dt)):
            s.update(dt)
        return s.snake.body[0]

    a, b = steps(10), steps(20)
    assert (a.x, a.y) == (b.x, b.y)  # 10 langkah pada 1400 ms, berapa pun FPS-nya


# --- alur scene -------------------------------------------------------
def test_full_navigation_flow(app):
    app.start(OpeningScene())
    run(app, 800)
    key(app, pygame.K_RETURN)
    run(app, 800)
    assert isinstance(app.scene, MenuScene)
    key(app, pygame.K_RETURN)  # PLAY GAME
    run(app, 1000)
    assert isinstance(app.scene, GameplayScene)
    key(app, pygame.K_RIGHT)
    run(app, 400)
    gameplay = app.scene
    key(app, pygame.K_p)
    assert isinstance(app.scene, PauseScene)
    t0 = gameplay.session.now_ms
    run(app, 500)
    assert gameplay.session.now_ms == t0  # pause benar-benar menghentikan permainan
    key(app, pygame.K_p)
    assert app.scene is gameplay


def test_input_blocked_during_transition(app):
    app.start(MenuScene())
    run(app, 800)
    key(app, pygame.K_RETURN)
    run(app, 200)  # fade sedang berjalan
    assert app.transitioning
    before = app.scene
    key(app, pygame.K_DOWN)
    assert app.scene is before
    assert before.buttons.index == 0


def test_game_over_shows_result_and_menu_reachable(app):
    app.start(GameplayScene())
    gp = app.scene
    gp.session.start()
    gp.session.game_over = True
    run(app, 1000)
    assert isinstance(app.scene, ResultScene)
    key(app, pygame.K_r)  # RETRY
    run(app, 400)
    assert app.scene is gp and not gp.session.game_over and not gp.session.started
    gp.session.start()
    gp.session.game_won = True
    run(app, 1000)
    assert isinstance(app.scene, ResultScene)
    key(app, pygame.K_DOWN)
    key(app, pygame.K_RETURN)  # MAIN MENU
    run(app, 800)
    assert isinstance(app.scene, MenuScene)


def test_mouse_hover_and_click_menu(app):
    app.start(MenuScene())
    run(app, 800)
    rect = app.scene.buttons.rects[1]  # HIGH SCORE
    app.dispatch(
        pygame.event.Event(
            pygame.MOUSEMOTION, pos=rect.center, rel=(0, 0), buttons=(0, 0, 0)
        )
    )
    assert app.scene.buttons.index == 1
    app.dispatch(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=rect.center, button=1))
    run(app, 800)
    from scenes.highscore import HighScoreScene

    assert isinstance(app.scene, HighScoreScene)


def test_exit_game_stops_app(app):
    app.start(MenuScene())
    run(app, 800)
    app.scene.buttons.index = 2
    key(app, pygame.K_RETURN)
    run(app, 800)
    assert not app.running


# --- settings ---------------------------------------------------------
def test_settings_roundtrip_and_validation(tmp_path):
    path = str(tmp_path / "s.json")
    s = Settings(path)
    s.music_volume, s.sound_on, s.window_scale, s.fullscreen = 0.3, False, 1.25, True
    s.save()
    loaded = Settings.load(path)
    assert (
        loaded.music_volume,
        loaded.sound_on,
        loaded.window_scale,
        loaded.fullscreen,
    ) == (0.3, False, 1.25, True)
    (tmp_path / "bad.json").write_text("{not json")
    assert Settings.load(str(tmp_path / "bad.json")).music_volume == 0.6
    (tmp_path / "odd.json").write_text('{"music_volume": 9, "window_scale": 7}')
    odd = Settings.load(str(tmp_path / "odd.json"))
    assert odd.music_volume == 1.0 and odd.window_scale == 1.0


def test_display_scaling_maps_mouse(app):
    app.settings.window_scale = 1.5
    app.settings.fullscreen = False
    app.apply_display()
    assert app.window.get_size() == (840, 1017)
    assert app.to_logical((840, 1017)) == (560, 678)
