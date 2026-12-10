"""Pengaturan pemain yang disimpan di settings.json."""

import json

from core.config import SETTINGS_PATH

DEFAULTS = {
    "music_volume": 0.6,
    "sfx_volume": 0.8,
    "sound_on": True,
    "fullscreen": False,
    "window_scale": 1.0,
}

SCALE_CHOICES = (0.75, 1.0, 1.25, 1.5)


class Settings:
    def __init__(self, path=SETTINGS_PATH):
        self.path = path
        self.music_volume = DEFAULTS["music_volume"]
        self.sfx_volume = DEFAULTS["sfx_volume"]
        self.sound_on = DEFAULTS["sound_on"]
        self.fullscreen = DEFAULTS["fullscreen"]
        self.window_scale = DEFAULTS["window_scale"]

    @classmethod
    def load(cls, path=SETTINGS_PATH):
        s = cls(path)
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return s
        if not isinstance(data, dict):
            return s
        for key in ("music_volume", "sfx_volume"):
            v = data.get(key)
            if isinstance(v, (int, float)):
                setattr(s, key, min(1.0, max(0.0, float(v))))
        for key in ("sound_on", "fullscreen"):
            if isinstance(data.get(key), bool):
                setattr(s, key, data[key])
        scale = data.get("window_scale")
        if isinstance(scale, (int, float)) and scale in SCALE_CHOICES:
            s.window_scale = float(scale)
        return s

    def save(self):
        data = {k: getattr(self, k) for k in DEFAULTS}
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except OSError:
            pass
