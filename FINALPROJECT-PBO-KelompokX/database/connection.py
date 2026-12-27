"""Class DatabaseConnection untuk mengelola koneksi, transaksi, dan schema MySQL.

Tanggung jawab utama:
- Membaca & menyimpan konfigurasi kredensial lokal dari file .env (tidak di-commit ke Git).
- Membuka koneksi MySQL (mysql-connector-python) dan membungkus error menjadi
  DatabaseConnectionError dengan pesan Bahasa Indonesia yang ramah pengguna.
- Menyediakan context manager transaction() agar operasi multi-tabel otomatis commit()
  bila sukses dan rollback() bila terjadi kegagalan di tengah proses.
- Menyediakan initialize_schema() untuk menjalankan database/schema.sql langsung dari GUI/test.
"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import mysql.connector
from mysql.connector import Error as MySQLError

from models.exceptions import DatabaseConnectionError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ENV_PATH = PROJECT_ROOT / ".env"
DEFAULT_SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def _parse_env_file(env_path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not env_path.exists():
        return values
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        values[key.strip()] = val
    return values


def _split_sql_statements(sql_text: str) -> list[str]:
    """Pisahkan statement SQL dengan aman terhadap string literal dan komentar --."""
    statements: list[str] = []
    buf: list[str] = []
    in_single = False
    in_double = False
    i = 0
    n = len(sql_text)
    while i < n:
        ch = sql_text[i]
        nxt = sql_text[i + 1] if i + 1 < n else ""
        if not in_single and not in_double and ch == "-" and nxt == "-":
            while i < n and sql_text[i] != "\n":
                i += 1
            continue
        if ch == "'" and not in_double:
            if in_single and nxt == "'":
                buf.append("''")
                i += 2
                continue
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == ";" and not in_single and not in_double:
            stmt = "".join(buf).strip()
            if stmt:
                statements.append(stmt)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


def _format_mysql_error(exc: MySQLError) -> str:
    errno = getattr(exc, "errno", None)
    if errno == 1045:
        return "Autentikasi MySQL gagal: username atau password salah."
    if errno == 1049:
        return (
            "Database belum ditemukan di server MySQL. "
            "Gunakan tombol 'Inisialisasi Schema SQL' atau impor database/schema.sql terlebih dahulu."
        )
    if errno in (2003, 2005):
        return (
            "Tidak dapat terhubung ke server MySQL. "
            "Pastikan layanan MySQL/XAMPP berjalan serta host dan port sudah benar."
        )
    return f"Kesalahan MySQL ({errno}): {exc.msg}"


class DatabaseConnection:
    """Mengelola konfigurasi, koneksi, transaksi (commit/rollback), dan inisialisasi MySQL."""

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        user: str | None = None,
        password: str | None = None,
        database: str | None = None,
        env_path: str | Path = DEFAULT_ENV_PATH,
    ) -> None:
        self._env_path = Path(env_path)
        env = _parse_env_file(self._env_path)
        self._host = host if host is not None else env.get("DB_HOST", "localhost")
        raw_port = port if port is not None else env.get("DB_PORT", "3306")
        self._port = int(raw_port)
        self._user = user if user is not None else env.get("DB_USER", "root")
        self._password = password if password is not None else env.get("DB_PASSWORD", "")
        self._database = database if database is not None else env.get("DB_NAME", "db_event_seminar")

    @property
    def host(self) -> str:
        return self._host

    @property
    def port(self) -> int:
        return self._port

    @property
    def user(self) -> str:
        return self._user

    @property
    def password(self) -> str:
        return self._password

    @property
    def database(self) -> str:
        return self._database

    def config_dict(self) -> dict[str, Any]:
        return {
            "host": self._host,
            "port": self._port,
            "user": self._user,
            "password": self._password,
            "database": self._database,
        }

    def update_config(
        self,
        host: str,
        port: int,
        user: str,
        password: str,
        database: str,
    ) -> None:
        self._host = host.strip() or "localhost"
        self._port = int(port)
        self._user = user.strip() or "root"
        self._password = password
        self._database = database.strip() or "db_event_seminar"

    def save_config(self, env_path: str | Path | None = None) -> Path:
        target = Path(env_path) if env_path is not None else self._env_path
        lines = [
            "# Konfigurasi lokal MySQL (jangan di-commit ke git)",
            f"DB_HOST={self._host}",
            f"DB_PORT={self._port}",
            f"DB_USER={self._user}",
            f"DB_PASSWORD={self._password}",
            f"DB_NAME={self._database}",
            "",
        ]
        target.write_text("\n".join(lines), encoding="utf-8")
        return target

    def get_connection(self, use_database: bool = True):
        """Membuka koneksi MySQL baru; melempar DatabaseConnectionError bila gagal."""
        params: dict[str, Any] = {
            "host": self._host,
            "port": self._port,
            "user": self._user,
            "password": self._password,
            "autocommit": False,
            "connection_timeout": 5,
            "charset": "utf8mb4",
            "use_unicode": True,
        }
        if use_database:
            params["database"] = self._database
        try:
            return mysql.connector.connect(**params)
        except MySQLError as exc:
            raise DatabaseConnectionError(_format_mysql_error(exc)) from exc

    def test_connection(self, use_database: bool = True) -> tuple[bool, str]:
        """Menguji koneksi MySQL dan mengembalikan (berhasil, pesan)."""
        conn = None
        try:
            conn = self.get_connection(use_database=use_database)
            cur = conn.cursor()
            cur.execute("SELECT 1")
            cur.fetchone()
            cur.close()
            target = f"{self._host}:{self._port}/{self._database}" if use_database else f"{self._host}:{self._port}"
            return True, f"Terhubung ke MySQL ({target})."
        except DatabaseConnectionError as exc:
            return False, str(exc)
        finally:
            if conn is not None and conn.is_connected():
                conn.close()

    @contextmanager
    def transaction(self) -> Iterator[tuple[Any, Any]]:
        """Context manager transaksi MySQL: otomatis commit saat sukses dan rollback saat gagal."""
        conn = self.get_connection(use_database=True)
        cur = conn.cursor(dictionary=True)
        try:
            yield conn, cur
            # Semua perintah SQL dalam blok 'with' berhasil -> simpan permanen.
            conn.commit()
        except Exception as exc:
            # Jika salah satu perintah gagal -> batalkan semua perubahan transaksi.
            try:
                conn.rollback()
            except MySQLError:
                pass
            if isinstance(exc, MySQLError):
                raise DatabaseConnectionError(_format_mysql_error(exc)) from exc
            raise
        finally:
            cur.close()
            if conn.is_connected():
                conn.close()

    @contextmanager
    def cursor(self) -> Iterator[Any]:
        """Context manager cursor read-only untuk query SELECT."""
        conn = self.get_connection(use_database=True)
        cur = conn.cursor(dictionary=True)
        try:
            yield cur
        except MySQLError as exc:
            raise DatabaseConnectionError(_format_mysql_error(exc)) from exc
        finally:
            cur.close()
            if conn.is_connected():
                conn.close()

    def initialize_schema(
        self,
        sql_path: str | Path = DEFAULT_SCHEMA_PATH,
        target_database: str | None = None,
    ) -> None:
        """Menjalankan file schema.sql untuk membuat database, tabel, relasi, dan seed data."""
        path = Path(sql_path)
        if not path.exists():
            raise DatabaseConnectionError(f"File schema SQL tidak ditemukan: {path}")

        sql_text = path.read_text(encoding="utf-8")
        db_name = (target_database or self._database).strip()
        if not db_name.replace("_", "").isalnum():
            raise DatabaseConnectionError(f"Nama database tidak valid: {db_name}")
        if db_name != "db_event_seminar":
            sql_text = sql_text.replace("db_event_seminar", db_name)

        statements = _split_sql_statements(sql_text)
        conn = self.get_connection(use_database=False)
        cur = conn.cursor()
        try:
            for stmt in statements:
                cur.execute(stmt)
                while cur.nextset():
                    pass
            conn.commit()
        except MySQLError as exc:
            try:
                conn.rollback()
            except MySQLError:
                pass
            raise DatabaseConnectionError(f"Gagal menginisialisasi schema SQL: {_format_mysql_error(exc)}") from exc
        finally:
            cur.close()
            if conn.is_connected():
                conn.close()
