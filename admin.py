import customtkinter as ctk
from tkinter import messagebox
import database as db
import assets_ui as ui

NAVY = "#0F294A"
ORANGE = "#F97316"
ORANGE_HOVER = "#EA580C"
BG_LIGHT = "#F8FAFC"
CARD_BG = "#FFFFFF"
TEXT_DARK = "#1E293B"


class AdminDashboard(ctk.CTkFrame):
    def __init__(self, master, user_data, on_logout):
        super().__init__(master, fg_color=BG_LIGHT)
        self.user = user_data
        self.on_logout = on_logout
        self.editing_tool_id = None

        self.build_header()

        self.tabview = ctk.CTkTabview(self, segmented_button_selected_color=NAVY)
        self.tabview.pack(fill="both", expand=True, padx=20, pady=10)

        tab_crud = self.tabview.add("🛠️ Manajemen Barang (CRUD)")
        tab_rentals = self.tabview.add("📋 Monitoring Pengembalian & Sewa")

        self.build_crud_tab(tab_crud)
        self.build_rentals_tab(tab_rentals)

    def build_header(self):
        header = ctk.CTkFrame(self, fg_color=NAVY, height=65, corner_radius=0)
        header.pack(fill="x", side="top")

        ctk.CTkLabel(
            header, text="🛡️ OMNITOOL ADMIN PANEL  |  CRUD Barang & Konfirmasi Pengembalian",
            font=ctk.CTkFont(size=17, weight="bold"), text_color="white"
        ).pack(side="left", padx=25, pady=15)

        ctk.CTkButton(
            header, text="🚪 Keluar Admin", width=120, fg_color=ORANGE,
            hover_color=ORANGE_HOVER, font=ctk.CTkFont(weight="bold"),
            command=self.on_logout
        ).pack(side="right", padx=25)

    # =========================================================================
    # TAB 1: CRUD BARANG / PERKAKAS
    # =========================================================================
    def build_crud_tab(self, parent):
        container = ctk.CTkFrame(parent, fg_color="transparent")
        container.pack(fill="both", expand=True)

        form_card = ctk.CTkFrame(container, fg_color=CARD_BG, width=350, corner_radius=12, border_width=1, border_color="#CBD5E1")
        form_card.pack(side="left", fill="y", padx=(0, 15), pady=5)
        form_card.pack_propagate(False)

        self.form_title = ctk.CTkLabel(
            form_card, text="➕ Tambah Alat Baru",
            font=ctk.CTkFont(size=16, weight="bold"), text_color=NAVY
        )
        self.form_title.pack(anchor="w", padx=20, pady=(15, 10))

        ctk.CTkLabel(form_card, text="Nama Perkakas:", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=20)
        self.inp_nama = ctk.CTkEntry(form_card, placeholder_text="Contoh: Bor Listrik 13mm")
        self.inp_nama.pack(fill="x", padx=20, pady=(2, 8))

        ctk.CTkLabel(form_card, text="Kategori:", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=20)
        self.inp_kategori = ctk.CTkOptionMenu(
            form_card, values=["Alat Rumah", "Alat Berat", "Alat Lainnya"],
            fg_color=NAVY
        )
        self.inp_kategori.pack(fill="x", padx=20, pady=(2, 8))

        ctk.CTkLabel(form_card, text="Harga Sewa / Jam (Rp):", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=20)
        self.inp_harga = ctk.CTkEntry(form_card, placeholder_text="Contoh: 15000")
        self.inp_harga.pack(fill="x", padx=20, pady=(2, 8))

        ctk.CTkLabel(form_card, text="Jumlah Stok Unit:", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=20)
        self.inp_stok = ctk.CTkEntry(form_card, placeholder_text="Contoh: 10")
        self.inp_stok.pack(fill="x", padx=20, pady=(2, 8))

        ctk.CTkLabel(form_card, text="Link Video Tutorial (YouTube):", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=20)
        self.inp_url = ctk.CTkEntry(form_card, placeholder_text="https://youtube.com/...")
        self.inp_url.pack(fill="x", padx=20, pady=(2, 8))

        ctk.CTkLabel(form_card, text="Deskripsi Alat:", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=20)
        self.inp_desk = ctk.CTkTextbox(form_card, height=75, border_width=1, border_color="#CBD5E1")
        self.inp_desk.pack(fill="x", padx=20, pady=(2, 10))

        self.btn_save = ctk.CTkButton(
            form_card, text="💾 Simpan Barang", height=36, fg_color=ORANGE,
            hover_color=ORANGE_HOVER, font=ctk.CTkFont(weight="bold"),
            command=self.save_tool
        )
        self.btn_save.pack(fill="x", padx=20, pady=(0, 6))

        ctk.CTkButton(
            form_card, text="🔄 Reset Form", height=30, fg_color="#E2E8F0",
            text_color=TEXT_DARK, hover_color="#CBD5E1",
            command=self.reset_form
        ).pack(fill="x", padx=20)

        list_card = ctk.CTkFrame(container, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color="#CBD5E1")
        list_card.pack(side="left", fill="both", expand=True, pady=5)

        top_bar = ctk.CTkFrame(list_card, fg_color="transparent")
        top_bar.pack(fill="x", padx=15, pady=12)
        ctk.CTkLabel(top_bar, text="Daftar Inventaris Perkakas", font=ctk.CTkFont(size=16, weight="bold"), text_color=NAVY).pack(side="left")

        self.tools_scroll = ctk.CTkScrollableFrame(list_card, fg_color=BG_LIGHT)
        self.tools_scroll.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        self.refresh_tools_table()

    def refresh_tools_table(self):
        for w in self.tools_scroll.winfo_children():
            w.destroy()

        tools = db.get_all_tools()
        for t in tools:
            row = ctk.CTkFrame(self.tools_scroll, fg_color=CARD_BG, corner_radius=10, border_width=1, border_color="#E2E8F0")
            row.pack(fill="x", pady=5, padx=5)

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", padx=15, pady=10)

            ctk.CTkLabel(
                info, text=f"[{t['kategori']}]  {t['nama']}",
                font=ctk.CTkFont(size=14, weight="bold"), text_color=NAVY
            ).pack(anchor="w")

            ctk.CTkLabel(
                info, text=f"Tarif: Rp {t['harga_per_jam']:,}/jam   •   Stok Tersedia: {t['stok']} unit".replace(",", "."),
                font=ctk.CTkFont(size=12), text_color="#475569"
            ).pack(anchor="w")

            btns = ctk.CTkFrame(row, fg_color="transparent")
            btns.pack(side="right", padx=15)

            ctk.CTkButton(
                btns, text="✏️ Edit", width=75, height=30, fg_color="#2563EB",
                command=lambda item=t: self.load_to_edit(item)
            ).pack(side="left", padx=4)

            ctk.CTkButton(
                btns, text="🗑️ Hapus", width=75, height=30, fg_color="#DC2626",
                hover_color="#B91C1C",
                command=lambda tid=t["id"], tname=t["nama"]: self.delete_item(tid, tname)
            ).pack(side="left", padx=4)

        ui.bind_mousewheel_to_scrollframe(self.tools_scroll)

    def save_tool(self):
        nama = self.inp_nama.get().strip()
        kategori = self.inp_kategori.get()
        harga_str = self.inp_harga.get().strip()
        stok_str = self.inp_stok.get().strip()
        url = self.inp_url.get().strip()
        desk = self.inp_desk.get("1.0", "end").strip()

        if not nama or not harga_str.isdigit() or not stok_str.isdigit():
            messagebox.showwarning("Input Tidak Valid", "Pastikan Nama diisi, serta Harga dan Stok berupa angka!")
            return

        harga = int(harga_str)
        stok = int(stok_str)

        if self.editing_tool_id is None:
            db.add_tool(nama, kategori, harga, stok, desk, url)
            messagebox.showinfo("Sukses", f"Barang '{nama}' berhasil ditambahkan!")
        else:
            db.update_tool(self.editing_tool_id, nama, kategori, harga, stok, desk, url)
            messagebox.showinfo("Sukses", f"Data barang '{nama}' berhasil diperbarui!")

        self.reset_form()
        self.refresh_tools_table()

    def load_to_edit(self, item):
        self.editing_tool_id = item["id"]
        self.form_title.configure(text=f"✏️ Edit Alat (ID #{item['id']})")
        self.btn_save.configure(text="💾 Update Barang")

        self.inp_nama.delete(0, "end")
        self.inp_nama.insert(0, item["nama"])
        self.inp_kategori.set(item["kategori"])
        self.inp_harga.delete(0, "end")
        self.inp_harga.insert(0, str(item["harga_per_jam"]))
        self.inp_stok.delete(0, "end")
        self.inp_stok.insert(0, str(item["stok"]))
        self.inp_url.delete(0, "end")
        self.inp_url.insert(0, item["tutorial_url"] or "")
        self.inp_desk.delete("1.0", "end")
        self.inp_desk.insert("1.0", item["deskripsi"] or "")

    def reset_form(self):
        self.editing_tool_id = None
        self.form_title.configure(text="➕ Tambah Alat Baru")
        self.btn_save.configure(text="💾 Simpan Barang")
        self.inp_nama.delete(0, "end")
        self.inp_harga.delete(0, "end")
        self.inp_stok.delete(0, "end")
        self.inp_url.delete(0, "end")
        self.inp_desk.delete("1.0", "end")

    def delete_item(self, tool_id, tool_name):
        if messagebox.askyesno("Konfirmasi Hapus", f"Yakin ingin menghapus '{tool_name}' dari katalog?"):
            db.delete_tool(tool_id)
            self.refresh_tools_table()

    # =========================================================================
    # TAB 2: MONITORING PENYEWAAN & KONFIRMASI PENGEMBALIAN OLEH ADMIN
    # =========================================================================
    def build_rentals_tab(self, parent):
        top = ctk.CTkFrame(parent, fg_color="transparent")
        top.pack(fill="x", padx=10, pady=(6, 2))
        ctk.CTkLabel(
            top, text="Daftar Sewa Aktif & Pengembalian Barang (Admin menandai Selesai saat barang kembali)",
            font=ctk.CTkFont(size=13, weight="bold"), text_color=NAVY
        ).pack(side="left")
        ctk.CTkButton(
            top, text="🔄 Refresh Data", width=110, height=28, fg_color=NAVY,
            command=self.refresh_rentals_list
        ).pack(side="right")

        self.rentals_scroll = ctk.CTkScrollableFrame(parent, fg_color=BG_LIGHT)
        self.rentals_scroll.pack(fill="both", expand=True, padx=10, pady=8)
        self.refresh_rentals_list()

    def refresh_rentals_list(self):
        for w in self.rentals_scroll.winfo_children():
            w.destroy()

        rentals = db.get_all_rentals()
        for r in rentals:
            card = ctk.CTkFrame(self.rentals_scroll, fg_color=CARD_BG, corner_radius=10, border_width=1, border_color="#CBD5E1")
            card.pack(fill="x", pady=5, padx=5)

            left = ctk.CTkFrame(card, fg_color="transparent")
            left.pack(side="left", padx=15, pady=10)

            op_txt = "Dengan Jasa Operator" if r["pakai_operator"] else "Hanya Alat"
            ctk.CTkLabel(
                left, text=f"{r['kode_inv']}  •  Pelanggan: {r['nama_pelanggan']}  •  {r['tool_nama']}",
                font=ctk.CTkFont(size=14, weight="bold"), text_color=NAVY
            ).pack(anchor="w")

            ctk.CTkLabel(
                left, text=f"📅 {r['tanggal_sewa']}  |  🕒 {r['slot_jam']} ({r['durasi_jam']} Jam)  |  {op_txt}",
                font=ctk.CTkFont(size=12), text_color="#475569"
            ).pack(anchor="w")

            if r["status"] != "Selesai":
                timer = db.evaluate_rental_timer(
                    r.get("waktu_selesai"),
                    r.get("harga_per_jam", 15000),
                    tanggal_sewa=r.get("tanggal_sewa"),
                    slot_jam=r.get("slot_jam"),
                    durasi_jam=r.get("durasi_jam", 1)
                )
                if timer["not_started"]:
                    ctk.CTkLabel(
                        left,
                        text=f"🗓️ Belum Digunakan ({timer['label']})  |  Tagihan: Rp {r['total_bayar']:,}".replace(",", "."),
                        font=ctk.CTkFont(size=12, weight="bold"), text_color="#2563EB"
                    ).pack(anchor="w", pady=(2, 0))
                elif timer["is_late"]:
                    ctk.CTkLabel(
                        left,
                        text=f"⚠️ TERLAMBAT: {timer['label']}  |  Estimasi Denda: Rp {timer['denda']:,}".replace(",", "."),
                        font=ctk.CTkFont(size=12, weight="bold"), text_color="#DC2626"
                    ).pack(anchor="w", pady=(2, 0))
                else:
                    ctk.CTkLabel(
                        left,
                        text=f"⏳ Sisa Waktu Sewa: {timer['label']}  |  Tagihan Awal: Rp {r['total_bayar']:,}".replace(",", "."),
                        font=ctk.CTkFont(size=12, weight="bold"), text_color="#0284C7"
                    ).pack(anchor="w", pady=(2, 0))
            else:
                denda_txt = f" (Termasuk Denda Rp {r['denda_telat']:,})".replace(",", ".") if (r.get("denda_telat") or 0) > 0 else ""
                ctk.CTkLabel(
                    left,
                    text=f"✅ Selesai  |  Total Akhir: Rp {r['total_bayar']:,}{denda_txt}".replace(",", "."),
                    font=ctk.CTkFont(size=12, weight="bold"), text_color="#16A34A"
                ).pack(anchor="w", pady=(2, 0))

            right = ctk.CTkFrame(card, fg_color="transparent")
            right.pack(side="right", padx=15)

            if r["status"] != "Selesai":
                ctk.CTkButton(
                    right, text="✅ Tandai Selesai\n(Barang Kembali)", width=155, height=40,
                    fg_color="#16A34A", hover_color="#15803D",
                    font=ctk.CTkFont(size=12, weight="bold"),
                    command=lambda rid=r["id"], tname=r["tool_nama"]: self.konfirmasi_kembali(rid, tname)
                ).pack()
            else:
                ctk.CTkLabel(
                    right, text=" SELESAI ", fg_color="#DCFCE7", text_color="#16A34A",
                    corner_radius=8, font=ctk.CTkFont(size=12, weight="bold")
                ).pack()

        ui.bind_mousewheel_to_scrollframe(self.rentals_scroll)

    def konfirmasi_kembali(self, rental_id, tool_name):
        if messagebox.askyesno(
            "Konfirmasi Pengembalian Alat",
            f"Apakah alat '{tool_name}' sudah dikembalikan oleh pelanggan?\n\nStatus akan diubah menjadi Selesai dan stok alat otomatis bertambah kembali."
        ):
            db.complete_rental_by_admin(rental_id)
            self.refresh_rentals_list()
            self.refresh_tools_table()
            messagebox.showinfo("Selesai", f"Pengembalian '{tool_name}' telah dikonfirmasi Selesai!")