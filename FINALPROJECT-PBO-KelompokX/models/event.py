"""Class Event untuk menyimpan detail seminar/workshop, kuota, dan narasumber.

Penerapan Konsep OOP di file ini:
- Encapsulation: Kuota, status event, dan jumlah pendaftar tidak diubah bebas dari luar,
  melainkan melalui tambah_pendaftar(), kurangi_pendaftar(), ubah_kuota(), dan ubah_status().
- Exception    : Tanggal tidak valid melempar InvalidDateError; kuota penuh melempar QuotaFullError.
- Assertion    : _cek_invariant_kuota() memastikan konsistensi internal 0 <= pendaftar <= kuota
                 setelah validasi aturan bisnis selesai dijalankan.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from models.exceptions import InvalidDateError, QuotaFullError, ValidationError
from models.narasumber import Narasumber

KATEGORI_VALID = ("Seminar", "Workshop", "Pelatihan")
STATUS_EVENT_VALID = ("Terjadwal", "Berlangsung", "Selesai", "Dibatalkan")
DATETIME_FMT = "%Y-%m-%d %H:%M"


def parse_datetime(value: datetime | str, label: str = "Tanggal") -> datetime:
    """Konversi string tanggal ke datetime atau lempar InvalidDateError."""
    if isinstance(value, datetime):
        return value.replace(second=0, microsecond=0)
    if not isinstance(value, str) or not value.strip():
        raise InvalidDateError(f"{label} wajib diisi dengan format YYYY-MM-DD HH:MM.")
    raw = value.strip()
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M"):
        try:
            return datetime.strptime(raw, fmt).replace(second=0, microsecond=0)
        except ValueError:
            continue
    raise InvalidDateError(
        f"{label} '{raw}' tidak valid. Gunakan format YYYY-MM-DD HH:MM (contoh: 2026-11-20 09:00)."
    )


class Event:
    """Mewakili kegiatan seminar, workshop, atau pelatihan beserta kontrol kuotanya."""

    def __init__(
        self,
        id_event: int | None,
        judul: str,
        kategori: str,
        tanggal_mulai: datetime | str,
        tanggal_selesai: datetime | str,
        lokasi: str,
        kuota: int,
        biaya: float = 0.0,
        status: str = "Terjadwal",
        deskripsi: str = "",
        jumlah_pendaftar: int = 0,
        daftar_narasumber: list[Narasumber] | None = None,
        created_by: int | None = None,
    ) -> None:
        self._id_event = id_event
        self._judul = self._validasi_teks(judul, "Judul event")
        if kategori not in KATEGORI_VALID:
            raise ValidationError(f"Kategori event harus salah satu dari: {', '.join(KATEGORI_VALID)}.")
        self._kategori = kategori

        mulai = parse_datetime(tanggal_mulai, "Tanggal mulai")
        selesai = parse_datetime(tanggal_selesai, "Tanggal selesai")
        if selesai < mulai:
            raise InvalidDateError("Tanggal selesai tidak boleh lebih awal dari tanggal mulai.")
        self._tanggal_mulai = mulai
        self._tanggal_selesai = selesai

        self._lokasi = self._validasi_teks(lokasi, "Lokasi event")

        try:
            kuota_int = int(kuota)
        except (TypeError, ValueError) as exc:
            raise ValidationError("Kuota harus berupa bilangan bulat positif.") from exc
        if kuota_int <= 0:
            raise ValidationError("Kuota event harus lebih besar dari 0.")
        self._kuota = kuota_int

        try:
            biaya_float = float(biaya)
        except (TypeError, ValueError) as exc:
            raise ValidationError("Biaya event harus berupa angka (>= 0).") from exc
        if biaya_float < 0:
            raise ValidationError("Biaya event tidak boleh bernilai negatif.")
        self._biaya = round(biaya_float, 2)

        if status not in STATUS_EVENT_VALID:
            raise ValidationError(f"Status event harus salah satu dari: {', '.join(STATUS_EVENT_VALID)}.")
        self._status = status
        self._deskripsi = (deskripsi or "").strip()

        if jumlah_pendaftar < 0:
            raise ValidationError("Jumlah pendaftar tidak boleh negatif.")
        if jumlah_pendaftar > self._kuota:
            raise QuotaFullError(
                f"Jumlah pendaftar ({jumlah_pendaftar}) melebihi kuota event ({self._kuota})."
            )
        self._jumlah_pendaftar = int(jumlah_pendaftar)
        self._daftar_narasumber: list[Narasumber] = list(daftar_narasumber or [])
        self._created_by = created_by
        self._cek_invariant_kuota()

    @staticmethod
    def _validasi_teks(nilai: str, label: str) -> str:
        cleaned = (nilai or "").strip()
        if not cleaned:
            raise ValidationError(f"{label} wajib diisi.")
        return cleaned

    def _cek_invariant_kuota(self) -> None:
        # Konsep Assertion (Panduan D.2 & 3.3):
        # Aturan kuota penuh ditegakkan lewat Exception (validasi_pendaftaran);
        # assert di sini hanya memeriksa invariant internal setelah state diperbarui.
        assert 0 <= self._jumlah_pendaftar <= self._kuota, (
            f"Invariant kuota dilanggar: pendaftar={self._jumlah_pendaftar}, kuota={self._kuota}"
        )

    @property
    def id_event(self) -> int | None:
        return self._id_event

    @property
    def judul(self) -> str:
        return self._judul

    @property
    def kategori(self) -> str:
        return self._kategori

    @property
    def tanggal_mulai(self) -> datetime:
        return self._tanggal_mulai

    @property
    def tanggal_selesai(self) -> datetime:
        return self._tanggal_selesai

    @property
    def lokasi(self) -> str:
        return self._lokasi

    @property
    def kuota(self) -> int:
        return self._kuota

    @property
    def biaya(self) -> float:
        return self._biaya

    @property
    def status(self) -> str:
        return self._status

    @property
    def deskripsi(self) -> str:
        return self._deskripsi

    @property
    def jumlah_pendaftar(self) -> int:
        return self._jumlah_pendaftar

    @property
    def daftar_narasumber(self) -> list[Narasumber]:
        return list(self._daftar_narasumber)

    @property
    def created_by(self) -> int | None:
        return self._created_by

    def sisa_kuota(self) -> int:
        return self._kuota - self._jumlah_pendaftar

    def is_gratis(self) -> bool:
        return self._biaya == 0.0

    def is_penuh(self) -> bool:
        return self.sisa_kuota() <= 0

    def validasi_pendaftaran(self) -> None:
        """Validasi aturan bisnis sebelum menambah pendaftar baru."""
        if self._status != "Terjadwal":
            raise ValidationError(
                f"Pendaftaran ditutup karena event '{self._judul}' berstatus '{self._status}'."
            )
        if self.sisa_kuota() <= 0:
            raise QuotaFullError(
                f"Kuota event '{self._judul}' sudah penuh ({self._jumlah_pendaftar}/{self._kuota})."
            )

    def tambah_pendaftar(self) -> None:
        """Encapsulation: menambah jumlah pendaftar dengan validasi kuota & cek assertion."""
        self.validasi_pendaftaran()
        self._jumlah_pendaftar += 1
        self._cek_invariant_kuota()

    def kurangi_pendaftar(self) -> None:
        """Encapsulation: mengurangi jumlah pendaftar saat registrasi dibatalkan/dihapus."""
        if self._jumlah_pendaftar <= 0:
            raise ValidationError("Jumlah pendaftar sudah 0, tidak dapat dikurangi lagi.")
        self._jumlah_pendaftar -= 1
        self._cek_invariant_kuota()

    def ubah_kuota(self, kuota_baru: int) -> None:
        """Encapsulation: menolak kuota baru jika lebih kecil dari pendaftar aktif saat ini."""
        if kuota_baru <= 0:
            raise ValidationError("Kuota baru harus lebih besar dari 0.")
        if kuota_baru < self._jumlah_pendaftar:
            raise ValidationError(
                f"Kuota baru ({kuota_baru}) tidak boleh lebih kecil dari jumlah pendaftar aktif ({self._jumlah_pendaftar})."
            )
        self._kuota = int(kuota_baru)
        self._cek_invariant_kuota()

    def ubah_status(self, status_baru: str) -> None:
        if status_baru not in STATUS_EVENT_VALID:
            raise ValidationError(
                f"Status event tidak valid. Pilihan: {', '.join(STATUS_EVENT_VALID)}."
            )
        self._status = status_baru

    def atur_narasumber(self, daftar: list[Narasumber]) -> None:
        for item in daftar:
            if not isinstance(item, Narasumber):
                raise ValidationError("Daftar narasumber harus berisi objek Narasumber.")
        self._daftar_narasumber = list(daftar)

    def nama_narasumber_ringkas(self) -> str:
        if not self._daftar_narasumber:
            return "-"
        return ", ".join(n.nama for n in self._daftar_narasumber)

    def format_biaya(self) -> str:
        if self.is_gratis():
            return "Gratis"
        return f"Rp {self._biaya:,.0f}".replace(",", ".")

    def format_jadwal(self) -> str:
        return f"{self._tanggal_mulai.strftime(DATETIME_FMT)} s/d {self._tanggal_selesai.strftime('%H:%M')}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id_event": self._id_event,
            "judul": self._judul,
            "kategori": self._kategori,
            "tanggal_mulai": self._tanggal_mulai.strftime(DATETIME_FMT),
            "tanggal_selesai": self._tanggal_selesai.strftime(DATETIME_FMT),
            "lokasi": self._lokasi,
            "kuota": self._kuota,
            "biaya": self._biaya,
            "status": self._status,
            "deskripsi": self._deskripsi,
            "jumlah_pendaftar": self._jumlah_pendaftar,
            "narasumber_ids": [n.id_narasumber for n in self._daftar_narasumber if n.id_narasumber],
        }

    @classmethod
    def from_record(
        cls,
        row: dict[str, Any],
        daftar_narasumber: list[Narasumber] | None = None,
    ) -> Event:
        return cls(
            id_event=row.get("id_event"),
            judul=row["judul"],
            kategori=row["kategori"],
            tanggal_mulai=row["tanggal_mulai"],
            tanggal_selesai=row["tanggal_selesai"],
            lokasi=row["lokasi"],
            kuota=int(row["kuota"]),
            biaya=float(row.get("biaya", 0.0)),
            status=row.get("status", "Terjadwal"),
            deskripsi=row.get("deskripsi") or "",
            jumlah_pendaftar=int(row.get("jumlah_pendaftar", 0)),
            daftar_narasumber=daftar_narasumber or [],
            created_by=row.get("created_by"),
        )

    def __repr__(self) -> str:
        return (
            f"Event(id={self._id_event}, judul={self._judul!r}, "
            f"terdaftar={self._jumlah_pendaftar}/{self._kuota})"
        )
