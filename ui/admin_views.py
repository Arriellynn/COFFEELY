"""Tampilan area Admin: Login, Sidebar Navigasi, Dashboard, Kelola Menu, Pesanan, dan Laporan."""

import csv
import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from models.pesanan import Pesanan
from services.auth_service import AuthService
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


class AdminViews:
    """Mengelola seluruh halaman autentikasi dan manajemen kedai untuk Admin."""

    def __init__(self, app):
        self.app = app
        self._selected_image_path = None
        self._existing_image_path = None
        self._editing_menu_id = None

    def show_entry(self):
        """Mengarahkan ke dashboard jika sudah login, atau ke form login."""
        if self.app.admin:
            self.show_dashboard()
        else:
            self.show_login()

    def show_login(self):
        """Menampilkan form login admin dengan validasi password PBKDF2."""
        self.app.render_shell("admin")
        scroll = ScrollableFrame(self.app.content_frame, bg=theme.BG)
        scroll.pack(fill="both", expand=True)

        card = make_card(scroll.inner, padx=34, pady=32)
        card.pack(pady=s(60), padx=s(280), fill="x")

        tk.Label(card, text="COFFEELY MANAGEMENT", bg=theme.WHITE, fg=theme.CARAMEL, font=theme.FONT_EYEBROW).pack(anchor="w")
        tk.Label(card, text="Login Admin", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_H1).pack(anchor="w", pady=(4, 18))

        tk.Label(card, text="Username", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_SMALL_BOLD).pack(anchor="w")
        username_var = tk.StringVar()
        user_entry = tk.Entry(card, textvariable=username_var, font=theme.FONT_UI, bg=theme.WHITE, fg=theme.INK, relief="solid", bd=1)
        user_entry.pack(fill="x", pady=(4, 14), ipady=6)

        tk.Label(card, text="Password", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_SMALL_BOLD).pack(anchor="w")
        pw_var = tk.StringVar()
        pw_entry = tk.Entry(card, textvariable=pw_var, show="*", font=theme.FONT_UI, bg=theme.WHITE, fg=theme.INK, relief="solid", bd=1)
        pw_entry.pack(fill="x", pady=(4, 20), ipady=6)

        def do_login(_event=None):
            try:
                admin = AuthService.login(username_var.get(), pw_var.get())
                if not admin:
                    messagebox.showerror("Login Gagal", "Username atau password salah.")
                    return
                self.app.admin = admin
                self.show_dashboard()
            except Exception as exc:
                messagebox.showerror("Kesalahan Database", "Tidak dapat memeriksa akun admin:\n" + str(exc))

        user_entry.bind("<Return>", lambda _e: pw_entry.focus_set())
        pw_entry.bind("<Return>", do_login)

        make_button(card, "Masuk", do_login, variant="primary", pady=10).pack(fill="x")
        make_button(
            card,
            "← Kembali ke Katalog",
            self.app.customer_views.show_catalog,
            variant="secondary",
        ).pack(fill="x", pady=(10, 0))
        user_entry.focus_set()

    def _render_admin_layout(self, active_key):
        """Membangun kerangka dua kolom admin: sidebar kiri + area konten kanan."""
        self.app.render_shell("admin")
        wrapper = tk.Frame(self.app.content_frame, bg=theme.BG)
        wrapper.pack(fill="both", expand=True, padx=s(28), pady=s(22))

        # Sidebar kiri bergaya Coffeely v2
        sidebar = make_card(wrapper, padx=16, pady=18)
        sidebar.configure(width=s(225))
        sidebar.pack(side="left", fill="y", padx=(0, s(22)))
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="MANAGEMENT", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_SMALL_BOLD).pack(anchor="w", padx=s(10), pady=(s(4), s(14)))

        def side_link(key, label, command):
            is_active = active_key == key
            btn = tk.Button(
                sidebar,
                text=label,
                command=command,
                anchor="w",
                bg=theme.BROWN_SIDEBAR if is_active else theme.WHITE,
                fg=theme.WHITE if is_active else theme.INK,
                activebackground=theme.BROWN if is_active else theme.BTN_LIGHT,
                activeforeground=theme.WHITE if is_active else theme.BROWN,
                relief="flat",
                bd=0,
                padx=s(12),
                pady=s(10),
                font=theme.FONT_UI_BOLD if is_active else theme.FONT_UI,
                cursor="hand2",
            )
            btn.pack(fill="x", pady=s(3))

        side_link("dashboard", "Dashboard", self.show_dashboard)
        side_link("menu", "Kelola Menu", self.show_menu_management)
        side_link("orders", "Pesanan", self.show_orders_management)
        side_link("report", "Laporan", self.show_report)

        tk.Frame(sidebar, bg=theme.BORDER, height=1).pack(fill="x", pady=14)
        side_link("logout", "Keluar", self._logout)

        # Area konten kanan
        right_scroll = ScrollableFrame(wrapper, bg=theme.BG)
        right_scroll.pack(side="left", fill="both", expand=True)
        return right_scroll.inner

    def _logout(self):
        self.app.admin = None
        self.show_login()

    def show_dashboard(self):
        """Menampilkan statistik ringkas dan daftar pesanan terbaru di dashboard admin."""
        if not self.app.admin:
            self.show_login()
            return
        content = self._render_admin_layout("dashboard")

        tk.Label(content, text="OVERVIEW", bg=theme.BG, fg=theme.CARAMEL, font=theme.FONT_EYEBROW).pack(anchor="w")
        tk.Label(content, text="Dashboard Admin", bg=theme.BG, fg=theme.INK, font=theme.FONT_H1).pack(anchor="w")
        tk.Label(
            content,
            text=f"Halo, {self.app.admin['nama']}",
            bg=theme.BG,
            fg=theme.MUTED,
            font=theme.FONT_UI,
        ).pack(anchor="w", pady=(2, 18))

        try:
            summary = OrderService.get_dashboard_summary()
        except Exception as exc:
            messagebox.showerror("Kesalahan Database", str(exc))
            return

        stats_row = tk.Frame(content, bg=theme.BG)
        stats_row.pack(fill="x", pady=(0, 20))
        for i in range(3):
            stats_row.grid_columnconfigure(i, weight=1)

        cards_data = [
            (
                "Total Pesanan Masuk",
                str(summary["total_pesanan_semua"]),
                f"Aktif / tidak dibatalkan: {summary['total_pesanan_aktif']}",
            ),
            (
                "Menu Aktif",
                str(summary["menu_aktif"]),
                "Tampil di katalog pelanggan",
            ),
            (
                "Total Penjualan",
                rupiah(summary["total_penjualan"]),
                "Hanya pesanan tidak dibatalkan",
            ),
        ]
        for idx, (title, value, note) in enumerate(cards_data):
            card = make_card(stats_row, padx=20, pady=18)
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 8, 0 if idx == 2 else 8))
            tk.Label(card, text=title, bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_SMALL_BOLD).pack(anchor="w")
            tk.Label(card, text=value, bg=theme.WHITE, fg=theme.BROWN, font=theme.FONT_STAT).pack(anchor="w", pady=(6, 4))
            tk.Label(card, text=note, bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_MINI).pack(anchor="w")

        latest_card = make_card(content, padx=22, pady=20)
        latest_card.pack(fill="x")
        head = tk.Frame(latest_card, bg=theme.WHITE)
        head.pack(fill="x", pady=(0, 12))
        tk.Label(head, text="Pesanan Terbaru", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_H2).pack(side="left")
        make_button(head, "Kelola Semua Pesanan →", self.show_orders_management, variant="secondary", padx=12, pady=6).pack(side="right")

        latest = summary["pesanan_terbaru"]
        if not latest:
            tk.Label(latest_card, text="Belum ada pesanan yang tercatat.", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_UI).pack(anchor="w")
            return

        for idx, o in enumerate(latest):
            if idx > 0:
                tk.Frame(latest_card, bg=theme.BORDER, height=1).pack(fill="x", pady=6)
            row = tk.Frame(latest_card, bg=theme.WHITE)
            row.pack(fill="x")
            tk.Label(
                row,
                text=f"#{o['id']}  ·  {o['nama_pelanggan']} (Meja {o['nomor_meja']})",
                bg=theme.WHITE,
                fg=theme.INK,
                font=theme.FONT_UI_BOLD,
            ).pack(side="left")
            tk.Label(
                row,
                text=f"{rupiah(o['total'])}  |  {o['metode_pembayaran']} ({o['status_pembayaran']})  |  {o['status_pesanan']}",
                bg=theme.WHITE,
                fg=theme.MUTED,
                font=theme.FONT_SMALL,
            ).pack(side="right")

    def show_menu_management(self):
        """Menampilkan form CRUD menu, pemilihan/preview foto, dan daftar semua menu."""
        if not self.app.admin:
            self.show_login()
            return
        content = self._render_admin_layout("menu")
        self._selected_image_path = None
        self._existing_image_path = None
        self._editing_menu_id = None

        tk.Label(content, text="MENU MANAGEMENT", bg=theme.BG, fg=theme.CARAMEL, font=theme.FONT_EYEBROW).pack(anchor="w")
        tk.Label(content, text="Kelola Menu", bg=theme.BG, fg=theme.INK, font=theme.FONT_H1).pack(anchor="w", pady=(2, 16))

        # --- Card Form Tambah / Edit Menu ---
        form_card = make_card(content, padx=22, pady=20)
        form_card.pack(fill="x", pady=(0, 18))

        form_title = tk.Label(form_card, text="Tambah Menu Baru", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_H2)
        form_title.pack(anchor="w", pady=(0, 12))

        form_body = tk.Frame(form_card, bg=theme.WHITE)
        form_body.pack(fill="x")
        form_body.grid_columnconfigure(0, weight=2)
        form_body.grid_columnconfigure(1, weight=1)

        fields_col = tk.Frame(form_body, bg=theme.WHITE)
        fields_col.grid(row=0, column=0, sticky="nsew", padx=(0, 20))
        fields_col.grid_columnconfigure(0, weight=1)
        fields_col.grid_columnconfigure(1, weight=1)

        tk.Label(fields_col, text="Nama Menu *", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_SMALL_BOLD).grid(row=0, column=0, sticky="w")
        tk.Label(fields_col, text="Kategori", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_SMALL_BOLD).grid(row=0, column=1, sticky="w", padx=(10, 0))

        nama_var = tk.StringVar()
        kat_var = tk.StringVar(value="Coffee")
        tk.Entry(fields_col, textvariable=nama_var, font=theme.FONT_UI, bg=theme.WHITE, relief="solid", bd=1).grid(row=1, column=0, sticky="ew", pady=(3, 10), ipady=4)
        ttk.Combobox(fields_col, textvariable=kat_var, values=("Coffee", "Non-Coffee", "Snack"), font=theme.FONT_UI).grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=(3, 10))

        tk.Label(fields_col, text="Harga (Rp) *", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_SMALL_BOLD).grid(row=2, column=0, sticky="w")
        tk.Label(fields_col, text="Stok *", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_SMALL_BOLD).grid(row=2, column=1, sticky="w", padx=(10, 0))

        harga_var = tk.StringVar()
        stok_var = tk.StringVar()
        tk.Entry(fields_col, textvariable=harga_var, font=theme.FONT_UI, bg=theme.WHITE, relief="solid", bd=1).grid(row=3, column=0, sticky="ew", pady=(3, 10), ipady=4)
        tk.Entry(fields_col, textvariable=stok_var, font=theme.FONT_UI, bg=theme.WHITE, relief="solid", bd=1).grid(row=3, column=1, sticky="ew", padx=(10, 0), pady=(3, 10), ipady=4)

        tk.Label(fields_col, text="Deskripsi Singkat", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_SMALL_BOLD).grid(row=4, column=0, columnspan=2, sticky="w")
        desk_var = tk.StringVar()
        tk.Entry(fields_col, textvariable=desk_var, font=theme.FONT_UI, bg=theme.WHITE, relief="solid", bd=1).grid(row=5, column=0, columnspan=2, sticky="ew", pady=(3, 4), ipady=4)

        # Kolom Preview & Pilih Foto
        photo_col = tk.Frame(form_body, bg=theme.WHITE)
        photo_col.grid(row=0, column=1, sticky="nsew")
        tk.Label(photo_col, text="Foto Menu (Maks. 5 MB)", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_SMALL_BOLD).pack(anchor="w")

        preview_container = tk.Frame(photo_col, bg=theme.BEIGE, width=s(180), height=s(118), highlightbackground=theme.BORDER, highlightthickness=1)
        preview_container.pack(anchor="w", pady=(s(4), s(6)))
        preview_container.pack_propagate(False)

        img_status_lbl = tk.Label(photo_col, text="Belum ada foto dipilih", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_MINI, wraplength=s(210), justify="left")
        img_status_lbl.pack(anchor="w", pady=(0, 6))

        def update_preview(path_or_rel, status_text=None):
            for child in preview_container.winfo_children():
                child.destroy()
            box = render_image_box(preview_container, self.app.image_cache, path_or_rel, 178, 116)
            box.pack(fill="both", expand=True)
            if status_text is not None:
                img_status_lbl.configure(text=status_text)

        update_preview(None, "Belum ada foto dipilih")

        def choose_image():
            path = filedialog.askopenfilename(
                title="Pilih Foto Menu",
                filetypes=[("File Gambar", "*.png *.jpg *.jpeg *.jpe *.webp")],
            )
            if not path:
                return
            self._selected_image_path = path
            update_preview(path, f"File baru: {os.path.basename(path)}")

        make_button(photo_col, "Pilih Gambar...", choose_image, variant="secondary", padx=12, pady=6).pack(anchor="w")

        # --- Tabel Daftar Semua Menu ---
        list_card = make_card(content, padx=22, pady=18)
        list_card.pack(fill="both", expand=True)
        tk.Label(list_card, text="Daftar Semua Menu (Klik baris untuk mengedit)", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_H2).pack(anchor="w", pady=(0, 10))

        tree_wrap = tk.Frame(list_card, bg=theme.WHITE)
        tree_wrap.pack(fill="both", expand=True)

        cols = ("id", "nama", "kategori", "harga", "stok", "status", "foto")
        tree = ttk.Treeview(tree_wrap, columns=cols, show="headings", height=9)
        for c, label, w, anc in [
            ("id", "ID", 50, "center"),
            ("nama", "Nama Menu", 190, "w"),
            ("kategori", "Kategori", 95, "center"),
            ("harga", "Harga", 110, "e"),
            ("stok", "Stok", 65, "center"),
            ("status", "Status", 90, "center"),
            ("foto", "File Foto", 180, "w"),
        ]:
            tree.heading(c, text=label)
            tree.column(c, width=s(w), anchor=anc)
        vsb = ttk.Scrollbar(tree_wrap, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        menu_map = {}

        def reset_form():
            self._editing_menu_id = None
            self._selected_image_path = None
            self._existing_image_path = None
            nama_var.set("")
            kat_var.set("Coffee")
            harga_var.set("")
            stok_var.set("")
            desk_var.set("")
            form_title.configure(text="Tambah Menu Baru")
            save_btn.configure(text="Simpan Menu Baru")
            toggle_btn.configure(text="Nonaktifkan Menu", state="disabled")
            update_preview(None, "Belum ada foto dipilih")
            for sel in tree.selection():
                tree.selection_remove(sel)

        def refresh_table():
            tree.delete(*tree.get_children())
            menu_map.clear()
            try:
                menus = MenuService.list_menus(only_active=False)
            except Exception as exc:
                messagebox.showerror("Kesalahan Database", str(exc))
                return
            for m in menus:
                menu_map[m.id] = m
                foto_txt = os.path.basename(m.gambar) if m.gambar else "-"
                if m.gambar and not MenuService.resolve_image_path(m.gambar):
                    foto_txt = f"{foto_txt} (tidak ada)"
                tree.insert(
                    "",
                    "end",
                    iid=str(m.id),
                    values=(
                        m.id,
                        m.nama,
                        m.kategori,
                        rupiah(m.get_harga()),
                        m.get_stok(),
                        "Aktif" if m.aktif else "Nonaktif",
                        foto_txt,
                    ),
                )

        def on_select_row(_event=None):
            sel = tree.selection()
            if not sel:
                return
            mid = int(sel[0])
            m = menu_map.get(mid)
            if not m:
                return
            self._editing_menu_id = m.id
            self._selected_image_path = None
            self._existing_image_path = m.gambar
            nama_var.set(m.nama)
            kat_var.set(m.kategori or "Coffee")
            harga_var.set(str(int(m.get_harga())) if float(m.get_harga()).is_integer() else str(m.get_harga()))
            stok_var.set(str(m.get_stok()))
            desk_var.set(m.deskripsi)
            form_title.configure(text=f"Edit Menu #{m.id}: {m.nama}")
            save_btn.configure(text="Simpan Perubahan")
            toggle_btn.configure(
                text="Nonaktifkan Menu" if m.aktif else "Aktifkan Kembali",
                state="normal",
            )
            if m.gambar:
                resolved = MenuService.resolve_image_path(m.gambar)
                info_txt = f"Foto tersimpan: {os.path.basename(m.gambar)}" if resolved else "File foto lama tidak ditemukan di disk"
                update_preview(m.gambar, info_txt)
            else:
                update_preview(None, "Menu ini belum memiliki foto")

        def save_menu():
            try:
                harga_val = float(harga_var.get().strip())
            except ValueError:
                messagebox.showwarning("Validasi Harga", "Harga harus berupa angka positif yang valid.")
                return
            try:
                stok_val = int(stok_var.get().strip())
            except ValueError:
                messagebox.showwarning("Validasi Stok", "Stok harus berupa bilangan bulat (0 atau lebih).")
                return

            try:
                if self._editing_menu_id is not None:
                    MenuService.update_menu(
                        menu_id=self._editing_menu_id,
                        nama=nama_var.get(),
                        harga=harga_val,
                        stok=stok_val,
                        deskripsi=desk_var.get(),
                        source_image_path=self._selected_image_path,
                        kategori=kat_var.get(),
                    )
                    messagebox.showinfo("Berhasil", "Perubahan data menu berhasil disimpan.")
                else:
                    MenuService.create_menu(
                        nama=nama_var.get(),
                        harga=harga_val,
                        stok=stok_val,
                        deskripsi=desk_var.get(),
                        source_image_path=self._selected_image_path,
                        kategori=kat_var.get(),
                    )
                    messagebox.showinfo("Berhasil", "Menu baru berhasil ditambahkan.")
                self.app.image_cache.clear()
                reset_form()
                refresh_table()
            except ValueError as exc:
                messagebox.showwarning("Validasi Menu", str(exc))
            except Exception as exc:
                messagebox.showerror("Gagal Menyimpan", str(exc))

        def toggle_active():
            if self._editing_menu_id is None:
                messagebox.showwarning("Pilih Menu", "Pilih baris menu terlebih dahulu.")
                return
            m = menu_map.get(self._editing_menu_id)
            if not m:
                return
            target_aktif = not m.aktif
            tanya = (
                f"Aktifkan kembali menu '{m.nama}' agar muncul di katalog?"
                if target_aktif
                else f"Nonaktifkan menu '{m.nama}' (soft delete)? Menu akan disembunyikan dari katalog pelanggan."
            )
            if not messagebox.askyesno("Konfirmasi Status Menu", tanya):
                return
            try:
                MenuService.set_menu_active(m.id, aktif=target_aktif)
                messagebox.showinfo(
                    "Berhasil",
                    f"Menu '{m.nama}' sekarang berstatus {'Aktif' if target_aktif else 'Nonaktif'}.",
                )
                reset_form()
                refresh_table()
            except Exception as exc:
                messagebox.showerror("Kesalahan Database", str(exc))

        actions = tk.Frame(form_card, bg=theme.WHITE)
        actions.pack(fill="x", pady=(14, 0))
        save_btn = make_button(actions, "Simpan Menu Baru", save_menu, variant="primary")
        save_btn.pack(side="left", padx=(0, 8))
        make_button(actions, "Menu Baru / Reset Form", reset_form, variant="secondary").pack(side="left", padx=(0, 8))
        toggle_btn = make_button(actions, "Nonaktifkan Menu", toggle_active, variant="danger")
        toggle_btn.configure(state="disabled")
        toggle_btn.pack(side="left")

        tree.bind("<<TreeviewSelect>>", on_select_row)
        refresh_table()

    def show_orders_management(self):
        """Menampilkan daftar pesanan, detail item, ubah status, pembayaran tunai, dan hapus aman."""
        if not self.app.admin:
            self.show_login()
            return
        content = self._render_admin_layout("orders")

        tk.Label(content, text="ORDER MANAGEMENT", bg=theme.BG, fg=theme.CARAMEL, font=theme.FONT_EYEBROW).pack(anchor="w")
        tk.Label(content, text="Daftar & Pengelolaan Pesanan", bg=theme.BG, fg=theme.INK, font=theme.FONT_H1).pack(anchor="w", pady=(2, 16))

        top_card = make_card(content, padx=20, pady=18)
        top_card.pack(fill="x", pady=(0, 16))
        tk.Label(top_card, text="Semua Pesanan (Klik baris untuk melihat detail & melakukan aksi)", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_H2).pack(anchor="w", pady=(0, 10))

        tree_wrap = tk.Frame(top_card, bg=theme.WHITE)
        tree_wrap.pack(fill="both", expand=True)
        cols = ("id", "waktu", "pelanggan", "meja", "total", "metode", "bayar", "status")
        tree = ttk.Treeview(tree_wrap, columns=cols, show="headings", height=8)
        for c, lbl, w, anc in [
            ("id", "ID", 48, "center"),
            ("waktu", "Waktu", 145, "center"),
            ("pelanggan", "Pelanggan", 145, "w"),
            ("meja", "Meja", 55, "center"),
            ("total", "Total", 105, "e"),
            ("metode", "Metode", 75, "center"),
            ("bayar", "Pembayaran", 155, "center"),
            ("status", "Status Pesanan", 115, "center"),
        ]:
            tree.heading(c, text=lbl)
            tree.column(c, width=s(w), anchor=anc)
        vsb = ttk.Scrollbar(tree_wrap, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        # Panel bawah: Detail Pesanan (kiri) + Aksi Admin (kanan)
        bottom = tk.Frame(content, bg=theme.BG)
        bottom.pack(fill="both", expand=True)
        bottom.grid_columnconfigure(0, weight=3)
        bottom.grid_columnconfigure(1, weight=2)

        detail_card = make_card(bottom, padx=20, pady=18)
        detail_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        detail_title = tk.Label(detail_card, text="Detail Item Pesanan", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_H2)
        detail_title.pack(anchor="w", pady=(0, 8))
        detail_meta = tk.Label(detail_card, text="Pilih satu pesanan dari tabel di atas.", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_SMALL)
        detail_meta.pack(anchor="w", pady=(0, 8))

        detail_tree = ttk.Treeview(detail_card, columns=("menu", "opsi", "harga", "qty", "sub"), show="headings", height=6)
        for c, lbl, w, anc in [
            ("menu", "Menu", 150, "w"),
            ("opsi", "Opsi Es / Gula", 145, "w"),
            ("harga", "Harga", 90, "e"),
            ("qty", "Qty", 45, "center"),
            ("sub", "Subtotal", 95, "e"),
        ]:
            detail_tree.heading(c, text=lbl)
            detail_tree.column(c, width=s(w), anchor=anc)
        detail_tree.pack(fill="both", expand=True)

        action_card = make_card(bottom, padx=20, pady=18)
        action_card.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        tk.Label(action_card, text="Aksi Pesanan", bg=theme.WHITE, fg=theme.INK, font=theme.FONT_H2).pack(anchor="w", pady=(0, 12))

        tk.Label(action_card, text="Ubah Status Pesanan", bg=theme.WHITE, fg=theme.MUTED, font=theme.FONT_SMALL_BOLD).pack(anchor="w")
        status_var = tk.StringVar(value="Menunggu")
        ttk.Combobox(action_card, textvariable=status_var, values=Pesanan.STATUS_VALID, font=theme.FONT_UI, state="readonly").pack(fill="x", pady=(4, 10))

        selected_order = {"row": None, "details": []}

        def refresh_orders(keep_id=None):
            tree.delete(*tree.get_children())
            detail_tree.delete(*detail_tree.get_children())
            selected_order["row"] = None
            selected_order["details"] = []
            detail_title.configure(text="Detail Item Pesanan")
            detail_meta.configure(text="Pilih satu pesanan dari tabel di atas.")
            try:
                orders = OrderService.list_orders()
            except Exception as exc:
                messagebox.showerror("Kesalahan Database", str(exc))
                return
            for o in orders:
                tree.insert(
                    "",
                    "end",
                    iid=str(o["id"]),
                    values=(
                        o["id"],
                        str(o["dibuat_pada"]),
                        o["nama_pelanggan"],
                        o["nomor_meja"],
                        rupiah(o["total"]),
                        o["metode_pembayaran"],
                        o["status_pembayaran"],
                        o["status_pesanan"],
                    ),
                )
            if keep_id and tree.exists(str(keep_id)):
                tree.selection_set(str(keep_id))
                load_selected_detail()

        def load_selected_detail(_event=None):
            sel = tree.selection()
            if not sel:
                return
            oid = int(sel[0])
            try:
                order, details = OrderService.get_order_with_details(oid)
            except Exception as exc:
                messagebox.showerror("Kesalahan Database", str(exc))
                return
            if not order:
                return
            selected_order["row"] = order
            selected_order["details"] = details
            status_var.set(order["status_pesanan"] if order["status_pesanan"] in Pesanan.STATUS_VALID else "Menunggu")
            detail_title.configure(text=f"Detail Pesanan #{order['id']}")
            detail_meta.configure(
                text=f"{order['nama_pelanggan']} · Meja {order['nomor_meja']} · Total {rupiah(order['total'])} · {order['metode_pembayaran']} ({order['status_pembayaran']})"
            )
            detail_tree.delete(*detail_tree.get_children())
            for d in details:
                detail_tree.insert(
                    "",
                    "end",
                    values=(
                        d["nama_menu"],
                        f"{d['pilihan_es']} · {d['pilihan_gula']}",
                        rupiah(d["harga"]),
                        d["jumlah"],
                        rupiah(d["subtotal"]),
                    ),
                )

        def on_update_status():
            if not selected_order["row"]:
                messagebox.showwarning("Pilih Pesanan", "Pilih pesanan terlebih dahulu.")
                return
            oid = selected_order["row"]["id"]
            try:
                OrderService.update_order_status(oid, status_var.get())
                messagebox.showinfo("Berhasil", f"Status pesanan #{oid} diperbarui menjadi '{status_var.get()}'.")
                refresh_orders(keep_id=oid)
            except ValueError as exc:
                messagebox.showwarning("Validasi Status", str(exc))
            except Exception as exc:
                messagebox.showerror("Kesalahan Database", str(exc))

        def on_mark_paid():
            if not selected_order["row"]:
                messagebox.showwarning("Pilih Pesanan", "Pilih pesanan terlebih dahulu.")
                return
            oid = selected_order["row"]["id"]
            try:
                OrderService.mark_cash_paid(oid)
                messagebox.showinfo("Berhasil", f"Pembayaran tunai pesanan #{oid} ditandai Sudah dibayar.")
                refresh_orders(keep_id=oid)
            except ValueError as exc:
                messagebox.showwarning("Informasi", str(exc))
            except Exception as exc:
                messagebox.showerror("Kesalahan Database", str(exc))

        def on_delete_order():
            order = selected_order["row"]
            details = selected_order["details"]
            if not order:
                messagebox.showwarning("Pilih Pesanan", "Pilih pesanan yang akan dihapus terlebih dahulu.")
                return
            oid = order["id"]
            item_lines = "\n".join(f"- {d['nama_menu']} x{d['jumlah']}" for d in details) or "- (tanpa item)"
            stok_info = (
                "Stok item akan dikembalikan ke menu."
                if order["status_pesanan"] != "Dibatalkan"
                else "Status sudah Dibatalkan, sehingga stok tidak akan dikembalikan lagi."
            )
            konfirmasi = (
                f"Hapus permanen Pesanan #{oid} atas nama {order['nama_pelanggan']} (Meja {order['nomor_meja']})?\n\n"
                f"Item pesanan:\n{item_lines}\n\n{stok_info}"
            )
            if not messagebox.askyesno("Konfirmasi Hapus Pesanan", konfirmasi):
                return
            try:
                restored = OrderService.delete_order(oid)
                pesan = f"Pesanan #{oid} dan detailnya berhasil dihapus."
                if restored:
                    pesan += "\nStok menu terkait telah dipulihkan."
                messagebox.showinfo("Berhasil", pesan)
                refresh_orders()
            except Exception as exc:
                messagebox.showerror("Gagal Menghapus Pesanan", str(exc))

        make_button(action_card, "Simpan Status Pesanan", on_update_status, variant="primary").pack(fill="x", pady=(0, 8))
        make_button(action_card, "Tandai Tunai Sudah Dibayar", on_mark_paid, variant="secondary").pack(fill="x", pady=(0, 14))
        tk.Frame(action_card, bg=theme.BORDER, height=1).pack(fill="x", pady=(0, 14))
        make_button(action_card, "Hapus Pesanan", on_delete_order, variant="danger").pack(fill="x")

        tree.bind("<<TreeviewSelect>>", load_selected_detail)
        refresh_orders()

    def show_report(self):
        """Menampilkan ringkasan laporan penjualan harian dan ekspor ke CSV."""
        if not self.app.admin:
            self.show_login()
            return
        content = self._render_admin_layout("report")

        tk.Label(content, text="SALES REPORT", bg=theme.BG, fg=theme.CARAMEL, font=theme.FONT_EYEBROW).pack(anchor="w")
        tk.Label(content, text="Laporan Penjualan Harian", bg=theme.BG, fg=theme.INK, font=theme.FONT_H1).pack(anchor="w")
        tk.Label(
            content,
            text="Ringkasan transaksi harian untuk pesanan yang tidak berstatus Dibatalkan.",
            bg=theme.BG,
            fg=theme.MUTED,
            font=theme.FONT_SMALL,
        ).pack(anchor="w", pady=(2, 16))

        try:
            rows = OrderService.get_daily_sales_report()
        except Exception as exc:
            messagebox.showerror("Kesalahan Database", str(exc))
            return

        card = make_card(content, padx=22, pady=20)
        card.pack(fill="both", expand=True)

        top_bar = tk.Frame(card, bg=theme.WHITE)
        top_bar.pack(fill="x", pady=(0, 12))
        total_semua = sum(float(r["total_penjualan"]) for r in rows)
        total_trx = sum(int(r["jumlah_pesanan"]) for r in rows)
        tk.Label(
            top_bar,
            text=f"Total: {total_trx} pesanan  |  {rupiah(total_semua)}",
            bg=theme.WHITE,
            fg=theme.BROWN,
            font=theme.FONT_H2,
        ).pack(side="left")

        def export_csv():
            if not rows:
                messagebox.showinfo("Data Kosong", "Belum ada transaksi untuk diekspor.")
                return
            path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                initialfile="Laporan_Penjualan_Coffeely.csv",
                filetypes=[("CSV file", "*.csv")],
            )
            if not path:
                return
            try:
                with open(path, "w", newline="", encoding="utf-8-sig") as fh:
                    writer = csv.writer(fh)
                    writer.writerow(["Tanggal", "Jumlah Pesanan", "Total Penjualan (Rp)"])
                    for r in rows:
                        writer.writerow([str(r["tanggal"]), int(r["jumlah_pesanan"]), float(r["total_penjualan"])])
                messagebox.showinfo("Ekspor Berhasil", f"Laporan CSV tersimpan di:\n{os.path.basename(path)}")
            except OSError as exc:
                messagebox.showerror("Gagal Ekspor", str(exc))

        make_button(top_bar, "Ekspor CSV", export_csv, variant="secondary", padx=14, pady=6).pack(side="right")

        tree = ttk.Treeview(card, columns=("tanggal", "jumlah", "total"), show="headings", height=11)
        tree.heading("tanggal", text="Tanggal")
        tree.heading("jumlah", text="Jumlah Pesanan")
        tree.heading("total", text="Total Penjualan")
        tree.column("tanggal", width=s(220), anchor="center")
        tree.column("jumlah", width=s(180), anchor="center")
        tree.column("total", width=s(240), anchor="e")
        tree.pack(fill="both", expand=True)

        for r in rows:
            tree.insert(
                "",
                "end",
                values=(str(r["tanggal"]), r["jumlah_pesanan"], rupiah(r["total_penjualan"])),
            )
