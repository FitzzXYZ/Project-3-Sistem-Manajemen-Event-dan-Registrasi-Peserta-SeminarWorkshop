"""Class Kehadiran untuk mencatat status hadir/tidak hadir peserta event.

Penerapan Konsep OOP di file ini:
- Association  : Berkolaborasi langsung dengan objek Registrasi pada catat_kehadiran().
- Encapsulation: Status kehadiran dan waktu check-in hanya diubah melalui method tervalidasi.
- Exception    : Event berbayar berstatus Unpaid otomatis ditolak via UnpaidAttendanceError.
- Assertion    : Memastikan waktu_checkin selalu terisi ketika status berubah menjadi Hadir.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from models.event import DATETIME_FMT
from models.exceptions import ValidationError
from models.registrasi import Registrasi

STATUS_KEHADIRAN_VALID = ("Belum Dicatat", "Hadir", "Tidak Hadir")


class Kehadiran:
    """Mencatat kehadiran peserta pada sebuah event berdasarkan objek Registrasi."""

    def __init__(
        self,
        id_kehadiran: int | None,
        id_registrasi: int,
        status_kehadiran: str = "Belum Dicatat",
        waktu_checkin: datetime | None = None,
        catatan: str = "",
        dicatat_oleh: int | None = None,
        id_event: int | None = None,
        id_peserta: int | None = None,
        kode_registrasi: str = "",
        judul_event: str = "",
        nama_peserta: str = "",
        status_pembayaran: str = "",
        status_registrasi: str = "Terdaftar",
    ) -> None:
        if status_kehadiran not in STATUS_KEHADIRAN_VALID:
            raise ValidationError(f"Status kehadiran tidak valid: {status_kehadiran}")
        self._id_kehadiran = id_kehadiran
        self._id_registrasi = int(id_registrasi)
        self._status_kehadiran = status_kehadiran
        self._waktu_checkin = waktu_checkin
        self._catatan = (catatan or "").strip()
        self._dicatat_oleh = dicatat_oleh

        self._id_event = id_event
        self._id_peserta = id_peserta
        self._kode_registrasi = kode_registrasi
        self._judul_event = judul_event
        self._nama_peserta = nama_peserta
        self._status_pembayaran = status_pembayaran
        self._status_registrasi = status_registrasi

    @property
    def id_kehadiran(self) -> int | None:
        return self._id_kehadiran

    @property
    def id_registrasi(self) -> int:
        return self._id_registrasi

    @property
    def status_kehadiran(self) -> str:
        return self._status_kehadiran

    @property
    def waktu_checkin(self) -> datetime | None:
        return self._waktu_checkin

    @property
    def catatan(self) -> str:
        return self._catatan

    @property
    def dicatat_oleh(self) -> int | None:
        return self._dicatat_oleh

    @property
    def id_event(self) -> int | None:
        return self._id_event

    @property
    def id_peserta(self) -> int | None:
        return self._id_peserta

    @property
    def kode_registrasi(self) -> str:
        return self._kode_registrasi

    @property
    def judul_event(self) -> str:
        return self._judul_event

    @property
    def nama_peserta(self) -> str:
        return self._nama_peserta

    @property
    def status_pembayaran(self) -> str:
        return self._status_pembayaran

    @property
    def status_registrasi(self) -> str:
        return self._status_registrasi

    def catat_kehadiran(
        self,
        status: str,
        registrasi: Registrasi,
        catatan: str = "",
        dicatat_oleh: int | None = None,
    ) -> None:
        """Encapsulation: mencatat kehadiran dengan validasi pembayaran & invariant."""
        if status not in ("Hadir", "Tidak Hadir"):
            raise ValidationError("Status pencatatan kehadiran harus 'Hadir' atau 'Tidak Hadir'.")
        if registrasi.id_registrasi != self._id_registrasi:
            raise ValidationError("Objek kehadiran tidak sesuai dengan ID registrasi.")
        if not registrasi.is_aktif():
            raise ValidationError("Tidak dapat mencatat kehadiran untuk registrasi yang dibatalkan.")
        if status == "Hadir":
            # Aturan bisnis Project 3: peserta event berbayar harus lunas sebelum check-in Hadir.
            registrasi.validasi_untuk_kehadiran()

        self._status_kehadiran = status
        self._waktu_checkin = datetime.now() if status == "Hadir" else None
        self._catatan = (catatan or "").strip()
        self._dicatat_oleh = dicatat_oleh

        # Assertion memeriksa konsistensi internal objek setelah validasi selesai.
        assert self._id_registrasi == registrasi.id_registrasi
        if self._status_kehadiran == "Hadir":
            assert self._waktu_checkin is not None and registrasi.is_lunas()

    def format_checkin(self) -> str:
        return self._waktu_checkin.strftime(DATETIME_FMT) if self._waktu_checkin else "-"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id_kehadiran": self._id_kehadiran,
            "id_registrasi": self._id_registrasi,
            "status_kehadiran": self._status_kehadiran,
            "waktu_checkin": self._waktu_checkin.strftime(DATETIME_FMT) if self._waktu_checkin else None,
            "catatan": self._catatan,
            "dicatat_oleh": self._dicatat_oleh,
        }

    @classmethod
    def from_record(cls, row: dict[str, Any]) -> Kehadiran:
        return cls(
            id_kehadiran=row.get("id_kehadiran"),
            id_registrasi=int(row["id_registrasi"]),
            status_kehadiran=row.get("status_kehadiran", "Belum Dicatat"),
            waktu_checkin=row.get("waktu_checkin"),
            catatan=row.get("catatan") or "",
            dicatat_oleh=row.get("dicatat_oleh"),
            id_event=row.get("id_event"),
            id_peserta=row.get("id_peserta"),
            kode_registrasi=row.get("kode_registrasi") or "",
            judul_event=row.get("judul_event") or "",
            nama_peserta=row.get("nama_peserta") or "",
            status_pembayaran=row.get("status_pembayaran") or "",
            status_registrasi=row.get("status_registrasi") or "Terdaftar",
        )

    def __repr__(self) -> str:
        return (
            f"Kehadiran(id={self._id_kehadiran}, reg_id={self._id_registrasi}, "
            f"status={self._status_kehadiran!r})"
        )
