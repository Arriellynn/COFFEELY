"""Hierarki kelas Pembayaran dengan penerapan inheritance dan polymorphism."""


class Pembayaran:
    """Kelas induk untuk merepresentasikan proses pembayaran transaksi."""

    def __init__(self, total):
        self._total = 0.0
        self.set_total(total)
        self.nama_metode = "Umum"

    def get_total(self):
        """Mengembalikan nominal total pembayaran."""
        return self._total

    def set_total(self, total):
        """Menetapkan nominal total pembayaran secara valid."""
        nilai = float(total)
        if nilai < 0:
            raise ValueError("Total pembayaran tidak boleh negatif.")
        self._total = nilai

    def proses_pembayaran(self):
        """Mengembalikan status awal pembayaran sesuai jenis metode (untuk di-override)."""
        return "Belum diproses"

    def keterangan_pembayaran(self):
        """Mengembalikan penjelasan singkat alur metode pembayaran."""
        return "Metode pembayaran standar."


class PembayaranTunai(Pembayaran):
    """Turunan Pembayaran untuk transaksi pembayaran tunai di meja atau kasir."""

    def __init__(self, total):
        super().__init__(total)
        self.nama_metode = "Tunai"

    def proses_pembayaran(self):
        """Polymorphism: pembayaran tunai berstatus menunggu pembayaran dari pelanggan."""
        return "Menunggu pembayaran tunai"

    def keterangan_pembayaran(self):
        """Keterangan khusus alur pembayaran tunai."""
        return "Silakan lakukan pembayaran tunai kepada pelayan setelah pesanan diantar ke meja."


class PembayaranQRIS(Pembayaran):
    """Turunan Pembayaran untuk simulasi pembayaran QRIS non-tunai."""

    def __init__(self, total):
        super().__init__(total)
        self.nama_metode = "QRIS"

    def proses_pembayaran(self):
        """Polymorphism: pembayaran QRIS masuk ke tahap simulasi konfirmasi."""
        return "Simulasi QRIS"

    def keterangan_pembayaran(self):
        """Keterangan eksplisit bahwa QRIS pada aplikasi adalah simulasi."""
        return "Simulasi QRIS lokal. Tidak terhubung dengan bank atau payment gateway sungguhan."


def buat_pembayaran(metode, total):
    """Factory sederhana memilih implementasi Pembayaran berdasarkan nama metode."""
    if metode == "QRIS":
        return PembayaranQRIS(total)
    if metode == "Tunai":
        return PembayaranTunai(total)
    raise ValueError(f"Metode pembayaran tidak dikenal: {metode}")
