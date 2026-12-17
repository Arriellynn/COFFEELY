-- Skema awal COFFEELY Desktop (aman: tidak menghapus database atau data yang sudah ada)
CREATE DATABASE IF NOT EXISTS coffeely_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE coffeely_db;

CREATE TABLE IF NOT EXISTS admin(
 id INT AUTO_INCREMENT PRIMARY KEY,
 nama VARCHAR(100) NOT NULL,
 username VARCHAR(50) NOT NULL UNIQUE,
 password VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS menu(
 id INT AUTO_INCREMENT PRIMARY KEY,
 nama VARCHAR(100) NOT NULL,
 deskripsi TEXT,
 harga DECIMAL(12,2) NOT NULL,
 stok INT NOT NULL DEFAULT 0,
 gambar VARCHAR(500) NULL,
 aktif TINYINT(1) NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS pesanan(
 id INT AUTO_INCREMENT PRIMARY KEY,
 nama_pelanggan VARCHAR(100) NOT NULL,
 nomor_meja VARCHAR(30) NOT NULL,
 total DECIMAL(12,2) NOT NULL,
 metode_pembayaran VARCHAR(30) NOT NULL,
 status_pembayaran VARCHAR(50) NOT NULL,
 status_pesanan VARCHAR(40) NOT NULL DEFAULT 'Menunggu',
 dibuat_pada TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS detail_pesanan(
 id INT AUTO_INCREMENT PRIMARY KEY,
 pesanan_id INT NOT NULL,
 menu_id INT NOT NULL,
 nama_menu VARCHAR(100) NOT NULL,
 harga DECIMAL(12,2) NOT NULL,
 jumlah INT NOT NULL,
 pilihan_es VARCHAR(30) DEFAULT 'Dengan es',
 pilihan_gula VARCHAR(30) DEFAULT 'Dengan gula',
 FOREIGN KEY(pesanan_id) REFERENCES pesanan(id),
 FOREIGN KEY(menu_id) REFERENCES menu(id)
);

INSERT INTO menu(nama,deskripsi,harga,stok,gambar)
SELECT 'Americano','Espresso dengan air, ringan dan clean.',18000,25,'static/uploads/sample_americano.jpe'
WHERE NOT EXISTS (SELECT 1 FROM menu WHERE nama='Americano');

INSERT INTO menu(nama,deskripsi,harga,stok,gambar)
SELECT 'Cafe Latte','Espresso dengan susu lembut dan creamy.',24000,20,'static/uploads/sample_latte.jpe'
WHERE NOT EXISTS (SELECT 1 FROM menu WHERE nama='Cafe Latte');

INSERT INTO menu(nama,deskripsi,harga,stok,gambar)
SELECT 'Cappuccino','Espresso, susu, dan foam lembut.',23000,20,NULL
WHERE NOT EXISTS (SELECT 1 FROM menu WHERE nama='Cappuccino');

INSERT INTO menu(nama,deskripsi,harga,stok,gambar)
SELECT 'Caramel Latte','Latte lembut dengan sentuhan karamel.',27000,15,NULL
WHERE NOT EXISTS (SELECT 1 FROM menu WHERE nama='Caramel Latte');

INSERT INTO menu(nama,deskripsi,harga,stok,gambar)
SELECT 'Matcha Latte','Matcha dengan susu yang creamy.',26000,15,'static/uploads/sample_matcha_latte.jpe'
WHERE NOT EXISTS (SELECT 1 FROM menu WHERE nama='Matcha Latte');

INSERT INTO menu(nama,deskripsi,harga,stok,gambar)
SELECT 'Chocolate','Minuman cokelat creamy untuk teman santai.',22000,18,'static/uploads/sample_chocolate.jpe'
WHERE NOT EXISTS (SELECT 1 FROM menu WHERE nama='Chocolate');
