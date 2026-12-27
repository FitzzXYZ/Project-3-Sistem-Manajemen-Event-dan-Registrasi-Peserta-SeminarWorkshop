# Desain UML Class Diagram & Alur Proses Utama — Project 3

Dokumen ini disusun sesuai ketentuan **Bagian E.2 Panduan Final Project Praktikum PBO** dan siap disalin/dirender ke dalam Laporan Praktikum Final Project.

---

## 1. UML Class Diagram

```mermaid
classDiagram
    class User {
        <<abstract>>
        #_id_user: int
        #_username: str
        #_password_hash: str
        #_nama: str
        #_email: str
        #_telepon: str
        #_role: str
        #_jabatan_atau_instansi: str
        +deskripsi_peran()* str
        +tampilkan_menu()* list~str~
        +ubah_profil(nama: str, email: str, telepon: str) void
        +set_password(plain: str) void
        +verifikasi_password(plain: str) bool
        +ringkasan_profil() str
        +from_record(row: dict) User
    }

    class Admin {
        +jabatan: str
        +deskripsi_peran() str
        +tampilkan_menu() list~str~
        +boleh_kelola_event() bool
        +boleh_kelola_narasumber() bool
        +boleh_kelola_user() bool
        +boleh_sync_backup() bool
    }

    class Panitia {
        +divisi: str
        +deskripsi_peran() str
        +tampilkan_menu() list~str~
        +boleh_kelola_peserta() bool
        +boleh_kelola_registrasi() bool
        +boleh_catat_kehadiran() bool
        +boleh_backup_restore() bool
    }

    class Peserta {
        +instansi: str
        +ubah_instansi(instansi: str) void
        +deskripsi_peran() str
        +tampilkan_menu() list~str~
    }

    class Event {
        -_id_event: int
        -_judul: str
        -_kategori: str
        -_tanggal_mulai: datetime
        -_tanggal_selesai: datetime
        -_lokasi: str
        -_kuota: int
        -_biaya: float
        -_status: str
        -_deskripsi: str
        -_jumlah_pendaftar: int
        -_daftar_narasumber: list~Narasumber~
        +sisa_kuota() int
        +is_gratis() bool
        +is_penuh() bool
        +validasi_pendaftaran() void
        +tambah_pendaftar() void
        +kurangi_pendaftar() void
        +ubah_kuota(kuota_baru: int) void
        +ubah_status(status_baru: str) void
        -_cek_invariant_kuota() void
    }

    class Narasumber {
        -_id_narasumber: int
        -_nama: str
        -_bidang_keahlian: str
        -_instansi: str
        -_email: str
        -_telepon: str
        -_event_ids: list~int~
        +kaitkan_event(id_event: int, judul: str) void
        +perbarui_profil(...) void
        +ringkasan() str
    }

    class Registrasi {
        -_id_registrasi: int
        -_kode_registrasi: str
        -_id_event: int
        -_id_peserta: int
        -_tanggal_daftar: datetime
        -_status_registrasi: str
        -_status_pembayaran: str
        -_nominal_bayar: float
        -_metode_pembayaran: str
        -_tanggal_bayar: datetime
        +buat_baru(event: Event, peserta: Peserta, kode: str) Registrasi
        +is_aktif() bool
        +is_lunas() bool
        +konfirmasi_pembayaran(metode: str) void
        +batalkan() void
        +validasi_untuk_kehadiran() void
    }

    class Kehadiran {
        -_id_kehadiran: int
        -_id_registrasi: int
        -_status_kehadiran: str
        -_waktu_checkin: datetime
        -_catatan: str
        -_dicatat_oleh: int
        +catat_kehadiran(status: str, registrasi: Registrasi, catatan: str) void
        +format_checkin() str
    }

    class DatabaseConnection {
        -_host: str
        -_port: int
        -_user: str
        -_password: str
        -_database: str
        +get_connection(use_database: bool) MySQLConnection
        +test_connection(use_database: bool) tuple~bool, str~
        +transaction() ContextManager
        +cursor() ContextManager
        +initialize_schema(sql_path: str) void
        +save_config(env_path: str) Path
    }

    class PersistenceObject {
        +SCHEMA_TAG: str
        -_koleksi: dict~str, list~
        -_metadata: dict
        +muat_koleksi(events, narasumber, peserta, registrasi, kehadiran) void
        +ambil_koleksi(nama: str) list
        +ringkasan_jumlah() dict~str, int~
        +backup(file_path: str) Path
        +restore(file_path: str) dict
    }

    class EventService {
        -_db: DatabaseConnection
        +authenticate(username: str, password: str) User
        +list_events(keyword: str, status: str) list~Event~
        +register_participant(actor: User, id_event: int, id_peserta: int) Registrasi
        +confirm_payment(actor: User, id_registrasi: int, metode: str) Registrasi
        +record_attendance(actor: User, id_registrasi: int, status: str) Kehadiran
        +load_all_collections() PersistenceObject
        +sync_restored_collections_to_db(actor: User, persistence: PersistenceObject) dict
    }

    class EventApp {
        -_db: DatabaseConnection
        -_service: EventService
        -_persistence: PersistenceObject
        -_restored_persistence: PersistenceObject
        -_current_user: User
        +run() void
        +show_login() void
        +show_main_shell() void
        +navigate(page_key: str) void
    }

    User <|-- Admin
    User <|-- Panitia
    User <|-- Peserta
    Event "*" -- "*" Narasumber : event_narasumber
    Event "1" -- "*" Registrasi : memiliki
    Peserta "1" -- "*" Registrasi : mendaftar
    Registrasi "1" -- "0..1" Kehadiran : dicatat_pada
    EventService --> DatabaseConnection : transaksi SQL
    EventService ..> PersistenceObject : hidrasi & sync
    EventApp --> EventService : operasi bisnis
    EventApp --> DatabaseConnection : konfigurasi DB
    EventApp --> PersistenceObject : backup & restore
    EventApp --> User : sesi aktif
```

