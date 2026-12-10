from collections import deque
import random
import time

from vektor import Vektor2, KANAN, KIRI, ATAS, BAWAH

# Ukuran papan permainan dalam satuan kotak
GRID_WIDTH = 20
GRID_HEIGHT = 20

INITIAL_LENGTH = 3
INITIAL_LIVES = 3
GUARD_DURATION_MS = 10_000


def _current_ms(now_ms=None):
    return int(time.monotonic() * 1000) if now_ms is None else now_ms


class Snake:
    """Objek ular yang menyimpan seluruh data dan perilaku ular.

    Atribut utama:
        body: kumpulan koordinat segmen ular, dengan kepala pada indeks 0.
        direction: vektor arah gerak ular.
        growth_pending: jumlah segmen yang masih harus ditambahkan.
        lives: jumlah nyawa yang tersisa.

    Method utama:
        change_direction(): mengubah arah berdasarkan input pemain.
        move(): memindahkan kepala dengan penjumlahan vektor.
        grow(): menjadwalkan penambahan satu segmen tubuh.
    """

    def __init__(self, start_x=5, start_y=10):
        self.reset(start_x, start_y)

    def _build_body(self, length, start_x=5, start_y=10):
        return deque([
            Vektor2(start_x - i, start_y).wrap(GRID_WIDTH, GRID_HEIGHT)
            for i in range(length)
        ])

    def reset(self, start_x=5, start_y=10, lives=INITIAL_LIVES):
        # Kepala berada di depan, ekor di belakang
        self.body = self._build_body(INITIAL_LENGTH, start_x, start_y)
        self.direction = KANAN
        self.growth_pending = 0
        self.lives = lives
        self._guard_end_ms = 0

    def reset_position(self, start_x=5, start_y=10):
        """Memindahkan ular ke posisi awal tanpa mengubah bentuk/panjang tubuh.

        Seluruh segmen diterjemahkan dengan vektor yang sama. Cara ini juga
        menghindari tubuh bertumpuk ketika panjang ular lebih dari lebar grid.
        """
        offset = Vektor2(start_x - self.head.x, start_y - self.head.y)
        self.body = deque((segment + offset).wrap(GRID_WIDTH, GRID_HEIGHT) for segment in self.body)
        # Pertahankan arah terakhir agar kepala tidak langsung berbalik ke tubuh.
        self.growth_pending = 0

    @property
    def head(self):
        return self.body[0]

    def activate_guard(self, duration_ms=GUARD_DURATION_MS, now_ms=None):
        """Mengaktifkan perlindungan Guard selama durasi tertentu (default 10 detik)."""
        self._guard_end_ms = _current_ms(now_ms) + duration_ms

    def clear_guard(self):
        """Menonaktifkan perlindungan Guard."""
        self._guard_end_ms = 0

    def is_guard_active(self, now_ms=None):
        """Mengecek apakah perlindungan Guard masih aktif."""
        return _current_ms(now_ms) < self._guard_end_ms

    def guard_remaining_seconds(self, now_ms=None):
        """Mengembalikan sisa waktu Guard dalam detik (dibulatkan ke atas)."""
        remaining_ms = self._guard_end_ms - _current_ms(now_ms)
        if remaining_ms <= 0:
            return 0
        return (remaining_ms + 999) // 1000

    def lose_life(self):
        """Mengurangi 1 nyawa ular dan mengembalikan sisa nyawa."""
        self.lives = max(0, self.lives - 1)
        return self.lives

    # [PROSES: Pergerakan Arah] Validasi arah baru agar tidak langsung berbalik 180 derajat
    def change_direction(self, new_direction):
        # Memastikan arah yang diberikan valid
        valid_directions = [KANAN, KIRI, ATAS, BAWAH]

        if new_direction not in valid_directions:
            return False

        # Mencegah ular langsung berbalik arah
        opposite = Vektor2(
            -self.direction.x,
            -self.direction.y
        )

        if new_direction == opposite:
            return False

        self.direction = new_direction
        return True

    def move(self):
        # [PROSES: Penjumlahan Vektor] Posisi kepala baru = posisi kepala saat ini + vektor arah
        new_head = (
            self.head + self.direction
        ).wrap(GRID_WIDTH, GRID_HEIGHT)

        # Tambahkan kepala baru
        self.body.appendleft(new_head)

        # Jika sedang tumbuh, ekor tidak dihapus
        if self.growth_pending > 0:
            self.growth_pending -= 1
        else:
            self.body.pop()

        return new_head

    def grow(self):
        # Menambah panjang ular satu bagian
        self.growth_pending += 1

    def collides_with_self(self):
        # Memeriksa apakah kepala menyentuh tubuh sendiri
        return self.head in list(self.body)[1:]


def _available_cells(occupied=()):
    """Mengembalikan daftar koordinat (x, y) yang belum ditempati."""
    occupied_positions = {(pos.x, pos.y) for pos in occupied if pos is not None}
    return [
        (x, y)
        for x in range(GRID_WIDTH)
        for y in range(GRID_HEIGHT)
        if (x, y) not in occupied_positions
    ]


FOOD_TYPES = ("apple", "banana", "berry", "watermelon", "cherry", "orange")

