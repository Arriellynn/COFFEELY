"""Komponen widget Tkinter reusable, manajemen gambar Pillow HD, dan scrollable container."""

import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageOps, ImageTk
from services.menu_service import MenuService
from ui import theme
from ui.theme import s


class ImageCache:
    """Menyimpan cache ImageTk.PhotoImage agar tidak terhapus oleh garbage collector."""

    def __init__(self):
        self._cache = {}

    def clear(self):
        """Membersihkan cache gambar saat diperlukan."""
        self._cache.clear()

    def get_photo(self, path_or_rel, width, height):
        """Memuat dan mengubah ukuran gambar pada resolusi piksel native dengan crop proporsional."""
        abs_path = MenuService.resolve_image_path(path_or_rel)
        if not abs_path:
            return None
        key = (abs_path, int(width), int(height))
        if key in self._cache:
            return self._cache[key]
        try:
            with Image.open(abs_path) as img:
                rgb = img.convert("RGB")
                fitted = ImageOps.fit(rgb, (int(width), int(height)), method=Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(fitted)
                self._cache[key] = photo
                return photo
        except Exception:
            return None


class ScrollableFrame(tk.Frame):
    """Frame scrollable vertikal yang responsif terhadap ukuran jendela dan mousewheel."""

    def __init__(self, parent, bg=theme.BG):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.vbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._window_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.vbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.vbar.pack(side="right", fill="y")

        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind("<Enter>", self._bind_mousewheel)
        self.canvas.bind("<Leave>", self._unbind_mousewheel)

    def _on_inner_configure(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfigure(self._window_id, width=event.width)

    def _on_mousewheel(self, event):
        if event.delta:
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _bind_mousewheel(self, _event=None):
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbind_mousewheel(self, _event=None):
        self.canvas.unbind_all("<MouseWheel>")

    def scroll_to_widget(self, widget):
        """Menggulir canvas secara halus ke posisi widget target."""
        self.update_idletasks()
        total_h = max(1, self.inner.winfo_height())
        y = widget.winfo_y()
        self.canvas.yview_moveto(min(1.0, max(0.0, y / total_h)))


def make_button(parent, text, command, variant="primary", padx=16, pady=9, font=theme.FONT_UI_BOLD):
    """Membuat tombol datar bergaya Coffeely dengan padding terskala DPI."""
    if variant == "primary":
        bg, fg, active_bg, active_fg = theme.BROWN, theme.WHITE, theme.BROWN_DARK, theme.WHITE
    elif variant == "danger":
        bg, fg, active_bg, active_fg = theme.DANGER_BG, theme.DANGER, "#F2D5CF", theme.DANGER
    else:
        bg, fg, active_bg, active_fg = theme.BTN_LIGHT, theme.INK, theme.BTN_LIGHT_HOVER, theme.INK

    return tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg,
        fg=fg,
        activebackground=active_bg,
        activeforeground=active_fg,
        disabledforeground=theme.DISABLED_FG,
        relief="flat",
        bd=0,
        padx=s(padx),
        pady=s(pady),
        font=font,
        cursor="hand2",
    )


def make_card(parent, bg=theme.WHITE, border=theme.BORDER, padx=0, pady=0):
    """Membuat panel kartu berbingkai tipis sesuai gaya Coffeely v2."""
    return tk.Frame(
        parent,
        bg=bg,
        highlightbackground=border,
        highlightthickness=1,
        bd=0,
        padx=s(padx),
        pady=s(pady),
    )


def render_image_box(parent, image_cache, image_path, width, height, placeholder_text="coffeely."):
    """Menampilkan foto menu beresolusi HD (terskala DPI) atau placeholder bila gambar tidak ada."""
    pw, ph = s(width), s(height)
    photo = image_cache.get_photo(image_path, pw, ph) if image_path else None
    if photo is not None:
        lbl = tk.Label(parent, image=photo, bg=theme.BEIGE, bd=0)
        lbl.image = photo
        return lbl

    box = tk.Frame(parent, bg=theme.BEIGE, width=pw, height=ph)
    box.pack_propagate(False)
    tk.Label(
        box,
        text=placeholder_text,
        bg=theme.BEIGE,
        fg="#9B7C64",
        font=theme.FONT_H2,
    ).pack(expand=True)
    return box


def build_header(parent, active_tab, cart_count, on_menu, on_cart, on_admin):
    """Membangun header navigasi atas bergaya Coffeely v2."""
    outer = tk.Frame(parent, bg=theme.WHITE, height=s(70))
    outer.pack(fill="x")
    outer.pack_propagate(False)

    inner = tk.Frame(outer, bg=theme.WHITE)
    inner.pack(fill="both", expand=True, padx=s(28))

    logo_wrap = tk.Frame(inner, bg=theme.WHITE, cursor="hand2")
    logo_wrap.pack(side="left", pady=s(14))
    lbl_logo = tk.Label(logo_wrap, text="coffeely", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_LOGO)
    lbl_logo.pack(side="left")
    lbl_dot = tk.Label(logo_wrap, text=".", bg=theme.WHITE, fg=theme.CARAMEL, font=theme.FONT_LOGO)
    lbl_dot.pack(side="left")
    for w in (logo_wrap, lbl_logo, lbl_dot):
        w.bind("<Button-1>", lambda _e: on_menu())

    nav = tk.Frame(inner, bg=theme.WHITE)
    nav.pack(side="right", pady=s(15))

    def nav_btn(key, text, cmd):
        is_active = active_tab == key
        btn = tk.Button(
            nav,
            text=text,
            command=cmd,
            bg=theme.BROWN if is_active else theme.WHITE,
            fg=theme.WHITE if is_active else theme.INK,
            activebackground=theme.BROWN_DARK if is_active else theme.BTN_LIGHT,
            activeforeground=theme.WHITE if is_active else theme.BROWN,
            relief="flat",
            bd=0,
            padx=s(14),
            pady=s(7),
            font=theme.FONT_UI_BOLD,
            cursor="hand2",
        )
        btn.pack(side="left", padx=s(4))

    nav_btn("menu", "Menu", on_menu)
    cart_label = f"Keranjang ({cart_count})" if cart_count > 0 else "Keranjang"
    nav_btn("cart", cart_label, on_cart)
    nav_btn("admin", "Admin", on_admin)

    tk.Frame(parent, bg=theme.BORDER, height=1).pack(fill="x")


def build_footer(parent):
    """Membangun footer minimalis di bagian bawah jendela."""
    tk.Frame(parent, bg=theme.BORDER, height=1).pack(fill="x", side="bottom")
    bar = tk.Frame(parent, bg=theme.BG, height=s(34))
    bar.pack(fill="x", side="bottom")
    bar.pack_propagate(False)
    tk.Label(
        bar,
        text="Coffeely  ·  A little coffee, a better day.",
        bg=theme.BG,
        fg=theme.MUTED,
        font=theme.FONT_SMALL,
    ).pack(pady=s(7))
