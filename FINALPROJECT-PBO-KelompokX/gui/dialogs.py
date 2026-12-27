"""Dialog modal Tkinter/ttk untuk konfigurasi DB, autentikasi, CRUD, pembayaran, dan kehadiran.

Semua dialog mewarisi _BaseDialog (Inheritance pada komponen GUI) agar perilaku modal
(transient, grab_set, posisi tengah layar, dan tombol Escape) seragam dan bebas duplikasi.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any

from database.connection import DEFAULT_SCHEMA_PATH, DatabaseConnection
from gui.theme import COLORS, FONTS, center_window
from models.event import DATETIME_FMT, Event, KATEGORI_VALID, STATUS_EVENT_VALID
from models.exceptions import EventAppError
from models.kehadiran import Kehadiran
from models.narasumber import Narasumber
from models.registrasi import METODE_PEMBAYARAN_VALID, Registrasi
from models.user import Peserta, User
from services.event_service import EventService


class _BaseDialog(tk.Toplevel):
    """Base modal dialog dengan positioning tengah layar dan handling tombol Escape."""

    def __init__(self, parent: tk.Misc, title: str, width: int, height: int) -> None:
        super().__init__(parent)
        self.title(title)
        self.configure(bg=COLORS["surface"])
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.result: dict[str, Any] | None = None
        self.bind("<Escape>", lambda _e: self.destroy())
        center_window(self, width, height)


class ConnectionDialog(_BaseDialog):
    """Dialog pengaturan koneksi MySQL + Uji Koneksi + Inisialisasi Schema SQL."""

    def __init__(self, parent: tk.Misc, db: DatabaseConnection) -> None:
        super().__init__(parent, "Pengaturan Koneksi MySQL", 470, 390)
        self._db = db
        self.connected = False

        body = tk.Frame(self, bg=COLORS["surface"], padx=22, pady=18)
        body.pack(fill="both", expand=True)

        tk.Label(body, text="Konfigurasi Database MySQL", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["heading"]).pack(anchor="w")
        tk.Label(
            body,
            text="Kredensial disimpan secara lokal pada file .env (tidak ikut di-commit).",
            bg=COLORS["surface"],
            fg=COLORS["muted"],
            font=FONTS["small"],
        ).pack(anchor="w", pady=(2, 14))

        form = tk.Frame(body, bg=COLORS["surface"])
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)

        self._host_var = tk.StringVar(value=db.host)
        self._port_var = tk.StringVar(value=str(db.port))
        self._user_var = tk.StringVar(value=db.user)
        self._pass_var = tk.StringVar(value=db.password)
        self._db_var = tk.StringVar(value=db.database)

        fields = [
            ("Host", self._host_var, False),
            ("Port", self._port_var, False),
            ("Username", self._user_var, False),
            ("Password", self._pass_var, True),
            ("Nama Database", self._db_var, False),
        ]
        for idx, (label, var, secret) in enumerate(fields):
            tk.Label(form, text=label, bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"]).grid(
                row=idx, column=0, sticky="w", pady=6, padx=(0, 12)
            )
            entry = ttk.Entry(form, textvariable=var, show="*" if secret else "")
            entry.grid(row=idx, column=1, sticky="ew", pady=6)

        self._status_lbl = tk.Label(body, text="", bg=COLORS["surface"], fg=COLORS["muted"], font=FONTS["small"], wraplength=420, justify="left")
        self._status_lbl.pack(fill="x", pady=(10, 12))

        btn_row1 = tk.Frame(body, bg=COLORS["surface"])
        btn_row1.pack(fill="x", pady=(0, 8))
        ttk.Button(btn_row1, text="Uji Koneksi", style="Secondary.TButton", command=self._on_test).pack(side="left", padx=(0, 8))
        ttk.Button(btn_row1, text="Inisialisasi Schema SQL", style="Warning.TButton", command=self._on_init_schema).pack(side="left")

        btn_row2 = tk.Frame(body, bg=COLORS["surface"])
        btn_row2.pack(fill="x", pady=(4, 0))
        ttk.Button(btn_row2, text="Batal", style="Secondary.TButton", command=self.destroy).pack(side="right")
        ttk.Button(btn_row2, text="Simpan & Hubungkan", style="Primary.TButton", command=self._on_save).pack(side="right", padx=(0, 8))

    def _apply_inputs(self) -> bool:
        try:
            port = int(self._port_var.get().strip())
        except ValueError:
            messagebox.showerror("Input Tidak Valid", "Port MySQL harus berupa angka (misal: 3306).", parent=self)
            return False
        self._db.update_config(
            host=self._host_var.get(),
            port=port,
            user=self._user_var.get(),
            password=self._pass_var.get(),
            database=self._db_var.get(),
        )
        return True

    def _on_test(self) -> None:
        if not self._apply_inputs():
            return
        ok, msg = self._db.test_connection(use_database=True)
        self._status_lbl.configure(text=msg, fg=COLORS["success"] if ok else COLORS["danger"])

    def _on_init_schema(self) -> None:
        if not self._apply_inputs():
            return
        ok_srv, msg_srv = self._db.test_connection(use_database=False)
        if not ok_srv:
            self._status_lbl.configure(text=msg_srv, fg=COLORS["danger"])
            messagebox.showerror("Koneksi Server Gagal", msg_srv, parent=self)
            return
        confirm = messagebox.askyesno(
            "Konfirmasi Inisialisasi Schema",
            f"Menjalankan database/schema.sql akan membuat ulang tabel & data contoh pada database '{self._db.database}'.\n\nLanjutkan?",
            parent=self,
        )
        if not confirm:
            return
        try:
            self._db.initialize_schema(DEFAULT_SCHEMA_PATH, target_database=self._db.database)
            self._db.save_config()
            self._status_lbl.configure(
                text=f"Schema SQL berhasil diinisialisasi pada '{self._db.database}'.",
                fg=COLORS["success"],
            )
            messagebox.showinfo(
                "Inisialisasi Berhasil",
                f"Database '{self._db.database}' dan data contoh berhasil dibuat!\nAnda dapat langsung klik 'Simpan & Hubungkan'.",
                parent=self,
            )
        except EventAppError as exc:
            self._status_lbl.configure(text=str(exc), fg=COLORS["danger"])
            messagebox.showerror("Gagal Inisialisasi", str(exc), parent=self)

    def _on_save(self) -> None:
        if not self._apply_inputs():
            return
        ok, msg = self._db.test_connection(use_database=True)
        if not ok:
            self._status_lbl.configure(text=msg, fg=COLORS["danger"])
            messagebox.showerror("Koneksi Gagal", msg, parent=self)
            return
        self._db.save_config()
        self.connected = True
        self.destroy()


class SignUpPesertaDialog(_BaseDialog):
    """Dialog pendaftaran akun Peserta mandiri dari layar Login."""

    def __init__(self, parent: tk.Misc, service: EventService) -> None:
        super().__init__(parent, "Daftar Akun Peserta Baru", 460, 440)
        self._service = service
        self.created_user: Peserta | None = None

        body = tk.Frame(self, bg=COLORS["surface"], padx=22, pady=18)
        body.pack(fill="both", expand=True)

        tk.Label(body, text="Registrasi Akun Peserta", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["heading"]).pack(anchor="w")
        tk.Label(body, text="Akun yang dibuat otomatis memiliki role Peserta.", bg=COLORS["surface"], fg=COLORS["muted"], font=FONTS["small"]).pack(anchor="w", pady=(2, 12))

        form = tk.Frame(body, bg=COLORS["surface"])
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)

        self._vars = {
            "username": tk.StringVar(),
            "password": tk.StringVar(),
            "confirm": tk.StringVar(),
            "nama": tk.StringVar(),
            "email": tk.StringVar(),
            "telepon": tk.StringVar(),
            "instansi": tk.StringVar(value="Umum"),
        }
        rows = [
            ("Username", "username", False),
            ("Password (min 6)", "password", True),
            ("Ulangi Password", "confirm", True),
            ("Nama Lengkap", "nama", False),
            ("Email", "email", False),
            ("No. Telepon", "telepon", False),
            ("Instansi / Asal", "instansi", False),
        ]
        for idx, (lbl, key, secret) in enumerate(rows):
            tk.Label(form, text=lbl, bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"]).grid(
                row=idx, column=0, sticky="w", pady=5, padx=(0, 12)
            )
            ttk.Entry(form, textvariable=self._vars[key], show="*" if secret else "").grid(row=idx, column=1, sticky="ew", pady=5)

        btns = tk.Frame(body, bg=COLORS["surface"])
        btns.pack(fill="x", pady=(18, 0))
        ttk.Button(btns, text="Batal", style="Secondary.TButton", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Daftar Sekarang", style="Primary.TButton", command=self._on_submit).pack(side="right", padx=(0, 8))

    def _on_submit(self) -> None:
        if self._vars["password"].get() != self._vars["confirm"].get():
            messagebox.showerror("Password Tidak Cocok", "Konfirmasi password tidak sama.", parent=self)
            return
        try:
            self.created_user = self._service.register_peserta_account(
                username=self._vars["username"].get(),
                password=self._vars["password"].get(),
                nama=self._vars["nama"].get(),
                email=self._vars["email"].get(),
                telepon=self._vars["telepon"].get(),
                instansi=self._vars["instansi"].get(),
            )
            messagebox.showinfo(
                "Pendaftaran Berhasil",
                f"Akun Peserta '{self.created_user.username}' berhasil dibuat. Silakan login.",
                parent=self,
            )
            self.destroy()
        except EventAppError as exc:
            messagebox.showerror("Gagal Mendaftar", str(exc), parent=self)


class EventFormDialog(_BaseDialog):
    """Dialog tambah/ubah Event termasuk multi-select Narasumber (Many-to-Many)."""

    def __init__(
        self,
        parent: tk.Misc,
        all_narasumber: list[Narasumber],
        event: Event | None = None,
    ) -> None:
        super().__init__(parent, "Ubah Event" if event else "Tambah Event Baru", 560, 620)
        self._speakers = all_narasumber

        body = tk.Frame(self, bg=COLORS["surface"], padx=22, pady=16)
        body.pack(fill="both", expand=True)

        tk.Label(
            body,
            text="Ubah Detail Kegiatan" if event else "Buat Seminar / Workshop Baru",
            bg=COLORS["surface"],
            fg=COLORS["text"],
            font=FONTS["heading"],
        ).pack(anchor="w", pady=(0, 10))

        form = tk.Frame(body, bg=COLORS["surface"])
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)

        default_start = (datetime.now() + timedelta(days=7)).replace(hour=9, minute=0).strftime(DATETIME_FMT)
        default_end = (datetime.now() + timedelta(days=7)).replace(hour=12, minute=0).strftime(DATETIME_FMT)

        self._judul = tk.StringVar(value=event.judul if event else "")
        self._kategori = tk.StringVar(value=event.kategori if event else KATEGORI_VALID[0])
        self._mulai = tk.StringVar(value=event.tanggal_mulai.strftime(DATETIME_FMT) if event else default_start)
        self._selesai = tk.StringVar(value=event.tanggal_selesai.strftime(DATETIME_FMT) if event else default_end)
        self._lokasi = tk.StringVar(value=event.lokasi if event else "")
        self._kuota = tk.StringVar(value=str(event.kuota) if event else "30")
        self._biaya = tk.StringVar(value=str(int(event.biaya)) if event else "0")
        self._status = tk.StringVar(value=event.status if event else STATUS_EVENT_VALID[0])

        rows: list[tuple[str, tk.Widget]] = [
            ("Judul Event", ttk.Entry(form, textvariable=self._judul)),
            ("Kategori", ttk.Combobox(form, textvariable=self._kategori, values=KATEGORI_VALID, state="readonly")),
            ("Tanggal Mulai", ttk.Entry(form, textvariable=self._mulai)),
            ("Tanggal Selesai", ttk.Entry(form, textvariable=self._selesai)),
            ("Lokasi", ttk.Entry(form, textvariable=self._lokasi)),
            ("Kuota Peserta", ttk.Entry(form, textvariable=self._kuota)),
            ("Biaya (Rp, 0=Gratis)", ttk.Entry(form, textvariable=self._biaya)),
            ("Status Event", ttk.Combobox(form, textvariable=self._status, values=STATUS_EVENT_VALID, state="readonly")),
        ]
        for idx, (lbl, widget) in enumerate(rows):
            tk.Label(form, text=lbl, bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"]).grid(
                row=idx, column=0, sticky="w", pady=4, padx=(0, 12)
            )
            widget.grid(row=idx, column=1, sticky="ew", pady=4)

        tk.Label(form, text="Format waktu: YYYY-MM-DD HH:MM (contoh: 2027-01-25 09:00)", bg=COLORS["surface"], fg=COLORS["muted"], font=FONTS["small"]).grid(
            row=len(rows), column=1, sticky="w", pady=(0, 6)
        )

        # Deskripsi
        tk.Label(body, text="Deskripsi Singkat", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"]).pack(anchor="w", pady=(6, 2))
        self._desc = tk.Text(body, height=3, font=FONTS["body"], relief="solid", bd=1, wrap="word")
        self._desc.pack(fill="x")
        if event and event.deskripsi:
            self._desc.insert("1.0", event.deskripsi)

        # Multi-select Narasumber
        tk.Label(
            body,
            text="Pilih Narasumber (klik untuk memilih satu atau lebih):",
            bg=COLORS["surface"],
            fg=COLORS["text"],
            font=FONTS["body_bold"],
        ).pack(anchor="w", pady=(10, 2))
        lb_frame = tk.Frame(body, bg=COLORS["surface"])
        lb_frame.pack(fill="both", expand=True)
        self._speaker_lb = tk.Listbox(
            lb_frame,
            selectmode="multiple",
            height=5,
            font=FONTS["body"],
            exportselection=False,
            relief="solid",
            bd=1,
        )
        sb = ttk.Scrollbar(lb_frame, orient="vertical", command=self._speaker_lb.yview)
        self._speaker_lb.configure(yscrollcommand=sb.set)
        self._speaker_lb.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        selected_ids = {n.id_narasumber for n in (event.daftar_narasumber if event else [])}
        for idx, sp in enumerate(self._speakers):
            self._speaker_lb.insert("end", sp.ringkasan())
            if sp.id_narasumber in selected_ids:
                self._speaker_lb.selection_set(idx)

        btns = tk.Frame(body, bg=COLORS["surface"])
        btns.pack(fill="x", pady=(12, 0))
        ttk.Button(btns, text="Batal", style="Secondary.TButton", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Simpan Event", style="Primary.TButton", command=self._on_save).pack(side="right", padx=(0, 8))

    def _on_save(self) -> None:
        try:
            kuota = int(self._kuota.get().strip())
        except ValueError:
            messagebox.showerror("Input Tidak Valid", "Kuota harus berupa bilangan bulat.", parent=self)
            return
        try:
            biaya = float(self._biaya.get().strip().replace(".", "").replace(",", "."))
        except ValueError:
            messagebox.showerror("Input Tidak Valid", "Biaya harus berupa angka (>= 0).", parent=self)
            return

        sel_indices = self._speaker_lb.curselection()
        speaker_ids = [
            self._speakers[i].id_narasumber
            for i in sel_indices
            if self._speakers[i].id_narasumber is not None
        ]
        self.result = {
            "judul": self._judul.get(),
            "kategori": self._kategori.get(),
            "tanggal_mulai": self._mulai.get(),
            "tanggal_selesai": self._selesai.get(),
            "lokasi": self._lokasi.get(),
            "kuota": kuota,
            "biaya": biaya,
            "status": self._status.get(),
            "deskripsi": self._desc.get("1.0", "end").strip(),
            "narasumber_ids": speaker_ids,
        }
        self.destroy()


class NarasumberFormDialog(_BaseDialog):
    """Dialog tambah/ubah Narasumber."""

    def __init__(self, parent: tk.Misc, narasumber: Narasumber | None = None) -> None:
        super().__init__(parent, "Ubah Narasumber" if narasumber else "Tambah Narasumber", 460, 340)
        body = tk.Frame(self, bg=COLORS["surface"], padx=22, pady=18)
        body.pack(fill="both", expand=True)

        tk.Label(body, text="Profil Narasumber", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["heading"]).pack(anchor="w", pady=(0, 12))
        form = tk.Frame(body, bg=COLORS["surface"])
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)

        self._vars = {
            "nama": tk.StringVar(value=narasumber.nama if narasumber else ""),
            "bidang_keahlian": tk.StringVar(value=narasumber.bidang_keahlian if narasumber else ""),
            "instansi": tk.StringVar(value=narasumber.instansi if narasumber else ""),
            "email": tk.StringVar(value=narasumber.email if narasumber else ""),
            "telepon": tk.StringVar(value=narasumber.telepon if narasumber else ""),
        }
        rows = [
            ("Nama Lengkap", "nama"),
            ("Bidang Keahlian", "bidang_keahlian"),
            ("Instansi", "instansi"),
            ("Email", "email"),
            ("No. Telepon", "telepon"),
        ]
        for idx, (lbl, key) in enumerate(rows):
            tk.Label(form, text=lbl, bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"]).grid(
                row=idx, column=0, sticky="w", pady=6, padx=(0, 12)
            )
            ttk.Entry(form, textvariable=self._vars[key]).grid(row=idx, column=1, sticky="ew", pady=6)

        btns = tk.Frame(body, bg=COLORS["surface"])
        btns.pack(fill="x", pady=(18, 0))
        ttk.Button(btns, text="Batal", style="Secondary.TButton", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Simpan", style="Primary.TButton", command=self._on_save).pack(side="right", padx=(0, 8))

    def _on_save(self) -> None:
        self.result = {k: v.get() for k, v in self._vars.items()}
        self.destroy()


class UserFormDialog(_BaseDialog):
    """Dialog tambah/ubah Peserta atau Pengguna (Admin/Panitia/Peserta)."""

    def __init__(
        self,
        parent: tk.Misc,
        user: User | None = None,
        allow_role_select: bool = False,
        fixed_role: str = "Peserta",
    ) -> None:
        title = f"Ubah Data {user.role}" if user else f"Tambah {fixed_role if not allow_role_select else 'Pengguna'}"
        super().__init__(parent, title, 470, 430)
        self._is_edit = user is not None

        body = tk.Frame(self, bg=COLORS["surface"], padx=22, pady=18)
        body.pack(fill="both", expand=True)

        tk.Label(body, text=title, bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["heading"]).pack(anchor="w", pady=(0, 12))
        form = tk.Frame(body, bg=COLORS["surface"])
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)

        self._username = tk.StringVar(value=user.username if user else "")
        self._password = tk.StringVar(value="")
        self._nama = tk.StringVar(value=user.nama if user else "")
        self._email = tk.StringVar(value=user.email if user else "")
        self._telepon = tk.StringVar(value=user.telepon if user else "")
        self._role = tk.StringVar(value=user.role if user else fixed_role)
        self._detail = tk.StringVar(value=user.jabatan_atau_instansi if user else ("Umum" if fixed_role == "Peserta" else ""))

        row_idx = 0
        tk.Label(form, text="Username", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"]).grid(row=row_idx, column=0, sticky="w", pady=5, padx=(0, 12))
        uname_entry = ttk.Entry(form, textvariable=self._username, state="disabled" if self._is_edit else "normal")
        uname_entry.grid(row=row_idx, column=1, sticky="ew", pady=5)
        row_idx += 1

        pwd_lbl = "Password Baru (opsional)" if self._is_edit else "Password (min 6)"
        tk.Label(form, text=pwd_lbl, bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"]).grid(row=row_idx, column=0, sticky="w", pady=5, padx=(0, 12))
        ttk.Entry(form, textvariable=self._password, show="*").grid(row=row_idx, column=1, sticky="ew", pady=5)
        row_idx += 1

        if allow_role_select:
            tk.Label(form, text="Role", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"]).grid(row=row_idx, column=0, sticky="w", pady=5, padx=(0, 12))
            cb = ttk.Combobox(form, textvariable=self._role, values=("Admin", "Panitia", "Peserta"), state="readonly")
            cb.grid(row=row_idx, column=1, sticky="ew", pady=5)
            cb.bind("<<ComboboxSelected>>", lambda _e: self._sync_detail_label())
            row_idx += 1

        for lbl, var in [("Nama Lengkap", self._nama), ("Email", self._email), ("No. Telepon", self._telepon)]:
            tk.Label(form, text=lbl, bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"]).grid(row=row_idx, column=0, sticky="w", pady=5, padx=(0, 12))
            ttk.Entry(form, textvariable=var).grid(row=row_idx, column=1, sticky="ew", pady=5)
            row_idx += 1

        self._detail_lbl = tk.Label(form, text="Instansi / Asal", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"])
        self._detail_lbl.grid(row=row_idx, column=0, sticky="w", pady=5, padx=(0, 12))
        ttk.Entry(form, textvariable=self._detail).grid(row=row_idx, column=1, sticky="ew", pady=5)
        self._sync_detail_label()

        btns = tk.Frame(body, bg=COLORS["surface"])
        btns.pack(fill="x", pady=(18, 0))
        ttk.Button(btns, text="Batal", style="Secondary.TButton", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Simpan", style="Primary.TButton", command=self._on_save).pack(side="right", padx=(0, 8))

    def _sync_detail_label(self) -> None:
        r = self._role.get()
        labels = {"Admin": "Jabatan", "Panitia": "Divisi", "Peserta": "Instansi / Asal"}
        self._detail_lbl.configure(text=labels.get(r, "Keterangan"))

    def _on_save(self) -> None:
        self.result = {
            "username": self._username.get(),
            "password": self._password.get(),
            "nama": self._nama.get(),
            "email": self._email.get(),
            "telepon": self._telepon.get(),
            "role": self._role.get(),
            "detail": self._detail.get(),
        }
        self.destroy()


class RegisterParticipantDialog(_BaseDialog):
    """Dialog mendaftarkan Peserta ke Event (oleh Admin/Panitia)."""

    def __init__(self, parent: tk.Misc, events: list[Event], peserta_list: list[Peserta]) -> None:
        super().__init__(parent, "Daftarkan Peserta ke Event", 520, 290)
        self._events = events
        self._peserta = peserta_list

        body = tk.Frame(self, bg=COLORS["surface"], padx=22, pady=18)
        body.pack(fill="both", expand=True)

        tk.Label(body, text="Pendaftaran Peserta Event", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["heading"]).pack(anchor="w", pady=(0, 12))

        form = tk.Frame(body, bg=COLORS["surface"])
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)

        event_labels = [
            f"[{e.id_event}] {e.judul} ({e.status} | Sisa {e.sisa_kuota()}/{e.kuota} | {e.format_biaya()})"
            for e in events
        ]
        peserta_labels = [f"[{p.id_user}] {p.nama} ({p.email})" for p in peserta_list]

        self._ev_var = tk.StringVar(value=event_labels[0] if event_labels else "")
        self._ps_var = tk.StringVar(value=peserta_labels[0] if peserta_labels else "")

        tk.Label(form, text="Pilih Event", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"]).grid(row=0, column=0, sticky="w", pady=8, padx=(0, 12))
        self._ev_cb = ttk.Combobox(form, textvariable=self._ev_var, values=event_labels, state="readonly")
        self._ev_cb.grid(row=0, column=1, sticky="ew", pady=8)

        tk.Label(form, text="Pilih Peserta", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"]).grid(row=1, column=0, sticky="w", pady=8, padx=(0, 12))
        self._ps_cb = ttk.Combobox(form, textvariable=self._ps_var, values=peserta_labels, state="readonly")
        self._ps_cb.grid(row=1, column=1, sticky="ew", pady=8)

        tk.Label(
            body,
            text="Sistem otomatis memeriksa kuota event, status event, dan mencegah peserta terdaftar ganda.",
            bg=COLORS["surface"],
            fg=COLORS["muted"],
            font=FONTS["small"],
        ).pack(anchor="w", pady=(8, 0))

        btns = tk.Frame(body, bg=COLORS["surface"])
        btns.pack(fill="x", pady=(18, 0))
        ttk.Button(btns, text="Batal", style="Secondary.TButton", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Daftarkan", style="Success.TButton", command=self._on_save).pack(side="right", padx=(0, 8))

    def _on_save(self) -> None:
        ev_idx = self._ev_cb.current()
        ps_idx = self._ps_cb.current()
        if ev_idx < 0 or ps_idx < 0:
            messagebox.showwarning("Pilihan Kosong", "Pilih event dan peserta terlebih dahulu.", parent=self)
            return
        self.result = {
            "id_event": self._events[ev_idx].id_event,
            "id_peserta": self._peserta[ps_idx].id_user,
        }
        self.destroy()


class PaymentDialog(_BaseDialog):
    """Dialog konfirmasi pembayaran simulasi (Unpaid -> Paid)."""

    def __init__(self, parent: tk.Misc, reg: Registrasi) -> None:
        super().__init__(parent, "Konfirmasi Pembayaran Simulasi", 440, 290)
        body = tk.Frame(self, bg=COLORS["surface"], padx=22, pady=18)
        body.pack(fill="both", expand=True)

        tk.Label(body, text="Pembayaran Registrasi Event", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["heading"]).pack(anchor="w", pady=(0, 10))

        info = (
            f"Kode Registrasi : {reg.kode_registrasi}\n"
            f"Event           : {reg.judul_event}\n"
            f"Peserta         : {reg.nama_peserta}\n"
            f"Nominal Tagihan : {reg.format_nominal()}"
        )
        tk.Label(body, text=info, bg="#F8FAFC", fg=COLORS["text"], font=FONTS["body"], justify="left", anchor="w", padx=12, pady=10, relief="solid", bd=1).pack(fill="x", pady=(0, 12))

        row = tk.Frame(body, bg=COLORS["surface"])
        row.pack(fill="x")
        tk.Label(row, text="Metode Pembayaran", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"]).pack(side="left", padx=(0, 12))
        self._metode = tk.StringVar(value=METODE_PEMBAYARAN_VALID[0])
        ttk.Combobox(row, textvariable=self._metode, values=METODE_PEMBAYARAN_VALID, state="readonly").pack(side="left", fill="x", expand=True)

        btns = tk.Frame(body, bg=COLORS["surface"])
        btns.pack(fill="x", pady=(18, 0))
        ttk.Button(btns, text="Batal", style="Secondary.TButton", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Konfirmasi Lunas (Paid)", style="Success.TButton", command=self._on_save).pack(side="right", padx=(0, 8))

    def _on_save(self) -> None:
        self.result = {"metode": self._metode.get()}
        self.destroy()


class AttendanceDialog(_BaseDialog):
    """Dialog pencatatan kehadiran peserta (Hadir / Tidak Hadir + Catatan)."""

    def __init__(self, parent: tk.Misc, kh: Kehadiran) -> None:
        super().__init__(parent, "Catat Kehadiran Peserta", 450, 320)
        body = tk.Frame(self, bg=COLORS["surface"], padx=22, pady=18)
        body.pack(fill="both", expand=True)

        tk.Label(body, text="Pencatatan Kehadiran", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["heading"]).pack(anchor="w", pady=(0, 10))
        info = (
            f"Kode    : {kh.kode_registrasi}\n"
            f"Event   : {kh.judul_event}\n"
            f"Peserta : {kh.nama_peserta}\n"
            f"Bayar   : {kh.status_pembayaran}"
        )
        tk.Label(body, text=info, bg="#F8FAFC", fg=COLORS["text"], font=FONTS["body"], justify="left", anchor="w", padx=12, pady=10, relief="solid", bd=1).pack(fill="x", pady=(0, 12))

        form = tk.Frame(body, bg=COLORS["surface"])
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)

        initial_status = kh.status_kehadiran if kh.status_kehadiran in ("Hadir", "Tidak Hadir") else "Hadir"
        self._status = tk.StringVar(value=initial_status)
        self._catatan = tk.StringVar(value=kh.catatan)

        tk.Label(form, text="Status Kehadiran", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"]).grid(row=0, column=0, sticky="w", pady=6, padx=(0, 12))
        ttk.Combobox(form, textvariable=self._status, values=("Hadir", "Tidak Hadir"), state="readonly").grid(row=0, column=1, sticky="ew", pady=6)

        tk.Label(form, text="Catatan", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"]).grid(row=1, column=0, sticky="w", pady=6, padx=(0, 12))
        ttk.Entry(form, textvariable=self._catatan).grid(row=1, column=1, sticky="ew", pady=6)

        btns = tk.Frame(body, bg=COLORS["surface"])
        btns.pack(fill="x", pady=(16, 0))
        ttk.Button(btns, text="Batal", style="Secondary.TButton", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Simpan Kehadiran", style="Primary.TButton", command=self._on_save).pack(side="right", padx=(0, 8))

    def _on_save(self) -> None:
        self.result = {"status": self._status.get(), "catatan": self._catatan.get()}
        self.destroy()
