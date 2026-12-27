-- ============================================================================
-- Project 3: Sistem Manajemen Event dan Registrasi Peserta Seminar/Workshop
-- Praktikum Pemrograman Berorientasi Objek (PBO) - S1 Informatika FIKOMDIGI UNIMUS
-- ============================================================================
-- Akun Demo (hash PBKDF2-HMAC-SHA256 siap pakai langsung setelah impor):
--   Admin    : username = admin     | password = admin123
--   Panitia  : username = panitia   | password = panitia123
--   Peserta  : username = peserta1  | password = peserta123
--              username = peserta2  | password = peserta123
--              username = peserta3  | password = peserta123
-- ============================================================================

CREATE DATABASE IF NOT EXISTS db_event_seminar
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE db_event_seminar;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS kehadiran;
DROP TABLE IF EXISTS registrasi;
DROP TABLE IF EXISTS event_narasumber;
DROP TABLE IF EXISTS events;
DROP TABLE IF EXISTS narasumber;
DROP TABLE IF EXISTS users;
SET FOREIGN_KEY_CHECKS = 1;

-- 1. Tabel Users (Single Table Inheritance: Admin, Panitia, Peserta)
CREATE TABLE users (
    id_user INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    nama VARCHAR(120) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    telepon VARCHAR(30) NOT NULL,
    role ENUM('Admin', 'Panitia', 'Peserta') NOT NULL,
    jabatan_atau_instansi VARCHAR(120) NOT NULL DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Tabel Narasumber
CREATE TABLE narasumber (
    id_narasumber INT AUTO_INCREMENT PRIMARY KEY,
    nama VARCHAR(120) NOT NULL,
    bidang_keahlian VARCHAR(150) NOT NULL,
    instansi VARCHAR(150) NOT NULL DEFAULT '',
    email VARCHAR(120) NOT NULL UNIQUE,
    telepon VARCHAR(30) NOT NULL
) ENGINE=InnoDB;

-- 3. Tabel Events
CREATE TABLE events (
    id_event INT AUTO_INCREMENT PRIMARY KEY,
    judul VARCHAR(180) NOT NULL,
    kategori ENUM('Seminar', 'Workshop', 'Pelatihan') NOT NULL DEFAULT 'Seminar',
    tanggal_mulai DATETIME NOT NULL,
    tanggal_selesai DATETIME NOT NULL,
    lokasi VARCHAR(180) NOT NULL,
    kuota INT NOT NULL,
    biaya DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    status ENUM('Terjadwal', 'Berlangsung', 'Selesai', 'Dibatalkan') NOT NULL DEFAULT 'Terjadwal',
    deskripsi TEXT,
    created_by INT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_events_created_by
        FOREIGN KEY (created_by) REFERENCES users(id_user)
        ON DELETE SET NULL
        ON UPDATE CASCADE,
    CONSTRAINT chk_events_kuota CHECK (kuota > 0),
    CONSTRAINT chk_events_biaya CHECK (biaya >= 0),
    CONSTRAINT chk_events_tanggal CHECK (tanggal_selesai >= tanggal_mulai)
) ENGINE=InnoDB;

-- 4. Tabel Relasi Many-to-Many Event <-> Narasumber
CREATE TABLE event_narasumber (
    id_event INT NOT NULL,
    id_narasumber INT NOT NULL,
    peran_sesi VARCHAR(80) NOT NULL DEFAULT 'Pembicara Utama',
    PRIMARY KEY (id_event, id_narasumber),
    CONSTRAINT fk_en_event
        FOREIGN KEY (id_event) REFERENCES events(id_event)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_en_narasumber
        FOREIGN KEY (id_narasumber) REFERENCES narasumber(id_narasumber)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 5. Tabel Registrasi (termasuk atribut Pembayaran Simulasi)
CREATE TABLE registrasi (
    id_registrasi INT AUTO_INCREMENT PRIMARY KEY,
    kode_registrasi VARCHAR(30) NOT NULL UNIQUE,
    id_event INT NOT NULL,
    id_peserta INT NOT NULL,
    tanggal_daftar DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status_registrasi ENUM('Terdaftar', 'Dibatalkan') NOT NULL DEFAULT 'Terdaftar',
    status_pembayaran ENUM('Free', 'Unpaid', 'Paid') NOT NULL DEFAULT 'Free',
    nominal_bayar DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    metode_pembayaran VARCHAR(50) NULL,
    tanggal_bayar DATETIME NULL,
    CONSTRAINT uq_event_peserta UNIQUE (id_event, id_peserta),
    CONSTRAINT fk_reg_event
        FOREIGN KEY (id_event) REFERENCES events(id_event)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,
    CONSTRAINT fk_reg_peserta
        FOREIGN KEY (id_peserta) REFERENCES users(id_user)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,
    CONSTRAINT chk_reg_nominal CHECK (nominal_bayar >= 0)
) ENGINE=InnoDB;

-- 6. Tabel Kehadiran
CREATE TABLE kehadiran (
    id_kehadiran INT AUTO_INCREMENT PRIMARY KEY,
    id_registrasi INT NOT NULL UNIQUE,
    status_kehadiran ENUM('Belum Dicatat', 'Hadir', 'Tidak Hadir') NOT NULL DEFAULT 'Belum Dicatat',
    waktu_checkin DATETIME NULL,
    catatan VARCHAR(255) NOT NULL DEFAULT '',
    dicatat_oleh INT NULL,
    CONSTRAINT fk_hadir_registrasi
        FOREIGN KEY (id_registrasi) REFERENCES registrasi(id_registrasi)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_hadir_petugas
        FOREIGN KEY (dicatat_oleh) REFERENCES users(id_user)
        ON DELETE SET NULL
        ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ============================================================================
-- DATA CONTOH (SEED DATA)
-- ============================================================================

INSERT INTO users (id_user, username, password_hash, nama, email, telepon, role, jabatan_atau_instansi) VALUES
(1, 'admin', 'pbkdf2_sha256$11111111111111111111111111111111$ff451516d760d6bc52458f053893174ce7f0b3f4bfd8822ab38eef958fdf5369', 'Ahmad Fauzi', 'admin@eo-unimus.ac.id', '081200001001', 'Admin', 'Koordinator Utama EO'),
(2, 'panitia', 'pbkdf2_sha256$22222222222222222222222222222222$5dc8afc2944b92329340ca2fb0eab502a7b5b842a50d7a395facb8753f8350a1', 'Siti Rahmawati', 'panitia@eo-unimus.ac.id', '081200001002', 'Panitia', 'Divisi Registrasi & Kehadiran'),
(3, 'peserta1', 'pbkdf2_sha256$33333333333333333333333333333333$2c75c6d88b1eabd7ac226008d077ea2fd3dd0af2c0a5eeb4e178dfe26dd8d450', 'Budi Santoso', 'budi.santoso@students.unimus.ac.id', '085700002001', 'Peserta', 'S1 Informatika UNIMUS'),
(4, 'peserta2', 'pbkdf2_sha256$44444444444444444444444444444444$cd71807b1b05e59102fa0bd9ef39f4e9f5e55d79b6d74822ac776250b7042bb3', 'Dewi Lestari', 'dewi.lestari@students.unimus.ac.id', '085700002002', 'Peserta', 'S1 Informatika UNIMUS'),
(5, 'peserta3', 'pbkdf2_sha256$55555555555555555555555555555555$03cada4c82a711b03f9dd6783c40f08acada5998e16954d09deb65606463e456', 'Reza Pratama', 'reza.pratama@gmail.com', '085700002003', 'Peserta', 'Komunitas Python Semarang');

INSERT INTO narasumber (id_narasumber, nama, bidang_keahlian, instansi, email, telepon) VALUES
(1, 'Dr. Hendra Wijaya', 'Rekayasa Perangkat Lunak & Arsitektur OOP', 'FIKOMDIGI UNIMUS', 'hendra.wijaya@unimus.ac.id', '081311110001'),
(2, 'Nadia Kusuma, M.Kom.', 'Python Engineering & Data Science', 'Lab AI Semarang', 'nadia.kusuma@labai.id', '081311110002'),
(3, 'Raka Pradipta, S.T.', 'Cybersecurity & Cloud Architecture', 'PT Nusantara Cyber', 'raka.pradipta@nusantaracyber.id', '081311110003'),
(4, 'Clara Anggraini, M.T.', 'UI/UX & Product Design', 'Studio Digital Jateng', 'clara.anggraini@studiodigital.id', '081311110004');

INSERT INTO events (id_event, judul, kategori, tanggal_mulai, tanggal_selesai, lokasi, kuota, biaya, status, deskripsi, created_by) VALUES
(1, 'Seminar Nasional Arsitektur OOP Modern', 'Seminar', '2027-01-15 09:00:00', '2027-01-15 12:30:00', 'Aula FIKOMDIGI UNIMUS Lt. 3', 50, 0.00, 'Terjadwal', 'Membahas desain class, SOLID, dan penerapan OOP pada aplikasi desktop modern.', 1),
(2, 'Workshop Praktis Python Desktop & MySQL', 'Workshop', '2027-01-20 13:00:00', '2027-01-20 16:30:00', 'Lab Komputer 2 FIKOMDIGI', 3, 75000.00, 'Terjadwal', 'Hands-on membangun aplikasi Tkinter/ttk terintegrasi MySQL dan serialisasi Pickle. Kuota kecil untuk simulasi penuh.', 1),
(3, 'Pelatihan Keamanan Aplikasi & Cloud Dasar', 'Pelatihan', '2027-02-02 08:30:00', '2027-02-02 15:00:00', 'Gedung NRC Ruang 204', 25, 120000.00, 'Terjadwal', 'Pelatihan praktik pengamanan autentikasi, validasi input, dan manajemen database.', 1),
(4, 'Seminar Pengantar Desain UI/UX Modern', 'Seminar', '2026-12-10 09:00:00', '2026-12-10 11:30:00', 'Auditorium Utama UNIMUS', 40, 0.00, 'Selesai', 'Pengenalan prinsip keterbacaan antarmuka pengguna untuk aplikasi desktop dan web.', 1);

INSERT INTO event_narasumber (id_event, id_narasumber, peran_sesi) VALUES
(1, 1, 'Keynote Speaker'),
(1, 4, 'Panelis'),
(2, 1, 'Instruktur Utama'),
(2, 2, 'Co-Instruktur'),
(3, 3, 'Instruktur Utama'),
(4, 4, 'Pembicara Utama');

INSERT INTO registrasi (id_registrasi, kode_registrasi, id_event, id_peserta, tanggal_daftar, status_registrasi, status_pembayaran, nominal_bayar, metode_pembayaran, tanggal_bayar) VALUES
(1, 'REG-20261227-0001', 1, 3, '2026-12-20 10:15:00', 'Terdaftar', 'Free', 0.00, NULL, NULL),
(2, 'REG-20261227-0002', 2, 3, '2026-12-21 14:20:00', 'Terdaftar', 'Paid', 75000.00, 'QRIS', '2026-12-21 15:00:00'),
(3, 'REG-20261227-0003', 2, 4, '2026-12-22 09:40:00', 'Terdaftar', 'Unpaid', 75000.00, NULL, NULL),
(4, 'REG-20261227-0004', 3, 5, '2026-12-23 11:10:00', 'Terdaftar', 'Paid', 120000.00, 'Transfer Bank', '2026-12-23 13:30:00'),
(5, 'REG-20261210-0005', 4, 4, '2026-12-05 08:30:00', 'Terdaftar', 'Free', 0.00, NULL, NULL);

INSERT INTO kehadiran (id_kehadiran, id_registrasi, status_kehadiran, waktu_checkin, catatan, dicatat_oleh) VALUES
(1, 1, 'Belum Dicatat', NULL, '', NULL),
(2, 2, 'Hadir', '2026-12-21 15:10:00', 'Check-in awal verifikasi lunas', 2),
(3, 3, 'Belum Dicatat', NULL, 'Menunggu pelunasan biaya workshop', NULL),
(4, 4, 'Belum Dicatat', NULL, '', NULL),
(5, 5, 'Hadir', '2026-12-10 08:55:00', 'Hadir tepat waktu', 2);
