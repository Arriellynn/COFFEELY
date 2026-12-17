"""Skrip CLI untuk membuat atau mereset akun admin COFFEELY dengan PBKDF2-HMAC-SHA256."""

import argparse
from database import db_session, detect_schema
from services.auth_service import hash_password


def upsert_admin(username="admin", password="admin123", nama="Administrator", reset=False):
    """Membuat akun admin awal atau mereset password jika diminta."""
    cols = detect_schema()["admin"]
    id_col = cols["id"]
    pw_col = cols["password"]
    nama_col = cols["nama"]
    hashed = hash_password(password)

    with db_session(dictionary=True, transactional=True) as (_, cur):
        cur.execute(
            f"SELECT `{id_col}` AS id FROM `admin` WHERE `username` = %s",
            (username,),
        )
        existing = cur.fetchone()
        if existing:
            if not reset:
                print(f"Akun admin '{username}' sudah tersedia. Gunakan --reset untuk mengatur ulang password.")
                return False
            cur.execute(
                f"UPDATE `admin` SET `{pw_col}` = %s WHERE `{id_col}` = %s",
                (hashed, existing["id"]),
            )
            print(f"Password akun admin '{username}' berhasil direset dengan PBKDF2-SHA256.")
            return True

        fields = ["username", pw_col]
        values = [username, hashed]
        if nama_col:
            fields.append(nama_col)
            values.append(nama)

        col_sql = ", ".join(f"`{f}`" for f in fields)
        ph_sql = ", ".join(["%s"] * len(fields))
        cur.execute(f"INSERT INTO `admin` ({col_sql}) VALUES ({ph_sql})", tuple(values))
        print(f"Akun admin '{username}' berhasil dibuat.")
        print(f"Username: {username}")
        print(f"Password: {password}")
        return True


def main():
    parser = argparse.ArgumentParser(description="Buat atau reset akun admin COFFEELY.")
    parser.add_argument("--username", default="admin", help="Username admin (default: admin)")
    parser.add_argument("--password", default="admin123", help="Password admin (default: admin123)")
    parser.add_argument("--nama", default="Administrator", help="Nama tampilan admin")
    parser.add_argument("--reset", action="store_true", help="Reset password jika akun sudah ada")
    args = parser.parse_args()
    upsert_admin(username=args.username, password=args.password, nama=args.nama, reset=args.reset)


if __name__ == "__main__":
    main()
