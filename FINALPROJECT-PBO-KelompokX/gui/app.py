"""Class EventApp untuk mengelola jendela utama, navigasi polymorphic, dan alur GUI Tkinter.

Penerapan Konsep GUI & OOP di file ini:
- Event Handling : Setiap tombol, pencarian (<Return>), dan Combobox terhubung ke method
                   instance via callback command=... / bind(...).
- Polymorphism   : Sidebar menu dibuat otomatis dari self._current_user.tampilkan_menu()
                   dan subtitle header berasal dari self._current_user.deskripsi_peran().
- Exception UI   : Setiap operasi ke EventService / PersistenceObject dibungkus try-except
                   agar error ditampilkan informatif lewat messagebox (bukan hanya terminal).
- Persistence UI : Menu Backup & Restore (.pkl) menampilkan 5 tab Treeview objek hasil restore.
"""

from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Any

from database.connection import PROJECT_ROOT, DatabaseConnection
from gui.dialogs import (
    AttendanceDialog,
    ConnectionDialog,
    EventFormDialog,
    NarasumberFormDialog,
    PaymentDialog,
    RegisterParticipantDialog,
    SignUpPesertaDialog,
    UserFormDialog,
)
from gui.theme import COLORS, FONTS, apply_theme, center_window, create_kpi_card, create_treeview
from models.event import Event, STATUS_EVENT_VALID
from models.exceptions import EventAppError
from models.kehadiran import Kehadiran, STATUS_KEHADIRAN_VALID
from models.narasumber import Narasumber
from models.persistence import PersistenceObject
from models.registrasi import Registrasi, STATUS_PEMBAYARAN_VALID
from models.user import Peserta, User
from services.event_service import EventService

DEFAULT_BACKUP_DIR = PROJECT_ROOT / "backups"
DEFAULT_BACKUP_FILE = DEFAULT_BACKUP_DIR / "backup_data.pkl"

MENU_LABELS: dict[str, str] = {
    "dashboard": "Dashboard",
    "event": "Data Event",
    "narasumber": "Data Narasumber",
    "peserta": "Data Peserta",
    "registrasi": "Registrasi & Bayar",
    "kehadiran": "Kehadiran",
    "users": "Kelola Pengguna",
    "backup": "Backup & Restore (.pkl)",
    "katalog_event": "Katalog Event",
    "registrasi_saya": "Registrasi Saya",
    "kehadiran_saya": "Kehadiran Saya",
    "profil": "Profil Saya",
}


