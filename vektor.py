class Vektor2:
    """Representasi vektor dua dimensi (x, y)."""

    def __init__(self, x, y):
        self.x = x
        self.y = y

    # [PROSES: Penjumlahan Vektor] Menjumlahkan komponen (x, y) dua vektor posisi/arah
    def __add__(self, other):
        if not isinstance(other, Vektor2):
            return NotImplemented

        return Vektor2(
            self.x + other.x,
            self.y + other.y
        )

    # Membandingkan dua vektor
    def __eq__(self, other):
        if not isinstance(other, Vektor2):
            return NotImplemented

        return self.x == other.x and self.y == other.y

    # Membatasi posisi agar tetap dalam area permainan
    def wrap(self, lebar, tinggi):
        if lebar <= 0 or tinggi <= 0:
            raise ValueError("Ukuran area harus lebih dari 0")

        return Vektor2(
            self.x % lebar,
            self.y % tinggi
        )

    def __repr__(self):
        return f"Vektor2({self.x}, {self.y})"


# Vektor arah pergerakan
KANAN = Vektor2(1, 0)
KIRI = Vektor2(-1, 0)
ATAS = Vektor2(0, -1)
BAWAH = Vektor2(0, 1)
