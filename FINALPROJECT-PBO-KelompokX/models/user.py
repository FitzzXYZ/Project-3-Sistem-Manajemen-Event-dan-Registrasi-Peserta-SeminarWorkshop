"""Hirarki class User (ABC), Admin, Panitia, dan Peserta.

Penerapan Konsep OOP di file ini:
1. Abstraction  : User mewarisi ABC dan mendefinisikan abstractmethod
                  deskripsi_peran() serta tampilkan_menu() (tidak bisa diinstansiasi langsung).
2. Inheritance  : Admin, Panitia, dan Peserta mewarisi atribut & perilaku dasar User via super().
3. Encapsulation: Atribut terlindungi (_nama, _email, _password_hash, dst.) dibaca via @property
                  dan hanya diubah lewat method tervalidasi (ubah_profil, set_password).
4. Polymorphism : deskripsi_peran(), tampilkan_menu(), serta method hak akses boleh_*()
                  menghasilkan perilaku berbeda sesuai subclass yang aktif.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
import hashlib
import hmac
import secrets
from typing import Any

from models.exceptions import ValidationError

PBKDF2_ITERATIONS = 120_000


def hash_password(plain_password: str, salt_hex: str | None = None) -> str:
    """Hash password dengan PBKDF2-HMAC-SHA256 dan salt acak."""
    if not isinstance(plain_password, str) or len(plain_password) < 6:
        raise ValidationError("Password minimal 6 karakter.")
    salt = salt_hex if salt_hex is not None else secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        bytes.fromhex(salt),
        PBKDF2_ITERATIONS,
    )
    return f"pbkdf2_sha256${salt}${dk.hex()}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Verifikasi password terhadap format hash pbkdf2_sha256$<salt>$<digest>."""
    if not plain_password or not stored_hash:
        return False
    parts = stored_hash.split("$")
    if len(parts) != 3 or parts[0] != "pbkdf2_sha256":
        return False
    _, salt_hex, expected_hex = parts
    try:
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            PBKDF2_ITERATIONS,
        )
    except ValueError:
        return False
    return hmac.compare_digest(dk.hex(), expected_hex)


def _validasi_email(email: str) -> str:
    cleaned = (email or "").strip()
    if not cleaned or "@" not in cleaned or "." not in cleaned.split("@")[-1]:
        raise ValidationError("Format email tidak valid.")
    return cleaned


def _validasi_teks_wajib(nilai: str, label: str) -> str:
    cleaned = (nilai or "").strip()
    if not cleaned:
        raise ValidationError(f"{label} wajib diisi.")
    return cleaned


class User(ABC):
    """Class dasar abstrak untuk seluruh pengguna aplikasi (Abstraction)."""

    def __init__(
        self,
        id_user: int | None,
        username: str,
        nama: str,
        email: str,
        telepon: str,
        role: str,
        password_hash: str = "",
        jabatan_atau_instansi: str = "",
    ) -> None:
        # Constructor & Encapsulation: atribut disimpan dengan prefix underscore (_)
        # dan divalidasi saat instansiasi agar state objek selalu konsisten.
        self._id_user = id_user
        self._username = _validasi_teks_wajib(username, "Username").lower()
        if " " in self._username:
            raise ValidationError("Username tidak boleh mengandung spasi.")
        self._nama = _validasi_teks_wajib(nama, "Nama")
        self._email = _validasi_email(email)
        self._telepon = _validasi_teks_wajib(telepon, "Nomor telepon")
        self._role = role
        self._password_hash = password_hash
        self._jabatan_atau_instansi = (jabatan_atau_instansi or "").strip()

    @property
    def id_user(self) -> int | None:
        return self._id_user

    @property
    def username(self) -> str:
        return self._username

    @property
    def nama(self) -> str:
        return self._nama

    @property
    def email(self) -> str:
        return self._email

    @property
    def telepon(self) -> str:
        return self._telepon

    @property
    def role(self) -> str:
        return self._role

    @property
    def password_hash(self) -> str:
        return self._password_hash

    @property
    def jabatan_atau_instansi(self) -> str:
        return self._jabatan_atau_instansi

    def ubah_profil(self, nama: str, email: str, telepon: str) -> None:
        """Encapsulation: memperbarui atribut profil melalui validasi terpusat."""
        self._nama = _validasi_teks_wajib(nama, "Nama")
        self._email = _validasi_email(email)
        self._telepon = _validasi_teks_wajib(telepon, "Nomor telepon")

    def set_password(self, plain_password: str) -> None:
        self._password_hash = hash_password(plain_password)

    def verifikasi_password(self, plain_password: str) -> bool:
        return verify_password(plain_password, self._password_hash)

    @abstractmethod
    def deskripsi_peran(self) -> str:
        """Kontrak abstrak (Abstraction): tiap subclass wajib menjelaskan tanggung jawab perannya."""

    @abstractmethod
    def tampilkan_menu(self) -> list[str]:
        """Kontrak abstrak (Abstraction): tiap subclass mengembalikan daftar menu GUI yang berbeda."""

    def ringkasan_profil(self) -> str:
        # Polymorphism: memanggil deskripsi_peran() milik subclass konkret yang sedang aktif.
        return f"{self._nama} ({self._role}) - {self.deskripsi_peran()}"

    def boleh_kelola_event(self) -> bool:
        return False

    def boleh_kelola_narasumber(self) -> bool:
        return False

    def boleh_kelola_peserta(self) -> bool:
        return False

    def boleh_kelola_registrasi(self) -> bool:
        return False

    def boleh_catat_kehadiran(self) -> bool:
        return False

    def boleh_kelola_user(self) -> bool:
        return False

    def boleh_backup_restore(self) -> bool:
        return False

    def boleh_sync_backup(self) -> bool:
        return False

    def to_dict(self) -> dict[str, Any]:
        return {
            "id_user": self._id_user,
            "username": self._username,
            "nama": self._nama,
            "email": self._email,
            "telepon": self._telepon,
            "role": self._role,
            "jabatan_atau_instansi": self._jabatan_atau_instansi,
        }

    @classmethod
    def from_record(cls, row: dict[str, Any]) -> User:
        """Factory method: membentuk objek Admin, Panitia, atau Peserta dari baris tabel MySQL."""
        role = row.get("role")
        common = dict(
            id_user=row.get("id_user"),
            username=row["username"],
            nama=row["nama"],
            email=row["email"],
            telepon=row["telepon"],
            password_hash=row.get("password_hash", ""),
        )
        detail = row.get("jabatan_atau_instansi") or ""
        if role == "Admin":
            return Admin(**common, jabatan=detail or "Administrator Sistem")
        if role == "Panitia":
            return Panitia(**common, divisi=detail or "Divisi Acara & Registrasi")
        if role == "Peserta":
            return Peserta(**common, instansi=detail or "Umum")
        raise ValidationError(f"Role pengguna tidak dikenal: {role}")

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}(id={self._id_user}, "
            f"username={self._username!r}, role={self._role!r})"
        )


