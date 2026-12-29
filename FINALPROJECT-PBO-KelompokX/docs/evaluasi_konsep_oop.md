# Evaluasi & Pemetaan Lengkap Penerapan Konsep OOP — Project 3 PBO

Dokumen ini disusun sebagai bahan **Laporan Final Project (BAB Implementasi OOP & Pengujian)** sekaligus **panduan evaluasi sidang presentasi** untuk **Project 3 – Sistem Manajemen Event dan Registrasi Peserta Seminar/Workshop**.

- **Disusun Oleh:** Achmad Hafiz Maulana (`13182520001`) & Mutia Hafid Dzakiroh (`13182520028`)
- **Program Studi:** S1 Informatika • FIKOMDIGI • Universitas Muhammadiyah Semarang

---

## 1. Pemetaan Lengkap 8 Konsep OOP (Panduan D.2) & Koleksi Objek Persisten (D.5)

| # | Konsep OOP | Class / File Utama | Bukti Implementasi Nyata di Kode |
| :-: | :--- | :--- | :--- |
| **1** | **Class & Object** | 11 Class Wajib (`User`, `Admin`, `Panitia`, `Peserta`, `Event`, `Narasumber`, `Registrasi`, `Kehadiran`, `DatabaseConnection`, `PersistenceObject`, `EventApp`) + `EventService` | Instansiasi aplikasi di `main.py` (`db`, `persistence`, `EventApp`), hidrasi baris MySQL menjadi objek OOP lewat `from_record()` di seluruh model, serta representasi inspeksi objek via `__repr__()`. |
| **2** | **Constructor (`__init__`) & `self`** | Seluruh class di `models/`, `database/`, `services/`, `gui/` | Setiap class menginisialisasi atribut instance lewat `__init__()` dan membaca/mengubah state internal menggunakan `self` disertai validasi awal sebelum objek terbentuk. |
| **3** | **Inheritance** | `models/user.py` (`Admin`, `Panitia`, `Peserta` → `User`) & `models/exceptions.py` (`InvalidDateError` → `ValidationError` → `EventAppError`) | Subclass memanggil `super().__init__(...)` untuk mewarisi atribut umum (`_id_user`, `_username`, `_nama`, `_email`, `_password_hash`) serta perilaku dasar (`verifikasi_password`, `ringkasan_profil`, `__repr__`). |
| **4** | **Encapsulation** | `models/event.py`, `models/registrasi.py`, `models/kehadiran.py`, `models/narasumber.py`, `models/user.py` | Atribut sensitif menggunakan prefix `_` dengan akses baca `@property` read-only; perubahan state wajib melalui method tervalidasi (`tambah_pendaftar()`, `kurangi_pendaftar()`, `ubah_kuota()`, `ubah_status()`, `konfirmasi_pembayaran()`, `batalkan()`, `catat_kehadiran()`, `ubah_profil()`, `set_password()` PBKDF2-HMAC-SHA256 120.000 iterasi). |
| **5** | **Polymorphism** | `models/user.py` ↔ `gui/app.py` (`show_main_shell`) & `services/event_service.py` | Method `deskripsi_peran()`, `tampilkan_menu()` (Admin 8, Panitia 7, Peserta 5 menu), `ringkasan_profil()`, dan method izin `boleh_*()` menghasilkan perilaku berbeda sesuai subclass aktif tanpa percabangan `if role == ...` di sidebar GUI. |
| **6** | **Abstraction** | `models/user.py` (`User(ABC)`), `database/connection.py`, `models/persistence.py` | `User` mewarisi `abc.ABC` dengan `@abstractmethod deskripsi_peran()` & `tampilkan_menu()` (melempar `TypeError` jika diinstansiasi langsung); `DatabaseConnection.transaction()` & `PersistenceObject` menyembunyikan detail teknis SQL/Pickle dari GUI. |
| **7** | **Exception Handling** | `models/exceptions.py` (1 base + **11 custom exception**), `services/event_service.py`, `database/connection.py`, `gui/app.py` (26 `try-except`) | Seluruh error bisnis, otorisasi, koneksi MySQL (errno `1045/1049/2003`), dan file `.pkl` korup dilempar lewat subclass `EventAppError`, memicu `rollback()` transaksi bila di tengah tulis DB, dan ditampilkan informatif lewat `messagebox`. |
| **8** | **Assertion** | `models/event.py:118`, `models/registrasi.py:75-79,184-185`, `models/kehadiran.py:134-136`, `services/event_service.py:108,716` | `assert` **tidak** dipakai untuk validasi input/otorisasi/bisnis utama (semua memakai Exception), melainkan murni memeriksa invariant internal setelah validasi: `0 <= _jumlah_pendaftar <= _kuota`, keselarasan `Free`/`Paid` vs nominal, serta `waktu_checkin` wajib ada saat `Hadir`. |
| **9** | **Koleksi Objek Persisten** | `models/persistence.py` (`PersistenceObject`) & `gui/app.py` (5 Tab GUI) | Dictionary `dict[str, list[DomainObj]]` menyimpan 5 koleksi objek hasil hidrasi MySQL, `backup()` via `pickle.dump()`, `restore()` via `pickle.load()` dengan validasi `SCHEMA_TAG` & `isinstance`, error handling `BackupPersistenceError`, dan opsi Admin Sync atomik ke MySQL. |

