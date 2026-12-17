"""Tampilan antarmuka pelanggan: Katalog Menu, Keranjang, Checkout, QRIS Simulasi, dan Bukti Pesanan."""

import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from services.menu_service import MenuService
from services.order_service import OrderService
from ui import theme
from ui.theme import rupiah, s
from ui.widgets import (
    ScrollableFrame,
    make_button,
    make_card,
    render_image_box,
)


class CustomerViews:
    """Kumpulan tampilan sisi pelanggan dengan adaptasi desain Coffeely v2."""

    def __init__(self, app):
        self.app = app
        self._resize_job = None
        self._last_cols = None

    def show_catalog(self):
        """Menampilkan halaman utama berisi hero banner, pencarian, dan grid katalog menu."""
        self.app.render_shell("menu")
        scroll = ScrollableFrame(self.app.content_frame, bg=theme.BG)
        scroll.pack(fill="both", expand=True)
        body = scroll.inner

        wrap = tk.Frame(body, bg=theme.BG)
        wrap.pack(fill="both", expand=True, padx=s(32), pady=s(24))

        # --- Hero Banner bernuansa Coffeely v2 ---
        hero = tk.Frame(wrap, bg=theme.BEIGE, highlightbackground=theme.BORDER, highlightthickness=1)
        hero.pack(fill="x", pady=(0, s(28)))
        hero.grid_columnconfigure(0, weight=1)
        hero.grid_columnconfigure(1, weight=1)

        hero_left = tk.Frame(hero, bg=theme.BEIGE, padx=s(32), pady=s(28))
        hero_left.grid(row=0, column=0, sticky="nsew")
        tk.Label(
            hero_left,
            text="GOOD COFFEE, GOOD MOOD",
            bg=theme.BEIGE,
            fg=theme.CARAMEL,
            font=theme.FONT_EYEBROW,
        ).pack(anchor="w")
        tk.Label(
            hero_left,
            text="Your daily cup\nof happiness.",
            bg=theme.BEIGE,
            fg=theme.INK,
            font=theme.FONT_HERO_TITLE,
            justify="left",
        ).pack(anchor="w", pady=(s(10), s(12)))
        tk.Label(
            hero_left,
            text="Temukan racikan favoritmu, pilih opsi es dan gula sesuai selera, lalu pesan dengan cepat.",
            bg=theme.BEIGE,
            fg=theme.MUTED,
            font=theme.FONT_UI,
            wraplength=s(420),
            justify="left",
        ).pack(anchor="w", pady=(0, s(18)))

        menu_heading = tk.Frame(wrap, bg=theme.BG)
        make_button(
            hero_left,
            "Jelajahi Menu",
            lambda: scroll.scroll_to_widget(menu_heading),
            variant="primary",
        ).pack(anchor="w")

        hero_right = tk.Frame(hero, bg=theme.BEIGE, padx=s(24), pady=s(22))
        hero_right.grid(row=0, column=1, sticky="nsew")
        hero_img_path = self._pick_hero_image()
        hero_photo_box = render_image_box(
            hero_right,
            self.app.image_cache,
            hero_img_path,
            width=430,
            height=220,
            placeholder_text="COFFEELY",
        )
        hero_photo_box.pack(anchor="e", fill="x")
        caption = tk.Frame(hero_right, bg="#3A2F28", padx=s(14), pady=s(8))
        caption.pack(fill="x")
        tk.Label(
            caption,
            text="THE COFFEE EXPERIENCE",
            bg="#3A2F28",
            fg="#EAD0B9",
            font=theme.FONT_MINI_BOLD,
        ).pack(anchor="w")
        tk.Label(
            caption,
            text="A little moment, just for you.",
            bg="#3A2F28",
            fg=theme.WHITE,
            font=theme.FONT_CAPTION,
        ).pack(anchor="w")

        # --- Heading Menu & Pencarian ---
        menu_heading.pack(fill="x", pady=(0, 14))
        left_head = tk.Frame(menu_heading, bg=theme.BG)
        left_head.pack(side="left")
        tk.Label(left_head, text="OUR MENU", bg=theme.BG, fg=theme.CARAMEL, font=theme.FONT_EYEBROW).pack(anchor="w")
        tk.Label(left_head, text="Temukan favoritmu", bg=theme.BG, fg=theme.INK, font=theme.FONT_H1).pack(anchor="w")
        tk.Label(
            left_head,
            text="Diseduh dengan hangat, dibuat untuk menemani harimu.",
            bg=theme.BG,
            fg=theme.MUTED,
            font=theme.FONT_SMALL,
        ).pack(anchor="w", pady=(2, 0))

        search_box = tk.Frame(menu_heading, bg=theme.BG)
        search_box.pack(side="right", anchor="s")
        tk.Label(search_box, text="Cari menu:", bg=theme.BG, fg=theme.MUTED, font=theme.FONT_SMALL).pack(side="left", padx=(0, 8))
        search_var = tk.StringVar()
        search_entry = tk.Entry(
            search_box,
            textvariable=search_var,
            font=theme.FONT_UI,
            width=24,
            bg=theme.WHITE,
            fg=theme.INK,
            relief="solid",
            bd=1,
        )
        search_entry.pack(side="left", ipady=4)

        try:
            all_menus = MenuService.list_menus(only_active=True)
        except Exception as exc:
            err = make_card(wrap, padx=20, pady=18)
            err.pack(fill="x", pady=12)
            tk.Label(
                err,
                text="Gagal memuat katalog menu dari database.\n" + str(exc),
                bg=theme.WHITE,
                fg=theme.DANGER,
                font=theme.FONT_UI,
                justify="left",
            ).pack(anchor="w")
            return

        grid_frame = tk.Frame(wrap, bg=theme.BG)
        grid_frame.pack(fill="x")

        # --- Bottom CTA ---
        cta = make_card(wrap, padx=22, pady=18)
        cta.pack(fill="x", pady=(26, 8))
        cta_left = tk.Frame(cta, bg=theme.WHITE)
        cta_left.pack(side="left")
        tk.Label(cta_left, text="Sudah menemukan pilihanmu?", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_CARD_TITLE).pack(anchor="w")
        tk.Label(
            cta_left,
            text="Lanjutkan untuk melihat ringkasan pesanan di keranjang.",
            bg=theme.WHITE,
            fg=theme.MUTED,
            font=theme.FONT_SMALL,
        ).pack(anchor="w", pady=(2, 0))
        self._cta_btn = make_button(
            cta,
            self._cta_label(),
            self.show_cart,
            variant="primary",
        )
        self._cta_btn.pack(side="right")

        def current_cols():
            width = max(self.app.winfo_width() / theme.SCALE, 1000)
            if width >= 1060:
                return 3
            if width >= 720:
                return 2
            return 1

        def render_cards(*_args):
            query = search_var.get().strip().lower()
            filtered = [
                m for m in all_menus
                if not query or query in m.nama.lower() or query in m.deskripsi.lower()
            ]
            for child in grid_frame.winfo_children():
                child.destroy()

            cols = current_cols()
            self._last_cols = cols
            for c in range(3):
                grid_frame.grid_columnconfigure(c, weight=1 if c < cols else 0)

            if not filtered:
                empty_card = make_card(grid_frame, padx=24, pady=28)
                empty_card.grid(row=0, column=0, columnspan=cols, sticky="ew")
                tk.Label(
                    empty_card,
                    text="Tidak ada menu yang sesuai dengan pencarian." if query else "Belum ada menu aktif yang tersedia.",
                    bg=theme.WHITE,
                    fg=theme.MUTED,
                    font=theme.FONT_UI,
                ).pack()
                return

            for idx, menu_obj in enumerate(filtered):
                r, c = divmod(idx, cols)
                self._render_menu_card(grid_frame, menu_obj, r, c)

        def on_resize(_event=None):
            if not grid_frame.winfo_exists():
                return
            if self._resize_job is not None:
                self.app.after_cancel(self._resize_job)

            def _apply():
                if grid_frame.winfo_exists() and current_cols() != self._last_cols:
                    render_cards()

            self._resize_job = self.app.after(120, _apply)

        search_var.trace_add("write", render_cards)
        scroll.canvas.bind("<Configure>", lambda e: (scroll._on_canvas_configure(e), on_resize(e)), add="+")
        render_cards()

    def _pick_hero_image(self):
        """Memilih satu gambar contoh lokal yang tersedia untuk showcase hero banner."""
        for rel in (
            "static/uploads/sample_latte.jpe",
            "static/uploads/sample_americano.jpe",
            "images/Latte.jpe",
            "images/Americano.jpe",
        ):
            if MenuService.resolve_image_path(rel):
                return rel
        return None

    def _cta_label(self):
        cnt = self.app.cart.total_kuantitas()
        return f"Lanjut ke Keranjang ({cnt})" if cnt > 0 else "Lanjut ke Keranjang"

    def _refresh_cart_indicators(self):
        """Memperbarui angka keranjang di header dan tombol CTA tanpa mengulang seluruh halaman."""
        self.app.refresh_header_only("menu")
        if hasattr(self, "_cta_btn") and self._cta_btn.winfo_exists():
            self._cta_btn.configure(text=self._cta_label())

    def _render_menu_card(self, parent, menu_obj, row, col):
        """Membangun satu kartu menu pelanggan dengan foto, opsi es/gula, dan jumlah."""
        card = make_card(parent)
        card.grid(row=row, column=col, padx=s(10), pady=s(10), sticky="nsew")

        img_box = render_image_box(card, self.app.image_cache, menu_obj.gambar, width=320, height=175)
        img_box.pack(fill="x", padx=1, pady=(1, 0))

        inside = tk.Frame(card, bg=theme.WHITE, padx=s(16), pady=s(14))
        inside.pack(fill="both", expand=True)

        title_row = tk.Frame(inside, bg=theme.WHITE)
        title_row.pack(fill="x")
        tk.Label(
            title_row,
            text=menu_obj.nama,
            bg=theme.WHITE,
            fg=theme.INK,
            font=theme.FONT_CARD_TITLE,
            anchor="w",
        ).pack(side="left", fill="x", expand=True)
        tk.Label(
            title_row,
            text=rupiah(menu_obj.get_harga()),
            bg=theme.WHITE,
            fg=theme.BROWN,
            font=theme.FONT_UI_BOLD,
        ).pack(side="right")

        desc_text = menu_obj.deskripsi or "Racikan spesial kedai kopi Coffeely."
        tk.Label(
            inside,
            text=desc_text,
            bg=theme.WHITE,
            fg=theme.MUTED,
            font=theme.FONT_SMALL,
            wraplength=s(280),
            justify="left",
            anchor="nw",
            height=2,
        ).pack(fill="x", pady=(s(6), s(4)))

        stok = menu_obj.get_stok()
        stok_fg = theme.MUTED if stok > 0 else theme.DANGER
        stok_text = f"Stok tersedia: {stok}" if stok > 0 else "Stok habis"
        tk.Label(inside, text=stok_text, bg=theme.WHITE, fg=stok_fg, font=theme.FONT_SMALL_BOLD).pack(anchor="w", pady=(2, 8))

        controls = tk.Frame(inside, bg=theme.WHITE)
        controls.pack(fill="x", pady=(0, 10))
        controls.grid_columnconfigure(0, weight=1)
        controls.grid_columnconfigure(1, weight=1)
        controls.grid_columnconfigure(2, weight=1)

        tk.Label(controls, text="Jumlah", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_MINI).grid(row=0, column=0, sticky="w")
        tk.Label(controls, text="Es", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_MINI).grid(row=0, column=1, sticky="w", padx=(6, 0))
        tk.Label(controls, text="Gula", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_MINI).grid(row=0, column=2, sticky="w", padx=(6, 0))

        qty_var = tk.IntVar(value=1)
        spin = ttk.Spinbox(
            controls,
            from_=1,
            to=max(1, stok),
            textvariable=qty_var,
            width=5,
            font=theme.FONT_UI,
            state="normal" if stok > 0 else "disabled",
        )
        spin.grid(row=1, column=0, sticky="ew", pady=(2, 0))

        ice_var = tk.StringVar(value="Dengan es")
        ice_cb = ttk.Combobox(
            controls,
            textvariable=ice_var,
            values=("Dengan es", "Tanpa es"),
            font=theme.FONT_UI,
            state="readonly" if stok > 0 else "disabled",
            width=10,
        )
        ice_cb.grid(row=1, column=1, sticky="ew", padx=(6, 0), pady=(2, 0))

        sugar_var = tk.StringVar(value="Dengan gula")
        sugar_cb = ttk.Combobox(
            controls,
            textvariable=sugar_var,
            values=("Dengan gula", "Tanpa gula"),
            font=theme.FONT_UI,
            state="readonly" if stok > 0 else "disabled",
            width=11,
        )
        sugar_cb.grid(row=1, column=2, sticky="ew", padx=(6, 0), pady=(2, 0))

        feedback_lbl = tk.Label(inside, text="", bg=theme.WHITE, fg=theme.SUCCESS, font=theme.FONT_MINI_BOLD)
        feedback_lbl.pack(anchor="w", pady=(0, 4))

        def on_add():
            try:
                qty = int(qty_var.get())
            except (TypeError, ValueError, tk.TclError):
                messagebox.showwarning("Jumlah Tidak Valid", "Masukkan jumlah pesanan berupa angka bulat minimal 1.")
                return
            try:
                latest_menu = MenuService.get_menu_by_id(menu_obj.id)
                if not latest_menu:
                    raise ValueError("Menu tidak lagi tersedia.")
                self.app.cart.tambah_item(
                    latest_menu,
                    jumlah=qty,
                    pilihan_es=ice_var.get(),
                    pilihan_gula=sugar_var.get(),
                )
                self._refresh_cart_indicators()
                feedback_lbl.configure(text=f"✓ {qty}x ditambahkan ke keranjang")
                self.app.after(2200, lambda: feedback_lbl.winfo_exists() and feedback_lbl.configure(text=""))
            except ValueError as exc:
                messagebox.showwarning("Tidak Dapat Menambahkan", str(exc))
            except Exception as exc:
                messagebox.showerror("Kesalahan Database", str(exc))

        add_btn = make_button(
            inside,
            "Tambah ke Keranjang" if stok > 0 else "Stok Habis",
            on_add,
            variant="primary",
            pady=8,
        )
        if stok < 1:
            add_btn.configure(state="disabled", bg=theme.DISABLED_BG, cursor="arrow")
        add_btn.pack(fill="x")

    def show_cart(self):
        """Menampilkan halaman keranjang belanja dengan kontrol ubah jumlah dan hapus item."""
        self.app.render_shell("cart")
        scroll = ScrollableFrame(self.app.content_frame, bg=theme.BG)
        scroll.pack(fill="both", expand=True)
        wrap = tk.Frame(scroll.inner, bg=theme.BG)
        wrap.pack(fill="both", expand=True, padx=48, pady=28)

        tk.Label(wrap, text="YOUR ORDER", bg=theme.BG, fg=theme.CARAMEL, font=theme.FONT_EYEBROW).pack(anchor="w")
        tk.Label(wrap, text="Keranjang Belanja", bg=theme.BG, fg=theme.INK, font=theme.FONT_H1).pack(anchor="w", pady=(2, 16))

        if self.app.cart.kosong():
            empty = make_card(wrap, padx=32, pady=36)
            empty.pack(fill="x", pady=10)
            tk.Label(
                empty,
                text="Keranjang Anda masih kosong.",
                bg=theme.WHITE,
                fg=theme.INK,
                font=theme.FONT_H2,
            ).pack(anchor="w")
            tk.Label(
                empty,
                text="Pilih menu kopi atau minuman favorit Anda di halaman katalog terlebih dahulu.",
                bg=theme.WHITE,
                fg=theme.MUTED,
                font=theme.FONT_UI,
            ).pack(anchor="w", pady=(6, 18))
            make_button(empty, "Lihat Menu", self.show_catalog, variant="primary").pack(anchor="w")
            return

        panel = make_card(wrap, padx=24, pady=20)
        panel.pack(fill="x")

        items = self.app.cart.daftar_item()
        for idx, item in enumerate(items):
            if idx > 0:
                tk.Frame(panel, bg=theme.BORDER, height=1).pack(fill="x", pady=10)

            row = tk.Frame(panel, bg=theme.WHITE)
            row.pack(fill="x")

            info = tk.Frame(row, bg=theme.WHITE)
            info.pack(side="left", fill="x", expand=True)
            tk.Label(info, text=item.nama, bg=theme.WHITE, fg=theme.INK, font=theme.FONT_CARD_TITLE).pack(anchor="w")
            tk.Label(
                info,
                text=f"{item.pilihan_es} · {item.pilihan_gula}  |  {rupiah(item.harga)} / gelas (maks stok {item.stok_maks})",
                bg=theme.WHITE,
                fg=theme.MUTED,
                font=theme.FONT_SMALL,
            ).pack(anchor="w", pady=(2, 0))

            ctrl = tk.Frame(row, bg=theme.WHITE)
            ctrl.pack(side="right")

            def change_qty(k=item.key, delta=-1):
                try:
                    self.app.cart.ubah_jumlah(k, delta)
                    self.show_cart()
                except ValueError as exc:
                    messagebox.showwarning("Batas Stok", str(exc))

            def remove_item(k=item.key, nama=item.nama):
                if messagebox.askyesno("Hapus Item", f"Hapus {nama} dari keranjang?"):
                    self.app.cart.hapus_item(k)
                    self.show_cart()

            make_button(ctrl, "−", lambda k=item.key: change_qty(k, -1), variant="secondary", padx=10, pady=4).pack(side="left", padx=2)
            tk.Label(
                ctrl,
                text=str(item.jumlah),
                bg=theme.WHITE,
                fg=theme.INK,
                font=theme.FONT_UI_BOLD,
                width=3,
                anchor="center",
            ).pack(side="left", padx=4)
            make_button(ctrl, "+", lambda k=item.key: change_qty(k, 1), variant="secondary", padx=10, pady=4).pack(side="left", padx=2)

            tk.Label(
                ctrl,
                text=rupiah(item.subtotal()),
                bg=theme.WHITE,
                fg=theme.BROWN,
                font=theme.FONT_UI_BOLD,
                width=14,
                anchor="e",
            ).pack(side="left", padx=(14, 12))

            make_button(ctrl, "Hapus", lambda k=item.key, n=item.nama: remove_item(k, n), variant="danger", padx=10, pady=4).pack(side="left")

        tk.Frame(panel, bg=theme.BORDER, height=1).pack(fill="x", pady=16)

        total_row = tk.Frame(panel, bg=theme.WHITE)
        total_row.pack(fill="x")
        tk.Label(total_row, text="Total Pembayaran", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_H2).pack(side="left")
        tk.Label(
            total_row,
            text=rupiah(self.app.cart.total_harga()),
            bg=theme.WHITE,
            fg=theme.BROWN,
            font=theme.FONT_TOTAL,
        ).pack(side="right")

        actions = tk.Frame(wrap, bg=theme.BG)
        actions.pack(fill="x", pady=(18, 0))
        make_button(actions, "← Kembali ke Menu", self.show_catalog, variant="secondary").pack(side="left")
        make_button(actions, "Lanjut Checkout →", self.show_checkout, variant="primary").pack(side="right")

    def show_checkout(self):
        """Menampilkan form checkout pelanggan beserta ringkasan pesanan dan transaksi atomik."""
        if self.app.cart.kosong():
            messagebox.showwarning("Keranjang Kosong", "Tambahkan menu ke keranjang terlebih dahulu.")
            self.show_catalog()
            return

        self.app.render_shell("cart")
        scroll = ScrollableFrame(self.app.content_frame, bg=theme.BG)
        scroll.pack(fill="both", expand=True)
        wrap = tk.Frame(scroll.inner, bg=theme.BG)
        wrap.pack(fill="both", expand=True, padx=48, pady=28)

        tk.Label(wrap, text="ALMOST THERE", bg=theme.BG, fg=theme.CARAMEL, font=theme.FONT_EYEBROW).pack(anchor="w")
        tk.Label(wrap, text="Checkout Pesanan", bg=theme.BG, fg=theme.INK, font=theme.FONT_H1).pack(anchor="w", pady=(2, 16))

        cols = tk.Frame(wrap, bg=theme.BG)
        cols.pack(fill="x")
        cols.grid_columnconfigure(0, weight=1)
        cols.grid_columnconfigure(1, weight=1)

        # Kolom kiri: Form data pelanggan
        form_card = make_card(cols, padx=26, pady=24)
        form_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        tk.Label(form_card, text="Informasi Pelanggan", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_H2).pack(anchor="w", pady=(0, 14))

        tk.Label(form_card, text="Nama Pelanggan *", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_SMALL_BOLD).pack(anchor="w")
        name_var = tk.StringVar()
        name_entry = tk.Entry(form_card, textvariable=name_var, font=theme.FONT_UI, bg=theme.WHITE, fg=theme.INK, relief="solid", bd=1)
        name_entry.pack(fill="x", pady=(4, 14), ipady=6)

        tk.Label(form_card, text="Nomor Meja *", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_SMALL_BOLD).pack(anchor="w")
        table_var = tk.StringVar()
        table_cb = ttk.Combobox(
            form_card,
            textvariable=table_var,
            values=[str(i) for i in range(1, 21)],
            font=theme.FONT_UI,
        )
        table_cb.pack(fill="x", pady=(4, 14))

        tk.Label(form_card, text="Metode Pembayaran *", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_SMALL_BOLD).pack(anchor="w", pady=(0, 4))
        method_var = tk.StringVar(value="Tunai")

        pay_box = tk.Frame(form_card, bg=theme.WHITE)
        pay_box.pack(fill="x", pady=(0, 18))
        tk.Radiobutton(
            pay_box,
            text="Tunai (bayar ke pelayan / kasir setelah pesanan diantar)",
            variable=method_var,
            value="Tunai",
            bg=theme.WHITE,
            fg=theme.INK,
            selectcolor=theme.WHITE,
            activebackground=theme.WHITE,
            font=theme.FONT_UI,
        ).pack(anchor="w", pady=2)
        tk.Radiobutton(
            pay_box,
            text="QRIS (Simulasi konfirmasi non-tunai lokal)",
            variable=method_var,
            value="QRIS",
            bg=theme.WHITE,
            fg=theme.INK,
            selectcolor=theme.WHITE,
            activebackground=theme.WHITE,
            font=theme.FONT_UI,
        ).pack(anchor="w", pady=2)

        submitting = {"flag": False}

        def submit_order():
            if submitting["flag"]:
                return
            submitting["flag"] = True
            submit_btn.configure(state="disabled", text="Memproses Pesanan...")
            self.app.update_idletasks()
            try:
                order_id = OrderService.create_order(
                    nama_pelanggan=name_var.get(),
                    nomor_meja=table_var.get(),
                    metode_pembayaran=method_var.get(),
                    keranjang=self.app.cart,
                )
                self.app.cart.bersihkan()
                if method_var.get() == "QRIS":
                    self.show_qris(order_id)
                else:
                    self.show_receipt(order_id)
            except ValueError as exc:
                messagebox.showwarning("Validasi Checkout", str(exc))
                if submit_btn.winfo_exists():
                    submit_btn.configure(state="normal", text="Buat Pesanan")
                submitting["flag"] = False
            except Exception as exc:
                messagebox.showerror("Checkout Gagal", "Terjadi kesalahan saat menyimpan pesanan:\n" + str(exc))
                if submit_btn.winfo_exists():
                    submit_btn.configure(state="normal", text="Buat Pesanan")
                submitting["flag"] = False

        submit_btn = make_button(form_card, "Buat Pesanan", submit_order, variant="primary", pady=11)
        submit_btn.pack(fill="x", pady=(4, 8))
        make_button(form_card, "← Kembali ke Keranjang", self.show_cart, variant="secondary").pack(fill="x")

        # Kolom kanan: Ringkasan pesanan
        sum_card = make_card(cols, padx=26, pady=24)
        sum_card.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
        tk.Label(sum_card, text="Ringkasan Pesanan", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_H2).pack(anchor="w", pady=(0, 12))

        for item in self.app.cart.daftar_item():
            line = tk.Frame(sum_card, bg=theme.WHITE)
            line.pack(fill="x", pady=6)
            left = tk.Frame(line, bg=theme.WHITE)
            left.pack(side="left", fill="x", expand=True)
            tk.Label(left, text=f"{item.nama} × {item.jumlah}", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_UI_BOLD).pack(anchor="w")
            tk.Label(left, text=f"{item.pilihan_es} · {item.pilihan_gula}", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_MINI).pack(anchor="w")
            tk.Label(line, text=rupiah(item.subtotal()), bg=theme.WHITE, fg=theme.INK, font=theme.FONT_UI_BOLD).pack(side="right")
            tk.Frame(sum_card, bg=theme.BORDER, height=1).pack(fill="x", pady=(4, 0))

        tot = tk.Frame(sum_card, bg=theme.WHITE)
        tot.pack(fill="x", pady=(16, 0))
        tk.Label(tot, text="Total", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_H2).pack(side="left")
        tk.Label(tot, text=rupiah(self.app.cart.total_harga()), bg=theme.WHITE, fg=theme.BROWN, font=theme.FONT_TOTAL).pack(side="right")

    def show_qris(self, order_id):
        """Menampilkan halaman simulasi pembayaran QRIS lokal."""
        self.app.render_shell("cart")
        try:
            order, _ = OrderService.get_order_with_details(order_id)
            if not order:
                raise ValueError("Pesanan tidak ditemukan.")
        except Exception as exc:
            messagebox.showerror("Kesalahan", str(exc))
            self.show_catalog()
            return

        scroll = ScrollableFrame(self.app.content_frame, bg=theme.BG)
        scroll.pack(fill="both", expand=True)
        panel = make_card(scroll.inner, padx=36, pady=30)
        panel.pack(pady=s(32), padx=s(180), fill="x")

        tk.Label(panel, text="QRIS PAYMENT (SIMULASI)", bg=theme.WHITE, fg=theme.CARAMEL, font=theme.FONT_EYEBROW).pack()
        tk.Label(panel, text="Pembayaran QRIS", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_H1).pack(pady=(s(4), s(4)))
        tk.Label(
            panel,
            text=f"Pesanan #{order['id']}  ·  {order['nama_pelanggan']}  ·  Meja {order['nomor_meja']}",
            bg=theme.WHITE,
            fg=theme.MUTED,
            font=theme.FONT_UI,
        ).pack(pady=(0, s(14)))

        # Ilustrasi QR simulasi pada Canvas
        qr_wrap = tk.Frame(panel, bg=theme.BEIGE, padx=s(16), pady=s(16), highlightbackground=theme.BORDER, highlightthickness=1)
        qr_wrap.pack(pady=s(6))
        canvas = tk.Canvas(qr_wrap, width=s(176), height=s(176), bg=theme.WHITE, highlightthickness=0)
        canvas.pack()
        self._draw_simulated_qr(canvas)
        tk.Label(qr_wrap, text="COFFEELY  ·  QRIS SIMULASI", bg=theme.BEIGE, fg=theme.INK, font=theme.FONT_SMALL_BOLD).pack(pady=(s(8), 0))

        tk.Label(panel, text="Total Pembayaran", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_SMALL).pack(pady=(s(16), s(2)))
        tk.Label(panel, text=rupiah(order["total"]), bg=theme.WHITE, fg=theme.BROWN, font=theme.FONT_QRIS_TOTAL).pack(pady=(0, s(12)))

        tk.Label(
            panel,
            text="Halaman ini hanya simulasi tampilan pembayaran.\nKode QR tidak dapat dipindai dan tidak terhubung dengan bank atau payment gateway sungguhan.",
            bg=theme.WHITE,
            fg=theme.MUTED,
            font=theme.FONT_SMALL,
            justify="center",
            wraplength=s(480),
        ).pack(pady=(0, s(18)))

        confirmed = {"done": False}

        def confirm_sim():
            if confirmed["done"]:
                return
            confirmed["done"] = True
            confirm_btn.configure(state="disabled", text="Mengonfirmasi...")
            try:
                OrderService.confirm_qris_payment(order_id)
                self.show_receipt(order_id)
            except Exception as exc:
                confirmed["done"] = False
                if confirm_btn.winfo_exists():
                    confirm_btn.configure(state="normal", text="Konfirmasi Pembayaran Simulasi")
                messagebox.showerror("Gagal Konfirmasi", str(exc))

        confirm_btn = make_button(panel, "Konfirmasi Pembayaran Simulasi", confirm_sim, variant="primary", pady=11)
        confirm_btn.pack(fill="x")

    @staticmethod
    def _draw_simulated_qr(canvas):
        """Menggambar pola QR ilustratif pada Canvas Tkinter."""
        cell = s(8)
        pattern = [
            "1111111010101001111111",
            "1000001001100101000001",
            "1011101010011001011101",
            "1011101001010101011101",
            "1011101011101001011101",
            "1000001000100101000001",
            "1111111010101011111111",
            "0000000011010100000000",
            "1011011101001110101101",
            "0100100010110001010010",
            "1101101011010110110101",
            "0010010100101001001010",
            "1011101101110101101101",
            "0000000010011010010010",
            "1111111011001011010111",
            "1000001000110100101000",
            "1011101011010111011011",
            "1011101001101000100101",
            "1011101010110110110110",
            "1000001001001001001001",
            "1111111010110110101101",
        ]
        offset = s(4)
        for r, row_str in enumerate(pattern):
            for c, ch in enumerate(row_str):
                if ch == "1":
                    x0 = offset + c * cell
                    y0 = offset + r * cell
                    canvas.create_rectangle(x0, y0, x0 + cell, y0 + cell, fill=theme.INK, outline="")

    def show_receipt(self, order_id):
        """Menampilkan bukti pesanan setelah checkout dan menyediakan ekspor struk .txt."""
        self.app.render_shell("cart")
        try:
            order, details = OrderService.get_order_with_details(order_id)
            if not order:
                raise ValueError("Bukti pesanan tidak ditemukan.")
        except Exception as exc:
            messagebox.showerror("Kesalahan", str(exc))
            self.show_catalog()
            return

        scroll = ScrollableFrame(self.app.content_frame, bg=theme.BG)
        scroll.pack(fill="both", expand=True)

        panel = make_card(scroll.inner, padx=34, pady=28)
        panel.pack(pady=s(30), padx=s(160), fill="x")

        tk.Label(panel, text="COFFEELY RECEIPT", bg=theme.WHITE, fg=theme.CARAMEL, font=theme.FONT_EYEBROW).pack(anchor="w")
        tk.Label(panel, text="Terima kasih!", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_H1).pack(anchor="w", pady=(2, 2))
        tk.Label(panel, text=f"Pesanan #{order['id']} berhasil dicatat.", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_UI).pack(anchor="w")

        tk.Frame(panel, bg=theme.BORDER, height=1).pack(fill="x", pady=14)

        meta = tk.Frame(panel, bg=theme.WHITE)
        meta.pack(fill="x")
        for label, val in [
            ("Nama Pelanggan", order["nama_pelanggan"]),
            ("Nomor Meja", order["nomor_meja"]),
            ("Waktu Pesan", str(order["dibuat_pada"])),
        ]:
            r = tk.Frame(meta, bg=theme.WHITE)
            r.pack(fill="x", pady=2)
            tk.Label(r, text=label, bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_SMALL).pack(side="left")
            tk.Label(r, text=val, bg=theme.WHITE, fg=theme.INK, font=theme.FONT_SMALL_BOLD).pack(side="right")

        tk.Frame(panel, bg=theme.BORDER, height=1).pack(fill="x", pady=14)
        tk.Label(panel, text="Detail Pesanan", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_H2).pack(anchor="w", pady=(0, 8))

        for d in details:
            item_row = tk.Frame(panel, bg=theme.WHITE)
            item_row.pack(fill="x", pady=5)
            left = tk.Frame(item_row, bg=theme.WHITE)
            left.pack(side="left", fill="x", expand=True)
            tk.Label(left, text=f"{d['nama_menu']} × {d['jumlah']}", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_UI_BOLD).pack(anchor="w")
            tk.Label(left, text=f"{d['pilihan_es']} · {d['pilihan_gula']}", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_MINI).pack(anchor="w")
            tk.Label(item_row, text=rupiah(d["subtotal"]), bg=theme.WHITE, fg=theme.INK, font=theme.FONT_UI_BOLD).pack(side="right")

        tk.Frame(panel, bg=theme.BORDER, height=1).pack(fill="x", pady=14)
        tot_row = tk.Frame(panel, bg=theme.WHITE)
        tot_row.pack(fill="x")
        tk.Label(tot_row, text="Total", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_H2).pack(side="left")
        tk.Label(tot_row, text=rupiah(order["total"]), bg=theme.WHITE, fg=theme.BROWN, font=theme.FONT_TOTAL).pack(side="right")

        tk.Frame(panel, bg=theme.BORDER, height=1).pack(fill="x", pady=14)
        for label, val in [
            ("Metode Pembayaran", order["metode_pembayaran"]),
            ("Status Pembayaran", order["status_pembayaran"]),
            ("Status Pesanan", order["status_pesanan"]),
        ]:
            r = tk.Frame(panel, bg=theme.WHITE)
            r.pack(fill="x", pady=2)
            tk.Label(r, text=label, bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_SMALL).pack(side="left")
            tk.Label(r, text=val, bg=theme.WHITE, fg=theme.INK, font=theme.FONT_SMALL_BOLD).pack(side="right")

        if order["metode_pembayaran"] == "Tunai" and order["status_pembayaran"] != "Sudah dibayar":
            tk.Label(
                panel,
                text="Silakan lakukan pembayaran tunai kepada pelayan setelah pesanan diantar ke meja.",
                bg=theme.BEIGE,
                fg=theme.INK,
                font=theme.FONT_SMALL,
                padx=s(12),
                pady=s(8),
                wraplength=s(520),
                justify="left",
            ).pack(fill="x", pady=(s(12), 0))

        def save_receipt_txt():
            path = filedialog.asksaveasfilename(
                defaultextension=".txt",
                initialfile=f"Struk_Coffeely_{order['id']}.txt",
                filetypes=[("Text file", "*.txt")],
            )
            if not path:
                return
            lines = [
                "========================================",
                "              COFFEELY CAFE             ",
                "========================================",
                f"Pesanan   : #{order['id']}",
                f"Pelanggan : {order['nama_pelanggan']}",
                f"Meja      : {order['nomor_meja']}",
                f"Waktu     : {order['dibuat_pada']}",
                "----------------------------------------",
            ]
            for d in details:
                lines.append(f"{d['nama_menu']} x{d['jumlah']}  ({d['pilihan_es']}, {d['pilihan_gula']})")
                lines.append(f"   Subtotal: {rupiah(d['subtotal'])}")
            lines.extend([
                "----------------------------------------",
                f"TOTAL             : {rupiah(order['total'])}",
                f"Metode Pembayaran : {order['metode_pembayaran']}",
                f"Status Pembayaran : {order['status_pembayaran']}",
                f"Status Pesanan    : {order['status_pesanan']}",
                "========================================",
                "Terima kasih telah memesan di Coffeely!",
            ])
            try:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write("\n".join(lines))
                messagebox.showinfo("Struk Disimpan", f"Struk berhasil disimpan ke:\n{os.path.basename(path)}")
            except OSError as exc:
                messagebox.showerror("Gagal Menyimpan Struk", str(exc))

        btns = tk.Frame(panel, bg=theme.WHITE)
        btns.pack(fill="x", pady=(20, 0))
        make_button(btns, "Simpan Struk (.txt)", save_receipt_txt, variant="secondary").pack(side="left")
        make_button(btns, "Kembali ke Menu", self.show_catalog, variant="primary").pack(side="right")
