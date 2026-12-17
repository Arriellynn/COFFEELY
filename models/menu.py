"""Model Menu dengan penerapan encapsulation pada atribut stok dan harga."""


class Menu:
    """Merepresentasikan produk menu kedai kopi dengan enkapsulasi stok dan harga."""

    def __init__(
        self,
        nama,
        harga,
        stok,
        deskripsi="",
        gambar=None,
        menu_id=None,
        aktif=True,
        kategori="Coffee",
    ):
        self.id = menu_id
        self.nama = ""
        self.set_nama(nama)
        self.__harga = 0.0
        self.set_harga(harga)
        self.__stok = 0
        self.set_stok(stok)
        self.deskripsi = (deskripsi or "").strip()
        self.gambar = gambar
        self.aktif = bool(aktif)
        self.kategori = (kategori or "Coffee").strip() or "Coffee"

    def set_nama(self, nama):
        """Memvalidasi dan menetapkan nama menu agar tidak kosong."""
        cleaned = (nama or "").strip()
        if not cleaned:
            raise ValueError("Nama menu wajib diisi.")
        self.nama = cleaned

    def get_harga(self):
        """Mengembalikan harga menu saat ini."""
        return self.__harga

    def set_harga(self, harga):
        """Menetapkan harga menu dan memastikan nilainya lebih besar dari nol."""
        nilai = float(harga)
        if nilai <= 0:
            raise ValueError("Harga menu harus lebih besar dari 0.")
        self.__harga = nilai

    def get_stok(self):
        """Mengembalikan jumlah stok menu yang tersedia."""
        return self.__stok

    def set_stok(self, stok):
        """Menetapkan nilai stok baru secara aman (bilangan bulat >= 0)."""
        nilai = int(stok)
        if nilai < 0:
            raise ValueError("Stok menu tidak boleh negatif.")
        self.__stok = nilai

    def tambah_stok(self, jumlah):
        """Menambah stok menu ketika pesanan dibatalkan atau stok diisi ulang."""
        tambahan = int(jumlah)
        if tambahan <= 0:
            raise ValueError("Jumlah penambahan stok harus positif.")
        self.__stok += tambahan

    def kurangi_stok(self, jumlah):
        """Mengurangi stok secara aman saat transaksi checkout diproses."""
        pengurangan = int(jumlah)
        if pengurangan <= 0:
            raise ValueError("Jumlah pengurangan stok harus positif.")
        if pengurangan > self.__stok:
            raise ValueError(f"Stok {self.nama} tidak mencukupi (tersedia {self.__stok}).")
        self.__stok -= pengurangan

    def tersedia(self):
        """Menentukan apakah menu aktif dan memiliki stok minimal satu."""
        return self.aktif and self.__stok > 0

    def to_dict(self):
        """Mengubah objek Menu menjadi dictionary untuk kebutuhan UI."""
        return {
            "id": self.id,
            "nama": self.nama,
            "deskripsi": self.deskripsi,
            "harga": self.__harga,
            "stok": self.__stok,
            "gambar": self.gambar,
            "aktif": 1 if self.aktif else 0,
            "kategori": self.kategori,
        }
