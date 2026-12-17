"""Jendela utama aplikasi desktop COFFEELY berbasis Python Tkinter."""

import ctypes
import tkinter as tk
from tkinter import messagebox
from database import test_connection
from models.keranjang import Keranjang
from services.menu_service import MenuService
from ui import theme
from ui.admin_views import AdminViews
from ui.customer_views import CustomerViews
from ui.widgets import ImageCache, build_footer, build_header


def _ensure_dpi_awareness():
    """Memastikan proses Windows berjalan DPI-aware sebelum root window dibuat."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


class CoffeelyApp(tk.Tk):
    """Root window Tkinter yang mengatur navigasi halaman pelanggan dan admin."""

    def __init__(self):
        _ensure_dpi_awareness()
        super().__init__()
        self.title("COFFEELY — Sistem Pemesanan Kedai Kopi")
        self.configure(bg=theme.BG)

        theme.configure_ttk_styles(self)
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        win_w = min(theme.s(1200), int(screen_w * 0.92))
        win_h = min(theme.s(800), int(screen_h * 0.88))
        min_w = min(theme.s(1000), int(screen_w * 0.82))
        min_h = min(theme.s(700), int(screen_h * 0.80))
        pos_x = max(0, (screen_w - win_w) // 2)
        pos_y = max(0, (screen_h - win_h) // 2 - theme.s(12))
        self.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
        self.minsize(min_w, min_h)

        MenuService.ensure_upload_dir()

        self.cart = Keranjang()
        self.admin = None
        self.image_cache = ImageCache()
        self.header_frame = None
        self.content_frame = None
        self._active_tab = "menu"

        self.customer_views = CustomerViews(self)
        self.admin_views = AdminViews(self)

        ok, msg = test_connection()
        if not ok:
            messagebox.showerror(
                "Database Belum Siap",
                "Tidak dapat terhubung ke MySQL coffeely_db.\n\n"
                "Pastikan MySQL pada XAMPP sudah dijalankan dan database coffeely_db tersedia.\n\n"
                f"Detail: {msg}",
            )

        self.customer_views.show_catalog()

    def render_shell(self, active_tab):
        """Membangun ulang kerangka header, kontainer konten, dan footer."""
        self._active_tab = active_tab
        for widget in self.winfo_children():
            widget.destroy()

        self.header_frame = tk.Frame(self, bg=theme.WHITE)
        self.header_frame.pack(fill="x")
        build_header(
            self.header_frame,
            active_tab=active_tab,
            cart_count=self.cart.total_kuantitas(),
            on_menu=self.customer_views.show_catalog,
            on_cart=self.customer_views.show_cart,
            on_admin=self.admin_views.show_entry,
        )

        self.content_frame = tk.Frame(self, bg=theme.BG)
        self.content_frame.pack(fill="both", expand=True)

        build_footer(self)

    def refresh_header_only(self, active_tab=None):
        """Memperbarui badge jumlah keranjang di header tanpa mereset scroll konten."""
        if active_tab is not None:
            self._active_tab = active_tab
        if not self.header_frame or not self.header_frame.winfo_exists():
            return
        for widget in self.header_frame.winfo_children():
            widget.destroy()
        build_header(
            self.header_frame,
            active_tab=self._active_tab,
            cart_count=self.cart.total_kuantitas(),
            on_menu=self.customer_views.show_catalog,
            on_cart=self.customer_views.show_cart,
            on_admin=self.admin_views.show_entry,
        )
