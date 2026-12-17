"""Layanan pengelolaan menu dan unggah gambar produk COFFEELY."""

import os
import shutil
import uuid
from PIL import Image
from database import db_session, detect_schema
from models.menu import Menu


PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_REL_DIR = "static/uploads"
UPLOAD_ABS_DIR = os.path.join(PROJECT_ROOT, "static", "uploads")
IMAGES_ABS_DIR = os.path.join(PROJECT_ROOT, "images")
ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".jpe", ".webp"}
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


class MenuService:
    """Menangani CRUD menu, validasi gambar, serta pemetaan objek Menu."""

    @staticmethod
    def ensure_upload_dir():
        """Memastikan direktori penyimpanan foto unggahan tersedia."""
        os.makedirs(UPLOAD_ABS_DIR, exist_ok=True)

    @staticmethod
    def resolve_image_path(stored_path):
        """Mengubah path relatif/tersimpan menjadi path absolut yang valid atau None."""
        if not stored_path:
            return None
        cleaned = str(stored_path).strip().replace("\\", "/")
        if not cleaned or cleaned.startswith(("http://", "https://")):
            return None

        if os.path.isabs(cleaned):
            return cleaned if os.path.isfile(cleaned) else None

        candidate = os.path.join(PROJECT_ROOT, *cleaned.split("/"))
        if os.path.isfile(candidate):
            return candidate
        return None

    @classmethod
    def validate_and_copy_image(cls, source_path):
        """Memvalidasi format/ukuran foto lalu menyalinnya ke static/uploads/."""
        if not source_path:
            return None
        if not os.path.isfile(source_path):
            raise ValueError("File gambar yang dipilih tidak ditemukan.")

        ext = os.path.splitext(source_path)[1].lower()
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            raise ValueError("Format gambar harus PNG, JPG, JPEG, JPE, atau WEBP.")

        size = os.path.getsize(source_path)
        if size <= 0:
            raise ValueError("File gambar kosong atau rusak.")
        if size > MAX_IMAGE_SIZE_BYTES:
            raise ValueError("Ukuran gambar melebihi batas maksimum 5 MB.")

        try:
            with Image.open(source_path) as img:
                img.verify()
        except Exception as exc:
            raise ValueError("File tidak dapat dibaca sebagai gambar yang valid.") from exc

        cls.ensure_upload_dir()
        filename = f"{uuid.uuid4().hex}{ext}"
        dest_abs = os.path.join(UPLOAD_ABS_DIR, filename)
        shutil.copy2(source_path, dest_abs)
        return f"{UPLOAD_REL_DIR}/{filename}"

    @classmethod
    def _cleanup_old_image_if_unused(cls, rel_path, cur):
        """Menghapus file foto lama di static/uploads jika tidak dipakai baris menu lain."""
        if not rel_path:
            return
        normalized = str(rel_path).strip().replace("\\", "/")
        if not normalized.startswith(f"{UPLOAD_REL_DIR}/"):
            return
        basename = os.path.basename(normalized)
        if basename.startswith("sample_"):
            return

        cols = detect_schema()["menu"]
        cur.execute(
            f"SELECT COUNT(*) AS cnt FROM `menu` WHERE `{cols['gambar']}` = %s",
            (normalized,),
        )
        row = cur.fetchone()
        count = row["cnt"] if isinstance(row, dict) else row[0]
        if count == 0:
            abs_path = cls.resolve_image_path(normalized)
            if abs_path and os.path.isfile(abs_path):
                try:
                    os.remove(abs_path)
                except OSError:
                    pass

    @staticmethod
    def _row_to_menu(row):
        """Mengonversi baris dictionary database menjadi objek Menu OOP."""
        return Menu(
            menu_id=row["id"],
            nama=row["nama"],
            deskripsi=row.get("deskripsi") or "",
            harga=row["harga"],
            stok=row["stok"],
            gambar=row.get("gambar"),
            aktif=bool(row.get("aktif", 1)),
            kategori=row.get("kategori") or "Coffee",
        )

    @classmethod
    def list_menus(cls, only_active=False):
        """Mengambil daftar menu dari database sebagai list objek Menu."""
        cols = detect_schema()["menu"]
        kat_expr = f"`{cols['kategori']}` AS kategori" if cols["kategori"] else "'Coffee' AS kategori"
        where_clause = f"WHERE `{cols['aktif']}` = 1" if only_active else ""

        sql = (
            f"SELECT `{cols['id']}` AS id, `{cols['nama']}` AS nama, "
            f"`{cols['deskripsi']}` AS deskripsi, `{cols['harga']}` AS harga, "
            f"`{cols['stok']}` AS stok, `{cols['gambar']}` AS gambar, "
            f"`{cols['aktif']}` AS aktif, {kat_expr} "
            f"FROM `menu` {where_clause} ORDER BY `{cols['nama']}` ASC"
        )
        with db_session(dictionary=True) as (_, cur):
            cur.execute(sql)
            rows = cur.fetchall()
        return [cls._row_to_menu(r) for r in rows]

    @classmethod
    def get_menu_by_id(cls, menu_id):
        """Mengambil satu objek Menu berdasarkan ID."""
        cols = detect_schema()["menu"]
        kat_expr = f"`{cols['kategori']}` AS kategori" if cols["kategori"] else "'Coffee' AS kategori"
        sql = (
            f"SELECT `{cols['id']}` AS id, `{cols['nama']}` AS nama, "
            f"`{cols['deskripsi']}` AS deskripsi, `{cols['harga']}` AS harga, "
            f"`{cols['stok']}` AS stok, `{cols['gambar']}` AS gambar, "
            f"`{cols['aktif']}` AS aktif, {kat_expr} "
            f"FROM `menu` WHERE `{cols['id']}` = %s"
        )
        with db_session(dictionary=True) as (_, cur):
            cur.execute(sql, (int(menu_id),))
            row = cur.fetchone()
        return cls._row_to_menu(row) if row else None

    @classmethod
    def create_menu(cls, nama, harga, stok, deskripsi="", source_image_path=None, kategori="Coffee"):
        """Memvalidasi input melalui model Menu lalu menyimpan menu baru ke database."""
        menu_obj = Menu(
            nama=nama,
            harga=harga,
            stok=stok,
            deskripsi=deskripsi,
            kategori=kategori,
            aktif=True,
        )
        rel_image = cls.validate_and_copy_image(source_image_path) if source_image_path else None
        menu_obj.gambar = rel_image

        cols = detect_schema()["menu"]
        fields = [cols["nama"], cols["deskripsi"], cols["harga"], cols["stok"], cols["gambar"], cols["aktif"]]
        values = [menu_obj.nama, menu_obj.deskripsi, menu_obj.get_harga(), menu_obj.get_stok(), rel_image, 1]
        if cols["kategori"]:
            fields.append(cols["kategori"])
            values.append(menu_obj.kategori)

        placeholders = ", ".join(["%s"] * len(fields))
        col_sql = ", ".join(f"`{f}`" for f in fields)
        try:
            with db_session(dictionary=True, transactional=True) as (_, cur):
                cur.execute(f"INSERT INTO `menu` ({col_sql}) VALUES ({placeholders})", tuple(values))
                menu_obj.id = cur.lastrowid
        except Exception:
            if rel_image:
                abs_new = cls.resolve_image_path(rel_image)
                if abs_new and os.path.isfile(abs_new):
                    try:
                        os.remove(abs_new)
                    except OSError:
                        pass
            raise
        return menu_obj

    @classmethod
    def update_menu(cls, menu_id, nama, harga, stok, deskripsi="", source_image_path=None, kategori="Coffee"):
        """Memperbarui data menu; foto lama dipertahankan jika admin tidak memilih foto baru."""
        existing = cls.get_menu_by_id(menu_id)
        if not existing:
            raise ValueError("Menu tidak ditemukan di database.")

        menu_obj = Menu(
            menu_id=existing.id,
            nama=nama,
            harga=harga,
            stok=stok,
            deskripsi=deskripsi,
            gambar=existing.gambar,
            aktif=existing.aktif,
            kategori=kategori,
        )

        new_rel_image = None
        if source_image_path:
            new_rel_image = cls.validate_and_copy_image(source_image_path)
            menu_obj.gambar = new_rel_image

        cols = detect_schema()["menu"]
        set_parts = [
            f"`{cols['nama']}` = %s",
            f"`{cols['deskripsi']}` = %s",
            f"`{cols['harga']}` = %s",
            f"`{cols['stok']}` = %s",
            f"`{cols['gambar']}` = %s",
        ]
        params = [
            menu_obj.nama,
            menu_obj.deskripsi,
            menu_obj.get_harga(),
            menu_obj.get_stok(),
            menu_obj.gambar,
        ]
        if cols["kategori"]:
            set_parts.append(f"`{cols['kategori']}` = %s")
            params.append(menu_obj.kategori)
        params.append(menu_obj.id)

        try:
            with db_session(dictionary=True, transactional=True) as (_, cur):
                cur.execute(
                    f"UPDATE `menu` SET {', '.join(set_parts)} WHERE `{cols['id']}` = %s",
                    tuple(params),
                )
                if new_rel_image and existing.gambar and existing.gambar != new_rel_image:
                    cls._cleanup_old_image_if_unused(existing.gambar, cur)
        except Exception:
            if new_rel_image:
                abs_new = cls.resolve_image_path(new_rel_image)
                if abs_new and os.path.isfile(abs_new):
                    try:
                        os.remove(abs_new)
                    except OSError:
                        pass
            raise
        return menu_obj

    @staticmethod
    def set_menu_active(menu_id, aktif=False):
        """Mengubah status aktif menu (soft delete aktif=0 atau aktifkan kembali aktif=1)."""
        cols = detect_schema()["menu"]
        with db_session(dictionary=True, transactional=True) as (_, cur):
            cur.execute(
                f"UPDATE `menu` SET `{cols['aktif']}` = %s WHERE `{cols['id']}` = %s",
                (1 if aktif else 0, int(menu_id)),
            )
