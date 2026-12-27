# Project 3 — Sistem Manajemen Event dan Registrasi Peserta Seminar/Workshop

Aplikasi desktop berbasis **Pemrograman Berorientasi Objek (Python 3 + Tkinter/ttk + MySQL + Pickle)** untuk Final Project Praktikum PBO — Program Studi S1 Informatika, FIKOMDIGI, Universitas Muhammadiyah Semarang.

Seluruh source code, skema database, diagram UML/ERD, dan unit test berada di folder [`FINALPROJECT-PBO-KelompokX/`](FINALPROJECT-PBO-KelompokX/).

---

## Prasyarat

- **Python 3.10+** (Tkinter/ttk sudah bawaan; saat install di Windows centang **"Add python.exe to PATH"**)
- **MySQL Server 8.0+** (atau **XAMPP / Laragon / MariaDB** dengan layanan MySQL aktif)
- Driver Python-MySQL:
  ```powershell
  pip install mysql-connector-python
  ```

---

## Cara Menjalankan Aplikasi

### 1. Jalankan di Laptop Ini (Terminal VS Code / PowerShell)
```powershell
cd "FINALPROJECT-PBO-KelompokX"
python main.py
```
*(Alternatif: buka `FINALPROJECT-PBO-KelompokX/main.py` di VS Code lalu klik tombol **Run ▶** di pojok kanan atas.)*

### 2. Hubungkan & Inisialisasi Database MySQL (Cukup Sekali di Awal)

**Cara A — Otomatis lewat GUI Aplikasi (Disarankan):**
1. Saat aplikasi terbuka dan muncul notifikasi koneksi MySQL belum siap, klik **Yes** (atau klik tombol **Pengaturan MySQL** di halaman Login).
2. Isi konfigurasi server MySQL lokal Anda:
   - **Host:** `localhost`
   - **Port:** `3306`
   - **Username:** `root`
   - **Password:** *(password root MySQL lokal Anda; kosongkan jika XAMPP tanpa password)*
   - **Nama Database:** `db_event_seminar`
3. Klik **Inisialisasi Schema SQL** → pilih **Yes** (otomatis mengeksekusi `database/schema.sql` beserta data contoh).
4. Klik **Simpan & Hubungkan** (otomatis menyimpan file lokal `.env` agar sesi berikutnya langsung terhubung).

**Cara B — Manual lewat MySQL Workbench:**
1. Buka dan eksekusi file `FINALPROJECT-PBO-KelompokX/database/schema.sql` di MySQL Workbench.
2. Salin `FINALPROJECT-PBO-KelompokX/.env.example` menjadi `FINALPROJECT-PBO-KelompokX/.env`, lalu isi `DB_USER` dan `DB_PASSWORD` sesuai MySQL lokal Anda.

---

## Cara Menjalankan di Laptop Lain (Teman Kelompok / Presentasi)

1. **Install Python 3.10+** dari https://www.python.org/downloads/ *(centang **"Add python.exe to PATH"**)*.
2. **Aktifkan MySQL** di laptop tersebut (klik **Start** pada **MySQL** di XAMPP Control Panel, atau pastikan service `MySQL80` berstatus **Running**).
3. **Ambil source code** lewat Git atau Download ZIP:
   ```powershell
   git clone https://github.com/FitzzXYZ/Project-3-Sistem-Manajemen-Event-dan-Registrasi-Peserta-SeminarWorkshop.git
   cd "Project-3-Sistem-Manajemen-Event-dan-Registrasi-Peserta-SeminarWorkshop\FINALPROJECT-PBO-KelompokX"
   ```
4. **Install driver MySQL** (cukup 1 library):
   ```powershell
   pip install mysql-connector-python
   ```
   *(Jika `pip` tidak dikenali di Windows, gunakan `py -m pip install mysql-connector-python`.)*
5. **Jalankan aplikasi:**
   ```powershell
   python main.py
   ```
   *(Atau `py main.py` bila `python` tidak di PATH.)*
6. Karena file `.env` tidak ikut di-push ke GitHub, pada dialog **Pengaturan MySQL** masukkan password MySQL milik laptop tersebut (kosongkan bila XAMPP default), klik **Inisialisasi Schema SQL** → **Simpan & Hubungkan**.

### Troubleshooting Umum
- **`No module named 'mysql'`:** Jalankan `python -m pip install mysql-connector-python` pada interpreter Python yang sama dengan VS Code.
- **Gagal konek MySQL (`2003`):** Pastikan service MySQL/XAMPP sudah aktif dan nomor port cocok (default `3306`).

---

## Akun Demo Siap Pakai

Di halaman Login, klik salah satu tombol **Isi Cepat Akun Demo** lalu klik **Masuk ke Aplikasi**:

| Role | Username | Password | Hak Akses Utama |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `admin123` | Akses penuh semua menu, CRUD Event/Narasumber/Pengguna, Sync Restore `.pkl` ke MySQL |
| **Panitia** | `panitia` | `panitia123` | Dashboard, lihat Event/Narasumber, CRUD Peserta, Registrasi & Bayar, Kehadiran, Backup/Restore preview |
| **Peserta** | `peserta1` | `peserta123` | Dashboard pribadi, Katalog Event + daftar mandiri, Konfirmasi Bayar simulasi, Riwayat Kehadiran, Profil |

*(Tersedia juga akun `peserta2` dan `peserta3` dengan password `peserta123`, serta tombol **Daftar Akun Peserta** di layar Login.)*

---

## UML Class Diagram & Skema Database (Siap Unduh)

| Diagram | Unduh PNG (Resolusi Tinggi) | Unduh SVG (Vektor) |
| :--- | :--- | :--- |
| **UML Class Diagram** (11 Class Wajib + `EventService`) | [`uml_class_diagram.png`](FINALPROJECT-PBO-KelompokX/docs/diagrams/uml_class_diagram.png) | [`uml_class_diagram.svg`](FINALPROJECT-PBO-KelompokX/docs/diagrams/uml_class_diagram.svg) |
| **Skema Database / ERD** (`db_event_seminar`, 6 Tabel PK/FK) | [`skema_database_erd.png`](FINALPROJECT-PBO-KelompokX/docs/diagrams/skema_database_erd.png) | [`skema_database_erd.svg`](FINALPROJECT-PBO-KelompokX/docs/diagrams/skema_database_erd.svg) |

### Preview UML Class Diagram
![UML Class Diagram Project 3](FINALPROJECT-PBO-KelompokX/docs/diagrams/uml_class_diagram.png)

### Preview Skema Database (ERD)
![Skema Database ERD db_event_seminar](FINALPROJECT-PBO-KelompokX/docs/diagrams/skema_database_erd.png)

Dokumentasi lengkap versi teks/Mermaid dan narasi alur proses untuk laporan tersedia di [`FINALPROJECT-PBO-KelompokX/docs/class_diagram.md`](FINALPROJECT-PBO-KelompokX/docs/class_diagram.md).

---

## Menjalankan Automated Test

```powershell
cd "FINALPROJECT-PBO-KelompokX"
python -m unittest discover -s tests -v
```
- `tests/test_models_oop.py` menguji seluruh konsep OOP dan Backup/Restore `.pkl` tanpa membutuhkan koneksi MySQL.
- `tests/test_service_db.py` menguji integrasi penuh ke MySQL pada database terpisah `db_event_seminar_test` setelah `.env` dikonfigurasi.