---

## 2. Pemetaan 11 Class Wajib & Penerapan Konsep OOP

| Konsep / Class | Lokasi File | Bukti Implementasi |
| :--- | :--- | :--- |
| `User` (Abstraction) | `models/user.py` | Mewarisi `abc.ABC`; memiliki `@abstractmethod deskripsi_peran()` dan `tampilkan_menu()` sehingga tidak bisa diinstansiasi langsung. |
| `Admin`, `Panitia`, `Peserta` (Inheritance & Polymorphism) | `models/user.py` | Mewarisi `User` via `super().__init__()`; masing-masing menghasilkan daftar menu sidebar (`tampilkan_menu()`), deskripsi peran (`deskripsi_peran()`), dan izin aksi berbeda. |
| `Event` (Encapsulation & Assertion) | `models/event.py` | Atribut `_kuota`, `_status`, `_jumlah_pendaftar` hanya diubah lewat `tambah_pendaftar()`, `kurangi_pendaftar()`, `ubah_kuota()`, `ubah_status()`; `_cek_invariant_kuota()` memverifikasi `assert 0 <= pendaftar <= kuota`. |
| `Narasumber` | `models/narasumber.py` | Menyimpan profil pembicara beserta relasi Many-to-Many dengan event melalui `event_ids` dan `daftar_judul_event`. |
| `Registrasi` (Encapsulation + Pembayaran Simulasi) | `models/registrasi.py` | Mengelola status `Terdaftar`/`Dibatalkan` dan pembayaran `Free`/`Unpaid`/`Paid` melalui `buat_baru()`, `konfirmasi_pembayaran()`, `batalkan()`, dan `validasi_untuk_kehadiran()`. |
| `Kehadiran` | `models/kehadiran.py` | Mencatat `Hadir`/`Tidak Hadir` via `catat_kehadiran()`, menolak `Hadir` bila status bayar `Unpaid` (`UnpaidAttendanceError`), disertai assertion invariant waktu check-in. |
| `DatabaseConnection` | `database/connection.py` | Koneksi MySQL (`mysql-connector-python`), context manager `transaction()` dengan `commit()`/`rollback()`, serta `initialize_schema()` dari `database/schema.sql`. |
| `PersistenceObject` | `models/persistence.py` | Koleksi dictionary berisi list objek (`Event`, `Narasumber`, `Peserta`, `Registrasi`, `Kehadiran`), `backup()` via `pickle.dump`, dan `restore()` via `pickle.load` dengan validasi skema & tipe objek. |
| `EventApp` | `gui/app.py` | Jendela utama Tkinter/ttk, layar Login + Sign-Up Peserta, sidebar polymorphic berdasarkan role aktif, seluruh halaman CRUD, dan tampilan 5 tab objek hasil restore `.pkl`. |
| Exception Handling | `models/exceptions.py`, `services/event_service.py`, `gui/app.py` | Custom exception (`EventNotFoundError`, `DuplicateRegistrationError`, `QuotaFullError`, `InvalidDateError`, `UnpaidAttendanceError`, `IntegrityConstraintError`, `DatabaseConnectionError`, `BackupPersistenceError`) ditangkap dan ditampilkan informatif lewat `messagebox`. |

