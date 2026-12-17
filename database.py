"""Modul koneksi MySQL dan adaptor skema non-destruktif untuk COFFEELY."""

from contextlib import contextmanager
import mysql.connector
from mysql.connector import Error


DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "coffeely_db",
}

_SCHEMA_CACHE = None


def get_connection():
    """Membuka koneksi baru ke database MySQL coffeely_db."""
    return mysql.connector.connect(**DB_CONFIG)


@contextmanager
def db_session(dictionary=True, transactional=False):
    """Context manager aman untuk mengelola koneksi, transaksi, dan penutupan cursor."""
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=dictionary)
        if transactional:
            conn.start_transaction()
        yield conn, cur
        if transactional:
            conn.commit()
    except Exception:
        if conn and transactional:
            try:
                conn.rollback()
            except Exception:
                pass
        raise
    finally:
        if cur is not None:
            try:
                cur.close()
            except Exception:
                pass
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def test_connection():
    """Memeriksa ketersediaan koneksi ke MySQL coffeely_db."""
    try:
        conn = get_connection()
        conn.close()
        return True, "Koneksi database berhasil."
    except Error as exc:
        return False, str(exc)


def _pick(cols, *candidates):
    for name in candidates:
        if name in cols:
            return name
    return None


def detect_schema(force_refresh=False):
    """Mendeteksi nama kolom aktual pada tabel coffeely_db tanpa mengubah data."""
    global _SCHEMA_CACHE
    if _SCHEMA_CACHE is not None and not force_refresh:
        return _SCHEMA_CACHE

    tables = {}
    with db_session(dictionary=False) as (_, cur):
        for table in ("admin", "menu", "pesanan", "detail_pesanan"):
            cur.execute(f"SHOW COLUMNS FROM `{table}`")
            tables[table] = {row[0] for row in cur.fetchall()}

    admin_cols = tables["admin"]
    menu_cols = tables["menu"]
    pesanan_cols = tables["pesanan"]
    detail_cols = tables["detail_pesanan"]

    _SCHEMA_CACHE = {
        "admin": {
            "id": _pick(admin_cols, "id", "id_admin"),
            "nama": _pick(admin_cols, "nama"),
            "username": _pick(admin_cols, "username"),
            "password": _pick(admin_cols, "password", "password_hash"),
        },
        "menu": {
            "id": _pick(menu_cols, "id", "id_menu"),
            "nama": _pick(menu_cols, "nama", "nama_menu"),
            "deskripsi": _pick(menu_cols, "deskripsi"),
            "harga": _pick(menu_cols, "harga"),
            "stok": _pick(menu_cols, "stok"),
            "gambar": _pick(menu_cols, "gambar"),
            "aktif": _pick(menu_cols, "aktif", "status_menu"),
            "kategori": _pick(menu_cols, "kategori"),
        },
        "pesanan": {
            "id": _pick(pesanan_cols, "id", "id_pesanan"),
            "nama_pelanggan": _pick(pesanan_cols, "nama_pelanggan"),
            "nomor_meja": _pick(pesanan_cols, "nomor_meja"),
            "total": _pick(pesanan_cols, "total", "total_harga"),
            "metode_pembayaran": _pick(pesanan_cols, "metode_pembayaran"),
            "status_pembayaran": _pick(pesanan_cols, "status_pembayaran"),
            "status_pesanan": _pick(pesanan_cols, "status_pesanan"),
            "dibuat_pada": _pick(pesanan_cols, "dibuat_pada", "tanggal_pesanan"),
        },
        "detail_pesanan": {
            "id": _pick(detail_cols, "id", "id_detail"),
            "pesanan_id": _pick(detail_cols, "pesanan_id", "id_pesanan"),
            "menu_id": _pick(detail_cols, "menu_id", "id_menu"),
            "nama_menu": _pick(detail_cols, "nama_menu"),
            "harga": _pick(detail_cols, "harga"),
            "jumlah": _pick(detail_cols, "jumlah"),
            "subtotal": _pick(detail_cols, "subtotal"),
            "pilihan_es": _pick(detail_cols, "pilihan_es"),
            "pilihan_gula": _pick(detail_cols, "pilihan_gula"),
            "catatan": _pick(detail_cols, "catatan"),
        },
    }
    return _SCHEMA_CACHE


def reset_schema_cache():
    """Mengosongkan cache metadata skema (berguna untuk pengujian)."""
    global _SCHEMA_CACHE
    _SCHEMA_CACHE = None
