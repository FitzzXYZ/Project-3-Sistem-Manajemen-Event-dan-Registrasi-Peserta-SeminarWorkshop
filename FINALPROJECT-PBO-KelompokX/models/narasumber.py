"""Class Narasumber untuk data pembicara dan relasinya dengan Event.

Mewakili entitas pembicara yang terhubung Many-to-Many dengan Event melalui
tabel pivot event_narasumber (disimpan dalam koleksi _event_ids & _daftar_judul_event).
"""

from __future__ import annotations

from typing import Any

from models.exceptions import ValidationError


class Narasumber:
    """Menyimpan data narasumber serta keterkaitannya dengan event (Many-to-Many)."""

    def __init__(
        self,
        id_narasumber: int | None,
        nama: str,
        bidang_keahlian: str,
        email: str,
        telepon: str,
        instansi: str = "",
        event_ids: list[int] | None = None,
        daftar_judul_event: list[str] | None = None,
    ) -> None:
        self._id_narasumber = id_narasumber
        self._nama = self._validasi_teks(nama, "Nama narasumber")
        self._bidang_keahlian = self._validasi_teks(bidang_keahlian, "Bidang keahlian")
        self._email = self._validasi_email(email)
        self._telepon = self._validasi_teks(telepon, "Telepon narasumber")
        self._instansi = (instansi or "").strip()
        self._event_ids: list[int] = list(event_ids or [])
        self._daftar_judul_event: list[str] = list(daftar_judul_event or [])

    @staticmethod
    def _validasi_teks(nilai: str, label: str) -> str:
        cleaned = (nilai or "").strip()
        if not cleaned:
            raise ValidationError(f"{label} wajib diisi.")
        return cleaned

    @staticmethod
    def _validasi_email(email: str) -> str:
        cleaned = (email or "").strip()
        if not cleaned or "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValidationError("Format email narasumber tidak valid.")
        return cleaned

    @property
    def id_narasumber(self) -> int | None:
        return self._id_narasumber

    @property
    def nama(self) -> str:
        return self._nama

    @property
    def bidang_keahlian(self) -> str:
        return self._bidang_keahlian

    @property
    def instansi(self) -> str:
        return self._instansi

    @property
    def email(self) -> str:
        return self._email

    @property
    def telepon(self) -> str:
        return self._telepon

    @property
    def event_ids(self) -> list[int]:
        return list(self._event_ids)

    @property
    def daftar_judul_event(self) -> list[str]:
        return list(self._daftar_judul_event)

    def kaitkan_event(self, id_event: int, judul_event: str = "") -> None:
        """Menambahkan relasi event ke daftar keterkaitan narasumber tanpa duplikasi."""
        if id_event not in self._event_ids:
            self._event_ids.append(id_event)
        if judul_event and judul_event not in self._daftar_judul_event:
            self._daftar_judul_event.append(judul_event)

    def perbarui_profil(
        self,
        nama: str,
        bidang_keahlian: str,
        email: str,
        telepon: str,
        instansi: str = "",
    ) -> None:
        self._nama = self._validasi_teks(nama, "Nama narasumber")
        self._bidang_keahlian = self._validasi_teks(bidang_keahlian, "Bidang keahlian")
        self._email = self._validasi_email(email)
        self._telepon = self._validasi_teks(telepon, "Telepon narasumber")
        self._instansi = (instansi or "").strip()

    def ringkasan(self) -> str:
        asal = f" ({self._instansi})" if self._instansi else ""
        return f"{self._nama}{asal} — {self._bidang_keahlian}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id_narasumber": self._id_narasumber,
            "nama": self._nama,
            "bidang_keahlian": self._bidang_keahlian,
            "instansi": self._instansi,
            "email": self._email,
            "telepon": self._telepon,
            "event_ids": list(self._event_ids),
        }

    @classmethod
    def from_record(cls, row: dict[str, Any]) -> Narasumber:
        return cls(
            id_narasumber=row.get("id_narasumber"),
            nama=row["nama"],
            bidang_keahlian=row["bidang_keahlian"],
            email=row["email"],
            telepon=row["telepon"],
            instansi=row.get("instansi") or "",
            event_ids=row.get("event_ids") or [],
            daftar_judul_event=row.get("daftar_judul_event") or [],
        )

    def __repr__(self) -> str:
        return f"Narasumber(id={self._id_narasumber}, nama={self._nama!r}, bidang={self._bidang_keahlian!r})"