class EventApp:
    """Aplikasi GUI desktop Project 3 berbasis Tkinter/ttk."""

    def __init__(
        self,
        db: DatabaseConnection | None = None,
        persistence: PersistenceObject | None = None,
    ) -> None:
        self._db = db or DatabaseConnection()
        self._service = EventService(self._db)
        self._persistence = persistence or PersistenceObject()
        self._restored_persistence = PersistenceObject()
        self._current_user: User | None = None
        self._active_page: str = "dashboard"
        self._nav_buttons: dict[str, tk.Button] = {}

        self._root = tk.Tk()
        self._root.title("Sistem Manajemen Event & Registrasi Peserta — Project 3 PBO")
        self._root.minsize(1060, 660)
        apply_theme(self._root)
        center_window(self._root, 1220, 740)

        self._container = tk.Frame(self._root, bg=COLORS["bg"])
        self._container.pack(fill="both", expand=True)

        self._content_frame: tk.Frame | None = None
        self._page_title_var = tk.StringVar(value="Dashboard")
        self._role_desc_var = tk.StringVar(value="")

    @property
    def root(self) -> tk.Tk:
        return self._root

    def run(self) -> None:
        """Menjalankan loop utama Tkinter dan memeriksa koneksi awal MySQL."""
        self.show_login()
        self._root.after(150, self._check_startup_connection)
        self._root.mainloop()

    def _check_startup_connection(self) -> None:
        ok, msg = self._db.test_connection(use_database=True)
        self._update_login_db_badge(ok, msg)
        if not ok:
            open_cfg = messagebox.askyesno(
                "Koneksi MySQL Belum Siap",
                f"{msg}\n\nApakah Anda ingin membuka dialog Pengaturan Koneksi MySQL sekarang?",
                parent=self._root,
            )
            if open_cfg:
                self._open_connection_dialog()

    def _clear_container(self) -> None:
        for widget in self._container.winfo_children():
            widget.destroy()

    def _open_connection_dialog(self) -> None:
        dlg = ConnectionDialog(self._root, self._db)
        self._root.wait_window(dlg)
        ok, msg = self._db.test_connection(use_database=True)
        self._update_login_db_badge(ok, msg)

    def _update_login_db_badge(self, ok: bool, msg: str) -> None:
        if hasattr(self, "_login_db_lbl") and self._login_db_lbl.winfo_exists():
            self._login_db_lbl.configure(
                text=f"MySQL: {msg}",
                fg=COLORS["success"] if ok else COLORS["danger"],
            )

    # ------------------------------------------------------------------
    # HALAMAN LOGIN & PENDAFTARAN PESERTA
    # ------------------------------------------------------------------

    def show_login(self) -> None:
        """Menampilkan layar login dengan tombol isi-cepat demo untuk tiap role."""
        self._current_user = None
        self._clear_container()

        outer = tk.Frame(self._container, bg=COLORS["bg"])
        outer.pack(fill="both", expand=True)

        card = tk.Frame(
            outer,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=32,
            pady=28,
            width=460,
        )
        card.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(card, text="PROJECT 3 — PBO UNIMUS", bg=COLORS["surface"], fg=COLORS["primary"], font=FONTS["small"]).pack(anchor="w")
        tk.Label(card, text="Sistem Manajemen Event & Peserta", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["title"]).pack(anchor="w", pady=(2, 2))
        tk.Label(
            card,
            text="Seminar, Workshop & Pelatihan — Login sesuai peran (Admin, Panitia, Peserta)",
            bg=COLORS["surface"],
            fg=COLORS["muted"],
            font=FONTS["small"],
            wraplength=400,
            justify="left",
        ).pack(anchor="w", pady=(0, 14))

        self._login_db_lbl = tk.Label(
            card,
            text="Memeriksa koneksi MySQL...",
            bg="#F8FAFC",
            fg=COLORS["muted"],
            font=FONTS["small"],
            anchor="w",
            padx=10,
            pady=6,
            wraplength=390,
            justify="left",
            relief="solid",
            bd=1,
        )
        self._login_db_lbl.pack(fill="x", pady=(0, 14))

        self._login_user_var = tk.StringVar()
        self._login_pass_var = tk.StringVar()

        tk.Label(card, text="Username", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"]).pack(anchor="w")
        u_entry = ttk.Entry(card, textvariable=self._login_user_var, width=44)
        u_entry.pack(fill="x", pady=(4, 10))
        u_entry.focus_set()

        tk.Label(card, text="Password", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"]).pack(anchor="w")
        p_entry = ttk.Entry(card, textvariable=self._login_pass_var, show="*", width=44)
        p_entry.pack(fill="x", pady=(4, 16))
        p_entry.bind("<Return>", lambda _e: self._on_login_submit())
        u_entry.bind("<Return>", lambda _e: self._on_login_submit())

        ttk.Button(card, text="Masuk ke Aplikasi", style="Primary.TButton", command=self._on_login_submit).pack(fill="x", pady=(0, 10))

        sec_row = tk.Frame(card, bg=COLORS["surface"])
        sec_row.pack(fill="x", pady=(0, 14))
        ttk.Button(sec_row, text="Daftar Akun Peserta", style="Success.TButton", command=self._on_open_signup).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ttk.Button(sec_row, text="Pengaturan MySQL", style="Secondary.TButton", command=self._open_connection_dialog).pack(side="left", fill="x", expand=True, padx=(6, 0))

        # Quick-fill demo akun agar presentasi UAS lancar
        sep = ttk.Separator(card, orient="horizontal")
        sep.pack(fill="x", pady=(4, 10))
        tk.Label(card, text="Isi Cepat Akun Demo (Presentasi UAS):", bg=COLORS["surface"], fg=COLORS["muted"], font=FONTS["small"]).pack(anchor="w", pady=(0, 6))

        demo_row = tk.Frame(card, bg=COLORS["surface"])
        demo_row.pack(fill="x")
        for label, uname, pwd in [
            ("Demo Admin", "admin", "admin123"),
            ("Demo Panitia", "panitia", "panitia123"),
            ("Demo Peserta", "peserta1", "peserta123"),
        ]:
            ttk.Button(
                demo_row,
                text=label,
                style="Secondary.TButton",
                command=lambda u=uname, p=pwd: self._fill_demo(u, p),
            ).pack(side="left", fill="x", expand=True, padx=3)

        ok, msg = self._db.test_connection(use_database=True)
        self._update_login_db_badge(ok, msg)

    def _fill_demo(self, username: str, password: str) -> None:
        self._login_user_var.set(username)
        self._login_pass_var.set(password)

    def _on_open_signup(self) -> None:
        dlg = SignUpPesertaDialog(self._root, self._service)
        self._root.wait_window(dlg)
        if dlg.created_user:
            self._login_user_var.set(dlg.created_user.username)
            self._login_pass_var.set("")

    def _on_login_submit(self) -> None:
        """Callback tombol Masuk: autentikasi ke MySQL lalu buka shell sesuai role User."""
        try:
            user = self._service.authenticate(self._login_user_var.get(), self._login_pass_var.get())
        except EventAppError as exc:
            messagebox.showerror("Login Gagal", str(exc), parent=self._root)
            return
        self._current_user = user
        self.show_main_shell()

    # ------------------------------------------------------------------
    # MAIN SHELL & SIDEBAR POLYMORPHIC
    # ------------------------------------------------------------------

    def show_main_shell(self) -> None:
        """Membangun kerangka utama dengan sidebar navigasi hasil polymorphism tampilkan_menu()."""
        assert self._current_user is not None
        self._clear_container()
        self._nav_buttons.clear()

        sidebar = tk.Frame(self._container, bg=COLORS["sidebar"], width=245)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        brand = tk.Frame(sidebar, bg=COLORS["sidebar"], padx=18, pady=18)
        brand.pack(fill="x")
        tk.Label(brand, text="EVENT MANAGER", bg=COLORS["sidebar"], fg="#FFFFFF", font=("Segoe UI", 13, "bold")).pack(anchor="w")
        tk.Label(brand, text="Seminar & Workshop EO", bg=COLORS["sidebar"], fg=COLORS["sidebar_muted"], font=FONTS["small"]).pack(anchor="w")

        user_box = tk.Frame(sidebar, bg=COLORS["sidebar_hover"], padx=14, pady=10)
        user_box.pack(fill="x", padx=12, pady=(0, 14))
        tk.Label(user_box, text=self._current_user.nama, bg=COLORS["sidebar_hover"], fg="#FFFFFF", font=FONTS["body_bold"], anchor="w").pack(fill="x")
        tk.Label(
            user_box,
            text=f"Role: {self._current_user.role} (@{self._current_user.username})",
            bg=COLORS["sidebar_hover"],
            fg="#93C5FD",
            font=FONTS["small"],
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        # Polymorphism nyata di GUI: daftar menu berbeda otomatis untuk Admin, Panitia, dan Peserta.
        menu_keys = self._current_user.tampilkan_menu()
        nav_frame = tk.Frame(sidebar, bg=COLORS["sidebar"], padx=10)
        nav_frame.pack(fill="both", expand=True)

        for key in menu_keys:
            btn = tk.Button(
                nav_frame,
                text=f"  {MENU_LABELS.get(key, key.title())}",
                bg=COLORS["sidebar"],
                fg=COLORS["sidebar_text"],
                activebackground=COLORS["sidebar_active"],
                activeforeground="#FFFFFF",
                relief="flat",
                bd=0,
                anchor="w",
                padx=12,
                pady=9,
                font=FONTS["body"],
                cursor="hand2",
                command=lambda k=key: self.navigate(k),
            )
            btn.pack(fill="x", pady=2)
            self._nav_buttons[key] = btn

        bottom = tk.Frame(sidebar, bg=COLORS["sidebar"], padx=12, pady=14)
        bottom.pack(fill="x", side="bottom")
        if self._current_user.boleh_kelola_user():
            ttk.Button(bottom, text="Pengaturan MySQL", style="Secondary.TButton", command=self._open_connection_dialog).pack(fill="x", pady=(0, 8))
        ttk.Button(bottom, text="Logout / Ganti Akun", style="Danger.TButton", command=self.show_login).pack(fill="x")

        # Right area: Header + Page content
        right = tk.Frame(self._container, bg=COLORS["bg"])
        right.pack(side="left", fill="both", expand=True)

        header = tk.Frame(right, bg=COLORS["surface"], padx=22, pady=14, highlightbackground=COLORS["border"], highlightthickness=1)
        header.pack(fill="x")
        tk.Label(header, textvariable=self._page_title_var, bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["title"]).pack(anchor="w")
        # Polymorphism deskripsi_peran() ditampilkan langsung di header
        self._role_desc_var.set(self._current_user.deskripsi_peran())
        tk.Label(header, textvariable=self._role_desc_var, bg=COLORS["surface"], fg=COLORS["muted"], font=FONTS["small"]).pack(anchor="w", pady=(2, 0))

        self._content_frame = tk.Frame(right, bg=COLORS["bg"], padx=20, pady=16)
        self._content_frame.pack(fill="both", expand=True)

        self.navigate(menu_keys[0])

    def navigate(self, page_key: str) -> None:
        """Berpindah halaman aktif sesuai menu yang diizinkan oleh role."""
        assert self._current_user is not None and self._content_frame is not None
        self._active_page = page_key
        self._page_title_var.set(MENU_LABELS.get(page_key, page_key.title()))

        for key, btn in self._nav_buttons.items():
            active = key == page_key
            btn.configure(
                bg=COLORS["sidebar_active"] if active else COLORS["sidebar"],
                fg="#FFFFFF" if active else COLORS["sidebar_text"],
                font=FONTS["body_bold"] if active else FONTS["body"],
            )

        for child in self._content_frame.winfo_children():
            child.destroy()

        routes = {
            "dashboard": self._render_dashboard,
            "event": self._render_event_view,
            "narasumber": self._render_narasumber_view,
            "peserta": self._render_peserta_view,
            "registrasi": self._render_registrasi_view,
            "kehadiran": self._render_kehadiran_view,
            "users": self._render_users_view,
            "backup": self._render_backup_view,
            "katalog_event": self._render_katalog_event_view,
            "registrasi_saya": self._render_registrasi_saya_view,
            "kehadiran_saya": self._render_kehadiran_saya_view,
            "profil": self._render_profil_saya_view,
        }
        handler = routes.get(page_key)
        if handler:
            try:
                handler()
            except EventAppError as exc:
                messagebox.showerror("Kesalahan Memuat Data", str(exc), parent=self._root)

    # ------------------------------------------------------------------
    # 1. DASHBOARD
    # ------------------------------------------------------------------

    def _render_dashboard(self) -> None:
        assert self._current_user is not None and self._content_frame is not None
        summary = self._service.get_dashboard_summary(self._current_user)

        kpi_frame = tk.Frame(self._content_frame, bg=COLORS["bg"])
        kpi_frame.pack(fill="x", pady=(0, 16))

        if isinstance(self._current_user, Peserta):
            cards = [
                ("Event Terbuka", str(summary["event_terbuka"]), "Siap didaftar saat ini", COLORS["primary"]),
                ("Registrasi Aktif", str(summary["registrasi_saya"]), "Kegiatan yang Anda ikuti", COLORS["success"]),
                ("Menunggu Pembayaran", str(summary["belum_bayar"]), "Status Unpaid", COLORS["warning"]),
                ("Total Kehadiran", str(summary["total_hadir"]), "Tercatat Hadir", "#7C3AED"),
            ]
        else:
            rev = f"Rp {summary['pendapatan_simulasi']:,.0f}".replace(",", ".")
            cards = [
                ("Total Event", str(summary["total_event"]), f"{summary['total_narasumber']} narasumber terdaftar", COLORS["primary"]),
                ("Total Peserta", str(summary["total_peserta"]), f"Sisa kuota total: {summary['sisa_kuota_total']}", "#0EA5E9"),
                ("Registrasi Aktif", str(summary["registrasi_aktif"]), f"{summary['menunggu_bayar']} menunggu bayar", COLORS["warning"]),
                ("Total Hadir", str(summary["total_hadir"]), f"Simulasi Paid: {rev}", COLORS["success"]),
            ]

        for idx, (title, val, sub, accent) in enumerate(cards):
            kpi_frame.columnconfigure(idx, weight=1)
            card = create_kpi_card(kpi_frame, title, val, sub, accent)
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 8, 0))

        # Tabel pemantauan kuota event
        panel = tk.Frame(self._content_frame, bg=COLORS["surface"], highlightbackground=COLORS["border"], highlightthickness=1, padx=16, pady=14)
        panel.pack(fill="both", expand=True)

        top = tk.Frame(panel, bg=COLORS["surface"])
        top.pack(fill="x", pady=(0, 10))
        tk.Label(top, text="Ringkasan Event & Pemantauan Kuota", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["heading"]).pack(side="left")
        ttk.Button(top, text="Segarkan", style="Secondary.TButton", command=lambda: self.navigate("dashboard")).pack(side="right")

        cols = ["judul", "kategori", "jadwal", "narasumber", "kapasitas", "pendaftar", "sisa", "biaya", "status"]
        heads = ["Judul Event", "Kategori", "Jadwal", "Narasumber", "Kuota", "Pendaftar", "Sisa Kuota", "Biaya", "Status"]
        widths = [220, 90, 165, 180, 65, 80, 85, 95, 90]
        box, tree = create_treeview(panel, cols, heads, widths, height=13)
        box.pack(fill="both", expand=True)

        for ev in self._service.list_events():
            tag = "muted"
            if ev.status == "Terjadwal":
                tag = "red" if ev.is_penuh() else "green"
            elif ev.status == "Berlangsung":
                tag = "blue"
            tree.insert(
                "",
                "end",
                values=(
                    ev.judul,
                    ev.kategori,
                    ev.format_jadwal(),
                    ev.nama_narasumber_ringkas(),
                    ev.kuota,
                    ev.jumlah_pendaftar,
                    ev.sisa_kuota(),
                    ev.format_biaya(),
                    ev.status,
                ),
                tags=(tag,),
            )

    # ------------------------------------------------------------------
    # 2. DATA EVENT (Admin CRUD, Panitia Read-Only)
    # ------------------------------------------------------------------

    def _render_event_view(self) -> None:
        assert self._current_user is not None and self._content_frame is not None
        can_edit = self._current_user.boleh_kelola_event()

        toolbar = tk.Frame(self._content_frame, bg=COLORS["surface"], padx=14, pady=10, highlightbackground=COLORS["border"], highlightthickness=1)
        toolbar.pack(fill="x", pady=(0, 12))

        self._ev_search = tk.StringVar()
        self._ev_status_filter = tk.StringVar(value="Semua")

        tk.Label(toolbar, text="Cari:", bg=COLORS["surface"], font=FONTS["body_bold"]).pack(side="left", padx=(0, 6))
        s_entry = ttk.Entry(toolbar, textvariable=self._ev_search, width=26)
        s_entry.pack(side="left", padx=(0, 10))
        s_entry.bind("<Return>", lambda _e: self._load_event_rows())

        tk.Label(toolbar, text="Status:", bg=COLORS["surface"], font=FONTS["body_bold"]).pack(side="left", padx=(0, 6))
        cb = ttk.Combobox(toolbar, textvariable=self._ev_status_filter, values=("Semua", *STATUS_EVENT_VALID), state="readonly", width=13)
        cb.pack(side="left", padx=(0, 8))
        cb.bind("<<ComboboxSelected>>", lambda _e: self._load_event_rows())

        ttk.Button(toolbar, text="Cari", style="Secondary.TButton", command=self._load_event_rows).pack(side="left", padx=(0, 12))

        if can_edit:
            ttk.Button(toolbar, text="+ Tambah Event", style="Primary.TButton", command=self._on_add_event).pack(side="right", padx=(6, 0))
            ttk.Button(toolbar, text="Ubah", style="Warning.TButton", command=self._on_edit_event).pack(side="right", padx=(6, 0))
            ttk.Button(toolbar, text="Hapus", style="Danger.TButton", command=self._on_delete_event).pack(side="right")
        else:
            tk.Label(toolbar, text="Mode Lihat Saja (Perubahan Event khusus Admin)", bg=COLORS["surface"], fg=COLORS["muted"], font=FONTS["small"]).pack(side="right")

        cols = ["id", "judul", "kategori", "jadwal", "lokasi", "narasumber", "kuota", "pendaftar", "sisa", "biaya", "status"]
        heads = ["ID", "Judul Event", "Kategori", "Jadwal", "Lokasi", "Narasumber", "Kuota", "Terdaftar", "Sisa", "Biaya", "Status"]
        widths = [45, 200, 85, 155, 145, 150, 60, 75, 55, 90, 85]
        box, self._ev_tree = create_treeview(self._content_frame, cols, heads, widths, height=16)
        box.pack(fill="both", expand=True)
        self._ev_cache: dict[int, Event] = {}
        self._load_event_rows()

    def _load_event_rows(self) -> None:
        for item in self._ev_tree.get_children():
            self._ev_tree.delete(item)
        self._ev_cache.clear()
        events = self._service.list_events(keyword=self._ev_search.get(), status=self._ev_status_filter.get())
        for ev in events:
            assert ev.id_event is not None
            self._ev_cache[ev.id_event] = ev
            tag = "muted"
            if ev.status == "Terjadwal":
                tag = "red" if ev.is_penuh() else "green"
            elif ev.status == "Berlangsung":
                tag = "blue"
            self._ev_tree.insert(
                "",
                "end",
                iid=str(ev.id_event),
                values=(
                    ev.id_event,
                    ev.judul,
                    ev.kategori,
                    ev.format_jadwal(),
                    ev.lokasi,
                    ev.nama_narasumber_ringkas(),
                    ev.kuota,
                    ev.jumlah_pendaftar,
                    ev.sisa_kuota(),
                    ev.format_biaya(),
                    ev.status,
                ),
                tags=(tag,),
            )

    def _selected_event(self) -> Event | None:
        sel = self._ev_tree.selection()
        if not sel:
            messagebox.showwarning("Belum Memilih Data", "Pilih salah satu baris Event terlebih dahulu.", parent=self._root)
            return None
        return self._ev_cache.get(int(sel[0]))

    def _on_add_event(self) -> None:
        assert self._current_user is not None
        speakers = self._service.list_narasumber()
        dlg = EventFormDialog(self._root, speakers)
        self._root.wait_window(dlg)
        if not dlg.result:
            return
        try:
            self._service.create_event(self._current_user, **dlg.result)
            messagebox.showinfo("Berhasil", "Event baru berhasil ditambahkan.", parent=self._root)
            self._load_event_rows()
        except EventAppError as exc:
            messagebox.showerror("Gagal Menambah Event", str(exc), parent=self._root)

    def _on_edit_event(self) -> None:
        assert self._current_user is not None
        ev = self._selected_event()
        if not ev or ev.id_event is None:
            return
        speakers = self._service.list_narasumber()
        dlg = EventFormDialog(self._root, speakers, event=ev)
        self._root.wait_window(dlg)
        if not dlg.result:
            return
        try:
            self._service.update_event(self._current_user, ev.id_event, **dlg.result)
            messagebox.showinfo("Berhasil", "Perubahan data event berhasil disimpan.", parent=self._root)
            self._load_event_rows()
        except EventAppError as exc:
            messagebox.showerror("Gagal Mengubah Event", str(exc), parent=self._root)

    def _on_delete_event(self) -> None:
        assert self._current_user is not None
        ev = self._selected_event()
        if not ev or ev.id_event is None:
            return
        if not messagebox.askyesno("Konfirmasi Hapus", f"Hapus event '{ev.judul}'?", parent=self._root):
            return
        try:
            self._service.delete_event(self._current_user, ev.id_event)
            messagebox.showinfo("Berhasil", f"Event '{ev.judul}' berhasil dihapus.", parent=self._root)
            self._load_event_rows()
        except EventAppError as exc:
            messagebox.showerror("Tidak Dapat Menghapus Event", str(exc), parent=self._root)

    # ------------------------------------------------------------------
    # 3. DATA NARASUMBER (Admin CRUD, Panitia Read-Only)
    # ------------------------------------------------------------------

    def _render_narasumber_view(self) -> None:
        assert self._current_user is not None and self._content_frame is not None
        can_edit = self._current_user.boleh_kelola_narasumber()

        toolbar = tk.Frame(self._content_frame, bg=COLORS["surface"], padx=14, pady=10, highlightbackground=COLORS["border"], highlightthickness=1)
        toolbar.pack(fill="x", pady=(0, 12))

        self._ns_search = tk.StringVar()
        tk.Label(toolbar, text="Cari Narasumber:", bg=COLORS["surface"], font=FONTS["body_bold"]).pack(side="left", padx=(0, 6))
        s_entry = ttk.Entry(toolbar, textvariable=self._ns_search, width=28)
        s_entry.pack(side="left", padx=(0, 8))
        s_entry.bind("<Return>", lambda _e: self._load_narasumber_rows())
        ttk.Button(toolbar, text="Cari", style="Secondary.TButton", command=self._load_narasumber_rows).pack(side="left")

        if can_edit:
            ttk.Button(toolbar, text="+ Tambah Narasumber", style="Primary.TButton", command=self._on_add_narasumber).pack(side="right", padx=(6, 0))
            ttk.Button(toolbar, text="Ubah", style="Warning.TButton", command=self._on_edit_narasumber).pack(side="right", padx=(6, 0))
            ttk.Button(toolbar, text="Hapus", style="Danger.TButton", command=self._on_delete_narasumber).pack(side="right")
        else:
            tk.Label(toolbar, text="Mode Lihat Saja (Kelola Narasumber khusus Admin)", bg=COLORS["surface"], fg=COLORS["muted"], font=FONTS["small"]).pack(side="right")

        cols = ["id", "nama", "keahlian", "instansi", "email", "telepon", "events"]
        heads = ["ID", "Nama Narasumber", "Bidang Keahlian", "Instansi", "Email", "Telepon", "Event Terkait"]
        widths = [45, 165, 200, 150, 175, 115, 240]
        box, self._ns_tree = create_treeview(self._content_frame, cols, heads, widths, height=16)
        box.pack(fill="both", expand=True)
        self._ns_cache: dict[int, Narasumber] = {}
        self._load_narasumber_rows()

    def _load_narasumber_rows(self) -> None:
        for item in self._ns_tree.get_children():
            self._ns_tree.delete(item)
        self._ns_cache.clear()
        for ns in self._service.list_narasumber(keyword=self._ns_search.get()):
            assert ns.id_narasumber is not None
            self._ns_cache[ns.id_narasumber] = ns
            ev_text = f"({len(ns.daftar_judul_event)}) " + ", ".join(ns.daftar_judul_event) if ns.daftar_judul_event else "-"
            self._ns_tree.insert(
                "",
                "end",
                iid=str(ns.id_narasumber),
                values=(ns.id_narasumber, ns.nama, ns.bidang_keahlian, ns.instansi or "-", ns.email, ns.telepon, ev_text),
            )

    def _selected_narasumber(self) -> Narasumber | None:
        sel = self._ns_tree.selection()
        if not sel:
            messagebox.showwarning("Belum Memilih Data", "Pilih salah satu narasumber terlebih dahulu.", parent=self._root)
            return None
        return self._ns_cache.get(int(sel[0]))

    def _on_add_narasumber(self) -> None:
        assert self._current_user is not None
        dlg = NarasumberFormDialog(self._root)
        self._root.wait_window(dlg)
        if not dlg.result:
            return
        try:
            self._service.create_narasumber(self._current_user, **dlg.result)
            messagebox.showinfo("Berhasil", "Data narasumber berhasil ditambahkan.", parent=self._root)
            self._load_narasumber_rows()
        except EventAppError as exc:
            messagebox.showerror("Gagal", str(exc), parent=self._root)

    def _on_edit_narasumber(self) -> None:
        assert self._current_user is not None
        ns = self._selected_narasumber()
        if not ns or ns.id_narasumber is None:
            return
        dlg = NarasumberFormDialog(self._root, narasumber=ns)
        self._root.wait_window(dlg)
        if not dlg.result:
            return
        try:
            self._service.update_narasumber(self._current_user, ns.id_narasumber, **dlg.result)
            messagebox.showinfo("Berhasil", "Data narasumber berhasil diperbarui.", parent=self._root)
            self._load_narasumber_rows()
        except EventAppError as exc:
            messagebox.showerror("Gagal", str(exc), parent=self._root)

    def _on_delete_narasumber(self) -> None:
        assert self._current_user is not None
        ns = self._selected_narasumber()
        if not ns or ns.id_narasumber is None:
            return
        if not messagebox.askyesno("Konfirmasi Hapus", f"Hapus narasumber '{ns.nama}'?", parent=self._root):
            return
        try:
            self._service.delete_narasumber(self._current_user, ns.id_narasumber)
            messagebox.showinfo("Berhasil", "Data narasumber berhasil dihapus.", parent=self._root)
            self._load_narasumber_rows()
        except EventAppError as exc:
            messagebox.showerror("Gagal", str(exc), parent=self._root)

    # ------------------------------------------------------------------
    # 4. DATA PESERTA (Admin & Panitia CRUD)
    # ------------------------------------------------------------------

    def _render_peserta_view(self) -> None:
        assert self._content_frame is not None
        toolbar = tk.Frame(self._content_frame, bg=COLORS["surface"], padx=14, pady=10, highlightbackground=COLORS["border"], highlightthickness=1)
        toolbar.pack(fill="x", pady=(0, 12))

        self._ps_search = tk.StringVar()
        tk.Label(toolbar, text="Cari Peserta:", bg=COLORS["surface"], font=FONTS["body_bold"]).pack(side="left", padx=(0, 6))
        s_entry = ttk.Entry(toolbar, textvariable=self._ps_search, width=28)
        s_entry.pack(side="left", padx=(0, 8))
        s_entry.bind("<Return>", lambda _e: self._load_peserta_rows())
        ttk.Button(toolbar, text="Cari", style="Secondary.TButton", command=self._load_peserta_rows).pack(side="left")

        ttk.Button(toolbar, text="+ Tambah Peserta", style="Primary.TButton", command=self._on_add_peserta).pack(side="right", padx=(6, 0))
        ttk.Button(toolbar, text="Ubah", style="Warning.TButton", command=self._on_edit_peserta).pack(side="right", padx=(6, 0))
        ttk.Button(toolbar, text="Hapus", style="Danger.TButton", command=self._on_delete_peserta).pack(side="right")

        cols = ["id", "username", "nama", "email", "telepon", "instansi"]
        heads = ["ID", "Username", "Nama Peserta", "Email", "Telepon", "Instansi / Asal"]
        widths = [50, 120, 190, 220, 125, 220]
        box, self._ps_tree = create_treeview(self._content_frame, cols, heads, widths, height=16)
        box.pack(fill="both", expand=True)
        self._ps_cache: dict[int, Peserta] = {}
        self._load_peserta_rows()

    def _load_peserta_rows(self) -> None:
        for item in self._ps_tree.get_children():
            self._ps_tree.delete(item)
        self._ps_cache.clear()
        for ps in self._service.list_peserta(keyword=self._ps_search.get()):
            assert ps.id_user is not None
            self._ps_cache[ps.id_user] = ps
            self._ps_tree.insert("", "end", iid=str(ps.id_user), values=(ps.id_user, ps.username, ps.nama, ps.email, ps.telepon, ps.instansi))

    def _selected_peserta(self) -> Peserta | None:
        sel = self._ps_tree.selection()
        if not sel:
            messagebox.showwarning("Belum Memilih Data", "Pilih salah satu peserta terlebih dahulu.", parent=self._root)
            return None
        return self._ps_cache.get(int(sel[0]))

    def _on_add_peserta(self) -> None:
        assert self._current_user is not None
        dlg = UserFormDialog(self._root, allow_role_select=False, fixed_role="Peserta")
        self._root.wait_window(dlg)
        if not dlg.result:
            return
        try:
            self._service.create_user(self._current_user, **dlg.result)
            messagebox.showinfo("Berhasil", "Data peserta baru berhasil ditambahkan.", parent=self._root)
            self._load_peserta_rows()
        except EventAppError as exc:
            messagebox.showerror("Gagal", str(exc), parent=self._root)

    def _on_edit_peserta(self) -> None:
        assert self._current_user is not None
        ps = self._selected_peserta()
        if not ps or ps.id_user is None:
            return
        dlg = UserFormDialog(self._root, user=ps, allow_role_select=False, fixed_role="Peserta")
        self._root.wait_window(dlg)
        if not dlg.result:
            return
        try:
            self._service.update_user(
                self._current_user,
                ps.id_user,
                nama=dlg.result["nama"],
                email=dlg.result["email"],
                telepon=dlg.result["telepon"],
                detail=dlg.result["detail"],
                new_password=dlg.result["password"] or None,
            )
            messagebox.showinfo("Berhasil", "Data peserta berhasil diperbarui.", parent=self._root)
            self._load_peserta_rows()
        except EventAppError as exc:
            messagebox.showerror("Gagal", str(exc), parent=self._root)

    def _on_delete_peserta(self) -> None:
        assert self._current_user is not None
        ps = self._selected_peserta()
        if not ps or ps.id_user is None:
            return
        if not messagebox.askyesno("Konfirmasi Hapus", f"Hapus peserta '{ps.nama}'?", parent=self._root):
            return
        try:
            self._service.delete_user(self._current_user, ps.id_user)
            messagebox.showinfo("Berhasil", "Peserta berhasil dihapus.", parent=self._root)
            self._load_peserta_rows()
        except EventAppError as exc:
            messagebox.showerror("Tidak Dapat Menghapus Peserta", str(exc), parent=self._root)

    # ------------------------------------------------------------------
    # 5. REGISTRASI & PEMBAYARAN (Admin & Panitia)
    # ------------------------------------------------------------------

    def _render_registrasi_view(self) -> None:
        assert self._content_frame is not None
        toolbar = tk.Frame(self._content_frame, bg=COLORS["surface"], padx=14, pady=10, highlightbackground=COLORS["border"], highlightthickness=1)
        toolbar.pack(fill="x", pady=(0, 12))

        self._reg_search = tk.StringVar()
        self._reg_pay_filter = tk.StringVar(value="Semua")
        self._reg_event_filter = tk.StringVar(value="Semua Event")
        self._reg_events_list = self._service.list_events()
        ev_options = ["Semua Event"] + [f"[{e.id_event}] {e.judul}" for e in self._reg_events_list]

        ttk.Entry(toolbar, textvariable=self._reg_search, width=18).pack(side="left", padx=(0, 6))
        ev_cb = ttk.Combobox(toolbar, textvariable=self._reg_event_filter, values=ev_options, state="readonly", width=26)
        ev_cb.pack(side="left", padx=(0, 6))
        ev_cb.bind("<<ComboboxSelected>>", lambda _e: self._load_registrasi_rows())

        pay_cb = ttk.Combobox(toolbar, textvariable=self._reg_pay_filter, values=("Semua", *STATUS_PEMBAYARAN_VALID), state="readonly", width=10)
        pay_cb.pack(side="left", padx=(0, 6))
        pay_cb.bind("<<ComboboxSelected>>", lambda _e: self._load_registrasi_rows())

        ttk.Button(toolbar, text="Filter", style="Secondary.TButton", command=self._load_registrasi_rows).pack(side="left")

        ttk.Button(toolbar, text="+ Daftar", style="Primary.TButton", command=self._on_add_registration).pack(side="right", padx=(5, 0))
        ttk.Button(toolbar, text="Konfirmasi Bayar", style="Success.TButton", command=self._on_confirm_payment).pack(side="right", padx=(5, 0))
        ttk.Button(toolbar, text="Batalkan", style="Warning.TButton", command=self._on_cancel_registration).pack(side="right", padx=(5, 0))
        ttk.Button(toolbar, text="Hapus", style="Danger.TButton", command=self._on_delete_registration).pack(side="right")

        cols = ["id", "kode", "event", "peserta", "tgl", "status_reg", "status_bayar", "nominal", "metode"]
        heads = ["ID", "Kode Reg", "Event", "Peserta", "Tgl Daftar", "Status Reg", "Pembayaran", "Nominal", "Metode"]
        widths = [45, 135, 220, 150, 125, 90, 90, 95, 105]
        box, self._reg_tree = create_treeview(self._content_frame, cols, heads, widths, height=16)
        box.pack(fill="both", expand=True)
        self._reg_cache: dict[int, Registrasi] = {}
        self._load_registrasi_rows()

    def _get_filtered_event_id(self, var_value: str, events_list: list[Event]) -> int | None:
        if not var_value or var_value == "Semua Event":
            return None
        for ev in events_list:
            if var_value == f"[{ev.id_event}] {ev.judul}":
                return ev.id_event
        return None

    def _load_registrasi_rows(self) -> None:
        for item in self._reg_tree.get_children():
            self._reg_tree.delete(item)
        self._reg_cache.clear()
        ev_id = self._get_filtered_event_id(self._reg_event_filter.get(), self._reg_events_list)
        regs = self._service.list_registrations(
            id_event=ev_id,
            status_pembayaran=self._reg_pay_filter.get(),
            keyword=self._reg_search.get(),
        )
        for reg in regs:
            assert reg.id_registrasi is not None
            self._reg_cache[reg.id_registrasi] = reg
            if not reg.is_aktif():
                tag = "red"
            elif reg.status_pembayaran == "Unpaid":
                tag = "yellow"
            else:
                tag = "green"
            self._reg_tree.insert(
                "",
                "end",
                iid=str(reg.id_registrasi),
                values=(
                    reg.id_registrasi,
                    reg.kode_registrasi,
                    reg.judul_event,
                    reg.nama_peserta,
                    reg.format_tanggal_daftar(),
                    reg.status_registrasi,
                    reg.status_pembayaran,
                    reg.format_nominal(),
                    reg.metode_pembayaran or "-",
                ),
                tags=(tag,),
            )

    def _selected_reg(self) -> Registrasi | None:
        sel = self._reg_tree.selection()
        if not sel:
            messagebox.showwarning("Belum Memilih Data", "Pilih salah satu baris registrasi terlebih dahulu.", parent=self._root)
            return None
        return self._reg_cache.get(int(sel[0]))

    def _on_add_registration(self) -> None:
        assert self._current_user is not None
        events = self._service.list_events()
        peserta = self._service.list_peserta()
        if not events or not peserta:
            messagebox.showwarning("Data Belum Lengkap", "Pastikan sudah ada minimal 1 Event dan 1 Peserta.", parent=self._root)
            return
        dlg = RegisterParticipantDialog(self._root, events, peserta)
        self._root.wait_window(dlg)
        if not dlg.result:
            return
        try:
            reg = self._service.register_participant(self._current_user, dlg.result["id_event"], dlg.result["id_peserta"])
            messagebox.showinfo(
                "Registrasi Berhasil",
                f"Peserta '{reg.nama_peserta}' terdaftar pada '{reg.judul_event}'.\n"
                f"Kode: {reg.kode_registrasi} | Status Bayar: {reg.status_pembayaran}",
                parent=self._root,
            )
            self._load_registrasi_rows()
        except EventAppError as exc:
            messagebox.showerror("Registrasi Ditolak", str(exc), parent=self._root)

    def _on_confirm_payment(self) -> None:
        assert self._current_user is not None
        reg = self._selected_reg()
        if not reg or reg.id_registrasi is None:
            return
        if not reg.is_aktif() or reg.status_pembayaran != "Unpaid":
            messagebox.showinfo(
                "Info Pembayaran",
                f"Registrasi ini berstatus '{reg.status_registrasi}' / '{reg.status_pembayaran}' sehingga tidak perlu dikonfirmasi bayar.",
                parent=self._root,
            )
            return
        dlg = PaymentDialog(self._root, reg)
        self._root.wait_window(dlg)
        if not dlg.result:
            return
        try:
            updated = self._service.confirm_payment(self._current_user, reg.id_registrasi, dlg.result["metode"])
            messagebox.showinfo("Pembayaran Lunas", f"Pembayaran {updated.kode_registrasi} berhasil dikonfirmasi ({updated.metode_pembayaran}).", parent=self._root)
            self._load_registrasi_rows()
        except EventAppError as exc:
            messagebox.showerror("Gagal Konfirmasi Bayar", str(exc), parent=self._root)

    def _on_cancel_registration(self) -> None:
        assert self._current_user is not None
        reg = self._selected_reg()
        if not reg or reg.id_registrasi is None:
            return
        if not messagebox.askyesno("Konfirmasi Pembatalan", f"Batalkan registrasi {reg.kode_registrasi} ({reg.nama_peserta})?\nKuota event akan dibebaskan kembali.", parent=self._root):
            return
        try:
            self._service.cancel_registration(self._current_user, reg.id_registrasi)
            messagebox.showinfo("Berhasil", "Registrasi dibatalkan dan kuota event telah dikembalikan.", parent=self._root)
            self._load_registrasi_rows()
        except EventAppError as exc:
            messagebox.showerror("Gagal Membatalkan", str(exc), parent=self._root)

    def _on_delete_registration(self) -> None:
        assert self._current_user is not None
        reg = self._selected_reg()
        if not reg or reg.id_registrasi is None:
            return
        if not messagebox.askyesno("Konfirmasi Hapus", f"Hapus permanen registrasi {reg.kode_registrasi} beserta data kehadirannya?", parent=self._root):
            return
        try:
            self._service.delete_registration(self._current_user, reg.id_registrasi)
            messagebox.showinfo("Berhasil", "Registrasi berhasil dihapus.", parent=self._root)
            self._load_registrasi_rows()
        except EventAppError as exc:
            messagebox.showerror("Gagal Menghapus", str(exc), parent=self._root)

    # ------------------------------------------------------------------
    # 6. KEHADIRAN (Admin & Panitia)
    # ------------------------------------------------------------------

    def _render_kehadiran_view(self) -> None:
        assert self._content_frame is not None
        toolbar = tk.Frame(self._content_frame, bg=COLORS["surface"], padx=14, pady=10, highlightbackground=COLORS["border"], highlightthickness=1)
        toolbar.pack(fill="x", pady=(0, 12))

        self._kh_events_list = self._service.list_events()
        ev_options = ["Semua Event"] + [f"[{e.id_event}] {e.judul}" for e in self._kh_events_list]
        self._kh_event_filter = tk.StringVar(value="Semua Event")
        self._kh_status_filter = tk.StringVar(value="Semua")

        tk.Label(toolbar, text="Event:", bg=COLORS["surface"], font=FONTS["body_bold"]).pack(side="left", padx=(0, 6))
        ev_cb = ttk.Combobox(toolbar, textvariable=self._kh_event_filter, values=ev_options, state="readonly", width=28)
        ev_cb.pack(side="left", padx=(0, 8))
        ev_cb.bind("<<ComboboxSelected>>", lambda _e: self._load_kehadiran_rows())

        tk.Label(toolbar, text="Status:", bg=COLORS["surface"], font=FONTS["body_bold"]).pack(side="left", padx=(0, 6))
        st_cb = ttk.Combobox(toolbar, textvariable=self._kh_status_filter, values=("Semua", *STATUS_KEHADIRAN_VALID), state="readonly", width=14)
        st_cb.pack(side="left", padx=(0, 8))
        st_cb.bind("<<ComboboxSelected>>", lambda _e: self._load_kehadiran_rows())

        ttk.Button(toolbar, text="Tandai Hadir", style="Success.TButton", command=lambda: self._quick_attendance("Hadir")).pack(side="right", padx=(6, 0))
        ttk.Button(toolbar, text="Tidak Hadir", style="Danger.TButton", command=lambda: self._quick_attendance("Tidak Hadir")).pack(side="right", padx=(6, 0))
        ttk.Button(toolbar, text="Catat + Catatan", style="Primary.TButton", command=self._on_open_attendance_dialog).pack(side="right")

        note = tk.Label(
            self._content_frame,
            text="Aturan bisnis: Untuk event berbayar, status 'Hadir' hanya dapat dicatat bila pembayaran sudah berstatus Paid/Free.",
            bg=COLORS["bg"],
            fg=COLORS["muted"],
            font=FONTS["small"],
        )
        note.pack(anchor="w", pady=(0, 6))

        cols = ["id_reg", "kode", "event", "peserta", "bayar", "status", "checkin", "catatan"]
        heads = ["ID Reg", "Kode Reg", "Event", "Peserta", "Pembayaran", "Kehadiran", "Waktu Check-in", "Catatan"]
        widths = [55, 135, 220, 155, 95, 110, 130, 180]
        box, self._kh_tree = create_treeview(self._content_frame, cols, heads, widths, height=15)
        box.pack(fill="both", expand=True)
        self._kh_cache: dict[int, Kehadiran] = {}
        self._load_kehadiran_rows()

    def _load_kehadiran_rows(self) -> None:
        for item in self._kh_tree.get_children():
            self._kh_tree.delete(item)
        self._kh_cache.clear()
        ev_id = self._get_filtered_event_id(self._kh_event_filter.get(), self._kh_events_list)
        rows = self._service.list_attendance(id_event=ev_id, status_kehadiran=self._kh_status_filter.get())
        for kh in rows:
            self._kh_cache[kh.id_registrasi] = kh
            tag = "green" if kh.status_kehadiran == "Hadir" else ("red" if kh.status_kehadiran == "Tidak Hadir" else ("yellow" if kh.status_pembayaran == "Unpaid" else "muted"))
            self._kh_tree.insert(
                "",
                "end",
                iid=str(kh.id_registrasi),
                values=(
                    kh.id_registrasi,
                    kh.kode_registrasi,
                    kh.judul_event,
                    kh.nama_peserta,
                    kh.status_pembayaran,
                    kh.status_kehadiran,
                    kh.format_checkin(),
                    kh.catatan or "-",
                ),
                tags=(tag,),
            )

    def _selected_kh(self) -> Kehadiran | None:
        sel = self._kh_tree.selection()
        if not sel:
            messagebox.showwarning("Belum Memilih Data", "Pilih salah satu baris peserta terlebih dahulu.", parent=self._root)
            return None
        return self._kh_cache.get(int(sel[0]))

    def _quick_attendance(self, status: str) -> None:
        assert self._current_user is not None
        kh = self._selected_kh()
        if not kh:
            return
        try:
            self._service.record_attendance(self._current_user, kh.id_registrasi, status=status, catatan=kh.catatan)
            messagebox.showinfo("Berhasil", f"Kehadiran '{kh.nama_peserta}' dicatat sebagai '{status}'.", parent=self._root)
            self._load_kehadiran_rows()
        except EventAppError as exc:
            messagebox.showerror("Pencatatan Kehadiran Ditolak", str(exc), parent=self._root)

    def _on_open_attendance_dialog(self) -> None:
        assert self._current_user is not None
        kh = self._selected_kh()
        if not kh:
            return
        dlg = AttendanceDialog(self._root, kh)
        self._root.wait_window(dlg)
        if not dlg.result:
            return
        try:
            self._service.record_attendance(
                self._current_user,
                kh.id_registrasi,
                status=dlg.result["status"],
                catatan=dlg.result["catatan"],
            )
            messagebox.showinfo("Berhasil", "Status kehadiran berhasil diperbarui.", parent=self._root)
            self._load_kehadiran_rows()
        except EventAppError as exc:
            messagebox.showerror("Pencatatan Kehadiran Ditolak", str(exc), parent=self._root)

    # ------------------------------------------------------------------
    # 7. KELOLA PENGGUNA (Admin Only — Bukti Polymorphism User)
    # ------------------------------------------------------------------

    def _render_users_view(self) -> None:
        assert self._content_frame is not None
        toolbar = tk.Frame(self._content_frame, bg=COLORS["surface"], padx=14, pady=10, highlightbackground=COLORS["border"], highlightthickness=1)
        toolbar.pack(fill="x", pady=(0, 12))

        self._usr_search = tk.StringVar()
        self._usr_role_filter = tk.StringVar(value="Semua")

        tk.Label(toolbar, text="Cari:", bg=COLORS["surface"], font=FONTS["body_bold"]).pack(side="left", padx=(0, 6))
        ttk.Entry(toolbar, textvariable=self._usr_search, width=22).pack(side="left", padx=(0, 8))
        cb = ttk.Combobox(toolbar, textvariable=self._usr_role_filter, values=("Semua", "Admin", "Panitia", "Peserta"), state="readonly", width=11)
        cb.pack(side="left", padx=(0, 8))
        cb.bind("<<ComboboxSelected>>", lambda _e: self._load_users_rows())
        ttk.Button(toolbar, text="Filter", style="Secondary.TButton", command=self._load_users_rows).pack(side="left")

        ttk.Button(toolbar, text="+ Tambah Pengguna", style="Primary.TButton", command=self._on_add_user).pack(side="right", padx=(6, 0))
        ttk.Button(toolbar, text="Ubah", style="Warning.TButton", command=self._on_edit_user).pack(side="right", padx=(6, 0))
        ttk.Button(toolbar, text="Hapus", style="Danger.TButton", command=self._on_delete_user).pack(side="right")

        cols = ["id", "username", "nama", "role", "detail", "email", "deskripsi"]
        heads = ["ID", "Username", "Nama", "Role", "Jabatan/Divisi/Instansi", "Email", "Deskripsi Peran (Polymorphism)"]
        widths = [45, 100, 150, 75, 165, 175, 340]
        box, self._usr_tree = create_treeview(self._content_frame, cols, heads, widths, height=16)
        box.pack(fill="both", expand=True)
        self._usr_cache: dict[int, User] = {}
        self._load_users_rows()

    def _load_users_rows(self) -> None:
        for item in self._usr_tree.get_children():
            self._usr_tree.delete(item)
        self._usr_cache.clear()
        for usr in self._service.list_users(role=self._usr_role_filter.get(), keyword=self._usr_search.get()):
            assert usr.id_user is not None
            self._usr_cache[usr.id_user] = usr
            tag = "blue" if usr.role == "Admin" else ("yellow" if usr.role == "Panitia" else "green")
            self._usr_tree.insert(
                "",
                "end",
                iid=str(usr.id_user),
                values=(usr.id_user, usr.username, usr.nama, usr.role, usr.jabatan_atau_instansi, usr.email, usr.deskripsi_peran()),
                tags=(tag,),
            )

    def _selected_user(self) -> User | None:
        sel = self._usr_tree.selection()
        if not sel:
            messagebox.showwarning("Belum Memilih Data", "Pilih salah satu pengguna terlebih dahulu.", parent=self._root)
            return None
        return self._usr_cache.get(int(sel[0]))

    def _on_add_user(self) -> None:
        assert self._current_user is not None
        dlg = UserFormDialog(self._root, allow_role_select=True, fixed_role="Panitia")
        self._root.wait_window(dlg)
        if not dlg.result:
            return
        try:
            self._service.create_user(self._current_user, **dlg.result)
            messagebox.showinfo("Berhasil", "Pengguna baru berhasil ditambahkan.", parent=self._root)
            self._load_users_rows()
        except EventAppError as exc:
            messagebox.showerror("Gagal", str(exc), parent=self._root)

    def _on_edit_user(self) -> None:
        assert self._current_user is not None
        usr = self._selected_user()
        if not usr or usr.id_user is None:
            return
        dlg = UserFormDialog(self._root, user=usr, allow_role_select=True, fixed_role=usr.role)
        self._root.wait_window(dlg)
        if not dlg.result:
            return
        try:
            self._service.update_user(
                self._current_user,
                usr.id_user,
                nama=dlg.result["nama"],
                email=dlg.result["email"],
                telepon=dlg.result["telepon"],
                detail=dlg.result["detail"],
                role=dlg.result["role"],
                new_password=dlg.result["password"] or None,
            )
            messagebox.showinfo("Berhasil", "Data pengguna berhasil diperbarui.", parent=self._root)
            self._load_users_rows()
        except EventAppError as exc:
            messagebox.showerror("Gagal", str(exc), parent=self._root)

    def _on_delete_user(self) -> None:
        assert self._current_user is not None
        usr = self._selected_user()
        if not usr or usr.id_user is None:
            return
        if not messagebox.askyesno("Konfirmasi Hapus", f"Hapus pengguna '{usr.nama}' ({usr.role})?", parent=self._root):
            return
        try:
            self._service.delete_user(self._current_user, usr.id_user)
            messagebox.showinfo("Berhasil", "Pengguna berhasil dihapus.", parent=self._root)
            self._load_users_rows()
        except EventAppError as exc:
            messagebox.showerror("Tidak Dapat Menghapus", str(exc), parent=self._root)

    # ------------------------------------------------------------------
    # 8. BACKUP & RESTORE KOLEKSI OBJEK PERSISTEN (.pkl)
    # ------------------------------------------------------------------

    def _render_backup_view(self) -> None:
        assert self._current_user is not None and self._content_frame is not None
        self._persistence = self._service.load_all_collections()
        counts = self._persistence.ringkasan_jumlah()

        # Panel 1: Backup koleksi aktif dari MySQL
        top_card = tk.Frame(self._content_frame, bg=COLORS["surface"], padx=16, pady=14, highlightbackground=COLORS["border"], highlightthickness=1)
        top_card.pack(fill="x", pady=(0, 12))

        tk.Label(top_card, text="1. Backup Koleksi Objek (MySQL → File .pkl)", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["heading"]).pack(anchor="w")
        self._live_counts_lbl = tk.Label(
            top_card,
            text=self._format_collection_counts("Koleksi objek di memori saat ini", counts),
            bg=COLORS["surface"],
            fg=COLORS["muted"],
            font=FONTS["body"],
        )
        self._live_counts_lbl.pack(anchor="w", pady=(4, 10))

        b_row = tk.Frame(top_card, bg=COLORS["surface"])
        b_row.pack(fill="x")
        ttk.Button(b_row, text="Backup ke backups/backup_data.pkl", style="Primary.TButton", command=lambda: self._on_backup_pickle(use_default=True)).pack(side="left", padx=(0, 8))
        ttk.Button(b_row, text="Backup ke Lokasi Lain...", style="Secondary.TButton", command=lambda: self._on_backup_pickle(use_default=False)).pack(side="left", padx=(0, 8))
        ttk.Button(b_row, text="Muat Ulang dari MySQL", style="Secondary.TButton", command=lambda: self.navigate("backup")).pack(side="left")

        # Panel 2: Restore & Tampilkan Objek Hasil Restore di GUI
        bot_card = tk.Frame(self._content_frame, bg=COLORS["surface"], padx=16, pady=14, highlightbackground=COLORS["border"], highlightthickness=1)
        bot_card.pack(fill="both", expand=True)

        hdr = tk.Frame(bot_card, bg=COLORS["surface"])
        hdr.pack(fill="x", pady=(0, 8))
        tk.Label(hdr, text="2. Restore Koleksi Objek (.pkl → Koleksi Memori & Tampilan GUI)", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["heading"]).pack(side="left")

        r_btns = tk.Frame(hdr, bg=COLORS["surface"])
        r_btns.pack(side="right")
        ttk.Button(r_btns, text="Pilih & Restore File .pkl", style="Success.TButton", command=self._on_restore_pickle).pack(side="left", padx=(0, 8))
        if self._current_user.boleh_sync_backup():
            self._sync_btn = ttk.Button(r_btns, text="Sinkronkan ke MySQL (Admin)", style="Warning.TButton", command=self._on_sync_restored_to_db)
            self._sync_btn.pack(side="left")
        else:
            tk.Label(r_btns, text="(Sync ke MySQL khusus Admin)", bg=COLORS["surface"], fg=COLORS["muted"], font=FONTS["small"]).pack(side="left")

        self._restore_meta_lbl = tk.Label(
            bot_card,
            text="Belum ada file .pkl yang di-restore. Klik 'Pilih & Restore File .pkl' untuk memuat dan menampilkan objek hasil restore.",
            bg="#F8FAFC",
            fg=COLORS["muted"],
            font=FONTS["small"],
            anchor="w",
            padx=10,
            pady=6,
            relief="solid",
            bd=1,
        )
        self._restore_meta_lbl.pack(fill="x", pady=(0, 10))

        self._restore_nb = ttk.Notebook(bot_card)
        self._restore_nb.pack(fill="both", expand=True)

        self._restore_trees: dict[str, ttk.Treeview] = {}
        tab_specs = [
            ("events", "Event", ["id", "judul", "kategori", "jadwal", "kuota", "biaya", "status"], ["ID", "Judul", "Kategori", "Jadwal", "Kuota/Pendaftar", "Biaya", "Status"], [45, 220, 90, 155, 110, 95, 90]),
            ("narasumber", "Narasumber", ["id", "nama", "keahlian", "instansi", "email"], ["ID", "Nama", "Bidang Keahlian", "Instansi", "Email"], [45, 180, 220, 160, 190]),
            ("peserta", "Peserta", ["id", "username", "nama", "email", "instansi"], ["ID", "Username", "Nama", "Email", "Instansi"], [45, 120, 180, 200, 180]),
            ("registrasi", "Registrasi", ["id", "kode", "event", "peserta", "status_reg", "bayar", "nominal"], ["ID", "Kode", "Event", "Peserta", "Status Reg", "Bayar", "Nominal"], [45, 130, 210, 150, 90, 85, 95]),
            ("kehadiran", "Kehadiran", ["id_reg", "kode", "event", "peserta", "status", "checkin", "catatan"], ["ID Reg", "Kode", "Event", "Peserta", "Kehadiran", "Check-in", "Catatan"], [55, 130, 210, 150, 100, 125, 160]),
        ]
        for key, label, cols, heads, widths in tab_specs:
            tab = ttk.Frame(self._restore_nb)
            self._restore_nb.add(tab, text=label)
            box, tree = create_treeview(tab, cols, heads, widths, height=9)
            box.pack(fill="both", expand=True, padx=4, pady=4)
            self._restore_trees[key] = tree

        # Jika sebelumnya di sesi ini sudah ada objek restore di memori, tampilkan kembali
        if self._restored_persistence.metadata().get("source_file"):
            self._populate_restored_tables()

    @staticmethod
    def _format_collection_counts(prefix: str, counts: dict[str, int]) -> str:
        return (
            f"{prefix}: {counts['events']} Event | {counts['narasumber']} Narasumber | "
            f"{counts['peserta']} Peserta | {counts['registrasi']} Registrasi | {counts['kehadiran']} Kehadiran"
        )

    def _on_backup_pickle(self, use_default: bool) -> None:
        """Callback Backup: hidrasi data MySQL ke PersistenceObject lalu serialisasi ke .pkl."""
        try:
            self._persistence = self._service.load_all_collections()
            if use_default:
                target = DEFAULT_BACKUP_FILE
            else:
                DEFAULT_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
                chosen = filedialog.asksaveasfilename(
                    parent=self._root,
                    title="Simpan Backup Koleksi Objek (.pkl)",
                    initialdir=str(DEFAULT_BACKUP_DIR),
                    initialfile="backup_data.pkl",
                    defaultextension=".pkl",
                    filetypes=[("Pickle Backup", "*.pkl"), ("Semua File", "*.*")],
                )
                if not chosen:
                    return
                target = Path(chosen)
            saved = self._persistence.backup(target)
            counts = self._persistence.ringkasan_jumlah()
            self._live_counts_lbl.configure(text=self._format_collection_counts("Koleksi objek di memori saat ini", counts))
            messagebox.showinfo(
                "Backup Berhasil",
                f"Koleksi objek berhasil disimpan ke:\n{saved}\n\n{self._format_collection_counts('Total objek', counts)}",
                parent=self._root,
            )
        except EventAppError as exc:
            messagebox.showerror("Backup Gagal", str(exc), parent=self._root)

    def _on_restore_pickle(self) -> None:
        """Callback Restore: baca file .pkl, tangani file rusak/hilang, dan render 5 tab GUI."""
        DEFAULT_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        chosen = filedialog.askopenfilename(
            parent=self._root,
            title="Pilih File Backup Koleksi Objek (.pkl)",
            initialdir=str(DEFAULT_BACKUP_DIR),
            filetypes=[("Pickle Backup", "*.pkl"), ("Semua File", "*.*")],
        )
        if not chosen:
            return
        try:
            self._restored_persistence.restore(chosen)
            self._populate_restored_tables()
            messagebox.showinfo(
                "Restore Berhasil",
                f"Objek berhasil dibaca dari '{Path(chosen).name}' dan ditampilkan pada tabel Hasil Restore GUI.",
                parent=self._root,
            )
        except EventAppError as exc:
            messagebox.showerror("Restore Gagal", str(exc), parent=self._root)

    def _populate_restored_tables(self) -> None:
        meta = self._restored_persistence.metadata()
        counts = self._restored_persistence.ringkasan_jumlah()
        self._restore_meta_lbl.configure(
            text=(
                f"Sumber: {meta.get('source_file')} | Waktu Backup: {meta.get('updated_at')} | "
                f"{self._format_collection_counts('Objek dipulihkan', counts)}"
            ),
            fg=COLORS["success"],
        )

        for tree in self._restore_trees.values():
            for item in tree.get_children():
                tree.delete(item)

        for ev in self._restored_persistence.ambil_koleksi("events"):
            self._restore_trees["events"].insert(
                "",
                "end",
                values=(ev.id_event, ev.judul, ev.kategori, ev.format_jadwal(), f"{ev.jumlah_pendaftar}/{ev.kuota}", ev.format_biaya(), ev.status),
            )
        for ns in self._restored_persistence.ambil_koleksi("narasumber"):
            self._restore_trees["narasumber"].insert(
                "",
                "end",
                values=(ns.id_narasumber, ns.nama, ns.bidang_keahlian, ns.instansi or "-", ns.email),
            )
        for ps in self._restored_persistence.ambil_koleksi("peserta"):
            self._restore_trees["peserta"].insert(
                "",
                "end",
                values=(ps.id_user, ps.username, ps.nama, ps.email, ps.instansi),
            )
        for reg in self._restored_persistence.ambil_koleksi("registrasi"):
            self._restore_trees["registrasi"].insert(
                "",
                "end",
                values=(reg.id_registrasi, reg.kode_registrasi, reg.judul_event, reg.nama_peserta, reg.status_registrasi, reg.status_pembayaran, reg.format_nominal()),
            )
        for kh in self._restored_persistence.ambil_koleksi("kehadiran"):
            self._restore_trees["kehadiran"].insert(
                "",
                "end",
                values=(kh.id_registrasi, kh.kode_registrasi, kh.judul_event, kh.nama_peserta, kh.status_kehadiran, kh.format_checkin(), kh.catatan or "-"),
            )

    def _on_sync_restored_to_db(self) -> None:
        assert self._current_user is not None
        if not self._restored_persistence.metadata().get("source_file"):
            messagebox.showwarning("Belum Ada Data Restore", "Lakukan Restore file .pkl terlebih dahulu sebelum menyinkronkan ke MySQL.", parent=self._root)
            return
        if not messagebox.askyesno(
            "Konfirmasi Sinkronisasi MySQL",
            "Data hasil restore akan di-upsert kembali ke database MySQL dalam 1 transaksi atomik (commit/rollback).\n\nLanjutkan?",
            parent=self._root,
        ):
            return
        try:
            counts = self._service.sync_restored_collections_to_db(self._current_user, self._restored_persistence)
            messagebox.showinfo(
                "Sinkronisasi Berhasil",
                f"Objek hasil restore berhasil disinkronkan ke MySQL!\n{self._format_collection_counts('Tersinkron', counts)}",
                parent=self._root,
            )
            self.navigate("backup")
        except EventAppError as exc:
            messagebox.showerror("Sinkronisasi Gagal (Rollback)", str(exc), parent=self._root)

    # ------------------------------------------------------------------
    # 9. SELF-SERVICE VIEWS KHUSUS ROLE PESERTA
    # ------------------------------------------------------------------

    def _render_katalog_event_view(self) -> None:
        assert self._current_user is not None and self._content_frame is not None
        toolbar = tk.Frame(self._content_frame, bg=COLORS["surface"], padx=14, pady=10, highlightbackground=COLORS["border"], highlightthickness=1)
        toolbar.pack(fill="x", pady=(0, 12))

        self._kat_search = tk.StringVar()
        tk.Label(toolbar, text="Cari Event:", bg=COLORS["surface"], font=FONTS["body_bold"]).pack(side="left", padx=(0, 6))
        s_entry = ttk.Entry(toolbar, textvariable=self._kat_search, width=28)
        s_entry.pack(side="left", padx=(0, 8))
        s_entry.bind("<Return>", lambda _e: self._load_katalog_rows())
        ttk.Button(toolbar, text="Cari", style="Secondary.TButton", command=self._load_katalog_rows).pack(side="left")
        ttk.Button(toolbar, text="Daftar ke Event Terpilih", style="Success.TButton", command=self._on_self_register_event).pack(side="right")

        cols = ["id", "judul", "kategori", "jadwal", "lokasi", "narasumber", "sisa", "biaya", "status"]
        heads = ["ID", "Judul Event", "Kategori", "Jadwal", "Lokasi", "Narasumber", "Sisa Kuota", "Biaya", "Status"]
        widths = [45, 220, 90, 160, 150, 165, 95, 95, 90]
        box, self._kat_tree = create_treeview(self._content_frame, cols, heads, widths, height=16)
        box.pack(fill="both", expand=True)
        self._kat_cache: dict[int, Event] = {}
        self._load_katalog_rows()

    def _load_katalog_rows(self) -> None:
        for item in self._kat_tree.get_children():
            self._kat_tree.delete(item)
        self._kat_cache.clear()
        for ev in self._service.list_events(keyword=self._kat_search.get()):
            assert ev.id_event is not None
            self._kat_cache[ev.id_event] = ev
            tag = "green" if (ev.status == "Terjadwal" and not ev.is_penuh()) else ("red" if ev.is_penuh() else "muted")
            self._kat_tree.insert(
                "",
                "end",
                iid=str(ev.id_event),
                values=(
                    ev.id_event,
                    ev.judul,
                    ev.kategori,
                    ev.format_jadwal(),
                    ev.lokasi,
                    ev.nama_narasumber_ringkas(),
                    f"{ev.sisa_kuota()} / {ev.kuota}",
                    ev.format_biaya(),
                    ev.status,
                ),
                tags=(tag,),
            )

    def _on_self_register_event(self) -> None:
        assert self._current_user is not None and self._current_user.id_user is not None
        sel = self._kat_tree.selection()
        if not sel:
            messagebox.showwarning("Belum Memilih Event", "Pilih salah satu event dari katalog terlebih dahulu.", parent=self._root)
            return
        ev = self._kat_cache[int(sel[0])]
        assert ev.id_event is not None
        if not messagebox.askyesno("Konfirmasi Pendaftaran", f"Daftar pada event '{ev.judul}' ({ev.format_biaya()})?", parent=self._root):
            return
        try:
            reg = self._service.register_participant(self._current_user, ev.id_event, self._current_user.id_user)
            extra = "\nSilakan lakukan konfirmasi pembayaran di menu 'Registrasi Saya'." if reg.status_pembayaran == "Unpaid" else ""
            messagebox.showinfo("Pendaftaran Berhasil", f"Anda terdaftar dengan kode {reg.kode_registrasi} (Status: {reg.status_pembayaran}).{extra}", parent=self._root)
            self._load_katalog_rows()
        except EventAppError as exc:
            messagebox.showerror("Pendaftaran Ditolak", str(exc), parent=self._root)

    def _render_registrasi_saya_view(self) -> None:
        assert self._current_user is not None and self._content_frame is not None
        toolbar = tk.Frame(self._content_frame, bg=COLORS["surface"], padx=14, pady=10, highlightbackground=COLORS["border"], highlightthickness=1)
        toolbar.pack(fill="x", pady=(0, 12))
        tk.Label(toolbar, text="Daftar Registrasi & Status Pembayaran Anda", bg=COLORS["surface"], font=FONTS["heading"]).pack(side="left")
        ttk.Button(toolbar, text="Konfirmasi Bayar Simulasi", style="Success.TButton", command=self._on_self_pay).pack(side="right", padx=(6, 0))
        ttk.Button(toolbar, text="Batalkan Registrasi", style="Danger.TButton", command=self._on_self_cancel).pack(side="right")

        cols = ["id", "kode", "event", "tgl", "status_reg", "bayar", "nominal", "metode"]
        heads = ["ID", "Kode Reg", "Event", "Tanggal Daftar", "Status Reg", "Pembayaran", "Nominal", "Metode"]
        widths = [50, 140, 260, 130, 95, 95, 100, 120]
        box, self._my_reg_tree = create_treeview(self._content_frame, cols, heads, widths, height=16)
        box.pack(fill="both", expand=True)
        self._my_reg_cache: dict[int, Registrasi] = {}
        self._load_my_reg_rows()

    def _load_my_reg_rows(self) -> None:
        assert self._current_user is not None
        for item in self._my_reg_tree.get_children():
            self._my_reg_tree.delete(item)
        self._my_reg_cache.clear()
        for reg in self._service.list_registrations(id_peserta=self._current_user.id_user):
            assert reg.id_registrasi is not None
            self._my_reg_cache[reg.id_registrasi] = reg
            tag = "red" if not reg.is_aktif() else ("yellow" if reg.status_pembayaran == "Unpaid" else "green")
            self._my_reg_tree.insert(
                "",
                "end",
                iid=str(reg.id_registrasi),
                values=(
                    reg.id_registrasi,
                    reg.kode_registrasi,
                    reg.judul_event,
                    reg.format_tanggal_daftar(),
                    reg.status_registrasi,
                    reg.status_pembayaran,
                    reg.format_nominal(),
                    reg.metode_pembayaran or "-",
                ),
                tags=(tag,),
            )

    def _on_self_pay(self) -> None:
        assert self._current_user is not None
        sel = self._my_reg_tree.selection()
        if not sel:
            messagebox.showwarning("Belum Memilih", "Pilih registrasi berstatus Unpaid terlebih dahulu.", parent=self._root)
            return
        reg = self._my_reg_cache[int(sel[0])]
        if not reg.is_aktif() or reg.status_pembayaran != "Unpaid":
            messagebox.showinfo("Info", f"Registrasi ini berstatus '{reg.status_registrasi}' / '{reg.status_pembayaran}'.", parent=self._root)
            return
        dlg = PaymentDialog(self._root, reg)
        self._root.wait_window(dlg)
        if not dlg.result or reg.id_registrasi is None:
            return
        try:
            self._service.confirm_payment(self._current_user, reg.id_registrasi, dlg.result["metode"])
            messagebox.showinfo("Pembayaran Berhasil", "Status pembayaran Anda kini Paid. Anda siap check-in saat kegiatan!", parent=self._root)
            self._load_my_reg_rows()
        except EventAppError as exc:
            messagebox.showerror("Gagal Bayar", str(exc), parent=self._root)

    def _on_self_cancel(self) -> None:
        assert self._current_user is not None
        sel = self._my_reg_tree.selection()
        if not sel:
            messagebox.showwarning("Belum Memilih", "Pilih registrasi yang ingin dibatalkan.", parent=self._root)
            return
        reg = self._my_reg_cache[int(sel[0])]
        if reg.id_registrasi is None:
            return
        if not messagebox.askyesno("Konfirmasi Pembatalan", f"Batalkan pendaftaran Anda pada '{reg.judul_event}'?", parent=self._root):
            return
        try:
            self._service.cancel_registration(self._current_user, reg.id_registrasi)
            messagebox.showinfo("Berhasil", "Pendaftaran Anda telah dibatalkan.", parent=self._root)
            self._load_my_reg_rows()
        except EventAppError as exc:
            messagebox.showerror("Gagal Membatalkan", str(exc), parent=self._root)

    def _render_kehadiran_saya_view(self) -> None:
        assert self._current_user is not None and self._content_frame is not None
        cols = ["kode", "event", "bayar", "status", "checkin", "catatan"]
        heads = ["Kode Reg", "Event", "Pembayaran", "Status Kehadiran", "Waktu Check-in", "Catatan Panitia"]
        widths = [140, 260, 100, 120, 140, 220]
        box, tree = create_treeview(self._content_frame, cols, heads, widths, height=16)
        box.pack(fill="both", expand=True)

        for kh in self._service.list_attendance(id_peserta=self._current_user.id_user):
            tag = "green" if kh.status_kehadiran == "Hadir" else ("red" if kh.status_kehadiran == "Tidak Hadir" else "muted")
            tree.insert(
                "",
                "end",
                values=(kh.kode_registrasi, kh.judul_event, kh.status_pembayaran, kh.status_kehadiran, kh.format_checkin(), kh.catatan or "-"),
                tags=(tag,),
            )

    def _render_profil_saya_view(self) -> None:
        assert isinstance(self._current_user, Peserta) and self._content_frame is not None
        card = tk.Frame(self._content_frame, bg=COLORS["surface"], padx=24, pady=20, highlightbackground=COLORS["border"], highlightthickness=1)
        card.pack(anchor="nw", fill="x")

        tk.Label(card, text="Perbarui Profil Peserta", bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["heading"]).pack(anchor="w", pady=(0, 14))
        form = tk.Frame(card, bg=COLORS["surface"])
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)

        self._pf_nama = tk.StringVar(value=self._current_user.nama)
        self._pf_email = tk.StringVar(value=self._current_user.email)
        self._pf_telp = tk.StringVar(value=self._current_user.telepon)
        self._pf_inst = tk.StringVar(value=self._current_user.instansi)
        self._pf_pass = tk.StringVar(value="")

        fields = [
            ("Username", tk.StringVar(value=self._current_user.username), True, False),
            ("Nama Lengkap", self._pf_nama, False, False),
            ("Email", self._pf_email, False, False),
            ("No. Telepon", self._pf_telp, False, False),
            ("Instansi / Asal", self._pf_inst, False, False),
            ("Password Baru (opsional)", self._pf_pass, False, True),
        ]
        for idx, (lbl, var, disabled, secret) in enumerate(fields):
            tk.Label(form, text=lbl, bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["body_bold"]).grid(row=idx, column=0, sticky="w", pady=6, padx=(0, 16))
            ttk.Entry(form, textvariable=var, state="disabled" if disabled else "normal", show="*" if secret else "").grid(row=idx, column=1, sticky="ew", pady=6)

        ttk.Button(card, text="Simpan Perubahan Profil", style="Primary.TButton", command=self._on_save_own_profile).pack(anchor="e", pady=(16, 0))

    def _on_save_own_profile(self) -> None:
        assert self._current_user is not None and self._current_user.id_user is not None
        try:
            updated = self._service.update_user(
                self._current_user,
                self._current_user.id_user,
                nama=self._pf_nama.get(),
                email=self._pf_email.get(),
                telepon=self._pf_telp.get(),
                detail=self._pf_inst.get(),
                new_password=self._pf_pass.get() or None,
            )
            self._current_user = updated
            messagebox.showinfo("Profil Diperbarui", "Data profil Anda berhasil disimpan.", parent=self._root)
            self.show_main_shell()
        except EventAppError as exc:
            messagebox.showerror("Gagal Menyimpan Profil", str(exc), parent=self._root)
