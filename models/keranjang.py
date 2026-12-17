"""Model Keranjang untuk mengelola struktur data item belanja sementara di memori."""


class ItemKeranjang:
    """Merepresentasikan satu entri keranjang dengan opsi es dan gula."""

    def __init__(self, menu_id, nama, harga, jumlah, stok_maks, pilihan_es="Dengan es", pilihan_gula="Dengan gula"):
        self.menu_id = int(menu_id)
        self.nama = nama
        self.harga = float(harga)
        self.jumlah = int(jumlah)
        self.stok_maks = int(stok_maks)
        self.pilihan_es = pilihan_es or "Dengan es"
        self.pilihan_gula = pilihan_gula or "Dengan gula"

    @property
    def key(self):
        """Kunci unik item berdasarkan kombinasi menu, es, dan gula."""
        return f"{self.menu_id}|{self.pilihan_es}|{self.pilihan_gula}"

    def subtotal(self):
        """Menghitung subtotal harga item keranjang."""
        return self.harga * self.jumlah


class Keranjang:
    """Mengelola kumpulan ItemKeranjang menggunakan struktur data dictionary terenkapsulasi."""

    def __init__(self):
        self.__items = {}

    def kosong(self):
        """Mengembalikan True apabila keranjang belum berisi item."""
        return len(self.__items) == 0

    def daftar_item(self):
        """Mengembalikan list seluruh ItemKeranjang yang tersimpan."""
        return list(self.__items.values())

    def total_kuantitas(self):
        """Mengembalikan total jumlah gelas/item di dalam keranjang."""
        return sum(item.jumlah for item in self.__items.values())

    def jumlah_untuk_menu(self, menu_id):
        """Menghitung total jumlah seluruh varian untuk satu menu_id tertentu."""
        mid = int(menu_id)
        return sum(item.jumlah for item in self.__items.values() if item.menu_id == mid)

    def total_harga(self):
        """Menghitung total nilai belanja seluruh item di keranjang."""
        return sum(item.subtotal() for item in self.__items.values())

    def tambah_item(self, menu_obj, jumlah=1, pilihan_es="Dengan es", pilihan_gula="Dengan gula"):
        """Menambahkan menu ke keranjang dengan validasi stok maksimum terkini."""
        qty = int(jumlah)
        if qty < 1:
            raise ValueError("Jumlah pesanan minimal 1.")
        stok_tersedia = menu_obj.get_stok()
        if not menu_obj.aktif or stok_tersedia < 1:
            raise ValueError(f"Menu {menu_obj.nama} sedang habis atau tidak aktif.")

        sudah_ada = self.jumlah_untuk_menu(menu_obj.id)
        if sudah_ada + qty > stok_tersedia:
            sisa = max(0, stok_tersedia - sudah_ada)
            raise ValueError(
                f"Stok {menu_obj.nama} tersisa {stok_tersedia}. "
                f"Di keranjang sudah ada {sudah_ada} (maksimal tambah {sisa} lagi)."
            )

        item_baru = ItemKeranjang(
            menu_id=menu_obj.id,
            nama=menu_obj.nama,
            harga=menu_obj.get_harga(),
            jumlah=qty,
            stok_maks=stok_tersedia,
            pilihan_es=pilihan_es,
            pilihan_gula=pilihan_gula,
        )
        key = item_baru.key
        if key in self.__items:
            self.__items[key].jumlah += qty
            self.__items[key].stok_maks = stok_tersedia
        else:
            self.__items[key] = item_baru

    def ubah_jumlah(self, key, delta):
        """Mengubah jumlah item keranjang berdasarkan kunci item dan delta (+1 / -1)."""
        if key not in self.__items:
            raise KeyError("Item tidak ditemukan di keranjang.")
        item = self.__items[key]
        jumlah_baru = item.jumlah + int(delta)
        if jumlah_baru <= 0:
            del self.__items[key]
            return False

        lainnya = self.jumlah_untuk_menu(item.menu_id) - item.jumlah
        if lainnya + jumlah_baru > item.stok_maks:
            raise ValueError(f"Jumlah total {item.nama} melebihi stok tersedia ({item.stok_maks}).")
        item.jumlah = jumlah_baru
        return True

    def hapus_item(self, key):
        """Menghapus satu entri item dari keranjang berdasarkan kuncinya."""
        return self.__items.pop(key, None)

    def bersihkan(self):
        """Mengosongkan seluruh isi keranjang setelah checkout berhasil."""
        self.__items.clear()
