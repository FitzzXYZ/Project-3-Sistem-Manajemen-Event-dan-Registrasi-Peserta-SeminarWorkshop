"""Unit tests untuk memverifikasi seluruh konsep OOP, aturan bisnis, exception, assertion, dan pickle.

Dapat dijalankan kapan saja tanpa membutuhkan koneksi server MySQL:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import pickle
import sys
import tempfile
from types import SimpleNamespace
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.connection import _format_mysql_error
from models.event import Event
from models.exceptions import (
    AuthenticationError,
    AuthorizationError,
    BackupPersistenceError,
    DatabaseConnectionError,
    DuplicateRegistrationError,
    EventAppError,
    EventNotFoundError,
    IntegrityConstraintError,
    InvalidDateError,
    QuotaFullError,
    UnpaidAttendanceError,
    ValidationError,
)
from models.kehadiran import Kehadiran
from models.narasumber import Narasumber
from models.persistence import PersistenceObject
from models.registrasi import Registrasi
from models.user import Admin, Panitia, Peserta, User, hash_password, verify_password


class TestUserOOPHierarchy(unittest.TestCase):
    """Uji Abstraction, Inheritance, Polymorphism, dan Encapsulation pada User."""

    def test_user_is_abstract_cannot_instantiate(self) -> None:
        with self.assertRaises(TypeError):
            User(1, "u", "Nama", "u@example.com", "0812", "Admin")  # type: ignore[abstract]

    def test_inheritance_and_polymorphism(self) -> None:
        admin = Admin(1, "adm", "Ahmad", "adm@ex.com", "0811", jabatan="Koordinator")
        panitia = Panitia(2, "pnt", "Siti", "pnt@ex.com", "0812", divisi="Registrasi")
        peserta = Peserta(3, "pst", "Budi", "pst@ex.com", "0813", instansi="UNIMUS")

        for obj in (admin, panitia, peserta):
            self.assertIsInstance(obj, User)

        # Polymorphism: output deskripsi_peran() dan tampilkan_menu() berbeda tiap subclass.
        self.assertNotEqual(admin.deskripsi_peran(), panitia.deskripsi_peran())
        self.assertNotEqual(panitia.deskripsi_peran(), peserta.deskripsi_peran())
        self.assertIn("users", admin.tampilkan_menu())
        self.assertNotIn("users", panitia.tampilkan_menu())
        self.assertIn("katalog_event", peserta.tampilkan_menu())
        self.assertTrue(admin.boleh_sync_backup())
        self.assertFalse(panitia.boleh_sync_backup())
        self.assertFalse(peserta.boleh_kelola_event())

    def test_password_hashing_and_profile_encapsulation(self) -> None:
        h = hash_password("rahasia123")
        self.assertTrue(verify_password("rahasia123", h))
        self.assertFalse(verify_password("salah123", h))

        peserta = Peserta(1, "budi", "Budi", "budi@ex.com", "0812")
        peserta.ubah_profil("Budi Santoso", "budi.s@ex.com", "08570001")
        self.assertEqual(peserta.nama, "Budi Santoso")
        with self.assertRaises(ValidationError):
            peserta.ubah_profil("Budi", "email-tidak-valid", "0812")
        with self.assertRaises(ValidationError):
            peserta.set_password("123")


class TestEventRegistrasiKehadiran(unittest.TestCase):
    """Uji aturan bisnis Event, kuota, tanggal, Registrasi, Pembayaran, Kehadiran, dan Assertion."""

    def _make_event(self, kuota: int = 2, biaya: float = 50000.0, status: str = "Terjadwal") -> Event:
        return Event(
            id_event=10,
            judul="Workshop Python OOP",
            kategori="Workshop",
            tanggal_mulai="2027-02-10 09:00",
            tanggal_selesai="2027-02-10 12:00",
            lokasi="Lab Komputer 1",
            kuota=kuota,
            biaya=biaya,
            status=status,
        )

    def test_invalid_date_raises_exception(self) -> None:
        with self.assertRaises(InvalidDateError):
            Event(1, "Ev", "Seminar", "10-02-2027", "2027-02-10 12:00", "Aula", 10)
        with self.assertRaises(InvalidDateError):
            Event(1, "Ev", "Seminar", "2027-02-10 14:00", "2027-02-10 12:00", "Aula", 10)

    def test_quota_encapsulation_and_full_exception(self) -> None:
        ev = self._make_event(kuota=2)
        self.assertEqual(ev.sisa_kuota(), 2)
        ev.tambah_pendaftar()
        ev.tambah_pendaftar()
        self.assertEqual(ev.sisa_kuota(), 0)
        self.assertTrue(ev.is_penuh())
        with self.assertRaises(QuotaFullError):
            ev.tambah_pendaftar()

        # Tidak boleh memperkecil kuota di bawah jumlah pendaftar aktif
        with self.assertRaises(ValidationError):
            ev.ubah_kuota(1)

        ev.kurangi_pendaftar()
        self.assertEqual(ev.sisa_kuota(), 1)
        ev.ubah_kuota(1)
        self.assertEqual(ev.kuota, 1)

    def test_payment_and_unpaid_attendance_blocked(self) -> None:
        ev_paid = self._make_event(kuota=5, biaya=75000.0)
        peserta = Peserta(3, "budi", "Budi", "budi@ex.com", "0812")
        reg = Registrasi.buat_baru(ev_paid, peserta, "REG-TEST-01")
        reg = Registrasi(
            id_registrasi=99,
            kode_registrasi=reg.kode_registrasi,
            id_event=reg.id_event,
            id_peserta=reg.id_peserta,
            status_registrasi=reg.status_registrasi,
            status_pembayaran=reg.status_pembayaran,
            nominal_bayar=reg.nominal_bayar,
        )
        self.assertEqual(reg.status_pembayaran, "Unpaid")
        self.assertFalse(reg.is_lunas())

        kh = Kehadiran(id_kehadiran=1, id_registrasi=99)
        # Hadir ditolak sebelum lunas
        with self.assertRaises(UnpaidAttendanceError):
            kh.catat_kehadiran("Hadir", reg, catatan="Belum bayar", dicatat_oleh=2)

        # Tidak Hadir tetap boleh dicatat
        kh.catat_kehadiran("Tidak Hadir", reg, catatan="Absen", dicatat_oleh=2)
        self.assertEqual(kh.status_kehadiran, "Tidak Hadir")
        self.assertIsNone(kh.waktu_checkin)

        # Konfirmasi bayar -> kini Hadir diperbolehkan
        reg.konfirmasi_pembayaran("QRIS")
        self.assertTrue(reg.is_lunas())
        kh.catat_kehadiran("Hadir", reg, catatan="Check-in sukses", dicatat_oleh=2)
        self.assertEqual(kh.status_kehadiran, "Hadir")
        self.assertIsNotNone(kh.waktu_checkin)

    def test_free_event_immediately_lunas(self) -> None:
        ev_free = self._make_event(kuota=10, biaya=0.0)
        peserta = Peserta(4, "dewi", "Dewi", "dewi@ex.com", "0812")
        reg = Registrasi.buat_baru(ev_free, peserta, "REG-FREE-01")
        self.assertEqual(reg.status_pembayaran, "Free")
        self.assertTrue(reg.is_lunas())
        with self.assertRaises(ValidationError):
            reg.konfirmasi_pembayaran("Tunai")


class TestPersistenceObjectPickle(unittest.TestCase):
    """Uji Koleksi Objek Persisten: backup, restore, serta exception file hilang/rusak/format salah."""

    def test_backup_and_restore_roundtrip(self) -> None:
        ns = Narasumber(1, "Dr. Hendra", "OOP Architecture", "hendra@ex.com", "0811", "UNIMUS")
        ev = Event(
            1,
            "Seminar OOP",
            "Seminar",
            datetime(2027, 1, 15, 9, 0),
            datetime(2027, 1, 15, 12, 0),
            "Aula",
            50,
            0.0,
            daftar_narasumber=[ns],
        )
        ps = Peserta(3, "peserta1", "Budi", "budi@ex.com", "0857", instansi="UNIMUS")
        reg = Registrasi(1, "REG-001", 1, 3, status_pembayaran="Free", nominal_bayar=0.0, judul_event=ev.judul, nama_peserta=ps.nama)
        kh = Kehadiran(1, 1, status_kehadiran="Hadir", waktu_checkin=datetime(2027, 1, 15, 9, 5), kode_registrasi="REG-001", judul_event=ev.judul, nama_peserta=ps.nama)

        po = PersistenceObject()
        po.muat_koleksi([ev], [ns], [ps], [reg], [kh])

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "backup_test.pkl"
            saved_path = po.backup(target)
            self.assertTrue(saved_path.exists())

            restored_po = PersistenceObject()
            restored = restored_po.restore(saved_path)
            self.assertEqual(len(restored["events"]), 1)
            self.assertEqual(restored["events"][0].judul, "Seminar OOP")
            self.assertEqual(restored["narasumber"][0].nama, "Dr. Hendra")
            self.assertEqual(restored["peserta"][0].instansi, "UNIMUS")
            self.assertEqual(restored["registrasi"][0].kode_registrasi, "REG-001")
            self.assertEqual(restored["kehadiran"][0].status_kehadiran, "Hadir")

    def test_restore_missing_corrupted_and_invalid_format(self) -> None:
        po = PersistenceObject()
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)

            # 1. File tidak ditemukan
            with self.assertRaises(BackupPersistenceError):
                po.restore(tmp_dir / "tidak_ada.pkl")

            # 2. File rusak / bukan pickle
            corrupt = tmp_dir / "rusak.pkl"
            corrupt.write_bytes(b"bukan-data-pickle-yang-valid-123456")
            with self.assertRaises(BackupPersistenceError):
                po.restore(corrupt)

            # 3. File pickle valid tapi skema/tipe salah
            wrong_schema = tmp_dir / "salah_format.pkl"
            with wrong_schema.open("wb") as fh:
                pickle.dump({"schema_tag": "lain", "collections": {}}, fh)
            with self.assertRaises(BackupPersistenceError):
                po.restore(wrong_schema)


class TestEvaluasiOOPDan11Exception(unittest.TestCase):
    """Uji tambahan hasil evaluasi OOP: 11 custom exception, Narasumber, status, assertion, & __repr__."""

    def test_all_11_custom_exceptions_hierarchy_and_mysql_error_formatter(self) -> None:
        all_concrete = [
            ValidationError,
            InvalidDateError,
            EventNotFoundError,
            DuplicateRegistrationError,
            QuotaFullError,
            UnpaidAttendanceError,
            IntegrityConstraintError,
            AuthenticationError,
            AuthorizationError,
            DatabaseConnectionError,
            BackupPersistenceError,
        ]
        self.assertEqual(len(all_concrete), 11)
        for exc_cls in all_concrete:
            self.assertTrue(issubclass(exc_cls, EventAppError))
        self.assertTrue(issubclass(InvalidDateError, ValidationError))

        self.assertIn("username atau password salah", _format_mysql_error(SimpleNamespace(errno=1045, msg="denied")).lower())
        self.assertIn("database belum ditemukan", _format_mysql_error(SimpleNamespace(errno=1049, msg="unknown db")).lower())
        self.assertIn("tidak dapat terhubung", _format_mysql_error(SimpleNamespace(errno=2003, msg="refused")).lower())

    def test_narasumber_encapsulation_and_deduplication(self) -> None:
        ns = Narasumber(1, "Dr. Rina", "AI", "rina@unimus.ac.id", "081234", "UNIMUS")
        ns.kaitkan_event(10, "Seminar AI")
        ns.kaitkan_event(10, "Seminar AI")  # Anti duplikat
        self.assertEqual(ns.event_ids, [10])
        self.assertEqual(ns.daftar_judul_event, ["Seminar AI"])

        ns.perbarui_profil("Dr. Rina Kusuma", "Machine Learning", "rina.k@unimus.ac.id", "081999", "FIKOMDIGI")
        self.assertEqual(ns.nama, "Dr. Rina Kusuma")
        with self.assertRaises(ValidationError):
            ns.perbarui_profil("Dr. Rina", "ML", "bukan-email", "0812")

    def test_event_status_and_registration_cancel_rules(self) -> None:
        ev = Event(1, "Workshop", "Workshop", "2027-04-01 09:00", "2027-04-01 12:00", "Lab", 5, 0.0)
        ev.ubah_status("Selesai")
        with self.assertRaises(ValidationError):
            ev.validasi_pendaftaran()
        with self.assertRaises(ValidationError):
            ev.ubah_status("StatusTidakValid")

        ev.ubah_status("Terjadwal")
        ps = Peserta(5, "citra", "Citra", "citra@ex.com", "0815")
        reg = Registrasi.buat_baru(ev, ps, "REG-C-01")
        reg.batalkan()
        self.assertFalse(reg.is_aktif())
        with self.assertRaises(ValidationError):
            reg.batalkan()

    def test_assertion_invariants_trigger_on_corrupted_internal_state(self) -> None:
        ev = Event(1, "Seminar", "Seminar", "2027-04-02 09:00", "2027-04-02 11:00", "Aula", 2, 0.0)
        ev._jumlah_pendaftar = 5  # Simulasi kerusakan invariant internal
        with self.assertRaises(AssertionError):
            ev._cek_invariant_kuota()

        reg = Registrasi(1, "REG-INV-01", 1, 3, status_pembayaran="Free", nominal_bayar=0.0)
        reg._nominal_bayar = 50000.0  # Free tidak boleh punya nominal > 0
        with self.assertRaises(AssertionError):
            reg._cek_invariant_pembayaran()

    def test_domain_models_repr_output(self) -> None:
        admin = Admin(1, "adm", "Ahmad", "adm@ex.com", "0811")
        ns = Narasumber(2, "Dr. Hendra", "OOP", "h@ex.com", "0812")
        ev = Event(3, "Seminar OOP", "Seminar", "2027-05-01 09:00", "2027-05-01 12:00", "Aula", 20)
        reg = Registrasi(4, "REG-01", 3, 5)
        kh = Kehadiran(6, 4)

        self.assertIn("Admin(", repr(admin))
        self.assertIn("Narasumber(", repr(ns))
        self.assertIn("Event(", repr(ev))
        self.assertIn("Registrasi(", repr(reg))
        self.assertIn("Kehadiran(", repr(kh))


if __name__ == "__main__":
    unittest.main()