---

## 3. Penjelasan Alur Proses Utama Program (Siap Laporan)

**Alur Autentikasi, Pengelolaan Event, dan Registrasi Peserta:**  
Ketika aplikasi dijalankan melalui `main.py`, `EventApp` memverifikasi koneksi ke database MySQL menggunakan `DatabaseConnection`. Apabila koneksi belum siap, pengguna diarahkan ke dialog pengaturan koneksi yang juga menyediakan tombol inisialisasi otomatis `database/schema.sql`. Pada halaman login, pengguna masuk sebagai `Admin`, `Panitia`, atau `Peserta` (atau mendaftar akun `Peserta` baru). Sistem memverifikasi kredensial berbasis hash PBKDF2-HMAC-SHA256 lalu membentuk objek konkret subclass `User` melalui `User.from_record()`. Antarmuka utama kemudian membangun navigasi sidebar dan hak akses secara polymorphic melalui pemanggilan `tampilkan_menu()` serta menampilkan tanggung jawab peran via `deskripsi_peran()`. `Admin` dapat mengelola data `Narasumber` dan `Event` (termasuk menetapkan banyak narasumber ke satu event melalui tabel relasi `event_narasumber` dalam satu transaksi MySQL), sementara kuota dan validitas rentang tanggal dijaga oleh enkapsulasi class `Event`.

**Alur Validasi Kuota, Pembayaran Simulasi, dan Pencatatan Kehadiran:**  
Saat `Peserta` mendaftar sendiri melalui menu Katalog Event ataupun didaftarkan oleh `Panitia`/`Admin`, `EventService.register_participant()` menjalankan transaksi MySQL terkunci (`SELECT ... FOR UPDATE`) untuk memeriksa keberadaan event, memastikan status event `Terjadwal`, menolak pendaftaran ganda pada event yang sama (`DuplicateRegistrationError`), serta menolak pendaftaran jika kapasitas penuh (`QuotaFullError`). Setelah validasi lulus, baris `registrasi` (dengan status pembayaran otomatis `Free` untuk event gratis atau `Unpaid` untuk event berbayar) beserta baris awal `kehadiran` dibuat secara atomik, diikuti pemanggilan `Event.tambah_pendaftar()` yang memeriksa invariant internal melalui `assert 0 <= jumlah_pendaftar <= kuota`. Untuk event berbayar, peserta atau panitia dapat melakukan konfirmasi pembayaran simulasi (`Transfer Bank`, `QRIS`, atau `Tunai`) sehingga status berubah menjadi `Paid`. Pada hari pelaksanaan, `Panitia` atau `Admin` mencatat kehadiran melalui `Kehadiran.catat_kehadiran()`; apabila peserta event berbayar masih berstatus `Unpaid`, sistem menolak status `Hadir` dengan `UnpaidAttendanceError` agar integritas administrasi tetap terjaga.

**Alur Koleksi Objek Persisten (Backup & Restore `.pkl`):**  
Untuk memenuhi kebutuhan portabilitas salinan objek, menu **Backup & Restore (`.pkl`)** memuat seluruh entitas aktif dari MySQL dan menghidrasinya menjadi objek Python (`Event`, `Narasumber`, `Peserta`, `Registrasi`, dan `Kehadiran`) di dalam dictionary milik `PersistenceObject`. Pengguna dapat mengekspor koleksi tersebut menjadi file biner terstruktur (default `backups/backup_data.pkl`) menggunakan serialisasi `pickle`. Saat proses Restore dijalankan, `PersistenceObject.restore()` membaca file `.pkl`, memvalidasi tag skema serta tipe setiap objek terhadap class modelnya, lalu menangani kasus file tidak ditemukan, rusak, atau format tidak sesuai menggunakan `BackupPersistenceError`. Seluruh objek hasil restore langsung ditampilkan kembali pada 5 tab `Treeview` di GUI tanpa menimpa database MySQL secara otomatis; khusus `Admin` tersedia tombol opsional **Sinkronkan ke MySQL** yang menuliskan ulang koleksi hasil restore ke database dalam satu transaksi atomik `commit`/`rollback`.
