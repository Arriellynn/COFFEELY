-- Migrasi non-destruktif untuk memastikan indeks dan data contoh aman.
-- Catatan: aplikasi COFFEELY Desktop juga mendukung skema alternatif (id_menu/nama_menu/status_menu/dll.)
-- melalui SchemaAdapter di database.py tanpa menghapus data lama.

USE coffeely_db;

-- Contoh opsional jika ingin memperbarui path gambar lama yang belum tersedia di disk:
-- UPDATE menu SET gambar = 'static/uploads/sample_americano.jpe'
-- WHERE nama_menu = 'Americano' AND gambar = 'static/images/americano.png';
