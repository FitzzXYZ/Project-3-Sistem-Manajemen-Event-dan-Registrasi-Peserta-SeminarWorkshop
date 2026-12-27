"""Class PersistenceObject untuk pengelolaan koleksi objek & backup/restore pickle.

Penerapan Koleksi Objek Persisten (Panduan Bagian D.5):
1. Menyimpan kumpulan objek hasil hidrasi MySQL (Event, Narasumber, Peserta, Registrasi, Kehadiran)
   di dalam koleksi Python (dictionary berisi list objek domain).
2. backup()  : Menserialisasi seluruh koleksi ke file biner .pkl menggunakan pickle.dump().
               File .pkl adalah salinan koleksi objek, bukan pengganti database MySQL.
3. restore() : Membaca file .pkl via pickle.load(), memvalidasi tag skema & tipe setiap objek,
               dan melempar BackupPersistenceError bila file hilang, rusak, atau salah format.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import pickle
from typing import Any

from models.event import Event
from models.exceptions import BackupPersistenceError
from models.kehadiran import Kehadiran
from models.narasumber import Narasumber
from models.registrasi import Registrasi
from models.user import Peserta


class PersistenceObject:
    """Mengelola koleksi objek domain di memori serta backup/restore ke file .pkl."""

    SCHEMA_TAG = "project3_event_pbo_v1"
    COLLECTION_TYPES: dict[str, type] = {
        "events": Event,
        "narasumber": Narasumber,
        "peserta": Peserta,
        "registrasi": Registrasi,
        "kehadiran": Kehadiran,
    }

    def __init__(self) -> None:
        self._koleksi: dict[str, list[Any]] = {k: [] for k in self.COLLECTION_TYPES}
        self._metadata: dict[str, Any] = {
            "schema_tag": self.SCHEMA_TAG,
            "updated_at": None,
            "source_file": None,
        }

    def muat_koleksi(
        self,
        events: list[Event],
        narasumber: list[Narasumber],
        peserta: list[Peserta],
        registrasi: list[Registrasi],
        kehadiran: list[Kehadiran],
    ) -> None:
        """Memuat koleksi objek hasil hidrasi MySQL ke dictionary koleksi internal."""
        kandidat = {
            "events": list(events),
            "narasumber": list(narasumber),
            "peserta": list(peserta),
            "registrasi": list(registrasi),
            "kehadiran": list(kehadiran),
        }
        self._validasi_struktur_koleksi(kandidat)
        self._koleksi = kandidat
        self._metadata["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._metadata["source_file"] = None

    def _validasi_struktur_koleksi(self, kandidat: Any) -> None:
        # Validasi ketat memastikan setiap item hasil restore benar-benar objek class domain.
        if not isinstance(kandidat, dict):
            raise BackupPersistenceError("Format koleksi objek tidak valid (harus berupa dictionary).")
        for key, expected_cls in self.COLLECTION_TYPES.items():
            if key not in kandidat or not isinstance(kandidat[key], list):
                raise BackupPersistenceError(
                    f"Koleksi backup tidak lengkap atau rusak pada bagian '{key}'."
                )
            for item in kandidat[key]:
                if not isinstance(item, expected_cls):
                    raise BackupPersistenceError(
                        f"Tipe objek tidak cocok pada koleksi '{key}': ditemukan {type(item).__name__}, "
                        f"seharusnya {expected_cls.__name__}."
                    )

    def ambil_koleksi(self, nama: str) -> list[Any]:
        if nama not in self._koleksi:
            raise BackupPersistenceError(f"Nama koleksi tidak dikenal: {nama}")
        return list(self._koleksi[nama])

    def semua_koleksi(self) -> dict[str, list[Any]]:
        return {k: list(v) for k, v in self._koleksi.items()}

    def metadata(self) -> dict[str, Any]:
        return dict(self._metadata)

    def ringkasan_jumlah(self) -> dict[str, int]:
        return {k: len(v) for k, v in self._koleksi.items()}

    def backup(self, file_path: str | Path) -> Path:
        """Serialisasi koleksi objek ke file .pkl menggunakan pickle."""
        target = Path(file_path)
        if target.suffix.lower() != ".pkl":
            target = target.with_suffix(".pkl")
        payload = {
            "schema_tag": self.SCHEMA_TAG,
            "backed_up_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "collections": self.semua_koleksi(),
        }
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("wb") as fh:
                pickle.dump(payload, fh, protocol=pickle.HIGHEST_PROTOCOL)
        except (OSError, pickle.PicklingError) as exc:
            raise BackupPersistenceError(f"Gagal menyimpan file backup '{target}': {exc}") from exc
        self._metadata["updated_at"] = payload["backed_up_at"]
        self._metadata["source_file"] = str(target)
        return target

    def restore(self, file_path: str | Path) -> dict[str, list[Any]]:
        """Membaca kembali file .pkl, memvalidasi format & tipe objek, dan memuat ke koleksi."""
        source = Path(file_path)
        if not source.exists() or not source.is_file():
            raise BackupPersistenceError(f"File backup tidak ditemukan: {source}")

        try:
            with source.open("rb") as fh:
                # Hanya baca file backup lokal tepercaya yang dipilih langsung oleh pengguna.
                payload = pickle.load(fh)
        except (OSError, EOFError, pickle.UnpicklingError, AttributeError, ValueError, TypeError) as exc:
            raise BackupPersistenceError(
                f"File backup '{source.name}' rusak atau bukan file pickle yang valid: {exc}"
            ) from exc

        if not isinstance(payload, dict) or payload.get("schema_tag") != self.SCHEMA_TAG:
            raise BackupPersistenceError(
                f"Format file backup '{source.name}' tidak sesuai dengan skema aplikasi Project 3."
            )

        koleksi = payload.get("collections")
        self._validasi_struktur_koleksi(koleksi)
        self._koleksi = {k: list(v) for k, v in koleksi.items()}
        self._metadata = {
            "schema_tag": self.SCHEMA_TAG,
            "updated_at": payload.get("backed_up_at"),
            "source_file": str(source),
        }
        return self.semua_koleksi()
