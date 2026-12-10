"""Aplikasi utama: jendela, skala layar, tumpukan scene, dan transisi."""

import pygame

from core.audio import AudioManager
from core.config import FPS, HEIGHT, WIDTH
from core.settings import Settings
from ui import text as ui_text
from ui.background import Background

MOUSE_EVENTS = (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)


class App:
    def __init__(self, settings=None):
        pygame.init()
        ui_text.clear_caches()
        pygame.display.set_caption("Snake Adventure")
        self.settings = settings or Settings.load()
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        self.window = None
        self.view_scale = 1.0
        self.view_size = (WIDTH, HEIGHT)
        self.view_off = (0, 0)
        self.apply_display()
        self.audio = AudioManager(self.settings)
        self.background = Background(WIDTH, HEIGHT)
        self.clock = pygame.time.Clock()
        self.stack = []
        self.trans = None          # transisi fade aktif
        self.running = True

    # --- tampilan / skala ----------------------------------------
    def apply_display(self):
        """Menerapkan fullscreen/windowed dan skala jendela dari Settings."""
        if self.settings.fullscreen:
            self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            size = (int(WIDTH * self.settings.window_scale), int(HEIGHT * self.settings.window_scale))
            self.window = pygame.display.set_mode(size)
        ww, wh = self.window.get_size()
        s = min(ww / WIDTH, wh / HEIGHT)
        self.view_scale = s
        self.view_size = (max(1, int(WIDTH * s)), max(1, int(HEIGHT * s)))
        self.view_off = ((ww - self.view_size[0]) // 2, (wh - self.view_size[1]) // 2)

    def to_logical(self, pos):
        return (
            int((pos[0] - self.view_off[0]) / self.view_scale),
            int((pos[1] - self.view_off[1]) / self.view_scale),
        )

    def present(self):
        if self.view_size == (WIDTH, HEIGHT) and self.view_off == (0, 0):
            self.window.blit(self.canvas, (0, 0))
        else:
            self.window.fill((0, 0, 0))
            if abs(self.view_scale - round(self.view_scale)) < 1e-6:
                scaled = pygame.transform.scale(self.canvas, self.view_size)
            else:
                scaled = pygame.transform.smoothscale(self.canvas, self.view_size)
            self.window.blit(scaled, self.view_off)
        pygame.display.flip()

    # --- navigasi scene ------------------------------------------
    @property
    def scene(self):
        return self.stack[-1] if self.stack else None

    def _enter(self, scene):
        scene.on_enter(self)
        self.stack.append(scene)

    def _clear_stack(self):
        while self.stack:
            self.stack.pop().on_exit()

    def start(self, scene):
        """Scene pertama tanpa transisi."""
        self._clear_stack()
        self._enter(scene)

    def go(self, scene, duration_ms=280):
        """Ganti seluruh tumpukan scene dengan fade out lalu fade in."""
        def swap():
            self._clear_stack()
            self._enter(scene)
        self._begin_transition(swap, duration_ms)

    def push(self, scene):
        """Tumpuk scene overlay (mis. Pause) tanpa transisi."""
        self._enter(scene)

    def pop(self):
        if len(self.stack) > 1:
            self.stack.pop().on_exit()

    def quit(self, duration_ms=280):
        def stop():
            self.running = False
        self._begin_transition(stop, duration_ms)

    def _begin_transition(self, action, duration_ms):
        if self.trans is not None:
            return
        self.trans = dict(phase="out", t=0.0, dur=float(duration_ms), action=action)

    @property
    def transitioning(self):
        return self.trans is not None

    # --- siklus per frame ------------------------------------------
    def dispatch(self, event):
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            self.settings.fullscreen = not self.settings.fullscreen
            self.settings.save()
            self.apply_display()
            return
        if event.type in MOUSE_EVENTS:
            data = dict(event.dict)
            data["pos"] = self.to_logical(event.pos)
            event = pygame.event.Event(event.type, data)
        # Input diblokir saat transisi supaya tidak ada klik/tombol nyasar.
        if self.trans is None and self.scene is not None:
            self.scene.handle_event(event)

    def update(self, dt_ms):
        self.background.update(dt_ms)
        if self.scene is not None:
            self.scene.update(dt_ms)
        tr = self.trans
        if tr is not None:
            tr["t"] += dt_ms
            if tr["phase"] == "out" and tr["t"] >= tr["dur"]:
                tr["action"]()
                tr["phase"], tr["t"] = "in", 0.0
            elif tr["phase"] == "in" and tr["t"] >= tr["dur"]:
                self.trans = None

    def draw(self):
        first = len(self.stack) - 1
        while first > 0 and self.stack[first].transparent:
            first -= 1
        for scene in self.stack[max(first, 0):]:
            scene.draw(self.canvas)
        tr = self.trans
        if tr is not None:
            p = min(1.0, tr["t"] / tr["dur"]) if tr["dur"] > 0 else 1.0
            alpha = p if tr["phase"] == "out" else 1.0 - p
            if alpha > 0:
                veil = pygame.Surface((WIDTH, HEIGHT))
                veil.fill((4, 5, 16))
                veil.set_alpha(int(255 * alpha))
                self.canvas.blit(veil, (0, 0))
        self.present()

    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS), 100)
            for event in pygame.event.get():
                self.dispatch(event)
            self.update(dt)
            self.draw()
        self._clear_stack()
        pygame.quit()
