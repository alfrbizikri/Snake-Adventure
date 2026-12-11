"""Sistem audio terpisah. Aman dipakai walau mixer atau file audio tidak ada.

File dicari otomatis di:
  assets/audio/music/<nama>.(ogg|wav|mp3)
  assets/audio/sfx/<nama>.(ogg|wav|mp3)
Volume mengikuti Settings.
"""

import os

import pygame

from core.config import ASSETS_DIR

MUSIC_EXT = (".ogg", ".wav", ".mp3")
SFX_EXT = (".ogg", ".wav", ".mp3")


class AudioManager:
    def __init__(self, settings):
        self.settings = settings
        self.enabled = False
        self.sfx = {}
        self.music_paths = {}
        self.current_music = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            self.enabled = True
        except pygame.error:
            self.enabled = False
        self._discover()

    def _discover(self):
        music_dir = os.path.join(ASSETS_DIR, "audio", "music")
        sfx_dir = os.path.join(ASSETS_DIR, "audio", "sfx")
        self.music_paths = {}
        self.sfx = {}
        if os.path.isdir(music_dir):
            for name in sorted(os.listdir(music_dir)):
                stem, ext = os.path.splitext(name)
                if ext.lower() in MUSIC_EXT:
                    self.music_paths[stem] = os.path.join(music_dir, name)
        if self.enabled and os.path.isdir(sfx_dir):
            for name in sorted(os.listdir(sfx_dir)):
                stem, ext = os.path.splitext(name)
                if ext.lower() in SFX_EXT:
                    try:
                        self.sfx[stem] = pygame.mixer.Sound(os.path.join(sfx_dir, name))
                    except pygame.error:
                        pass

    def _music_volume(self):
        return self.settings.music_volume if self.settings.sound_on else 0.0

    def _sfx_volume(self):
        return self.settings.sfx_volume if self.settings.sound_on else 0.0

    def apply_volumes(self):
        if not self.enabled:
            return
        pygame.mixer.music.set_volume(self._music_volume())

    def play_music(self, name, loop=True):
        if not self.enabled or name == self.current_music:
            return
        path = self.music_paths.get(name)
        if path is None:
            self.stop_music()
            return
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(self._music_volume())
            pygame.mixer.music.play(-1 if loop else 0)
            self.current_music = name
        except pygame.error:
            self.current_music = None

    def stop_music(self):
        if self.enabled:
            pygame.mixer.music.stop()
        self.current_music = None

    def play_sfx(self, name):
        sound = self.sfx.get(name)
        if sound is None or not self.enabled:
            return
        sound.set_volume(self._sfx_volume())
        sound.play()
