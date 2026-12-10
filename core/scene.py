"""Kelas dasar Scene. Setiap layar (opening, menu, gameplay, dll) mewarisi ini."""


class Scene:
    # transparent=True: scene di bawahnya tetap digambar (untuk overlay pause).
    transparent = False

    def __init__(self):
        self.app = None

    def on_enter(self, app):
        self.app = app

    def on_exit(self):
        pass

    def handle_event(self, event):
        pass

    def update(self, dt_ms):
        pass

    def draw(self, surf):
        pass