class Admin(User):
    """Turunan User yang mengelola konfigurasi, pengguna, dan seluruh data event."""

    def __init__(
        self,
        id_user: int | None,
        username: str,
        nama: str,
        email: str,
        telepon: str,
        password_hash: str = "",
        jabatan: str = "Administrator Sistem",
    ) -> None:
        super().__init__(
            id_user=id_user,
            username=username,
            nama=nama,
            email=email,
            telepon=telepon,
            role="Admin",
            password_hash=password_hash,
            jabatan_atau_instansi=jabatan or "Administrator Sistem",
        )

    @property
    def jabatan(self) -> str:
        return self._jabatan_atau_instansi

    def deskripsi_peran(self) -> str:
        return (
            f"Admin ({self.jabatan}) — Akses penuh: kelola event, narasumber, "
            "peserta, registrasi, kehadiran, pengguna, dan sinkronisasi backup."
        )

    def tampilkan_menu(self) -> list[str]:
        return [
            "dashboard",
            "event",
            "narasumber",
            "peserta",
            "registrasi",
            "kehadiran",
            "users",
            "backup",
        ]

    def boleh_kelola_event(self) -> bool:
        return True

    def boleh_kelola_narasumber(self) -> bool:
        return True

    def boleh_kelola_peserta(self) -> bool:
        return True

    def boleh_kelola_registrasi(self) -> bool:
        return True

    def boleh_catat_kehadiran(self) -> bool:
        return True

    def boleh_kelola_user(self) -> bool:
        return True

    def boleh_backup_restore(self) -> bool:
        return True

    def boleh_sync_backup(self) -> bool:
        return True


class Panitia(User):
    """Turunan User yang mengelola peserta, registrasi, pembayaran, dan kehadiran."""

    def __init__(
        self,
        id_user: int | None,
        username: str,
        nama: str,
        email: str,
        telepon: str,
        password_hash: str = "",
        divisi: str = "Divisi Acara & Registrasi",
    ) -> None:
        super().__init__(
            id_user=id_user,
            username=username,
            nama=nama,
            email=email,
            telepon=telepon,
            role="Panitia",
            password_hash=password_hash,
            jabatan_atau_instansi=divisi or "Divisi Acara & Registrasi",
        )

    @property
    def divisi(self) -> str:
        return self._jabatan_atau_instansi

    def deskripsi_peran(self) -> str:
        return (
            f"Panitia ({self.divisi}) — Mengelola peserta, pendaftaran, verifikasi "
            "pembayaran, pencatatan kehadiran, serta backup/preview koleksi objek."
        )

    def tampilkan_menu(self) -> list[str]:
        return [
            "dashboard",
            "event",
            "narasumber",
            "peserta",
            "registrasi",
            "kehadiran",
            "backup",
        ]

    def boleh_kelola_peserta(self) -> bool:
        return True

    def boleh_kelola_registrasi(self) -> bool:
        return True

    def boleh_catat_kehadiran(self) -> bool:
        return True

    def boleh_backup_restore(self) -> bool:
        return True


class Peserta(User):
    """Turunan User yang menyimpan profil peserta seminar/workshop."""

    def __init__(
        self,
        id_user: int | None,
        username: str,
        nama: str,
        email: str,
        telepon: str,
        password_hash: str = "",
        instansi: str = "Umum",
    ) -> None:
        super().__init__(
            id_user=id_user,
            username=username,
            nama=nama,
            email=email,
            telepon=telepon,
            role="Peserta",
            password_hash=password_hash,
            jabatan_atau_instansi=instansi or "Umum",
        )

    @property
    def instansi(self) -> str:
        return self._jabatan_atau_instansi

    def ubah_instansi(self, instansi: str) -> None:
        self._jabatan_atau_instansi = (instansi or "").strip() or "Umum"

    def deskripsi_peran(self) -> str:
        return (
            f"Peserta ({self.instansi}) — Menjelajahi katalog event, mendaftar mandiri, "
            "konfirmasi pembayaran simulasi, dan melihat riwayat kehadiran."
        )

    def tampilkan_menu(self) -> list[str]:
        return [
            "dashboard",
            "katalog_event",
            "registrasi_saya",
            "kehadiran_saya",
            "profil",
        ]
