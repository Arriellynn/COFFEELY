"""Konstanta palet warna, tipografi, dan helper skala HiDPI bernuansa Coffeely v2."""

from tkinter import ttk


# Palet warna Coffeely v2
BG = "#F8F6F1"           # Cream background utama
WHITE = "#FFFFFF"        # Latar kartu dan panel
INK = "#332A25"          # Teks utama gelap
MUTED = "#81766D"        # Teks sekunder / keterangan
BROWN = "#684832"        # Warna utama tombol & state aktif
BROWN_DARK = "#543825"   # Hover tombol utama
BROWN_SIDEBAR = "#795C48"
CARAMEL = "#C58D70"      # Aksen hangat & eyebrow label
BORDER = "#EAE3DA"       # Garis pemisah & border kartu
BEIGE = "#EEE4D8"        # Area hero & placeholder gambar
BTN_LIGHT = "#F0E7DF"    # Tombol sekunder
BTN_LIGHT_HOVER = "#E5D8CB"
DANGER = "#9B3328"
DANGER_BG = "#FAE9E6"
SUCCESS = "#2A6B41"
SUCCESS_BG = "#E9F4EC"
DISABLED_BG = "#D8CFC7"
DISABLED_FG = "#8A7F76"

# Faktor skala DPI layar (diperbarui saat jendela utama diinisialisasi)
SCALE = 1.0

# Tipografi desktop seragam bergaya Times New Roman untuk input dan output
FONT_FAMILY = "Times New Roman"
FONT_LOGO = (FONT_FAMILY, 23, "bold")
FONT_HERO_TITLE = (FONT_FAMILY, 28, "bold")
FONT_H1 = (FONT_FAMILY, 20, "bold")
FONT_H2 = (FONT_FAMILY, 15, "bold")
FONT_CAPTION = (FONT_FAMILY, 11, "bold")
FONT_CARD_TITLE = (FONT_FAMILY, 13, "bold")
FONT_EYEBROW = (FONT_FAMILY, 9, "bold")
FONT_UI = (FONT_FAMILY, 11)
FONT_UI_BOLD = (FONT_FAMILY, 11, "bold")
FONT_SMALL = (FONT_FAMILY, 10)
FONT_SMALL_BOLD = (FONT_FAMILY, 10, "bold")
FONT_MINI = (FONT_FAMILY, 9)
FONT_MINI_BOLD = (FONT_FAMILY, 9, "bold")
FONT_STAT = (FONT_FAMILY, 21, "bold")
FONT_TOTAL = (FONT_FAMILY, 18, "bold")
FONT_QRIS_TOTAL = (FONT_FAMILY, 22, "bold")


def init_scale(dpi_pixels):
    """Menghitung faktor skala piksel berdasarkan DPI layar aktual (96 DPI = 1.0)."""
    global SCALE
    try:
        SCALE = max(1.0, min(float(dpi_pixels) / 96.0, 2.5))
    except (TypeError, ValueError):
        SCALE = 1.0
    return SCALE


def s(px):
    """Menskalakan ukuran piksel logis agar proporsional pada layar HiDPI/HD."""
    if px == 0:
        return 0
    sign = -1 if px < 0 else 1
    return sign * max(1, int(round(abs(px) * SCALE)))


def rupiah(value):
    """Memformat angka nominal menjadi format mata uang Rupiah Indonesia."""
    try:
        return f"Rp {float(value):,.0f}".replace(",", ".")
    except (TypeError, ValueError):
        return f"Rp {value}"


def configure_ttk_styles(root):
    """Mengatur DPI scaling dan tema widget ttk agar tajam serta memakai Times New Roman."""
    try:
        dpi = root.winfo_fpixels("1i")
        init_scale(dpi)
        root.tk.call("tk", "scaling", dpi / 72.0)
    except Exception:
        init_scale(96.0)

    root.option_add("*Font", FONT_UI)
    root.option_add("*TCombobox*Listbox.font", FONT_UI)

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass

    style.configure(".", font=FONT_UI)
    style.configure(
        "Treeview",
        background=WHITE,
        fieldbackground=WHITE,
        foreground=INK,
        rowheight=s(30),
        font=FONT_UI,
        bordercolor=BORDER,
        lightcolor=BORDER,
        darkcolor=BORDER,
    )
    style.configure(
        "Treeview.Heading",
        background=BEIGE,
        foreground=INK,
        font=FONT_SMALL_BOLD,
        relief="flat",
        padding=(s(8), s(6)),
    )
    style.map(
        "Treeview",
        background=[("selected", "#E8DCD0")],
        foreground=[("selected", INK)],
    )
    style.configure(
        "TCombobox",
        fieldbackground=WHITE,
        background=WHITE,
        foreground=INK,
        bordercolor=BORDER,
        font=FONT_UI,
        padding=s(4),
    )
    style.configure(
        "TSpinbox",
        fieldbackground=WHITE,
        background=WHITE,
        foreground=INK,
        bordercolor=BORDER,
        font=FONT_UI,
        padding=s(4),
    )
