"""Suite pengujian unit dan integrasi untuk aplikasi desktop COFFEELY."""

import os
import tempfile
import unittest
from PIL import Image

from database import db_session, detect_schema, test_connection
from models import (
    DetailPesanan,
    Keranjang,
    Menu,
    Pembayaran,
    PembayaranQRIS,
    PembayaranTunai,
    Pesanan,
    buat_pembayaran,
)
from services.auth_service import AuthService, hash_password, verify_password
from services.menu_service import MenuService, PROJECT_ROOT
from services.order_service import OrderService


class TestOOPModels(unittest.TestCase):
    """Menguji konsep Encapsulation, Inheritance, Polymorphism, dan Keranjang."""

    def test_menu_encapsulation_and_validation(self):
        m = Menu("Espresso", 18000, 10, deskripsi="Kopi hitam pekat")
        self.assertEqual(m.get_stok(), 10)
        self.assertEqual(m.get_harga(), 18000.0)
        with self.assertRaises(AttributeError):
            _ = m.__stok

        m.kurangi_stok(3)
        self.assertEqual(m.get_stok(), 7)
        m.tambah_stok(2)
        self.assertEqual(m.get_stok(), 9)

        with self.assertRaises(ValueError):
            m.kurangi_stok(20)
        with self.assertRaises(ValueError):
            m.set_harga(0)
        with self.assertRaises(ValueError):
            m.set_stok(-1)

    def test_pembayaran_inheritance_and_polymorphism(self):
        tunai = buat_pembayaran("Tunai", 42000)
        qris = buat_pembayaran("QRIS", 42000)
        self.assertIsInstance(tunai, Pembayaran)
        self.assertIsInstance(qris, Pembayaran)
        self.assertIsInstance(tunai, PembayaranTunai)
        self.assertIsInstance(qris, PembayaranQRIS)
        self.assertEqual(tunai.proses_pembayaran(), "Menunggu pembayaran tunai")
        self.assertEqual(qris.proses_pembayaran(), "Simulasi QRIS")
        self.assertNotEqual(tunai.proses_pembayaran(), qris.proses_pembayaran())

    def test_keranjang_variants_and_stock_limit(self):
        m = Menu(menu_id=99, nama="Cafe Latte", harga=24000, stok=3)
        cart = Keranjang()
        cart.tambah_item(m, jumlah=2, pilihan_es="Dengan es", pilihan_gula="Dengan gula")
        cart.tambah_item(m, jumlah=1, pilihan_es="Tanpa es", pilihan_gula="Tanpa gula")
        self.assertEqual(cart.total_kuantitas(), 3)
        self.assertEqual(cart.total_harga(), 72000.0)

        with self.assertRaises(ValueError):
            cart.tambah_item(m, jumlah=1, pilihan_es="Tanpa es", pilihan_gula="Dengan gula")

        key_first = "99|Dengan es|Dengan gula"
        cart.ubah_jumlah(key_first, -1)
        self.assertEqual(cart.total_kuantitas(), 2)
        cart.hapus_item(key_first)
        self.assertEqual(cart.total_kuantitas(), 1)


class TestAuthAndImageValidation(unittest.TestCase):
    """Menguji hashing password standard library dan validasi gambar."""

    def test_password_hashing_and_legacy_verify(self):
        h = hash_password("rahasia123")
        self.assertTrue(h.startswith("pbkdf2_sha256$"))
        self.assertTrue(verify_password(h, "rahasia123"))
        self.assertFalse(verify_password(h, "salah"))

        # Legacy format di database lokal (salt$pbkdf2_200k)
        legacy = "2a5260f08298982db517585113667da7$18877527edc766130d134d5d47f9dbe5314f13f68e91c0c5cf206c2e9ce1fc5e"
        self.assertTrue(verify_password(legacy, "admin123"))
        self.assertFalse(verify_password(legacy, "bukanadmin"))

    def test_image_validation_and_copy(self):
        self.assertIsNone(MenuService.resolve_image_path("static/uploads/tidak_ada_file.jpg"))

        with tempfile.TemporaryDirectory() as tmpdir:
            bad_ext = os.path.join(tmpdir, "test.txt")
            with open(bad_ext, "w", encoding="utf-8") as fh:
                fh.write("bukan gambar")
            with self.assertRaises(ValueError):
                MenuService.validate_and_copy_image(bad_ext)

            corrupt_jpg = os.path.join(tmpdir, "rusak.jpg")
            with open(corrupt_jpg, "wb") as fh:
                fh.write(b"not-a-valid-jpeg")
            with self.assertRaises(ValueError):
                MenuService.validate_and_copy_image(corrupt_jpg)

            valid_png = os.path.join(tmpdir, "valid.png")
            Image.new("RGB", (40, 40), color=(120, 80, 50)).save(valid_png, format="PNG")
            rel_saved = MenuService.validate_and_copy_image(valid_png)
            try:
                self.assertTrue(rel_saved.startswith("static/uploads/"))
                abs_saved = MenuService.resolve_image_path(rel_saved)
                self.assertIsNotNone(abs_saved)
                self.assertTrue(os.path.isfile(abs_saved))
            finally:
                abs_saved = os.path.join(PROJECT_ROOT, *rel_saved.split("/"))
                if os.path.isfile(abs_saved):
                    os.remove(abs_saved)


