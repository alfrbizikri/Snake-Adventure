"""Konfigurasi global, jalur file, dan palet warna Modern Arcade Adventure."""

import os

from logika_ular import GRID_HEIGHT, GRID_WIDTH

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
HIGH_SCORE_PATH = os.path.join(BASE_DIR, "high_score.txt")
SETTINGS_PATH = os.path.join(BASE_DIR, "settings.json")
CAT_BOSS_IMAGE_PATH = os.path.join(ASSETS_DIR, "images", "cat_boss.png")
CAT_PAW_IMAGE_PATH = os.path.join(ASSETS_DIR, "images", "cat_paw.png")

# Ukuran logis permainan. Seluruh game digambar ke surface ini lalu diskalakan
# ke jendela, sehingga grid dan collision tidak bergantung pada resolusi layar.
CELL_SIZE = 28
HEADER_HEIGHT = 118
WIDTH = GRID_WIDTH * CELL_SIZE
HEIGHT = GRID_HEIGHT * CELL_SIZE + HEADER_HEIGHT
FPS = 60

# Palet utama
NAVY_BG = (7, 9, 26)
NAVY_MID = (14, 18, 46)
NAVY_PANEL = (12, 16, 40)
PURPLE = (168, 85, 247)
PINK = (255, 45, 149)
CYAN = (0, 229, 255)
BLUE = (59, 130, 246)
WHITE = (240, 244, 255)
MUTED = (140, 150, 195)
GOLD = (255, 214, 10)
RED = (255, 70, 90)
GREEN = (57, 255, 140)

# Tema arena per level (nama, dua warna petak, garis, border, aksen)
LEVEL_THEMES = {
    1: dict(name="THE BEGINNING", tile_a=(13, 20, 46), tile_b=(17, 26, 58),
            border=CYAN, accent=CYAN),
    2: dict(name="RISING CHALLENGE", tile_a=(22, 15, 50), tile_b=(28, 19, 62),
            border=PURPLE, accent=PURPLE),
    3: dict(name="DANGER ZONE", tile_a=(38, 13, 44), tile_b=(46, 16, 54),
            border=PINK, accent=PINK),
    4: dict(name="SURVIVAL MODE", tile_a=(40, 14, 22), tile_b=(49, 17, 27),
            border=(255, 106, 61), accent=(255, 106, 61)),
    5: dict(name="FINAL BOSS", tile_a=(32, 8, 24), tile_b=(40, 10, 30),
            border=RED, accent=RED),
}
