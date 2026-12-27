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

- Python 3.10+ (teruji di Python 3.14.7 & Tkinter 9.0)
- MySQL Server 8.0+ (atau XAMPP/MariaDB)
- Driver Python MySQL:
  ```powershell
  pip install mysql-connector-python
  ```

## Menyiapkan Database MySQL

Pilih salah satu cara berikut:

1. **Otomatis lewat GUI aplikasi (Disarankan):**
   - Jalankan `python main.py`.
   - Klik **Pengaturan MySQL**, masukkan `Host`, `Port`, `Username`, dan `Password` MySQL lokal Anda.
   - Klik **Inisialisasi Schema SQL** untuk menjalankan `database/schema.sql` otomatis, lalu klik **Simpan & Hubungkan**.
2. **Manual lewat MySQL Workbench:**
   - Buka dan eksekusi file `database/schema.sql`.
   - Salin `.env.example` menjadi `.env` lalu isi `DB_USER` dan `DB_PASSWORD` sesuai server MySQL lokal Anda.

## Menjalankan Aplikasi

```powershell
cd "d:\Project 3 – PBO\FINALPROJECT-PBO-KelompokX"
python main.py
```

## Akun Demo Siap Pakai

| Role | Username | Password | Hak Akses Utama |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `admin123` | Akses penuh semua menu, CRUD Event/Narasumber/User, Sync Restore ke MySQL |
| **Panitia** | `panitia` | `panitia123` | Dashboard, lihat Event/Narasumber, CRUD Peserta, Registrasi/Bayar, Kehadiran, Backup/Restore preview |
| **Peserta** | `peserta1` | `peserta123` | Dashboard pribadi, Katalog Event + daftar mandiri, Pembayaran simulasi, Riwayat Kehadiran, Profil |

*(Tersedia juga akun `peserta2` dan `peserta3` dengan password `peserta123`.)*

## Menjalankan Pengujian Otomatis

```powershell
python -m unittest discover -s tests -v
```

## Referensi UML & Laporan

Lihat [docs/class_diagram.md](docs/class_diagram.md) untuk UML Class Diagram (Mermaid), pemetaan 11 class wajib & konsep OOP, serta narasi alur proses utama program siap laporan.