class TestLiveDatabaseIntegration(unittest.TestCase):
    """Menguji skema, CRUD menu, checkout transaksional, dan hapus pesanan pada MySQL lokal."""

    @classmethod
    def setUpClass(cls):
        ok, msg = test_connection()
        if not ok:
            raise unittest.SkipTest("MySQL lokal tidak aktif: " + msg)

    def test_schema_and_admin_login(self):
        schema = detect_schema(force_refresh=True)
        self.assertIn("menu", schema)
        admin = AuthService.login("admin", "admin123")
        self.assertIsNotNone(admin)
        self.assertEqual(admin["username"], "admin")
        self.assertIsNone(AuthService.login("admin", "password_salah"))

    def test_menu_crud_and_order_lifecycle_cleanup(self):
        sample_img = os.path.join(PROJECT_ROOT, "images", "Americano.jpe")
        created_menu = MenuService.create_menu(
            nama="__TEST_MENU_COFFEELY__",
            harga=15000,
            stok=5,
            deskripsi="Menu uji otomatis",
            source_image_path=sample_img if os.path.isfile(sample_img) else None,
        )
        created_order_id = None
        try:
            self.assertIsNotNone(created_menu.id)
            if os.path.isfile(sample_img):
                self.assertTrue(created_menu.gambar.startswith("static/uploads/"))

            # Edit tanpa pilih gambar baru: gambar lama tetap dipertahankan
            updated = MenuService.update_menu(
                menu_id=created_menu.id,
                nama="__TEST_MENU_COFFEELY_UPD__",
                harga=16000,
                stok=5,
                deskripsi="Menu uji diperbarui",
                source_image_path=None,
            )
            self.assertEqual(updated.gambar, created_menu.gambar)

            # Checkout valid: stok berkurang dari 5 -> 3
            cart = Keranjang()
            cart.tambah_item(updated, jumlah=2, pilihan_es="Tanpa es", pilihan_gula="Tanpa gula")
            created_order_id = OrderService.create_order("Budi Uji", "9", "Tunai", cart)
            after_order = MenuService.get_menu_by_id(created_menu.id)
            self.assertEqual(after_order.get_stok(), 3)

            # Checkout melebihi stok: rollback & stok tetap 3
            bad_cart = Keranjang()
            bad_cart.tambah_item(
                Menu(menu_id=created_menu.id, nama=updated.nama, harga=16000, stok=10),
                jumlah=5,
            )
            with self.assertRaises(ValueError):
                OrderService.create_order("Budi Gagal", "9", "Tunai", bad_cart)
            self.assertEqual(MenuService.get_menu_by_id(created_menu.id).get_stok(), 3)

            # Batalkan pesanan -> stok kembali ke 5; hapus setelah batal -> tidak dobel restore!
            OrderService.update_order_status(created_order_id, "Dibatalkan")
            self.assertEqual(MenuService.get_menu_by_id(created_menu.id).get_stok(), 5)
            restored_on_delete = OrderService.delete_order(created_order_id)
            self.assertFalse(restored_on_delete)
            self.assertEqual(MenuService.get_menu_by_id(created_menu.id).get_stok(), 5)
            created_order_id = None
        finally:
            if created_order_id is not None:
                try:
                    OrderService.delete_order(created_order_id)
                except Exception:
                    pass
            # Bersihkan menu uji dan file gambar ujinya agar database tetap bersih
            if created_menu and created_menu.id:
                img_abs = MenuService.resolve_image_path(created_menu.gambar)
                cols = detect_schema()["menu"]
                with db_session(dictionary=False, transactional=True) as (_, cur):
                    cur.execute(f"DELETE FROM `menu` WHERE `{cols['id']}` = %s", (created_menu.id,))
                if img_abs and os.path.isfile(img_abs) and "sample_" not in os.path.basename(img_abs):
                    os.remove(img_abs)


if __name__ == "__main__":
    unittest.main(verbosity=2)