WALL_SHAPES = {
    "horizontal": [
        [(0, 0), (1, 0), (2, 0)],
        [(0, 0), (1, 0), (2, 0), (3, 0)],
    ],
    "vertical": [
        [(0, 0), (0, 1), (0, 2)],
        [(0, 0), (0, 1), (0, 2), (0, 3)],
    ],
    "L": [
        [(0, 0), (0, 1), (0, 2), (1, 2)],
        [(0, 0), (1, 0), (2, 0), (0, 1)],
        [(0, 0), (1, 0), (1, 1), (1, 2)],
        [(2, 0), (0, 1), (1, 1), (2, 1)],
    ],
}


class Fruit:
    """Objek buah yang memiliki posisi dan jenis makanan.

    Fruit bertanggung jawab memilih posisi kosong secara acak dan
    memeriksa apakah kepala ular berada pada koordinat buah.
    """

    def __init__(self):
        self.position = None
        self.food_type = FOOD_TYPES[0]

    def randomize(self, occupied=(), food_type=None):
        # Menghindari posisi tubuh ular dan objek lain
        available_positions = _available_cells(occupied)

        if not available_positions:
            raise RuntimeError("Tidak ada kotak kosong untuk buah.")

        x, y = random.choice(available_positions)
        self.position = Vektor2(x, y)
        self.food_type = food_type if food_type in FOOD_TYPES else random.choice(FOOD_TYPES)

        return self.position

    def is_eaten_by(self, snake):
        # Mengecek apakah kepala ular menyentuh buah
        return snake.head == self.position


class Obstacles:
    """Kumpulan rintangan statis pada arena permainan.

    Rintangan dapat dibuat dalam bentuk horizontal, vertikal, dan L.
    Class ini juga menyediakan pemeriksaan tabrakan dengan posisi ular.
    """

    def __init__(self):
        self.positions = []

    def clear(self):
        self.positions = []

    def generate(self, count, occupied=(), safe_zone=()):
        """Menghasilkan sejumlah rintangan baru di area yang aman."""
        excluded = list(occupied) + list(safe_zone)
        available_positions = _available_cells(excluded)
        if not available_positions or count <= 0:
            return []

        sample_count = min(count, len(available_positions))
        chosen = random.sample(available_positions, sample_count)
        new_obstacles = [Vektor2(x, y) for x, y in chosen]
        self.positions.extend(new_obstacles)
        return new_obstacles

    def generate_walls(self, wall_count, occupied=(), safe_zone=()):
        """Menghasilkan dinding berbentuk horizontal, vertikal, dan L di area aman."""
        if wall_count <= 0:
            return []

        blocked = {
            (pos.x, pos.y)
            for pos in list(occupied) + list(safe_zone) + self.positions
            if pos is not None
        }
        shape_categories = ["horizontal", "vertical", "L"]
        random.shuffle(shape_categories)

        created = []
        for idx in range(wall_count):
            category = shape_categories[idx % len(shape_categories)]
            variants = list(WALL_SHAPES[category])
            random.shuffle(variants)

            placed_wall = self._try_place_wall(variants, blocked)
            if placed_wall:
                self.positions.extend(placed_wall)
                created.extend(placed_wall)
                for cell in placed_wall:
                    blocked.add((cell.x, cell.y))

        return created

    def _try_place_wall(self, variants, blocked, max_attempts=80):
        for offsets in variants:
            max_dx = max(dx for dx, _ in offsets)
            max_dy = max(dy for _, dy in offsets)
            for _ in range(max_attempts):
                ax = random.randint(0, GRID_WIDTH - 1 - max_dx)
                ay = random.randint(0, GRID_HEIGHT - 1 - max_dy)
                cells = [(ax + dx, ay + dy) for dx, dy in offsets]
                if all(cell not in blocked for cell in cells):
                    return [Vektor2(x, y) for x, y in cells]
        return []

    def collides_with(self, position):
        """Mengecek apakah posisi tertentu bertabrakan dengan rintangan."""
        return position in self.positions


class GuardItem:
    """Objek item Guard yang dapat dikumpulkan oleh ular.

    Ketika dikumpulkan, GameSession mengaktifkan perlindungan pada objek
    Snake selama durasi yang sudah ditentukan.
    """

    def __init__(self):
        self.position = None

    def clear(self):
        self.position = None

    def randomize(self, occupied=()):
        """Menempatkan Item Guard di kotak kosong secara acak."""
        available_positions = _available_cells(occupied)
        if not available_positions:
            self.position = None
            return None

        x, y = random.choice(available_positions)
        self.position = Vektor2(x, y)
        return self.position

    def is_collected_by(self, snake):
        """Mengecek apakah kepala ular mengambil Item Guard."""
        return self.position is not None and snake.head == self.position


def get_level(score):
    """Menghitung level permainan berdasarkan skor, dibatasi sampai Level 5."""
    return min(5, max(1, score // 5 + 1))


def get_move_interval(level, base_interval=140, min_interval=85, step=10):
    """Menghitung jeda pergerakan (ms) sesuai level."""
    return max(min_interval, base_interval - (level - 1) * step)


def load_high_score(filepath="high_score.txt"):
    """Membaca skor tertinggi dari file secara aman."""
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            raw = file.read().strip()
            return max(0, int(raw)) if raw else 0
    except (OSError, ValueError):
        return 0


def save_high_score(score, filepath="high_score.txt"):
    """Menyimpan skor tertinggi ke file."""
    try:
        with open(filepath, "w", encoding="utf-8") as file:
            file.write(str(max(0, int(score))))
    except OSError:
        pass
