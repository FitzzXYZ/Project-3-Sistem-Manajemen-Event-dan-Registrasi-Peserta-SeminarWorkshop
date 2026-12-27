"""Entry point aplikasi desktop Project 3 - Sistem Manajemen Event & Registrasi Peserta.

Alur eksekusi:
1. Menyiapkan objek DatabaseConnection (membaca konfigurasi MySQL dari .env / default).
2. Menyiapkan objek PersistenceObject untuk koleksi objek persisten (.pkl).
3. Menginstansiasi EventApp dan menjalankan mainloop GUI Tkinter.
"""

from __future__ import annotations

from pathlib import Path
import sys

# Pastikan root folder project berada di sys.path walau dijalankan dari direktori lain.
ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from database.connection import DatabaseConnection
from gui.app import EventApp
from models.persistence import PersistenceObject


def main() -> None:
    """Inisialisasi komponen utama (Dependency Injection ringan) dan jalankan GUI."""
    db = DatabaseConnection()
    persistence = PersistenceObject()
    app = EventApp(db=db, persistence=persistence)
    app.run()


if __name__ == "__main__":
    main()
