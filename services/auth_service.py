"""Layanan autentikasi admin berbasis standard library Python (tanpa Werkzeug)."""

import hashlib
import hmac
import secrets
from database import db_session, detect_schema


PBKDF2_ITERATIONS = 200_000


def hash_password(password):
    """Membuat hash kata sandi bersalt menggunakan PBKDF2-HMAC-SHA256."""
    if not password:
        raise ValueError("Password tidak boleh kosong.")
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    ).hex()
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${digest}"


def verify_password(stored_hash, password):
    """Memverifikasi password terhadap hash baru maupun format hash lama."""
    if not stored_hash or not password:
        return False

    # Format standar baru: pbkdf2_sha256$<iterations>$<salt>$<hex_digest>
    if stored_hash.startswith("pbkdf2_sha256$"):
        parts = stored_hash.split("$")
        if len(parts) != 4:
            return False
        try:
            iterations = int(parts[1])
        except ValueError:
            return False
        salt, expected_hex = parts[2], parts[3]
        actual_hex = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            iterations,
        ).hex()
        return hmac.compare_digest(actual_hex, expected_hex)

    # Format Werkzeug PBKDF2: pbkdf2:sha256:<iterations>$<salt>$<hex_digest>
    if stored_hash.startswith("pbkdf2:sha256"):
        parts = stored_hash.split("$")
        if len(parts) != 3:
            return False
        method_parts = parts[0].split(":")
        iterations = int(method_parts[2]) if len(method_parts) >= 3 else 260_000
        salt, expected_hex = parts[1], parts[2]
        actual_hex = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            iterations,
        ).hex()
        return hmac.compare_digest(actual_hex, expected_hex)

    # Format Werkzeug scrypt: scrypt:n:r:p$salt$hex
    if stored_hash.startswith("scrypt:") and hasattr(hashlib, "scrypt"):
        parts = stored_hash.split("$")
        if len(parts) != 3:
            return False
        params = parts[0].split(":")
        if len(params) != 4:
            return False
        try:
            n_val, r_val, p_val = int(params[1]), int(params[2]), int(params[3])
            salt, expected_hex = parts[1], parts[2]
            actual_hex = hashlib.scrypt(
                password.encode("utf-8"),
                salt=salt.encode("utf-8"),
                n=n_val,
                r=r_val,
                p=p_val,
                dklen=64,
            ).hex()
            return hmac.compare_digest(actual_hex, expected_hex)
        except Exception:
            return False

    # Format legacy 2 bagian di database lokal: <32_hex_salt>$<64_hex_hash>
    if "$" in stored_hash:
        parts = stored_hash.split("$", 1)
        if len(parts) == 2:
            salt, expected_hex = parts
            actual_hex = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                salt.encode("utf-8"),
                PBKDF2_ITERATIONS,
            ).hex()
            return hmac.compare_digest(actual_hex, expected_hex)

    return False


def needs_rehash(stored_hash):
    """Menandai apakah hash lama perlu dimigrasi ke format PBKDF2 standar."""
    return not (stored_hash or "").startswith("pbkdf2_sha256$")


class AuthService:
    """Mengelola proses login admin dan migrasi hash password yang aman."""

    @staticmethod
    def login(username, password):
        """Memverifikasi kredensial admin dan mengembalikan profil admin bila valid."""
        uname = (username or "").strip()
        if not uname or not password:
            return None

        schema = detect_schema()["admin"]
        id_col = schema["id"]
        nama_col = schema["nama"]
        pw_col = schema["password"]
        select_nama = f"`{nama_col}` AS nama" if nama_col else "`username` AS nama"

        with db_session(dictionary=True, transactional=True) as (_, cur):
            cur.execute(
                f"SELECT `{id_col}` AS id, {select_nama}, `username`, `{pw_col}` AS password "
                f"FROM `admin` WHERE `username` = %s",
                (uname,),
            )
            row = cur.fetchone()
            if not row:
                return None

            stored = row["password"]
            if not verify_password(stored, password):
                return None

            if needs_rehash(stored):
                new_hash = hash_password(password)
                cur.execute(
                    f"UPDATE `admin` SET `{pw_col}` = %s WHERE `{id_col}` = %s",
                    (new_hash, row["id"]),
                )

            return {
                "id": row["id"],
                "nama": row["nama"] or row["username"],
                "username": row["username"],
            }
