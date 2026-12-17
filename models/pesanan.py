"""Model Pesanan dan DetailPesanan untuk representasi objek transaksi."""


class DetailPesanan:
    """Merepresentasikan satu baris item pada pesanan pelanggan."""

    def __init__(
        self,
        menu_id,
        nama_menu,
        harga,
        jumlah,
        pilihan_es="Dengan es",
        pilihan_gula="Dengan gula",
        detail_id=None,
    ):
        self.id = detail_id
        self.menu_id = int(menu_id)
        self.nama_menu = nama_menu
        self.harga = float(harga)
        self.jumlah = int(jumlah)
        self.pilihan_es = pilihan_es or "Dengan es"
        self.pilihan_gula = pilihan_gula or "Dengan gula"

    def subtotal(self):
        """Menghitung subtotal baris item berdasarkan harga snapshot dan jumlah."""
        return self.harga * self.jumlah


class Pesanan:
    """Merepresentasikan header transaksi pesanan beserta daftar detail itemnya."""

    STATUS_VALID = ("Menunggu", "Diproses", "Selesai", "Dibatalkan")

    def __init__(
        self,
        nama_pelanggan,
        nomor_meja,
        metode_pembayaran,
        status_pembayaran="Belum diproses",
        status_pesanan="Menunggu",
        pesanan_id=None,
        dibuat_pada=None,
        details=None,
    ):
        self.id = pesanan_id
        self.nama_pelanggan = (nama_pelanggan or "").strip()
        self.nomor_meja = (nomor_meja or "").strip()
        self.metode_pembayaran = metode_pembayaran
        self.status_pembayaran = status_pembayaran
        self.status_pesanan = status_pesanan
        self.dibuat_pada = dibuat_pada
        self.__details = list(details or [])

    def tambah_detail(self, detail):
        """Menambahkan objek DetailPesanan ke dalam daftar item pesanan."""
        if not isinstance(detail, DetailPesanan):
            raise TypeError("Detail harus berupa objek DetailPesanan.")
        self.__details.append(detail)

    def get_details(self):
        """Mengembalikan salinan daftar detail item agar list internal terlindungi."""
        return list(self.__details)

    def hitung_total(self):
        """Menjumlahkan subtotal seluruh detail item pesanan."""
        return sum(item.subtotal() for item in self.__details)
