# COFFEELY — Aplikasi Desktop Pemesanan Kedai Kopi

Aplikasi desktop pemesanan menu kedai kopi berbasis **Python Tkinter** dan **MySQL (XAMPP)** untuk proyek akhir mata kuliah Pemrograman Berorientasi Objek (PBO).

## Fitur Utama
- **Pelanggan:**
  - Katalog menu responsif (3/2/1 kolom sesuai lebar jendela) dengan foto produk, deskripsi, harga Rupiah, dan stok.
  - Pemilihan jumlah, opsi es (`Dengan es` / `Tanpa es`), dan opsi gula (`Dengan gula` / `Tanpa gula`).
  - Keranjang belanja interaktif (tambah/kurangi jumlah, hapus item, validasi batas stok, hitung ulang total otomatis).
  - Checkout dengan transaksi database atomik (`SELECT ... FOR UPDATE`, rollback otomatis bila gagal, pencegahan klik ganda).
  - Pilihan pembayaran **Tunai** atau **QRIS (Simulasi lokal)** serta halaman **Bukti Pesanan** (dapat disimpan ke `.txt`).
- **Admin:**
  - Login aman menggunakan salted PBKDF2-HMAC-SHA256 (`hashlib`, `secrets`, `hmac` bawaan Python).
  - Dashboard ringkasan statistik & pesanan terbaru dengan sidebar navigasi.
  - Kelola Menu (CRUD lengkap, soft delete `aktif = 0`, aktifkan kembali, unggah & ganti foto PNG/JPG/JPEG/JPE/WEBP maks. 5 MB dengan preview).
  - Pengelolaan Pesanan (lihat detail item, ubah status, tandai pembayaran tunai diterima, hapus pesanan aman tanpa detail yatim dan tanpa pengembalian stok ganda).
  - Laporan Penjualan Harian + ekspor file **CSV**.

## Persiapan di Windows + XAMPP
1. Install **Python 3.10+** (pastikan `python` dan Tkinter tersedia).
2. Install & buka **XAMPP Control Panel**, lalu jalankan layanan **MySQL** (dan Apache bila ingin membuka phpMyAdmin).
3. Buka `http://localhost/phpmyadmin` di browser:
   - Jika database `coffeely_db` belum ada, import `database/coffeely.sql`.
   - Jika database `coffeely_db` sudah ada sebelumnya, **tidak perlu menghapus atau mengulang import** — aplikasi sudah memiliki adaptor skema non-destruktif.
4. Buka folder `COFFEELY` di **VS Code**.

## Instalasi dan Menjalankan Aplikasi
Buka terminal PowerShell di folder proyek `COFFEELY`:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python generate_admin.py
python app.py
```

Atau jalankan langsung dengan klik dua kali `run_coffeely.bat` setelah virtual environment dan dependensi terpasang.

### Kredensial Admin Default
- **Username:** `admin`
- **Password:** `admin123`

Jika ingin membuat ulang atau mereset password admin:
```powershell
python generate_admin.py --reset --password password_baru
```

## Dependensi
- `mysql-connector-python==9.1.0`: koneksi ke MySQL XAMPP.
- `Pillow>=10.0.0`: pembacaan, validasi, dan resize gambar format PNG, JPG, JPEG, JPE, dan WEBP.
- `Tkinter` & `hashlib`/`secrets`/`hmac`: library standar bawaan Python (tanpa Flask maupun Werkzeug).

## Troubleshooting Singkat
- **PowerShell menolak `Activate.ps1`:** jalankan `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, lalu aktifkan ulang `venv`.
- **Gagal terhubung ke MySQL:** pastikan module **MySQL** di XAMPP dalam status *Running* pada port `3306` dan kredensial di `database.py` (`root`, password kosong) sesuai.
- **Gambar menu tidak muncul:** pastikan foto diunggah ulang lewat menu **Admin -> Kelola Menu** atau file berada di folder `static/uploads/`. Aplikasi tidak akan crash bila file gambar hilang (menampilkan placeholder).