---

## 2. Daftar Lengkap 11 Custom Exception (`models/exceptions.py`)

| No | Exception Class | Parent | Kondisi Pemicu & Penanganan |
| :-: | :--- | :--- | :--- |
| 1 | `ValidationError` | `EventAppError` | Input kosong/format salah (email, kuota ≤ 0, biaya negatif, status/metode tidak valid, password < 6 karakter). |
| 2 | `InvalidDateError` | `ValidationError` | Format tanggal bukan `YYYY-MM-DD HH:MM` atau `tanggal_selesai < tanggal_mulai`. |
| 3 | `EventNotFoundError` | `EventAppError` | ID Event tidak ditemukan saat `get_event()` atau `register_participant()`. |
| 4 | `DuplicateRegistrationError` | `EventAppError` | Peserta mendaftar 2× pada event yang sama saat status masih `Terdaftar` (ditolak di service + `UNIQUE` MySQL + `rollback`). |
| 5 | `QuotaFullError` | `EventAppError` | `sisa_kuota() <= 0` saat mendaftar; dikunci dengan `SELECT ... FOR UPDATE` agar bebas *race condition*. |
| 6 | `UnpaidAttendanceError` | `EventAppError` | Percobaan mencatat kehadiran `Hadir` pada registrasi event berbayar yang masih berstatus `Unpaid`. |
| 7 | `IntegrityConstraintError` | `EventAppError` | Percobaan menghapus Event/Peserta yang masih punya registrasi aktif, atau menghapus/menurunkan Admin terakhir. |
| 8 | `AuthenticationError` | `EventAppError` | Username tidak ditemukan atau verifikasi hash PBKDF2-HMAC-SHA256 gagal saat login. |
| 9 | `AuthorizationError` | `EventAppError` | Pengguna mencoba operasi di luar hak akses perannya (misal Panitia membuat/menghapus Event atau kelola Users). |
| 10 | `DatabaseConnectionError` | `EventAppError` | Gagal koneksi/eksekusi MySQL (`1045` auth, `1049` DB belum ada, `2003/2005` server mati) → membuka `ConnectionDialog`. |
| 11 | `BackupPersistenceError` | `EventAppError` | File `.pkl` hilang, rusak (`UnpicklingError`), `SCHEMA_TAG` tidak cocok, atau tipe objek koleksi tidak sesuai class domain. |

---

## 3. Hasil Audit & Evaluasi Perbaikan (Kode & Video v2 → v3)

1. **Kebersihan Struktur Folder (Rubrik Kerapian 5%):** Menghapus 2 file kosong tak sengaja (`cd` dan `python`, 0 byte) di root proyek.
2. **Perbaikan Docstring & `__repr__()`:** Memulihkan docstring `models/registrasi.py` yang terpotong serta menambahkan `__repr__()` pada seluruh 5 model domain (`User`, `Event`, `Narasumber`, `Registrasi`, `Kehadiran`).
3. **Peningkatan Unit Test Offline (9 → 14 Test PASS):** Menambahkan 5 pengujian offline baru di `tests/test_models_oop.py` sehingga seluruh 11 custom exception, formatter error MySQL (`1045/1049/2003`), enkapsulasi `Narasumber`, status Event & pembatalan `Registrasi`, verifikasi `AssertionError`, dan `__repr__()` teruji 100% offline.
4. **Evaluasi & Peningkatan Video Presentasi (v2 → v3):**
   - Menambahkan penjelasan eksplisit **Latar Belakang** (Panduan G.2), **Class/Object/`__init__`/`self`** (Scene 02), **Abstraction & Inheritance** lengkap dengan bukti `TypeError` & `super()` (Scene 03), **Polymorphism** `models/user.py → gui/app.py` (Scene 04), serta pembedaan tegas **Exception vs Assertion** (Scene 07).
   - Menambahkan **Kartu Ringkasan Konsep OOP** di bawah viewport GUI untuk menghilangkan ruang kosong putih, menyinkronkan Tab Live Code ↔ Console secara **lockstep**, dan memperbaiki pelafalan fonetik TTS.

