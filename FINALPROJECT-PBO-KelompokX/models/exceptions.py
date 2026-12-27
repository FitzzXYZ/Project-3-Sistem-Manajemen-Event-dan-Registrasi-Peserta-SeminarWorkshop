"""Custom exception hierarchy untuk Sistem Manajemen Event & Registrasi Peserta.

Konsep OOP — Exception Handling:
Seluruh kesalahan aturan bisnis, validasi input, koneksi MySQL, dan file backup
dipisahkan menjadi subclass khusus dari EventAppError agar layer GUI (EventApp)
dapat menangkapnya lewat try-except dan menampilkan pesan yang jelas ke pengguna.
"""


class EventAppError(Exception):
    """Base exception untuk seluruh kesalahan domain aplikasi."""


class ValidationError(EventAppError):
    """Kesalahan validasi input atau aturan data."""


class InvalidDateError(ValidationError):
    """Kesalahan format tanggal/waktu atau rentang tanggal event tidak valid."""


class EventNotFoundError(EventAppError):
    """Event yang dicari tidak ditemukan."""


class DuplicateRegistrationError(EventAppError):
    """Peserta sudah terdaftar aktif pada event yang sama."""


class QuotaFullError(EventAppError):
    """Kuota pendaftar event sudah penuh."""


class UnpaidAttendanceError(EventAppError):
    """Kehadiran ditolak karena pembayaran registrasi event berbayar belum lunas."""


class IntegrityConstraintError(EventAppError):
    """Penghapusan ditolak karena masih memiliki relasi data aktif."""


class AuthenticationError(EventAppError):
    """Kredensial login tidak valid."""


class AuthorizationError(EventAppError):
    """Pengguna tidak memiliki hak akses untuk operasi yang diminta."""


class DatabaseConnectionError(EventAppError):
    """Kesalahan koneksi atau eksekusi database MySQL."""


class BackupPersistenceError(EventAppError):
    """Kesalahan saat proses backup atau restore file .pkl."""
