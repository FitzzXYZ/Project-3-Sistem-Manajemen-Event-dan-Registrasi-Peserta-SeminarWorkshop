"""Service layer untuk CRUD MySQL, hidrasi objek OOP, dan transaksi commit/rollback.

Alur arsitektur:
GUI (EventApp) -> EventService -> DatabaseConnection (MySQL) + Model OOP (models/).
- Setiap data hasil query SELECT dihidrasi menjadi objek class domain (Event, Narasumber,
  Peserta/Admin/Panitia, Registrasi, Kehadiran), bukan dipakai sebagai dict mentah.
- Seluruh operasi tulis multi-tabel dibungkus self._db.transaction() agar atomik
  (commit saat sukses, rollback saat gagal).
"""

from __future__ import annotations

from datetime import datetime
import secrets
from typing import Any

from database.connection import DatabaseConnection
from models.event import Event
from models.exceptions import (
    AuthenticationError,
    AuthorizationError,
    DatabaseConnectionError,
    DuplicateRegistrationError,
    EventNotFoundError,
    IntegrityConstraintError,
    ValidationError,
)
from models.kehadiran import Kehadiran
from models.narasumber import Narasumber
from models.persistence import PersistenceObject
from models.registrasi import Registrasi
from models.user import Admin, Panitia, Peserta, User, hash_password


def _generate_registration_code() -> str:
    stamp = datetime.now().strftime("%Y%m%d")
    token = secrets.token_hex(2).upper()
    return f"REG-{stamp}-{token}"


