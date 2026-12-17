"""Layanan pengelolaan pesanan, checkout transaksional, pembayaran, dan laporan."""

from database import db_session, detect_schema
from models.menu import Menu
from models.pembayaran import buat_pembayaran
from models.pesanan import Pesanan


class OrderService:
    """Mengelola siklus hidup pesanan secara transaksional dan konsisten terhadap stok."""

    @staticmethod
    def _parse_catatan(catatan_text):
        """Memisahkan kolom catatan lama menjadi pasangan (pilihan_es, pilihan_gula)."""
        text = (catatan_text or "").strip()
        if "|" in text:
            parts = [p.strip() for p in text.split("|", 1)]
            return parts[0] or "Dengan es", parts[1] or "Dengan gula"
        if text:
            return text, "-"
        return "Dengan es", "Dengan gula"

    @staticmethod
    def create_order(nama_pelanggan, nomor_meja, metode_pembayaran, keranjang):
        """Menyimpan pesanan beserta detailnya dalam satu transaksi MySQL atomik."""
        customer = (nama_pelanggan or "").strip()
        table_no = (nomor_meja or "").strip()
        if not customer:
            raise ValueError("Nama pelanggan wajib diisi.")
        if not table_no:
            raise ValueError("Nomor meja wajib diisi.")
        if keranjang is None or keranjang.kosong():
            raise ValueError("Keranjang masih kosong. Tambahkan menu terlebih dahulu.")

        schema = detect_schema()
        m_cols = schema["menu"]
        p_cols = schema["pesanan"]
        d_cols = schema["detail_pesanan"]

        items = keranjang.daftar_item()
        qty_per_menu = {}
        for item in items:
            qty_per_menu[item.menu_id] = qty_per_menu.get(item.menu_id, 0) + item.jumlah

        with db_session(dictionary=True, transactional=True) as (_, cur):
            locked_menus = {}
            for mid in sorted(qty_per_menu.keys()):
                cur.execute(
                    f"SELECT `{m_cols['id']}` AS id, `{m_cols['nama']}` AS nama, "
                    f"`{m_cols['harga']}` AS harga, `{m_cols['stok']}` AS stok, "
                    f"`{m_cols['aktif']}` AS aktif "
                    f"FROM `menu` WHERE `{m_cols['id']}` = %s FOR UPDATE",
                    (mid,),
                )
                row = cur.fetchone()
                if not row:
                    raise ValueError(f"Menu dengan ID {mid} tidak ditemukan.")
                if not row["aktif"]:
                    raise ValueError(f"Menu {row['nama']} sudah dinonaktifkan.")

                menu_obj = Menu(
                    menu_id=row["id"],
                    nama=row["nama"],
                    harga=row["harga"],
                    stok=row["stok"],
                    aktif=bool(row["aktif"]),
                )
                menu_obj.kurangi_stok(qty_per_menu[mid])
                locked_menus[mid] = menu_obj

            # Hitung total berdasarkan harga aktual dari database untuk konsistensi transaksi.
            total = sum(locked_menus[item.menu_id].get_harga() * item.jumlah for item in items)
            pembayaran = buat_pembayaran(metode_pembayaran, total)
            status_pembayaran = pembayaran.proses_pembayaran()

            cur.execute(
                f"INSERT INTO `pesanan` (`{p_cols['nama_pelanggan']}`, `{p_cols['nomor_meja']}`, "
                f"`{p_cols['total']}`, `{p_cols['metode_pembayaran']}`, "
                f"`{p_cols['status_pembayaran']}`, `{p_cols['status_pesanan']}`) "
                f"VALUES (%s, %s, %s, %s, %s, %s)",
                (customer, table_no, total, pembayaran.nama_metode, status_pembayaran, "Menunggu"),
            )
            order_id = cur.lastrowid

            for item in items:
                menu_obj = locked_menus[item.menu_id]
                harga_unit = menu_obj.get_harga()
                subtotal = harga_unit * item.jumlah

                detail_fields = [
                    d_cols["pesanan_id"],
                    d_cols["menu_id"],
                    d_cols["nama_menu"],
                    d_cols["harga"],
                    d_cols["jumlah"],
                ]
                detail_vals = [order_id, item.menu_id, menu_obj.nama, harga_unit, item.jumlah]

                if d_cols["subtotal"]:
                    detail_fields.append(d_cols["subtotal"])
                    detail_vals.append(subtotal)
                if d_cols["pilihan_es"] and d_cols["pilihan_gula"]:
                    detail_fields.extend([d_cols["pilihan_es"], d_cols["pilihan_gula"]])
                    detail_vals.extend([item.pilihan_es, item.pilihan_gula])
                elif d_cols["catatan"]:
                    detail_fields.append(d_cols["catatan"])
                    detail_vals.append(f"{item.pilihan_es} | {item.pilihan_gula}")

                cols_sql = ", ".join(f"`{c}`" for c in detail_fields)
                ph_sql = ", ".join(["%s"] * len(detail_fields))
                cur.execute(f"INSERT INTO `detail_pesanan` ({cols_sql}) VALUES ({ph_sql})", tuple(detail_vals))

            for mid, menu_obj in locked_menus.items():
                cur.execute(
                    f"UPDATE `menu` SET `{m_cols['stok']}` = %s WHERE `{m_cols['id']}` = %s",
                    (menu_obj.get_stok(), mid),
                )

            return order_id

    @staticmethod
    def confirm_qris_payment(order_id):
        """Mengonfirmasi pembayaran simulasi QRIS menjadi Sudah dibayar."""
        p_cols = detect_schema()["pesanan"]
        with db_session(dictionary=True, transactional=True) as (_, cur):
            cur.execute(
                f"UPDATE `pesanan` SET `{p_cols['status_pembayaran']}` = 'Sudah dibayar' "
                f"WHERE `{p_cols['id']}` = %s AND `{p_cols['metode_pembayaran']}` = 'QRIS'",
                (int(order_id),),
            )

    @classmethod
    def get_order_with_details(cls, order_id):
        """Mengambil header pesanan dan daftar detail itemnya."""
        schema = detect_schema()
        p_cols = schema["pesanan"]
        d_cols = schema["detail_pesanan"]

        with db_session(dictionary=True) as (_, cur):
            cur.execute(
                f"SELECT `{p_cols['id']}` AS id, `{p_cols['nama_pelanggan']}` AS nama_pelanggan, "
                f"`{p_cols['nomor_meja']}` AS nomor_meja, `{p_cols['total']}` AS total, "
                f"`{p_cols['metode_pembayaran']}` AS metode_pembayaran, "
                f"`{p_cols['status_pembayaran']}` AS status_pembayaran, "
                f"`{p_cols['status_pesanan']}` AS status_pesanan, "
                f"`{p_cols['dibuat_pada']}` AS dibuat_pada "
                f"FROM `pesanan` WHERE `{p_cols['id']}` = %s",
                (int(order_id),),
            )
            order = cur.fetchone()
            if not order:
                return None, []

            extra_cols = []
            if d_cols["pilihan_es"] and d_cols["pilihan_gula"]:
                extra_cols.append(f"`{d_cols['pilihan_es']}` AS pilihan_es")
                extra_cols.append(f"`{d_cols['pilihan_gula']}` AS pilihan_gula")
            elif d_cols["catatan"]:
                extra_cols.append(f"`{d_cols['catatan']}` AS catatan")

            extra_sql = (", " + ", ".join(extra_cols)) if extra_cols else ""
            cur.execute(
                f"SELECT `{d_cols['id']}` AS id, `{d_cols['pesanan_id']}` AS pesanan_id, "
                f"`{d_cols['menu_id']}` AS menu_id, `{d_cols['nama_menu']}` AS nama_menu, "
                f"`{d_cols['harga']}` AS harga, `{d_cols['jumlah']}` AS jumlah"
                f"{extra_sql} "
                f"FROM `detail_pesanan` WHERE `{d_cols['pesanan_id']}` = %s ORDER BY `{d_cols['id']}` ASC",
                (int(order_id),),
            )
            details = cur.fetchall()

        for d in details:
            if "pilihan_es" not in d:
                es, gula = cls._parse_catatan(d.get("catatan"))
                d["pilihan_es"] = es
                d["pilihan_gula"] = gula
            d["subtotal"] = float(d["harga"]) * int(d["jumlah"])
        return order, details

    @staticmethod
    def list_orders(limit=None):
        """Mengambil daftar seluruh pesanan diurutkan dari yang terbaru."""
        p_cols = detect_schema()["pesanan"]
        limit_sql = f" LIMIT {int(limit)}" if limit else ""
        with db_session(dictionary=True) as (_, cur):
            cur.execute(
                f"SELECT `{p_cols['id']}` AS id, `{p_cols['nama_pelanggan']}` AS nama_pelanggan, "
                f"`{p_cols['nomor_meja']}` AS nomor_meja, `{p_cols['total']}` AS total, "
                f"`{p_cols['metode_pembayaran']}` AS metode_pembayaran, "
                f"`{p_cols['status_pembayaran']}` AS status_pembayaran, "
                f"`{p_cols['status_pesanan']}` AS status_pesanan, "
                f"`{p_cols['dibuat_pada']}` AS dibuat_pada "
                f"FROM `pesanan` ORDER BY `{p_cols['dibuat_pada']}` DESC, `{p_cols['id']}` DESC"
                + limit_sql
            )
            return cur.fetchall()

    @staticmethod
    def _restore_or_deduct_stock_for_order(cur, order_id, restore=True):
        """Mengembalikan atau memotong ulang stok berdasarkan item pada detail_pesanan."""
        schema = detect_schema()
        d_cols = schema["detail_pesanan"]
        m_cols = schema["menu"]

        cur.execute(
            f"SELECT `{d_cols['menu_id']}` AS menu_id, `{d_cols['jumlah']}` AS jumlah "
            f"FROM `detail_pesanan` WHERE `{d_cols['pesanan_id']}` = %s",
            (int(order_id),),
        )
        details = cur.fetchall()
        qty_per_menu = {}
        for row in details:
            if row["menu_id"] is not None:
                mid = int(row["menu_id"])
                qty_per_menu[mid] = qty_per_menu.get(mid, 0) + int(row["jumlah"])

        for mid in sorted(qty_per_menu.keys()):
            cur.execute(
                f"SELECT `{m_cols['id']}` AS id, `{m_cols['nama']}` AS nama, "
                f"`{m_cols['harga']}` AS harga, `{m_cols['stok']}` AS stok "
                f"FROM `menu` WHERE `{m_cols['id']}` = %s FOR UPDATE",
                (mid,),
            )
            m_row = cur.fetchone()
            if not m_row:
                continue
            menu_obj = Menu(
                menu_id=m_row["id"],
                nama=m_row["nama"],
                harga=m_row["harga"],
                stok=m_row["stok"],
            )
            if restore:
                menu_obj.tambah_stok(qty_per_menu[mid])
            else:
                menu_obj.kurangi_stok(qty_per_menu[mid])
            cur.execute(
                f"UPDATE `menu` SET `{m_cols['stok']}` = %s WHERE `{m_cols['id']}` = %s",
                (menu_obj.get_stok(), mid),
            )

    @classmethod
    def update_order_status(cls, order_id, new_status):
        """Memperbarui status pesanan dan menjaga konsistensi stok saat pembatalan."""
        if new_status not in Pesanan.STATUS_VALID:
            raise ValueError(f"Status pesanan tidak valid: {new_status}")

        p_cols = detect_schema()["pesanan"]
        with db_session(dictionary=True, transactional=True) as (_, cur):
            cur.execute(
                f"SELECT `{p_cols['status_pesanan']}` AS status_pesanan "
                f"FROM `pesanan` WHERE `{p_cols['id']}` = %s FOR UPDATE",
                (int(order_id),),
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("Pesanan tidak ditemukan.")

            old_status = row["status_pesanan"]
            if old_status != "Dibatalkan" and new_status == "Dibatalkan":
                cls._restore_or_deduct_stock_for_order(cur, order_id, restore=True)
            elif old_status == "Dibatalkan" and new_status != "Dibatalkan":
                cls._restore_or_deduct_stock_for_order(cur, order_id, restore=False)

            cur.execute(
                f"UPDATE `pesanan` SET `{p_cols['status_pesanan']}` = %s WHERE `{p_cols['id']}` = %s",
                (new_status, int(order_id)),
            )

    @staticmethod
    def mark_cash_paid(order_id):
        """Menandai pembayaran tunai menjadi Sudah dibayar."""
        p_cols = detect_schema()["pesanan"]
        with db_session(dictionary=True, transactional=True) as (_, cur):
            cur.execute(
                f"SELECT `{p_cols['metode_pembayaran']}` AS metode, "
                f"`{p_cols['status_pembayaran']}` AS status_bayar, "
                f"`{p_cols['status_pesanan']}` AS status_pesanan "
                f"FROM `pesanan` WHERE `{p_cols['id']}` = %s FOR UPDATE",
                (int(order_id),),
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("Pesanan tidak ditemukan.")
            if row["metode"] != "Tunai":
                raise ValueError("Tombol ini hanya berlaku untuk pesanan metode Tunai.")
            if row["status_pesanan"] == "Dibatalkan":
                raise ValueError("Pesanan yang sudah dibatalkan tidak dapat ditandai dibayar.")
            if row["status_bayar"] == "Sudah dibayar":
                raise ValueError("Pesanan ini sudah berstatus Sudah dibayar.")

            cur.execute(
                f"UPDATE `pesanan` SET `{p_cols['status_pembayaran']}` = 'Sudah dibayar' "
                f"WHERE `{p_cols['id']}` = %s",
                (int(order_id),),
            )

    @classmethod
    def delete_order(cls, order_id):
        """Menghapus pesanan dan detailnya dalam transaksi serta memulihkan stok bila belum dibatalkan."""
        schema = detect_schema()
        p_cols = schema["pesanan"]
        d_cols = schema["detail_pesanan"]

        with db_session(dictionary=True, transactional=True) as (_, cur):
            cur.execute(
                f"SELECT `{p_cols['id']}` AS id, `{p_cols['status_pesanan']}` AS status_pesanan "
                f"FROM `pesanan` WHERE `{p_cols['id']}` = %s FOR UPDATE",
                (int(order_id),),
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("Pesanan tidak ditemukan.")

            # Kembalikan stok hanya bila pesanan belum berstatus Dibatalkan agar tidak double-restore.
            if row["status_pesanan"] != "Dibatalkan":
                cls._restore_or_deduct_stock_for_order(cur, order_id, restore=True)

            cur.execute(
                f"DELETE FROM `detail_pesanan` WHERE `{d_cols['pesanan_id']}` = %s",
                (int(order_id),),
            )
            cur.execute(
                f"DELETE FROM `pesanan` WHERE `{p_cols['id']}` = %s",
                (int(order_id),),
            )
            return row["status_pesanan"] != "Dibatalkan"

    @classmethod
    def get_dashboard_summary(cls):
        """Mengambil ringkasan statistik dashboard admin beserta daftar pesanan terbaru."""
        schema = detect_schema()
        p_cols = schema["pesanan"]
        m_cols = schema["menu"]

        with db_session(dictionary=True) as (_, cur):
            cur.execute("SELECT COUNT(*) AS jumlah FROM `pesanan`")
            total_semua = cur.fetchone()["jumlah"]

            cur.execute(
                f"SELECT COUNT(*) AS jumlah FROM `pesanan` WHERE `{p_cols['status_pesanan']}` != 'Dibatalkan'"
            )
            total_aktif = cur.fetchone()["jumlah"]

            cur.execute(f"SELECT COUNT(*) AS jumlah FROM `menu` WHERE `{m_cols['aktif']}` = 1")
            menu_aktif = cur.fetchone()["jumlah"]

            cur.execute(
                f"SELECT COALESCE(SUM(`{p_cols['total']}`), 0) AS total "
                f"FROM `pesanan` WHERE `{p_cols['status_pesanan']}` != 'Dibatalkan'"
            )
            total_penjualan = float(cur.fetchone()["total"])

        return {
            "total_pesanan_semua": total_semua,
            "total_pesanan_aktif": total_aktif,
            "menu_aktif": menu_aktif,
            "total_penjualan": total_penjualan,
            "pesanan_terbaru": cls.list_orders(limit=8),
        }

    @staticmethod
    def get_daily_sales_report():
        """Mengambil ringkasan laporan penjualan harian (tidak termasuk pesanan dibatalkan)."""
        p_cols = detect_schema()["pesanan"]
        date_col = p_cols["dibuat_pada"]
        total_col = p_cols["total"]
        status_col = p_cols["status_pesanan"]

        with db_session(dictionary=True) as (_, cur):
            cur.execute(
                f"SELECT DATE(`{date_col}`) AS tanggal, COUNT(*) AS jumlah_pesanan, "
                f"COALESCE(SUM(`{total_col}`), 0) AS total_penjualan "
                f"FROM `pesanan` WHERE `{status_col}` != 'Dibatalkan' "
                f"GROUP BY DATE(`{date_col}`) ORDER BY tanggal DESC"
            )
            return cur.fetchall()
