# Project 3 — Sistem Manajemen Event dan Registrasi Peserta Seminar/Workshop

Aplikasi desktop berbasis **Pemrograman Berorientasi Objek (Python 3 + Tkinter/ttk + MySQL + Pickle)** untuk memenuhi Final Project Praktikum PBO S1 Informatika FIKOMDIGI Universitas Muhammadiyah Semarang.

## Fitur Utama

1. **Multi-Role Login & Polymorphic UI:** `Admin`, `Panitia`, dan `Peserta` (lengkap dengan pendaftaran akun `Peserta` mandiri dan tombol isi-cepat akun demo untuk presentasi).
2. **Data Event & Pemantauan Kuota:** CRUD penuh (Admin), pencarian & filter status, validasi rentang tanggal (`InvalidDateError`), relasi Many-to-Many dengan Narasumber, serta tampilan kapasitas, pendaftar, dan sisa kuota real-time.
3. **Data Narasumber:** CRUD profil pembicara, bidang keahlian, kontak, dan keterkaitan event.
4. **Data Peserta & Kelola Pengguna:** CRUD peserta (Admin/Panitia), kelola seluruh role (Admin), dan edit profil mandiri (Peserta).
5. **Registrasi & Pembayaran Simulasi (Nilai Tambah):** Pencegahan daftar ganda (`DuplicateRegistrationError`), pencegahan kuota penuh (`QuotaFullError`), status bayar otomatis `Free`/`Unpaid`/`Paid` (`Transfer Bank`, `QRIS`, `Tunai`), serta pembatalan transaksi atomik yang membebaskan kuota.
6. **Kehadiran:** Pencatatan `Hadir`/`Tidak Hadir` + waktu check-in & catatan, dengan validasi yang menolak `Hadir` apabila event berbayar masih berstatus `Unpaid` (`UnpaidAttendanceError`).
7. **Dashboard Ringkasan:** KPI metrik jumlah event, peserta, registrasi aktif, total hadir, sisa kuota, dan ringkasan pembayaran simulasi.
8. **Koleksi Objek Persisten (Backup & Restore `.pkl`):** Hidrasi data MySQL ke koleksi objek `PersistenceObject`, backup ke `backups/backup_data.pkl`, restore ke 5 tab tabel GUI dengan penanganan file hilang/rusak, serta tombol opsional **Sinkronkan ke MySQL** (khusus Admin, transaksi `commit`/`rollback`).

## Prasyarat & Instalasi

- Python 3.10+ (teruji di Python 3.14.7 & Tkinter 9.0; centang **"Add python.exe to PATH"** saat install di Windows)
- MySQL Server 8.0+ (atau XAMPP/Laragon/MariaDB yang sedang aktif)
- Driver Python MySQL:
  ```powershell
  pip install mysql-connector-python
  ```

## Cara Menjalankan Aplikasi

### 1. Jalankan Program
Dari Terminal VS Code atau PowerShell di folder ini:
```powershell
python main.py
```
*(Atau buka `main.py` di VS Code lalu klik tombol **Run ▶** di pojok kanan atas.)*

### 2. Hubungkan & Inisialisasi Database MySQL (Cukup Sekali di Awal)

**Cara A — Otomatis lewat GUI Aplikasi (Disarankan):**
1. Saat aplikasi terbuka dan muncul notifikasi koneksi MySQL belum siap, klik **Yes** (atau klik tombol **Pengaturan MySQL** di halaman Login).
2. Isi konfigurasi server MySQL lokal Anda:
   - **Host:** `localhost`
   - **Port:** `3306`
   - **Username:** `root`
   - **Password:** *(isi password root MySQL lokal Anda; kosongkan jika pakai XAMPP tanpa password)*
   - **Nama Database:** `db_event_seminar`
3. Klik **Inisialisasi Schema SQL** → pilih **Yes** (otomatis menjalankan `database/schema.sql` beserta data contoh).
4. Klik **Simpan & Hubungkan** (otomatis menyimpan file lokal `.env` agar sesi berikutnya langsung terhubung).

**Cara B — Manual lewat MySQL Workbench:**
1. Buka dan eksekusi file `database/schema.sql` di MySQL Workbench.
2. Salin `.env.example` menjadi `.env`, lalu isi `DB_USER` dan `DB_PASSWORD` sesuai server MySQL lokal Anda.

## Cara Menjalankan di Laptop Lain

1. Install **Python 3.10+** *(centang "Add python.exe to PATH")* dan pastikan **MySQL / XAMPP** sudah berjalan.
2. Clone repositori atau ekstrak ZIP, lalu masuk ke folder `FINALPROJECT-PBO-KelompokX`.
3. Install driver MySQL: `pip install mysql-connector-python` *(atau `py -m pip install mysql-connector-python`)*.
4. Jalankan `python main.py` *(atau `py main.py`)* → atur kredensial MySQL laptop tersebut lewat dialog **Pengaturan MySQL** → klik **Inisialisasi Schema SQL** → **Simpan & Hubungkan**.

## Akun Demo Siap Pakai

| Role | Username | Password | Hak Akses Utama |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `admin123` | Akses penuh semua menu, CRUD Event/Narasumber/User, Sync Restore ke MySQL |
| **Panitia** | `panitia` | `panitia123` | Dashboard, lihat Event/Narasumber, CRUD Peserta, Registrasi/Bayar, Kehadiran, Backup/Restore preview |
| **Peserta** | `peserta1` | `peserta123` | Dashboard pribadi, Katalog Event + daftar mandiri, Pembayaran simulasi, Riwayat Kehadiran, Profil |

*(Tersedia juga akun `peserta2` dan `peserta3` dengan password `peserta123`, serta tombol **Daftar Akun Peserta** untuk registrasi akun baru.)*

## UML Class Diagram & Skema Database (Siap Unduh)

- **UML Class Diagram:** [PNG (3680×2510)](docs/diagrams/uml_class_diagram.png) | [SVG Vektor](docs/diagrams/uml_class_diagram.svg)
- **Skema Database / ERD (`db_event_seminar`):** [PNG (3600×2220)](docs/diagrams/skema_database_erd.png) | [SVG Vektor](docs/diagrams/skema_database_erd.svg)
- **Versi Mermaid & Narasi Alur Proses (Siap Laporan):** [docs/class_diagram.md](docs/class_diagram.md)

## Menjalankan Pengujian Otomatis

```powershell
python -m unittest discover -s tests -v
```
- `tests/test_models_oop.py` berjalan langsung tanpa perlu koneksi MySQL.
- `tests/test_service_db.py` otomatis berjalan ke database test terpisah (`db_event_seminar_test`) setelah file `.env` tersimpan.