class EventService:
    """Menghubungkan GUI EventApp dengan MySQL melalui objek domain OOP."""

    def __init__(self, db: DatabaseConnection) -> None:
        self._db = db

    @property
    def db(self) -> DatabaseConnection:
        return self._db

    # ------------------------------------------------------------------
    # AUTENTIKASI & PENGGUNA (Admin, Panitia, Peserta)
    # ------------------------------------------------------------------

    def authenticate(self, username: str, password: str) -> User:
        """Memverifikasi kredensial login dan mengembalikan subclass User (Admin/Panitia/Peserta)."""
        uname = (username or "").strip().lower()
        if not uname or not password:
            raise AuthenticationError("Username dan password wajib diisi.")
        with self._db.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE username = %s", (uname,))
            row = cur.fetchone()
        if not row:
            raise AuthenticationError("Username atau password tidak sesuai.")
        user = User.from_record(row)
        if not user.verifikasi_password(password):
            raise AuthenticationError("Username atau password tidak sesuai.")
        return user

    def register_peserta_account(
        self,
        username: str,
        password: str,
        nama: str,
        email: str,
        telepon: str,
        instansi: str = "Umum",
    ) -> Peserta:
        calon = Peserta(
            id_user=None,
            username=username,
            nama=nama,
            email=email,
            telepon=telepon,
            instansi=instansi,
        )
        calon.set_password(password)
        with self._db.transaction() as (_, cur):
            self._cek_duplikat_user(cur, calon.username, calon.email)
            cur.execute(
                """
                INSERT INTO users (username, password_hash, nama, email, telepon, role, jabatan_atau_instansi)
                VALUES (%s, %s, %s, %s, %s, 'Peserta', %s)
                """,
                (
                    calon.username,
                    calon.password_hash,
                    calon.nama,
                    calon.email,
                    calon.telepon,
                    calon.instansi,
                ),
            )
            new_id = cur.lastrowid
            cur.execute("SELECT * FROM users WHERE id_user = %s", (new_id,))
            row = cur.fetchone()
        user = User.from_record(row)
        assert isinstance(user, Peserta)
        return user

    def list_users(self, role: str | None = None, keyword: str = "") -> list[User]:
        clauses: list[str] = []
        params: list[Any] = []
        if role and role != "Semua":
            clauses.append("role = %s")
            params.append(role)
        kw = (keyword or "").strip()
        if kw:
            like = f"%{kw}%"
            clauses.append("(nama LIKE %s OR username LIKE %s OR email LIKE %s OR jabatan_atau_instansi LIKE %s)")
            params.extend([like, like, like, like])
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT * FROM users {where} ORDER BY role ASC, nama ASC"
        with self._db.cursor() as cur:
            cur.execute(sql, tuple(params))
            rows = cur.fetchall()
        return [User.from_record(r) for r in rows]

    def list_peserta(self, keyword: str = "") -> list[Peserta]:
        return [u for u in self.list_users(role="Peserta", keyword=keyword) if isinstance(u, Peserta)]

    def get_user(self, id_user: int) -> User:
        with self._db.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE id_user = %s", (id_user,))
            row = cur.fetchone()
        if not row:
            raise ValidationError(f"Pengguna dengan ID {id_user} tidak ditemukan.")
        return User.from_record(row)

    def create_user(
        self,
        actor: User,
        username: str,
        password: str,
        nama: str,
        email: str,
        telepon: str,
        role: str,
        detail: str = "",
    ) -> User:
        if role == "Peserta":
            if not actor.boleh_kelola_peserta():
                raise AuthorizationError("Anda tidak memiliki izin menambah data peserta.")
        else:
            if not actor.boleh_kelola_user():
                raise AuthorizationError("Hanya Admin yang dapat menambah akun Admin atau Panitia.")

        calon = User.from_record(
            {
                "id_user": None,
                "username": username,
                "nama": nama,
                "email": email,
                "telepon": telepon,
                "role": role,
                "jabatan_atau_instansi": detail,
            }
        )
        calon.set_password(password)
        with self._db.transaction() as (_, cur):
            self._cek_duplikat_user(cur, calon.username, calon.email)
            cur.execute(
                """
                INSERT INTO users (username, password_hash, nama, email, telepon, role, jabatan_atau_instansi)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    calon.username,
                    calon.password_hash,
                    calon.nama,
                    calon.email,
                    calon.telepon,
                    calon.role,
                    calon.jabatan_atau_instansi,
                ),
            )
            new_id = cur.lastrowid
            cur.execute("SELECT * FROM users WHERE id_user = %s", (new_id,))
            row = cur.fetchone()
        return User.from_record(row)

    def update_user(
        self,
        actor: User,
        id_user: int,
        nama: str,
        email: str,
        telepon: str,
        detail: str,
        role: str | None = None,
        new_password: str | None = None,
    ) -> User:
        target = self.get_user(id_user)
        is_self = actor.id_user == id_user
        if not is_self:
            if target.role == "Peserta":
                if not actor.boleh_kelola_peserta():
                    raise AuthorizationError("Anda tidak memiliki izin mengubah data peserta.")
            elif not actor.boleh_kelola_user():
                raise AuthorizationError("Hanya Admin yang dapat mengubah data Admin atau Panitia.")

        target_role = role if (role and actor.boleh_kelola_user()) else target.role
        if target.role == "Admin" and target_role != "Admin":
            self._pastikan_bukan_admin_terakhir(id_user)

        target.ubah_profil(nama=nama, email=email, telepon=telepon)
        if new_password:
            target.set_password(new_password)

        clean_detail = (detail or "").strip() or (
            "Umum" if target_role == "Peserta" else target.jabatan_atau_instansi
        )

        with self._db.transaction() as (_, cur):
            self._cek_duplikat_user(cur, target.username, target.email, exclude_id=id_user)
            cur.execute(
                """
                UPDATE users
                SET nama = %s, email = %s, telepon = %s, role = %s,
                    jabatan_atau_instansi = %s, password_hash = %s
                WHERE id_user = %s
                """,
                (
                    target.nama,
                    target.email,
                    target.telepon,
                    target_role,
                    clean_detail,
                    target.password_hash,
                    id_user,
                ),
            )
            cur.execute("SELECT * FROM users WHERE id_user = %s", (id_user,))
            row = cur.fetchone()
        return User.from_record(row)

    def delete_user(self, actor: User, id_user: int) -> None:
        if actor.id_user == id_user:
            raise ValidationError("Anda tidak dapat menghapus akun yang sedang digunakan login.")
        target = self.get_user(id_user)
        if target.role == "Peserta":
            if not actor.boleh_kelola_peserta():
                raise AuthorizationError("Anda tidak memiliki izin menghapus peserta.")
        else:
            if not actor.boleh_kelola_user():
                raise AuthorizationError("Hanya Admin yang dapat menghapus akun Admin atau Panitia.")
        if target.role == "Admin":
            self._pastikan_bukan_admin_terakhir(id_user)

        with self._db.transaction() as (_, cur):
            cur.execute(
                """
                SELECT COUNT(*) AS cnt FROM registrasi
                WHERE id_peserta = %s AND status_registrasi = 'Terdaftar'
                """,
                (id_user,),
            )
            aktif = int(cur.fetchone()["cnt"])
            if aktif > 0:
                raise IntegrityConstraintError(
                    f"Peserta '{target.nama}' tidak dapat dihapus karena masih memiliki {aktif} "
                    "registrasi aktif. Batalkan atau hapus registrasi terkait terlebih dahulu."
                )
            # Bersihkan riwayat registrasi yang sudah dibatalkan agar FK RESTRICT aman.
            cur.execute("DELETE FROM registrasi WHERE id_peserta = %s", (id_user,))
            cur.execute("DELETE FROM users WHERE id_user = %s", (id_user,))

    def _cek_duplikat_user(
        self, cur: Any, username: str, email: str, exclude_id: int | None = None
    ) -> None:
        if exclude_id is None:
            cur.execute("SELECT id_user, username, email FROM users WHERE username = %s OR email = %s", (username, email))
        else:
            cur.execute(
                "SELECT id_user, username, email FROM users WHERE (username = %s OR email = %s) AND id_user <> %s",
                (username, email, exclude_id),
            )
        conflict = cur.fetchone()
        if conflict:
            if conflict["username"].lower() == username.lower():
                raise ValidationError(f"Username '{username}' sudah digunakan.")
            raise ValidationError(f"Email '{email}' sudah terdaftar pada pengguna lain.")

    def _pastikan_bukan_admin_terakhir(self, exclude_id: int) -> None:
        with self._db.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM users WHERE role = 'Admin' AND id_user <> %s", (exclude_id,))
            if int(cur.fetchone()["cnt"]) == 0:
                raise IntegrityConstraintError("Tidak dapat menghapus atau menurunkan role Admin terakhir.")

    # ------------------------------------------------------------------
    # NARASUMBER (CRUD + Relasi Event)
    # ------------------------------------------------------------------

    def list_narasumber(self, keyword: str = "") -> list[Narasumber]:
        params: list[Any] = []
        where = ""
        kw = (keyword or "").strip()
        if kw:
            like = f"%{kw}%"
            where = "WHERE n.nama LIKE %s OR n.bidang_keahlian LIKE %s OR n.instansi LIKE %s OR n.email LIKE %s"
            params.extend([like, like, like, like])

        with self._db.cursor() as cur:
            cur.execute(f"SELECT * FROM narasumber n {where} ORDER BY n.nama ASC", tuple(params))
            rows = cur.fetchall()
            cur.execute(
                """
                SELECT en.id_narasumber, e.id_event, e.judul
                FROM event_narasumber en
                JOIN events e ON e.id_event = en.id_event
                ORDER BY e.tanggal_mulai DESC
                """
            )
            links = cur.fetchall()

        link_map: dict[int, tuple[list[int], list[str]]] = {}
        for lnk in links:
            ids, titles = link_map.setdefault(int(lnk["id_narasumber"]), ([], []))
            ids.append(int(lnk["id_event"]))
            titles.append(lnk["judul"])

        result: list[Narasumber] = []
        for row in rows:
            ids, titles = link_map.get(int(row["id_narasumber"]), ([], []))
            row["event_ids"] = ids
            row["daftar_judul_event"] = titles
            result.append(Narasumber.from_record(row))
        return result

    def create_narasumber(
        self,
        actor: User,
        nama: str,
        bidang_keahlian: str,
        email: str,
        telepon: str,
        instansi: str = "",
    ) -> Narasumber:
        if not actor.boleh_kelola_narasumber():
            raise AuthorizationError("Hanya Admin yang dapat menambah data narasumber.")
        obj = Narasumber(None, nama, bidang_keahlian, email, telepon, instansi)
        with self._db.transaction() as (_, cur):
            cur.execute("SELECT id_narasumber FROM narasumber WHERE email = %s", (obj.email,))
            if cur.fetchone():
                raise ValidationError(f"Email narasumber '{obj.email}' sudah terdaftar.")
            cur.execute(
                """
                INSERT INTO narasumber (nama, bidang_keahlian, instansi, email, telepon)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (obj.nama, obj.bidang_keahlian, obj.instansi, obj.email, obj.telepon),
            )
            new_id = cur.lastrowid
            cur.execute("SELECT * FROM narasumber WHERE id_narasumber = %s", (new_id,))
            row = cur.fetchone()
        return Narasumber.from_record(row)

    def update_narasumber(
        self,
        actor: User,
        id_narasumber: int,
        nama: str,
        bidang_keahlian: str,
        email: str,
        telepon: str,
        instansi: str = "",
    ) -> Narasumber:
        if not actor.boleh_kelola_narasumber():
            raise AuthorizationError("Hanya Admin yang dapat mengubah data narasumber.")
        obj = Narasumber(id_narasumber, nama, bidang_keahlian, email, telepon, instansi)
        with self._db.transaction() as (_, cur):
            cur.execute(
                "SELECT id_narasumber FROM narasumber WHERE email = %s AND id_narasumber <> %s",
                (obj.email, id_narasumber),
            )
            if cur.fetchone():
                raise ValidationError(f"Email narasumber '{obj.email}' sudah digunakan narasumber lain.")
            cur.execute(
                """
                UPDATE narasumber
                SET nama = %s, bidang_keahlian = %s, instansi = %s, email = %s, telepon = %s
                WHERE id_narasumber = %s
                """,
                (obj.nama, obj.bidang_keahlian, obj.instansi, obj.email, obj.telepon, id_narasumber),
            )
            if cur.rowcount == 0:
                raise ValidationError(f"Narasumber ID {id_narasumber} tidak ditemukan.")
            cur.execute("SELECT * FROM narasumber WHERE id_narasumber = %s", (id_narasumber,))
            row = cur.fetchone()
        return Narasumber.from_record(row)

    def delete_narasumber(self, actor: User, id_narasumber: int) -> None:
        if not actor.boleh_kelola_narasumber():
            raise AuthorizationError("Hanya Admin yang dapat menghapus data narasumber.")
        with self._db.transaction() as (_, cur):
            cur.execute("DELETE FROM narasumber WHERE id_narasumber = %s", (id_narasumber,))
            if cur.rowcount == 0:
                raise ValidationError(f"Narasumber ID {id_narasumber} tidak ditemukan.")

    # ------------------------------------------------------------------
    # EVENT (CRUD + Search + Kuota + Many-to-Many Narasumber)
    # ------------------------------------------------------------------

    def list_events(self, keyword: str = "", status: str = "Semua") -> list[Event]:
        clauses: list[str] = []
        params: list[Any] = []
        if status and status != "Semua":
            clauses.append("e.status = %s")
            params.append(status)
        kw = (keyword or "").strip()
        if kw:
            like = f"%{kw}%"
            clauses.append("(e.judul LIKE %s OR e.lokasi LIKE %s OR e.kategori LIKE %s OR e.deskripsi LIKE %s)")
            params.extend([like, like, like, like])
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""

        sql = f"""
            SELECT e.*,
                   COALESCE(SUM(CASE WHEN r.status_registrasi = 'Terdaftar' THEN 1 ELSE 0 END), 0) AS jumlah_pendaftar
            FROM events e
            LEFT JOIN registrasi r ON r.id_event = e.id_event
            {where}
            GROUP BY e.id_event
            ORDER BY e.tanggal_mulai ASC
        """
        with self._db.cursor() as cur:
            cur.execute(sql, tuple(params))
            event_rows = cur.fetchall()
            cur.execute(
                """
                SELECT en.id_event, n.*
                FROM event_narasumber en
                JOIN narasumber n ON n.id_narasumber = en.id_narasumber
                ORDER BY n.nama ASC
                """
            )
            speaker_rows = cur.fetchall()

        speaker_map: dict[int, list[Narasumber]] = {}
        for srow in speaker_rows:
            eid = int(srow["id_event"])
            speaker_map.setdefault(eid, []).append(Narasumber.from_record(srow))

        return [
            Event.from_record(erow, daftar_narasumber=speaker_map.get(int(erow["id_event"]), []))
            for erow in event_rows
        ]

    def get_event(self, id_event: int) -> Event:
        with self._db.cursor() as cur:
            cur.execute(
                """
                SELECT e.*,
                       COALESCE(SUM(CASE WHEN r.status_registrasi = 'Terdaftar' THEN 1 ELSE 0 END), 0) AS jumlah_pendaftar
                FROM events e
                LEFT JOIN registrasi r ON r.id_event = e.id_event
                WHERE e.id_event = %s
                GROUP BY e.id_event
                """,
                (id_event,),
            )
            row = cur.fetchone()
            if not row:
                raise EventNotFoundError(f"Event dengan ID {id_event} tidak ditemukan.")
            cur.execute(
                """
                SELECT n.*
                FROM event_narasumber en
                JOIN narasumber n ON n.id_narasumber = en.id_narasumber
                WHERE en.id_event = %s
                ORDER BY n.nama ASC
                """,
                (id_event,),
            )
            speakers = [Narasumber.from_record(s) for s in cur.fetchall()]
        return Event.from_record(row, daftar_narasumber=speakers)

    def create_event(
        self,
        actor: User,
        judul: str,
        kategori: str,
        tanggal_mulai: datetime | str,
        tanggal_selesai: datetime | str,
        lokasi: str,
        kuota: int,
        biaya: float,
        status: str,
        deskripsi: str,
        narasumber_ids: list[int] | None = None,
    ) -> Event:
        """Membuat Event baru + relasi Many-to-Many narasumber dalam 1 transaksi MySQL."""
        if not actor.boleh_kelola_event():
            raise AuthorizationError("Hanya Admin yang dapat membuat event baru.")
        # Validasi format tanggal, kuota, dan biaya lewat constructor Event sebelum menyentuh DB.
        event_obj = Event(
            id_event=None,
            judul=judul,
            kategori=kategori,
            tanggal_mulai=tanggal_mulai,
            tanggal_selesai=tanggal_selesai,
            lokasi=lokasi,
            kuota=kuota,
            biaya=biaya,
            status=status,
            deskripsi=deskripsi,
            jumlah_pendaftar=0,
            created_by=actor.id_user,
        )
        speaker_ids = list(dict.fromkeys(int(x) for x in (narasumber_ids or [])))
        with self._db.transaction() as (_, cur):
            cur.execute(
                """
                INSERT INTO events
                    (judul, kategori, tanggal_mulai, tanggal_selesai, lokasi, kuota, biaya, status, deskripsi, created_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    event_obj.judul,
                    event_obj.kategori,
                    event_obj.tanggal_mulai,
                    event_obj.tanggal_selesai,
                    event_obj.lokasi,
                    event_obj.kuota,
                    event_obj.biaya,
                    event_obj.status,
                    event_obj.deskripsi,
                    actor.id_user,
                ),
            )
            new_id = int(cur.lastrowid)
            for idx, sid in enumerate(speaker_ids):
                peran = "Pembicara Utama" if idx == 0 else "Panelis / Co-Instruktur"
                cur.execute(
                    "INSERT INTO event_narasumber (id_event, id_narasumber, peran_sesi) VALUES (%s, %s, %s)",
                    (new_id, sid, peran),
                )
        return self.get_event(new_id)

    def update_event(
        self,
        actor: User,
        id_event: int,
        judul: str,
        kategori: str,
        tanggal_mulai: datetime | str,
        tanggal_selesai: datetime | str,
        lokasi: str,
        kuota: int,
        biaya: float,
        status: str,
        deskripsi: str,
        narasumber_ids: list[int] | None = None,
    ) -> Event:
        if not actor.boleh_kelola_event():
            raise AuthorizationError("Hanya Admin yang dapat mengubah data event.")
        existing = self.get_event(id_event)
        existing.ubah_kuota(int(kuota))
        updated = Event(
            id_event=id_event,
            judul=judul,
            kategori=kategori,
            tanggal_mulai=tanggal_mulai,
            tanggal_selesai=tanggal_selesai,
            lokasi=lokasi,
            kuota=kuota,
            biaya=biaya,
            status=status,
            deskripsi=deskripsi,
            jumlah_pendaftar=existing.jumlah_pendaftar,
            created_by=existing.created_by,
        )
        speaker_ids = list(dict.fromkeys(int(x) for x in (narasumber_ids or [])))
        with self._db.transaction() as (_, cur):
            cur.execute(
                """
                UPDATE events
                SET judul = %s, kategori = %s, tanggal_mulai = %s, tanggal_selesai = %s,
                    lokasi = %s, kuota = %s, biaya = %s, status = %s, deskripsi = %s
                WHERE id_event = %s
                """,
                (
                    updated.judul,
                    updated.kategori,
                    updated.tanggal_mulai,
                    updated.tanggal_selesai,
                    updated.lokasi,
                    updated.kuota,
                    updated.biaya,
                    updated.status,
                    updated.deskripsi,
                    id_event,
                ),
            )
            cur.execute("DELETE FROM event_narasumber WHERE id_event = %s", (id_event,))
            for idx, sid in enumerate(speaker_ids):
                peran = "Pembicara Utama" if idx == 0 else "Panelis / Co-Instruktur"
                cur.execute(
                    "INSERT INTO event_narasumber (id_event, id_narasumber, peran_sesi) VALUES (%s, %s, %s)",
                    (id_event, sid, peran),
                )
        return self.get_event(id_event)

    def delete_event(self, actor: User, id_event: int) -> None:
        """Menghapus Event dengan proteksi integritas bila masih memiliki pendaftar aktif."""
        if not actor.boleh_kelola_event():
            raise AuthorizationError("Hanya Admin yang dapat menghapus event.")
        event = self.get_event(id_event)
        with self._db.transaction() as (_, cur):
            cur.execute(
                """
                SELECT COUNT(*) AS cnt FROM registrasi
                WHERE id_event = %s AND status_registrasi = 'Terdaftar'
                """,
                (id_event,),
            )
            aktif = int(cur.fetchone()["cnt"])
            if aktif > 0:
                raise IntegrityConstraintError(
                    f"Event '{event.judul}' tidak dapat dihapus karena masih memiliki {aktif} "
                    "pendaftar aktif. Ubah status event ke 'Dibatalkan'/'Selesai' atau hapus "
                    "registrasi terkait terlebih dahulu."
                )
            cur.execute("DELETE FROM registrasi WHERE id_event = %s", (id_event,))
            cur.execute("DELETE FROM events WHERE id_event = %s", (id_event,))

    # ------------------------------------------------------------------
    # REGISTRASI & PEMBAYARAN SIMULASI
    # ------------------------------------------------------------------

    def list_registrations(
        self,
        id_event: int | None = None,
        id_peserta: int | None = None,
        status_pembayaran: str = "Semua",
        keyword: str = "",
    ) -> list[Registrasi]:
        clauses: list[str] = []
        params: list[Any] = []
        if id_event is not None:
            clauses.append("r.id_event = %s")
            params.append(id_event)
        if id_peserta is not None:
            clauses.append("r.id_peserta = %s")
            params.append(id_peserta)
        if status_pembayaran and status_pembayaran != "Semua":
            clauses.append("r.status_pembayaran = %s")
            params.append(status_pembayaran)
        kw = (keyword or "").strip()
        if kw:
            like = f"%{kw}%"
            clauses.append("(r.kode_registrasi LIKE %s OR e.judul LIKE %s OR u.nama LIKE %s OR u.email LIKE %s)")
            params.extend([like, like, like, like])
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""

        sql = f"""
            SELECT r.*, e.judul AS judul_event, e.tanggal_mulai AS tanggal_event,
                   u.nama AS nama_peserta, u.email AS email_peserta
            FROM registrasi r
            JOIN events e ON e.id_event = r.id_event
            JOIN users u ON u.id_user = r.id_peserta
            {where}
            ORDER BY r.tanggal_daftar DESC, r.id_registrasi DESC
        """
        with self._db.cursor() as cur:
            cur.execute(sql, tuple(params))
            rows = cur.fetchall()
        return [Registrasi.from_record(r) for r in rows]

    def get_registration(self, id_registrasi: int) -> Registrasi:
        with self._db.cursor() as cur:
            cur.execute(
                """
                SELECT r.*, e.judul AS judul_event, e.tanggal_mulai AS tanggal_event,
                       u.nama AS nama_peserta, u.email AS email_peserta
                FROM registrasi r
                JOIN events e ON e.id_event = r.id_event
                JOIN users u ON u.id_user = r.id_peserta
                WHERE r.id_registrasi = %s
                """,
                (id_registrasi,),
            )
            row = cur.fetchone()
        if not row:
            raise ValidationError(f"Data registrasi ID {id_registrasi} tidak ditemukan.")
        return Registrasi.from_record(row)

    def register_participant(self, actor: User, id_event: int, id_peserta: int) -> Registrasi:
        """Mendaftarkan peserta ke event dalam 1 transaksi terkunci (anti ganda & anti overbooking)."""
        if not actor.boleh_kelola_registrasi():
            if not (isinstance(actor, Peserta) and actor.id_user == id_peserta):
                raise AuthorizationError("Anda tidak memiliki izin mendaftarkan peserta tersebut.")

        with self._db.transaction() as (_, cur):
            # Kunci baris event agar pengecekan kuota bebas race condition.
            cur.execute("SELECT * FROM events WHERE id_event = %s FOR UPDATE", (id_event,))
            erow = cur.fetchone()
            if not erow:
                raise EventNotFoundError(f"Event dengan ID {id_event} tidak ditemukan.")

            cur.execute("SELECT * FROM users WHERE id_user = %s AND role = 'Peserta'", (id_peserta,))
            prow = cur.fetchone()
            if not prow:
                raise ValidationError("Data peserta tidak ditemukan.")
            peserta_obj = User.from_record(prow)
            assert isinstance(peserta_obj, Peserta)

            cur.execute(
                """
                SELECT COUNT(*) AS cnt FROM registrasi
                WHERE id_event = %s AND status_registrasi = 'Terdaftar'
                """,
                (id_event,),
            )
            erow["jumlah_pendaftar"] = int(cur.fetchone()["cnt"])
            event_obj = Event.from_record(erow)

            cur.execute(
                "SELECT * FROM registrasi WHERE id_event = %s AND id_peserta = %s",
                (id_event, id_peserta),
            )
            existing = cur.fetchone()
            if existing and existing["status_registrasi"] == "Terdaftar":
                raise DuplicateRegistrationError(
                    f"Peserta '{peserta_obj.nama}' sudah terdaftar pada event '{event_obj.judul}'."
                )

            kode = existing["kode_registrasi"] if existing else _generate_registration_code()
            reg_obj = Registrasi.buat_baru(event_obj, peserta_obj, kode)

            if existing:
                reg_id = int(existing["id_registrasi"])
                cur.execute(
                    """
                    UPDATE registrasi
                    SET tanggal_daftar = %s, status_registrasi = 'Terdaftar',
                        status_pembayaran = %s, nominal_bayar = %s,
                        metode_pembayaran = NULL, tanggal_bayar = NULL
                    WHERE id_registrasi = %s
                    """,
                    (reg_obj.tanggal_daftar, reg_obj.status_pembayaran, reg_obj.nominal_bayar, reg_id),
                )
                cur.execute(
                    """
                    INSERT INTO kehadiran (id_registrasi, status_kehadiran, waktu_checkin, catatan, dicatat_oleh)
                    VALUES (%s, 'Belum Dicatat', NULL, '', NULL)
                    ON DUPLICATE KEY UPDATE
                        status_kehadiran = 'Belum Dicatat', waktu_checkin = NULL, catatan = '', dicatat_oleh = NULL
                    """,
                    (reg_id,),
                )
            else:
                cur.execute(
                    """
                    INSERT INTO registrasi
                        (kode_registrasi, id_event, id_peserta, tanggal_daftar,
                         status_registrasi, status_pembayaran, nominal_bayar)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        reg_obj.kode_registrasi,
                        reg_obj.id_event,
                        reg_obj.id_peserta,
                        reg_obj.tanggal_daftar,
                        reg_obj.status_registrasi,
                        reg_obj.status_pembayaran,
                        reg_obj.nominal_bayar,
                    ),
                )
                reg_id = int(cur.lastrowid)
                cur.execute(
                    "INSERT INTO kehadiran (id_registrasi, status_kehadiran) VALUES (%s, 'Belum Dicatat')",
                    (reg_id,),
                )

            # Perbarui state objek Event untuk memverifikasi invariant kuota internal via assert.
            event_obj.tambah_pendaftar()

        return self.get_registration(reg_id)

    def confirm_payment(self, actor: User, id_registrasi: int, metode: str) -> Registrasi:
        reg = self.get_registration(id_registrasi)
        if not actor.boleh_kelola_registrasi():
            if not (isinstance(actor, Peserta) and actor.id_user == reg.id_peserta):
                raise AuthorizationError("Anda tidak memiliki izin mengonfirmasi pembayaran ini.")
        reg.konfirmasi_pembayaran(metode)
        with self._db.transaction() as (_, cur):
            cur.execute(
                """
                UPDATE registrasi
                SET status_pembayaran = %s, metode_pembayaran = %s, tanggal_bayar = %s
                WHERE id_registrasi = %s
                """,
                (reg.status_pembayaran, reg.metode_pembayaran, reg.tanggal_bayar, id_registrasi),
            )
        return self.get_registration(id_registrasi)

    def cancel_registration(self, actor: User, id_registrasi: int) -> Registrasi:
        reg = self.get_registration(id_registrasi)
        if not actor.boleh_kelola_registrasi():
            if not (isinstance(actor, Peserta) and actor.id_user == reg.id_peserta):
                raise AuthorizationError("Anda tidak memiliki izin membatalkan registrasi ini.")
        reg.batalkan()
        with self._db.transaction() as (_, cur):
            cur.execute(
                "UPDATE registrasi SET status_registrasi = 'Dibatalkan' WHERE id_registrasi = %s",
                (id_registrasi,),
            )
            cur.execute(
                """
                UPDATE kehadiran
                SET status_kehadiran = 'Belum Dicatat', waktu_checkin = NULL,
                    catatan = 'Registrasi dibatalkan', dicatat_oleh = %s
                WHERE id_registrasi = %s
                """,
                (actor.id_user, id_registrasi),
            )
        return self.get_registration(id_registrasi)

    def delete_registration(self, actor: User, id_registrasi: int) -> None:
        if not actor.boleh_kelola_registrasi():
            raise AuthorizationError("Hanya Admin atau Panitia yang dapat menghapus data registrasi.")
        with self._db.transaction() as (_, cur):
            cur.execute("DELETE FROM registrasi WHERE id_registrasi = %s", (id_registrasi,))
            if cur.rowcount == 0:
                raise ValidationError(f"Registrasi ID {id_registrasi} tidak ditemukan.")

    # ------------------------------------------------------------------
    # KEHADIRAN
    # ------------------------------------------------------------------

    def list_attendance(
        self,
        id_event: int | None = None,
        id_peserta: int | None = None,
        status_kehadiran: str = "Semua",
        include_cancelled: bool = False,
    ) -> list[Kehadiran]:
        clauses: list[str] = []
        params: list[Any] = []
        if not include_cancelled:
            clauses.append("r.status_registrasi = 'Terdaftar'")
        if id_event is not None:
            clauses.append("r.id_event = %s")
            params.append(id_event)
        if id_peserta is not None:
            clauses.append("r.id_peserta = %s")
            params.append(id_peserta)
        if status_kehadiran and status_kehadiran != "Semua":
            clauses.append("k.status_kehadiran = %s")
            params.append(status_kehadiran)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""

        sql = f"""
            SELECT k.*, r.id_event, r.id_peserta, r.kode_registrasi,
                   r.status_pembayaran, r.status_registrasi,
                   e.judul AS judul_event, u.nama AS nama_peserta
            FROM kehadiran k
            JOIN registrasi r ON r.id_registrasi = k.id_registrasi
            JOIN events e ON e.id_event = r.id_event
            JOIN users u ON u.id_user = r.id_peserta
            {where}
            ORDER BY e.tanggal_mulai ASC, u.nama ASC
        """
        with self._db.cursor() as cur:
            cur.execute(sql, tuple(params))
            rows = cur.fetchall()
        return [Kehadiran.from_record(r) for r in rows]

    def record_attendance(
        self,
        actor: User,
        id_registrasi: int,
        status: str,
        catatan: str = "",
    ) -> Kehadiran:
        if not actor.boleh_catat_kehadiran():
            raise AuthorizationError("Hanya Admin atau Panitia yang dapat mencatat kehadiran.")

        reg = self.get_registration(id_registrasi)
        with self._db.transaction() as (_, cur):
            cur.execute("SELECT * FROM kehadiran WHERE id_registrasi = %s", (id_registrasi,))
            krow = cur.fetchone()
            if not krow:
                cur.execute(
                    "INSERT INTO kehadiran (id_registrasi, status_kehadiran) VALUES (%s, 'Belum Dicatat')",
                    (id_registrasi,),
                )
                cur.execute("SELECT * FROM kehadiran WHERE id_registrasi = %s", (id_registrasi,))
                krow = cur.fetchone()

            kehadiran_obj = Kehadiran.from_record(krow)
            # Validasi aturan bisnis (termasuk blokir Unpaid saat Hadir) + assertion internal.
            kehadiran_obj.catat_kehadiran(status=status, registrasi=reg, catatan=catatan, dicatat_oleh=actor.id_user)

            cur.execute(
                """
                UPDATE kehadiran
                SET status_kehadiran = %s, waktu_checkin = %s, catatan = %s, dicatat_oleh = %s
                WHERE id_registrasi = %s
                """,
                (
                    kehadiran_obj.status_kehadiran,
                    kehadiran_obj.waktu_checkin,
                    kehadiran_obj.catatan,
                    actor.id_user,
                    id_registrasi,
                ),
            )
            cur.execute(
                """
                SELECT k.*, r.id_event, r.id_peserta, r.kode_registrasi,
                       r.status_pembayaran, r.status_registrasi,
                       e.judul AS judul_event, u.nama AS nama_peserta
                FROM kehadiran k
                JOIN registrasi r ON r.id_registrasi = k.id_registrasi
                JOIN events e ON e.id_event = r.id_event
                JOIN users u ON u.id_user = r.id_peserta
                WHERE k.id_registrasi = %s
                """,
                (id_registrasi,),
            )
            updated_row = cur.fetchone()
        return Kehadiran.from_record(updated_row)

    # ------------------------------------------------------------------
    # DASHBOARD & KOLEKSI OBJEK PERSISTEN (PICKLE)
    # ------------------------------------------------------------------

    def get_dashboard_summary(self, actor: User) -> dict[str, Any]:
        with self._db.cursor() as cur:
            if isinstance(actor, Peserta):
                cur.execute(
                    "SELECT COUNT(*) AS cnt FROM events WHERE status = 'Terjadwal'"
                )
                event_terbuka = int(cur.fetchone()["cnt"])
                cur.execute(
                    """
                    SELECT
                        SUM(CASE WHEN status_registrasi = 'Terdaftar' THEN 1 ELSE 0 END) AS total_reg,
                        SUM(CASE WHEN status_registrasi = 'Terdaftar' AND status_pembayaran = 'Unpaid' THEN 1 ELSE 0 END) AS unpaid_cnt
                    FROM registrasi
                    WHERE id_peserta = %s
                    """,
                    (actor.id_user,),
                )
                rstat = cur.fetchone()
                cur.execute(
                    """
                    SELECT COUNT(*) AS cnt
                    FROM kehadiran k
                    JOIN registrasi r ON r.id_registrasi = k.id_registrasi
                    WHERE r.id_peserta = %s AND k.status_kehadiran = 'Hadir'
                    """,
                    (actor.id_user,),
                )
                hadir_cnt = int(cur.fetchone()["cnt"])
                return {
                    "event_terbuka": event_terbuka,
                    "registrasi_saya": int(rstat["total_reg"] or 0),
                    "belum_bayar": int(rstat["unpaid_cnt"] or 0),
                    "total_hadir": hadir_cnt,
                }

            cur.execute("SELECT COUNT(*) AS cnt, COALESCE(SUM(kuota), 0) AS total_kuota FROM events")
            ev = cur.fetchone()
            cur.execute("SELECT COUNT(*) AS cnt FROM users WHERE role = 'Peserta'")
            peserta_cnt = int(cur.fetchone()["cnt"])
            cur.execute("SELECT COUNT(*) AS cnt FROM narasumber")
            narasumber_cnt = int(cur.fetchone()["cnt"])
            cur.execute(
                """
                SELECT
                    SUM(CASE WHEN status_registrasi = 'Terdaftar' THEN 1 ELSE 0 END) AS reg_aktif,
                    SUM(CASE WHEN status_registrasi = 'Terdaftar' AND status_pembayaran = 'Unpaid' THEN 1 ELSE 0 END) AS reg_unpaid,
                    COALESCE(SUM(CASE WHEN status_registrasi = 'Terdaftar' AND status_pembayaran = 'Paid' THEN nominal_bayar ELSE 0 END), 0) AS total_bayar
                FROM registrasi
                """
            )
            reg = cur.fetchone()
            cur.execute(
                """
                SELECT COUNT(*) AS cnt
                FROM kehadiran k
                JOIN registrasi r ON r.id_registrasi = k.id_registrasi
                WHERE r.status_registrasi = 'Terdaftar' AND k.status_kehadiran = 'Hadir'
                """
            )
            hadir_cnt = int(cur.fetchone()["cnt"])

        total_kuota = int(ev["total_kuota"] or 0)
        reg_aktif = int(reg["reg_aktif"] or 0)
        return {
            "total_event": int(ev["cnt"] or 0),
            "total_narasumber": narasumber_cnt,
            "total_peserta": peserta_cnt,
            "registrasi_aktif": reg_aktif,
            "total_hadir": hadir_cnt,
            "menunggu_bayar": int(reg["reg_unpaid"] or 0),
            "sisa_kuota_total": max(0, total_kuota - reg_aktif),
            "pendapatan_simulasi": float(reg["total_bayar"] or 0.0),
        }

    def load_all_collections(self) -> PersistenceObject:
        """Menghidrasi seluruh data utama MySQL ke koleksi objek PersistenceObject."""
        persistence = PersistenceObject()
        persistence.muat_koleksi(
            events=self.list_events(),
            narasumber=self.list_narasumber(),
            peserta=self.list_peserta(),
            registrasi=self.list_registrations(),
            kehadiran=self.list_attendance(include_cancelled=True),
        )
        return persistence

    def sync_restored_collections_to_db(
        self, actor: User, persistence: PersistenceObject
    ) -> dict[str, int]:
        """Menyinkronkan hasil restore .pkl kembali ke MySQL dalam 1 transaksi commit/rollback.

        Urutan upsert mengikuti ketergantungan Foreign Key:
        1. narasumber -> 2. peserta (users) -> 3. events & event_narasumber ->
        4. registrasi -> 5. kehadiran. Bila ada 1 gagal, seluruh transaksi di-rollback.
        """
        if not actor.boleh_sync_backup():
            raise AuthorizationError("Hanya Admin yang dapat menyinkronkan hasil restore ke MySQL.")

        koleksi = persistence.semua_koleksi()
        counts = {k: len(v) for k, v in koleksi.items()}
        if sum(counts.values()) == 0:
            raise ValidationError("Koleksi hasil restore kosong; tidak ada data untuk disinkronkan.")

        default_peserta_hash = hash_password("peserta123")
        with self._db.transaction() as (_, cur):
            # 1. Narasumber
            for n in koleksi["narasumber"]:
                cur.execute(
                    """
                    INSERT INTO narasumber (id_narasumber, nama, bidang_keahlian, instansi, email, telepon)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        nama = VALUES(nama),
                        bidang_keahlian = VALUES(bidang_keahlian),
                        instansi = VALUES(instansi),
                        email = VALUES(email),
                        telepon = VALUES(telepon)
                    """,
                    (n.id_narasumber, n.nama, n.bidang_keahlian, n.instansi, n.email, n.telepon),
                )

            # 2. Peserta
            for p in koleksi["peserta"]:
                pwd_hash = p.password_hash or default_peserta_hash
                cur.execute(
                    """
                    INSERT INTO users
                        (id_user, username, password_hash, nama, email, telepon, role, jabatan_atau_instansi)
                    VALUES (%s, %s, %s, %s, %s, %s, 'Peserta', %s)
                    ON DUPLICATE KEY UPDATE
                        nama = VALUES(nama),
                        email = VALUES(email),
                        telepon = VALUES(telepon),
                        jabatan_atau_instansi = VALUES(jabatan_atau_instansi)
                    """,
                    (p.id_user, p.username, pwd_hash, p.nama, p.email, p.telepon, p.instansi),
                )

            # 3. Events + event_narasumber
            for e in koleksi["events"]:
                cur.execute(
                    """
                    INSERT INTO events
                        (id_event, judul, kategori, tanggal_mulai, tanggal_selesai, lokasi,
                         kuota, biaya, status, deskripsi, created_by)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        judul = VALUES(judul),
                        kategori = VALUES(kategori),
                        tanggal_mulai = VALUES(tanggal_mulai),
                        tanggal_selesai = VALUES(tanggal_selesai),
                        lokasi = VALUES(lokasi),
                        kuota = VALUES(kuota),
                        biaya = VALUES(biaya),
                        status = VALUES(status),
                        deskripsi = VALUES(deskripsi)
                    """,
                    (
                        e.id_event,
                        e.judul,
                        e.kategori,
                        e.tanggal_mulai,
                        e.tanggal_selesai,
                        e.lokasi,
                        e.kuota,
                        e.biaya,
                        e.status,
                        e.deskripsi,
                        actor.id_user,
                    ),
                )
                if e.id_event is not None:
                    cur.execute("DELETE FROM event_narasumber WHERE id_event = %s", (e.id_event,))
                    for idx, sp in enumerate(e.daftar_narasumber):
                        if sp.id_narasumber is not None:
                            peran = "Pembicara Utama" if idx == 0 else "Panelis / Co-Instruktur"
                            cur.execute(
                                """
                                INSERT IGNORE INTO event_narasumber (id_event, id_narasumber, peran_sesi)
                                VALUES (%s, %s, %s)
                                """,
                                (e.id_event, sp.id_narasumber, peran),
                            )

            # 4. Registrasi
            for r in koleksi["registrasi"]:
                cur.execute(
                    """
                    INSERT INTO registrasi
                        (id_registrasi, kode_registrasi, id_event, id_peserta, tanggal_daftar,
                         status_registrasi, status_pembayaran, nominal_bayar, metode_pembayaran, tanggal_bayar)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        status_registrasi = VALUES(status_registrasi),
                        status_pembayaran = VALUES(status_pembayaran),
                        nominal_bayar = VALUES(nominal_bayar),
                        metode_pembayaran = VALUES(metode_pembayaran),
                        tanggal_bayar = VALUES(tanggal_bayar)
                    """,
                    (
                        r.id_registrasi,
                        r.kode_registrasi,
                        r.id_event,
                        r.id_peserta,
                        r.tanggal_daftar,
                        r.status_registrasi,
                        r.status_pembayaran,
                        r.nominal_bayar,
                        r.metode_pembayaran,
                        r.tanggal_bayar,
                    ),
                )

            # 5. Kehadiran
            for k in koleksi["kehadiran"]:
                cur.execute(
                    """
                    INSERT INTO kehadiran
                        (id_kehadiran, id_registrasi, status_kehadiran, waktu_checkin, catatan, dicatat_oleh)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        status_kehadiran = VALUES(status_kehadiran),
                        waktu_checkin = VALUES(waktu_checkin),
                        catatan = VALUES(catatan),
                        dicatat_oleh = VALUES(dicatat_oleh)
                    """,
                    (
                        k.id_kehadiran,
                        k.id_registrasi,
                        k.status_kehadiran,
                        k.waktu_checkin,
                        k.catatan,
                        k.dicatat_oleh or actor.id_user,
                    ),
                )

        return counts