---

## 4. Tanya-Jawab Singkat Persiapan Sidang Evaluasi Dosen

1. **Mengapa `User` dibuat sebagai Abstract Base Class (`ABC`)?**  
   Karena setiap akun wajib memiliki peran konkret (`Admin`, `Panitia`, atau `Peserta`). `ABC` dengan `@abstractmethod` memaksa setiap subclass mengimplementasikan `deskripsi_peran()` dan `tampilkan_menu()`, sekaligus mencegah objek `User` generik dibuat langsung (`TypeError`).
2. **Di mana letak Polymorphism yang benar-benar terasa di aplikasi?**  
   Di `EventApp.show_main_shell()`: GUI cukup memanggil `self._current_user.tampilkan_menu()` dan `self._current_user.deskripsi_peran()`. Objek yang sama-sama bertipe `User` otomatis menghasilkan 8 menu (Admin), 7 menu (Panitia), atau 5 menu (Peserta) tanpa `if/elif role`.
3. **Kenapa aturan kuota penuh & daftar ganda pakai Exception, bukan `assert`?**  
   Sesuai Panduan D.2 & 3.3, validasi bisnis bisa dipicu oleh input/aksi user dan dapat dinonaktifkan jika Python dijalankan dengan flag `-O` bila memakai `assert`. Karena itu kuota penuh & duplikat dijaga `QuotaFullError`/`DuplicateRegistrationError` + `SELECT ... FOR UPDATE` + `UNIQUE` MySQL, sedangkan `assert` hanya memeriksa konsistensi invariant internal setelah validasi selesai.
4. **Apa yang terjadi jika peserta mendaftar 2× pada event yang sama?**  
   `EventService.register_participant()` mengunci baris event (`FOR UPDATE`), mendeteksi registrasi berstatus `Terdaftar`, melempar `DuplicateRegistrationError`, transaksi otomatis `rollback()`, dan GUI menampilkan pesan error—sekaligus dijaga constraint `UNIQUE (id_event, id_peserta)` di MySQL. Jika registrasi lama pernah dibatalkan, peserta boleh mendaftar ulang dengan mengaktifkan kembali baris tersebut.
5. **Mengapa `Backup & Restore (.pkl)` tidak langsung menimpa MySQL saat Restore?**  
   Sesuai Panduan D.5, file `.pkl` adalah salinan koleksi objek persisten, bukan pengganti MySQL. Restore memuat objek kembali ke `PersistenceObject` dan menampilkannya di 5 tab GUI terlebih dahulu; sinkronisasi ulang ke MySQL bersifat opsional khusus `Admin` dalam 1 transaksi atomik.
6. **Bagaimana aplikasi mencegah kesalahan saat banyak perubahan tabel terjadi bersamaan?**  
   `DatabaseConnection.transaction()` membungkus seluruh query multi-tabel (misal insert `registrasi` + insert `kehadiran`, atau insert `events` + `event_narasumber`) dengan `autocommit=False`, memanggil `commit()` hanya jika semua query sukses dan otomatis `rollback()` jika ada exception.
7. **Bagaimana keamanan password diterapkan pada enkapsulasi `User`?**  
   Password tidak pernah disimpan plaintext; `User.set_password()` melakukan hashing `PBKDF2-HMAC-SHA256` (120.000 iterasi + salt acak 16 byte) dan `verifikasi_password()` memakai `hmac.compare_digest()` untuk mencegah timing attack.
8. **Bagaimana cara membuktikan seluruh konsep OOP berfungsi tanpa harus membuka MySQL?**  
   Jalankan `python -m unittest discover -s tests -v`: 14 unit test offline di `tests/test_models_oop.py` langsung memverifikasi ABC `TypeError`, Inheritance, Polymorphism, Encapsulation, seluruh 11 Custom Exception, Assertion invariant, dan Backup/Restore Pickle dalam <0,3 detik.
