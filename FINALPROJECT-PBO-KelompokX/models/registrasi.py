"""Class Registrasi untuk relasi peserta-event dan pembayaran simulasi.

Penerapan Konsep OOP di file ini:
- Encapsulation: Status registrasi (Terdaftar/Dibatalkan) dan status pembayaran
                 (Free/Unpaid/Paid) hanya dapat diubah lewat method tervalidasi.
- Nilai Tambah : Pembayaran simulasi (Transfer Bank, QRIS, Tunai) dienkapsulasi di sini
                 agar jumlah class tetap tepat 11 sesuai struktur Panduan 3.2.
- Exception    : Menolak check-in 'Hadir' pada registrasi Unpaid via UnpaidAttendanceError.
- Assertion    : _cek_invariant_pembayaran() menjaga konsistensi nominal vs status bayar.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from models.event import DATETIME_FMT, Event
from models.exceptions import UnpaidAttendanceError, ValidationError
from models.user import Peserta

STATUS_REGISTRASI_VALID = ("Terdaftar", "Dibatalkan")
STATUS_PEMBAYARAN_VALID = ("Free", "Unpaid", "Paid")
METODE_PEMBAYARAN_VALID = ("Transfer Bank", "QRIS", "Tunai")


class Registrasi:
    """Mewakili pendaftaran seorang Peserta ke sebuah Event beserta status pembayarannya."""

    def __init__(
        self,
        id_registrasi: int | None,
        kode_registrasi: str,
        id_event: int,
        id_peserta: int,
        tanggal_daftar: datetime | None = None,
        status_registrasi: str = "Terdaftar",
        status_pembayaran: str = "Free",
        nominal_bayar: float = 0.0,
        metode_pembayaran: str | None = None,
        tanggal_bayar: datetime | None = None,
        judul_event: str = "",
        nama_peserta: str = "",
        email_peserta: str = "",
        tanggal_event: datetime | None = None,
    ) -> None:
        if status_registrasi not in STATUS_REGISTRASI_VALID:
            raise ValidationError(f"Status registrasi tidak valid: {status_registrasi}")
        if status_pembayaran not in STATUS_PEMBAYARAN_VALID:
            raise ValidationError(f"Status pembayaran tidak valid: {status_pembayaran}")
        nominal = round(float(nominal_bayar), 2)
        if nominal < 0:
            raise ValidationError("Nominal pembayaran tidak boleh negatif.")

        self._id_registrasi = id_registrasi
        self._kode_registrasi = (kode_registrasi or "").strip()
        if not self._kode_registrasi:
            raise ValidationError("Kode registrasi wajib diisi.")
        self._id_event = int(id_event)
        self._id_peserta = int(id_peserta)
        self._tanggal_daftar = tanggal_daftar or datetime.now()
        self._status_registrasi = status_registrasi
        self._status_pembayaran = status_pembayaran
        self._nominal_bayar = nominal
        self._metode_pembayaran = metode_pembayaran
        self._tanggal_bayar = tanggal_bayar

        self._judul_event = judul_event
        self._nama_peserta = nama_peserta
        self._email_peserta = email_peserta
        self._tanggal_event = tanggal_event
        self._cek_invariant_pembayaran()

    def _cek_invariant_pembayaran(self) -> None:
        # Assertion internal: memastikan status pembayaran selalu selaras dengan nominal.
        assert self._nominal_bayar >= 0, "Invariant nominal pembayaran negatif."
        if self._status_pembayaran == "Free":
            assert self._nominal_bayar == 0.0, "Status Free harus memiliki nominal 0."
        elif self._status_pembayaran == "Paid":
            assert self._nominal_bayar > 0.0, "Status Paid harus memiliki nominal > 0."

    @classmethod
    def buat_baru(cls, event: Event, peserta: Peserta, kode_registrasi: str) -> Registrasi:
        """Factory method: otomatis menentukan status Free (gratis) atau Unpaid (berbayar)."""
        if event.id_event is None or peserta.id_user is None:
            raise ValidationError("Event dan Peserta harus sudah tersimpan di database.")
        event.validasi_pendaftaran()
        status_bayar = "Free" if event.is_gratis() else "Unpaid"
        return cls(
            id_registrasi=None,
            kode_registrasi=kode_registrasi,
            id_event=event.id_event,
            id_peserta=peserta.id_user,
            tanggal_daftar=datetime.now(),
            status_registrasi="Terdaftar",
            status_pembayaran=status_bayar,
            nominal_bayar=0.0 if event.is_gratis() else event.biaya,
            judul_event=event.judul,
            nama_peserta=peserta.nama,
            email_peserta=peserta.email,
            tanggal_event=event.tanggal_mulai,
        )

    @property
    def id_registrasi(self) -> int | None:
        return self._id_registrasi

    @property
    def kode_registrasi(self) -> str:
        return self._kode_registrasi

    @property
    def id_event(self) -> int:
        return self._id_event

    @property
    def id_peserta(self) -> int:
        return self._id_peserta

    @property
    def tanggal_daftar(self) -> datetime:
        return self._tanggal_daftar

    @property
    def status_registrasi(self) -> str:
        return self._status_registrasi

    @property
    def status_pembayaran(self) -> str:
        return self._status_pembayaran

    @property
    def nominal_bayar(self) -> float:
        return self._nominal_bayar

    @property
    def metode_pembayaran(self) -> str | None:
        return self._metode_pembayaran

    @property
    def tanggal_bayar(self) -> datetime | None:
        return self._tanggal_bayar

    @property
    def judul_event(self) -> str:
        return self._judul_event

    @property
    def nama_peserta(self) -> str:
        return self._nama_peserta

    @property
    def email_peserta(self) -> str:
        return self._email_peserta

    @property
    def tanggal_event(self) -> datetime | None:
        return self._tanggal_event

    def is_aktif(self) -> bool:
        return self._status_registrasi == "Terdaftar"

    def is_lunas(self) -> bool:
        return self._status_pembayaran in ("Free", "Paid")

    def konfirmasi_pembayaran(
        self, metode: str, tanggal_bayar: datetime | None = None
    ) -> None:
        """Encapsulation: memvalidasi dan mengubah status pembayaran dari Unpaid ke Paid."""
        if not self.is_aktif():
            raise ValidationError("Registrasi yang sudah dibatalkan tidak dapat dibayar.")
        if self._status_pembayaran == "Free":
            raise ValidationError("Event ini gratis sehingga tidak memerlukan pembayaran.")
        if self._status_pembayaran == "Paid":
            raise ValidationError("Pembayaran registrasi ini sudah berstatus Paid.")
        if metode not in METODE_PEMBAYARAN_VALID:
            raise ValidationError(
                f"Metode pembayaran tidak valid. Pilihan: {', '.join(METODE_PEMBAYARAN_VALID)}."
            )

        self._status_pembayaran = "Paid"
        self._metode_pembayaran = metode
        self._tanggal_bayar = tanggal_bayar or datetime.now()
        self._cek_invariant_pembayaran()
        assert self._metode_pembayaran in METODE_PEMBAYARAN_VALID
        assert self._tanggal_bayar is not None

    def batalkan(self) -> None:
        """Encapsulation: membatalkan registrasi aktif."""
        if not self.is_aktif():
            raise ValidationError("Registrasi sudah berstatus Dibatalkan.")
        self._status_registrasi = "Dibatalkan"

    def validasi_untuk_kehadiran(self) -> None:
        """Aturan bisnis: kehadiran 'Hadir' mewajibkan registrasi aktif & pembayaran lunas."""
        if not self.is_aktif():
            raise ValidationError("Peserta dengan registrasi dibatalkan tidak dapat dicatat Hadir.")
        if not self.is_lunas():
            raise UnpaidAttendanceError(
                f"Pembayaran registrasi {self._kode_registrasi} masih berstatus Unpaid. "
                "Konfirmasi pembayaran terlebih dahulu sebelum mencatat Hadir."
            )

    def format_nominal(self) -> str:
        if self._nominal_bayar == 0.0:
            return "Gratis"
        return f"Rp {self._nominal_bayar:,.0f}".replace(",", ".")

    def format_tanggal_daftar(self) -> str:
        return self._tanggal_daftar.strftime(DATETIME_FMT)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id_registrasi": self._id_registrasi,
            "kode_registrasi": self._kode_registrasi,
            "id_event": self._id_event,
            "id_peserta": self._id_peserta,
            "tanggal_daftar": self._tanggal_daftar.strftime(DATETIME_FMT),
            "status_registrasi": self._status_registrasi,
            "status_pembayaran": self._status_pembayaran,
            "nominal_bayar": self._nominal_bayar,
            "metode_pembayaran": self._metode_pembayaran,
            "tanggal_bayar": self._tanggal_bayar.strftime(DATETIME_FMT) if self._tanggal_bayar else None,
        }

    @classmethod
    def from_record(cls, row: dict[str, Any]) -> Registrasi:
        return cls(
            id_registrasi=row.get("id_registrasi"),
            kode_registrasi=row["kode_registrasi"],
            id_event=int(row["id_event"]),
            id_peserta=int(row["id_peserta"]),
            tanggal_daftar=row.get("tanggal_daftar"),
            status_registrasi=row.get("status_registrasi", "Terdaftar"),
            status_pembayaran=row.get("status_pembayaran", "Free"),
            nominal_bayar=float(row.get("nominal_bayar", 0.0)),
            metode_pembayaran=row.get("metode_pembayaran"),
            tanggal_bayar=row.get("tanggal_bayar"),
            judul_event=row.get("judul_event") or "",
            nama_peserta=row.get("nama_peserta") or "",
            email_peserta=row.get("email_peserta") or "",
            tanggal_event=row.get("tanggal_event"),
        )

    def __repr__(self) -> str:
        return (
            f"Registrasi(kode={self._kode_registrasi!r}, "
            f"status={self._status_registrasi!r}, bayar={self._status_pembayaran!r})"
        )
