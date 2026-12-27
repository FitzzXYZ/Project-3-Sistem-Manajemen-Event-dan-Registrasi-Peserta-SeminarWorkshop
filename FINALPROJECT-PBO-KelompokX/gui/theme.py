"""Styling modern berbasis stdlib tkinter + ttk tanpa dependency UI eksternal.

Menyediakan palet warna konsisten (COLORS), tipografi (FONTS), tema ttk 'clam',
serta helper widget reusable (create_kpi_card dan create_treeview) untuk seluruh view EventApp.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

COLORS = {
    "bg": "#F1F5F9",
    "surface": "#FFFFFF",
    "sidebar": "#0F172A",
    "sidebar_hover": "#1E293B",
    "sidebar_active": "#2563EB",
    "sidebar_text": "#E2E8F0",
    "sidebar_muted": "#94A3B8",
    "text": "#0F172A",
    "muted": "#64748B",
    "border": "#CBD5E1",
    "primary": "#2563EB",
    "primary_hover": "#1D4ED8",
    "success": "#16A34A",
    "success_hover": "#15803D",
    "warning": "#D97706",
    "warning_hover": "#B45309",
    "danger": "#DC2626",
    "danger_hover": "#B91C1C",
    "secondary": "#E2E8F0",
    "secondary_hover": "#CBD5E1",
    "row_green": "#DCFCE7",
    "row_yellow": "#FEF3C7",
    "row_red": "#FEE2E2",
    "row_blue": "#DBEAFE",
    "row_muted": "#F1F5F9",
}

FONTS = {
    "title": ("Segoe UI", 17, "bold"),
    "subtitle": ("Segoe UI", 10),
    "heading": ("Segoe UI", 12, "bold"),
    "body": ("Segoe UI", 10),
    "body_bold": ("Segoe UI", 10, "bold"),
    "small": ("Segoe UI", 9),
    "kpi": ("Segoe UI", 22, "bold"),
}


def apply_theme(root: tk.Tk) -> ttk.Style:
    """Konfigurasi ttk.Style modern berbasis clam agar konsisten di Windows."""
    root.configure(bg=COLORS["bg"])
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")

    style.configure(".", font=FONTS["body"], background=COLORS["bg"], foreground=COLORS["text"])
    style.configure("TFrame", background=COLORS["bg"])
    style.configure("Card.TFrame", background=COLORS["surface"], relief="flat")
    style.configure("TLabel", background=COLORS["bg"], foreground=COLORS["text"])
    style.configure("Card.TLabel", background=COLORS["surface"], foreground=COLORS["text"])
    style.configure("Muted.TLabel", background=COLORS["bg"], foreground=COLORS["muted"], font=FONTS["small"])
    style.configure("CardMuted.TLabel", background=COLORS["surface"], foreground=COLORS["muted"], font=FONTS["small"])
    style.configure("Title.TLabel", background=COLORS["bg"], foreground=COLORS["text"], font=FONTS["title"])
    style.configure("Heading.TLabel", background=COLORS["surface"], foreground=COLORS["text"], font=FONTS["heading"])

    style.configure(
        "Primary.TButton",
        background=COLORS["primary"],
        foreground="#FFFFFF",
        borderwidth=0,
        focusthickness=0,
        padding=(12, 7),
        font=FONTS["body_bold"],
    )
    style.map("Primary.TButton", background=[("active", COLORS["primary_hover"]), ("disabled", "#94A3B8")])

    style.configure(
        "Success.TButton",
        background=COLORS["success"],
        foreground="#FFFFFF",
        borderwidth=0,
        padding=(12, 7),
        font=FONTS["body_bold"],
    )
    style.map("Success.TButton", background=[("active", COLORS["success_hover"]), ("disabled", "#94A3B8")])

    style.configure(
        "Warning.TButton",
        background=COLORS["warning"],
        foreground="#FFFFFF",
        borderwidth=0,
        padding=(12, 7),
        font=FONTS["body_bold"],
    )
    style.map("Warning.TButton", background=[("active", COLORS["warning_hover"]), ("disabled", "#94A3B8")])

    style.configure(
        "Danger.TButton",
        background=COLORS["danger"],
        foreground="#FFFFFF",
        borderwidth=0,
        padding=(12, 7),
        font=FONTS["body_bold"],
    )
    style.map("Danger.TButton", background=[("active", COLORS["danger_hover"]), ("disabled", "#94A3B8")])

    style.configure(
        "Secondary.TButton",
        background=COLORS["secondary"],
        foreground=COLORS["text"],
        borderwidth=0,
        padding=(12, 7),
        font=FONTS["body"],
    )
    style.map("Secondary.TButton", background=[("active", COLORS["secondary_hover"]), ("disabled", "#E2E8F0")])

    style.configure(
        "Treeview",
        background=COLORS["surface"],
        fieldbackground=COLORS["surface"],
        foreground=COLORS["text"],
        rowheight=28,
        borderwidth=1,
        relief="solid",
        font=FONTS["body"],
    )
    style.configure(
        "Treeview.Heading",
        background="#E2E8F0",
        foreground=COLORS["text"],
        font=FONTS["body_bold"],
        padding=(8, 6),
        relief="flat",
    )
    style.map(
        "Treeview",
        background=[("selected", "#BFDBFE")],
        foreground=[("selected", COLORS["text"])],
    )

    style.configure("TNotebook", background=COLORS["bg"], borderwidth=0)
    style.configure("TNotebook.Tab", padding=(14, 7), font=FONTS["body_bold"], background="#E2E8F0")
    style.map("TNotebook.Tab", background=[("selected", COLORS["surface"])], foreground=[("selected", COLORS["primary"])])

    style.configure("TEntry", padding=(6, 5), fieldbackground="#FFFFFF")
    style.configure("TCombobox", padding=(6, 5), fieldbackground="#FFFFFF")
    style.configure("TLabelframe", background=COLORS["surface"], bordercolor=COLORS["border"])
    style.configure("TLabelframe.Label", background=COLORS["surface"], foreground=COLORS["text"], font=FONTS["body_bold"])

    return style


def center_window(win: tk.Misc, width: int, height: int) -> None:
    """Posisikan jendela tepat di tengah layar."""
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    x = max(0, (screen_w - width) // 2)
    y = max(0, (screen_h - height) // 2)
    win.geometry(f"{width}x{height}+{x}+{y}")


def create_kpi_card(
    parent: tk.Misc,
    title: str,
    value: str,
    subtitle: str = "",
    accent: str = COLORS["primary"],
) -> tk.Frame:
    """Kartu metrik KPI untuk Dashboard."""
    card = tk.Frame(parent, bg=COLORS["surface"], highlightbackground=COLORS["border"], highlightthickness=1)
    bar = tk.Frame(card, bg=accent, height=4)
    bar.pack(fill="x", side="top")

    body = tk.Frame(card, bg=COLORS["surface"], padx=14, pady=12)
    body.pack(fill="both", expand=True)
    tk.Label(body, text=title, bg=COLORS["surface"], fg=COLORS["muted"], font=FONTS["small"], anchor="w").pack(fill="x")
    tk.Label(body, text=value, bg=COLORS["surface"], fg=COLORS["text"], font=FONTS["kpi"], anchor="w").pack(fill="x", pady=(4, 2))
    if subtitle:
        tk.Label(body, text=subtitle, bg=COLORS["surface"], fg=COLORS["muted"], font=FONTS["small"], anchor="w").pack(fill="x")
    return card


def create_treeview(
    parent: tk.Misc,
    columns: list[str],
    headings: list[str],
    widths: list[int],
    height: int = 12,
) -> tuple[ttk.Frame, ttk.Treeview]:
    """Membuat Treeview dengan scrollbar vertikal & horizontal plus tag warna status."""
    container = ttk.Frame(parent)
    tree = ttk.Treeview(container, columns=columns, show="headings", height=height, selectmode="browse")

    for col, head, width in zip(columns, headings, widths):
        tree.heading(col, text=head)
        anchor = "center" if width <= 105 else "w"
        tree.column(col, width=width, minwidth=max(50, width // 2), anchor=anchor, stretch=True)

    vsb = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
    hsb = ttk.Scrollbar(container, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    hsb.grid(row=1, column=0, sticky="ew")
    container.rowconfigure(0, weight=1)
    container.columnconfigure(0, weight=1)

    tree.tag_configure("green", background=COLORS["row_green"])
    tree.tag_configure("yellow", background=COLORS["row_yellow"])
    tree.tag_configure("red", background=COLORS["row_red"])
    tree.tag_configure("blue", background=COLORS["row_blue"])
    tree.tag_configure("muted", background=COLORS["row_muted"], foreground=COLORS["muted"])
    return container, tree
