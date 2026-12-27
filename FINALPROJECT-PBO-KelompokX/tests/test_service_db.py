"""Integration tests untuk EventService + DatabaseConnection terhadap MySQL test database.

Menggunakan database terpisah (db_event_seminar_test) agar data utama aplikasi tetap aman.
Akan otomatis di-skip bila kredensial MySQL lokal pada file .env belum dikonfigurasi.
"""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.connection import DEFAULT_SCHEMA_PATH, DatabaseConnection
from models.exceptions import (
    DuplicateRegistrationError,
    IntegrityConstraintError,
    QuotaFullError,
    UnpaidAttendanceError,
)
from models.persistence import PersistenceObject
from models.user import Admin, Panitia, Peserta
from services.event_service import EventService

TEST_DB_NAME = "db_event_seminar_test"


class TestEventServiceMySQL(unittest.TestCase):
    """Uji end-to-end CRUD, transaksi, aturan bisnis, dan sync restore pada MySQL terpisah."""

    db: DatabaseConnection
    service: EventService

    @classmethod
    def setUpClass(cls) -> None:
        cls.db = DatabaseConnection(database=TEST_DB_NAME)
        ok, msg = cls.db.test_connection(use_database=False)
        if not ok:
            raise unittest.SkipTest(
                f"Lewati integration test MySQL (konfigurasikan kredensial lokal di .env): {msg}"
            )
        cls.db.initialize_schema(DEFAULT_SCHEMA_PATH, target_database=TEST_DB_NAME)
        cls.service = EventService(cls.db)

    @classmethod
    def tearDownClass(cls) -> None:
        ok, _ = cls.db.test_connection(use_database=False)
        if ok:
            conn = cls.db.get_connection(use_database=False)
            cur = conn.cursor()
            try:
                cur.execute(f"DROP DATABASE IF EXISTS {TEST_DB_NAME}")
                conn.commit()
            finally:
                cur.close()
                conn.close()

    def setUp(self) -> None:
        self.db.initialize_schema(DEFAULT_SCHEMA_PATH, target_database=TEST_DB_NAME)
        self.admin = self.service.authenticate("admin", "admin123")
        self.panitia = self.service.authenticate("panitia", "panitia123")
        self.peserta1 = self.service.authenticate("peserta1", "peserta123")
        self.assertIsInstance(self.admin, Admin)
        self.assertIsInstance(self.panitia, Panitia)
        self.assertIsInstance(self.peserta1, Peserta)

    def test_event_crud_many_to_many_and_delete_protection(self) -> None:
        ev = self.service.create_event(
            actor=self.admin,
            judul="Workshop Testing Integrasi",
            kategori="Workshop",
            tanggal_mulai="2027-03-01 09:00",
            tanggal_selesai="2027-03-01 12:00",
            lokasi="Lab 3",
            kuota=1,
            biaya=50000.0,
            status="Terjadwal",
            deskripsi="Uji integrasi many-to-many dan kuota.",
            narasumber_ids=[1, 2],
        )
        self.assertIsNotNone(ev.id_event)
        self.assertEqual(len(ev.daftar_narasumber), 2)

        assert ev.id_event is not None and self.peserta1.id_user is not None
        reg = self.service.register_participant(self.panitia, ev.id_event, self.peserta1.id_user)
        self.assertEqual(reg.status_pembayaran, "Unpaid")

        # Daftar ganda peserta sama ditolak
        with self.assertRaises(DuplicateRegistrationError):
            self.service.register_participant(self.panitia, ev.id_event, self.peserta1.id_user)

        # Kuota penuh (kuota=1) menolak peserta ke-2 (id=4)
        with self.assertRaises(QuotaFullError):
            self.service.register_participant(self.panitia, ev.id_event, 4)

        # Proteksi hapus event saat masih ada pendaftar aktif
        with self.assertRaises(IntegrityConstraintError):
            self.service.delete_event(self.admin, ev.id_event)

        # Hadir ditolak saat Unpaid
        assert reg.id_registrasi is not None
        with self.assertRaises(UnpaidAttendanceError):
            self.service.record_attendance(self.panitia, reg.id_registrasi, "Hadir")

        # Konfirmasi bayar -> Hadir berhasil
        paid = self.service.confirm_payment(self.panitia, reg.id_registrasi, "QRIS")
        self.assertEqual(paid.status_pembayaran, "Paid")
        kh = self.service.record_attendance(self.panitia, reg.id_registrasi, "Hadir", "Hadir tepat waktu")
        self.assertEqual(kh.status_kehadiran, "Hadir")

        # Batalkan registrasi membebaskan kuota -> event kini bisa dihapus
        self.service.cancel_registration(self.panitia, reg.id_registrasi)
        refreshed = self.service.get_event(ev.id_event)
        self.assertEqual(refreshed.sisa_kuota(), 1)
        self.service.delete_event(self.admin, ev.id_event)

    def test_persistence_backup_restore_and_sync_db(self) -> None:
        po = self.service.load_all_collections()
        self.assertGreaterEqual(len(po.ambil_koleksi("events")), 4)

        with tempfile.TemporaryDirectory() as tmp:
            pkl_path = po.backup(Path(tmp) / "db_snapshot.pkl")
            restored = PersistenceObject()
            restored.restore(pkl_path)

            counts = self.service.sync_restored_collections_to_db(self.admin, restored)
            self.assertEqual(counts["events"], len(po.ambil_koleksi("events")))


if __name__ == "__main__":
    unittest.main()
