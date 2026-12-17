"""Entry point aplikasi desktop COFFEELY (Python Tkinter + MySQL)."""

import ctypes


def enable_dpi_awareness():
    """Mengaktifkan DPI awareness pada Windows agar teks dan gambar tampil tajam (HD)."""
    try:
        # Process Per-Monitor DPI Aware (Windows 8.1 / 10 / 11)
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


def main():
    """Menjalankan aplikasi desktop COFFEELY."""
    enable_dpi_awareness()
    from ui.main_window import CoffeelyApp

    app = CoffeelyApp()
    app.mainloop()


if __name__ == "__main__":
    main()
