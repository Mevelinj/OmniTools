import customtkinter as ctk
from tkinter import messagebox, filedialog
from datetime import datetime, timedelta
import webbrowser
import database as db
import assets_ui as ui

NAVY = "#0F294A"
ORANGE = "#F97316"
ORANGE_HOVER = "#EA580C"
BG_OUTER = "#E2E8F0"
BG_APP = "#F8FAFC"
CARD_BG = "#FFFFFF"
TEXT_DARK = "#1E293B"
TEXT_MUTED = "#64748B"

HARI_ID = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
BULAN_ID = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def format_tanggal_id(dt_obj):
    hari = HARI_ID[dt_obj.weekday()]
    bulan = BULAN_ID[dt_obj.month]
    return f"{hari}, {dt_obj.day} {bulan} {dt_obj.year}"


class PelangganDashboard(ctk.CTkFrame):
    def __init__(self, master, user_data, on_logout):
        super().__init__(master, fg_color=BG_OUTER)
        self.user = db.get_user_by_id(user_data["id"])
        self.on_logout = on_logout
        self.selected_category = "Semua"
        self.riwayat_filter = "Belum Digunakan"

        self.app_shell = ctk.CTkFrame(
            self, width=480, fg_color=BG_APP, corner_radius=24,
            border_width=2, border_color="#CBD5E1"
        )
        self.app_shell.pack(pady=8, fill="y", expand=True)
        self.app_shell.pack_propagate(False)

        self.build_header()

        self.content_area = ctk.CTkFrame(self.app_shell, fg_color=BG_APP)
        self.content_area.pack(fill="both", expand=True, padx=10, pady=2)

        self.build_bottom_nav()
        self.show_beranda()

    def build_header(self):
        header = ctk.CTkFrame(self.app_shell, fg_color=CARD_BG, height=64, corner_radius=20)
        header.pack(fill="x", side="top", padx=8, pady=(8, 2))
        header.pack_propagate(False)

        logo_img = ui.get_official_logo(size=(185, 48))
        if logo_img:
            ctk.CTkLabel(header, text="", image=logo_img).pack(side="left", padx=12, pady=6)
        else:
            ctk.CTkLabel(
                header, text="OMNITOOL", font=ctk.CTkFont(size=18, weight="bold"), text_color=NAVY
            ).pack(side="left", padx=14)

        right_box = ctk.CTkFrame(header, fg_color="transparent")
        right_box.pack(side="right", padx=10)

        self.cart_btn = ctk.CTkButton(
            right_box, text="🛒 0", width=54, height=32, corner_radius=10,
            fg_color="#FFF7ED", text_color=ORANGE_HOVER, hover_color="#FFEDD5",
            border_width=1, border_color="#FDBA74",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self.show_keranjang
        )
        self.cart_btn.pack(side="left", padx=4)

        ctk.CTkButton(
            right_box, text="🔔", width=34, height=32, corner_radius=10,
            fg_color="#F1F5F9", text_color=NAVY, hover_color="#E2E8F0",
            command=lambda: messagebox.showinfo("Notifikasi", "Sewa dihitung per 1 jam. Pantau jadwal & sisa waktu Anda di menu Riwayat.")
        ).pack(side="left")
        self.update_cart_badge()

    def update_cart_badge(self):
        items = db.get_cart_items(self.user["id"])
        self.cart_btn.configure(text=f"🛒 {len(items)}")

    def build_bottom_nav(self):
        nav = ctk.CTkFrame(self.app_shell, fg_color=CARD_BG, height=56, corner_radius=18, border_width=1, border_color="#E2E8F0")
        nav.pack(fill="x", side="bottom", padx=8, pady=(2, 8))
        nav.pack_propagate(False)

        self.nav_buttons = {}
        nav_items = [
            ("beranda", "🏠\nBeranda", self.show_beranda),
            ("riwayat", "📜\nRiwayat", self.show_riwayat),
            ("pesan", "💬\nPesan", self.show_pesan),
            ("akun", "👤\nAkun", self.show_akun),
        ]

        for key, label, cmd in nav_items:
            btn = ctk.CTkButton(
                nav, text=label, fg_color="transparent", text_color=TEXT_MUTED,
                hover_color="#FFF7ED", font=ctk.CTkFont(size=11, weight="bold"),
                height=44, width=90, corner_radius=12, command=cmd
            )
            btn.pack(side="left", expand=True, padx=3, pady=4)
            self.nav_buttons[key] = btn

    def highlight_nav(self, active_key):
        for key, btn in self.nav_buttons.items():
            if key == active_key:
                btn.configure(text_color=ORANGE, fg_color="#FFF7ED")
            else:
                btn.configure(text_color=TEXT_MUTED, fg_color="transparent")

    def clear_content(self):
        for w in self.content_area.winfo_children():
            w.destroy()

    # =========================================================================
    # 1. BERANDA
    # =========================================================================
    def show_beranda(self):
        self.highlight_nav("beranda")
        self.clear_content()

        scroll = ctk.CTkScrollableFrame(self.content_area, fg_color=BG_APP)
        scroll.pack(fill="both", expand=True)

        search_frame = ctk.CTkFrame(scroll, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color="#CBD5E1")
        search_frame.pack(fill="x", pady=(2, 8))

        self.search_entry = ctk.CTkEntry(
            search_frame, placeholder_text="🔍 Cari alat yang kamu butuhkan...",
            border_width=0, fg_color="transparent", height=36, font=ctk.CTkFont(size=12)
        )
        self.search_entry.pack(side="left", fill="x", expand=True, padx=10)
        self.search_entry.bind("<Return>", lambda e: self.render_tool_cards(grid_frame, scroll))

        ctk.CTkButton(
            search_frame, text="Cari", width=52, height=28, fg_color=NAVY,
            font=ctk.CTkFont(size=11, weight="bold"),
            command=lambda: self.render_tool_cards(grid_frame, scroll)
        ).pack(side="right", padx=6)

        cat_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        cat_frame.pack(fill="x", pady=4)

        categories = [
            ("Alat Rumah", "🏠\nAlat Rumah"),
            ("Alat Berat", "🚜\nAlat Berat"),
            ("Alat Lainnya", "🧰\nAlat Lainnya"),
            ("Semua", "•••\nLainnya")
        ]
        for cat_val, cat_label in categories:
            is_active = (self.selected_category == cat_val)
            ctk.CTkButton(
                cat_frame, text=cat_label,
                fg_color="#FFF7ED" if is_active else CARD_BG,
                text_color=ORANGE if is_active else NAVY,
                border_width=1, border_color=ORANGE if is_active else "#E2E8F0",
                hover_color="#FFEDD5", height=54, width=98, corner_radius=12,
                font=ctk.CTkFont(size=11, weight="bold"),
                command=lambda c=cat_val: self.set_category(c)
            ).pack(side="left", expand=True, padx=3)

        banner_wrap = ctk.CTkFrame(scroll, fg_color="transparent")
        banner_wrap.pack(fill="x", pady=8)

        banner_img = ui.create_banner_image(width=435, height=125)
        ctk.CTkLabel(banner_wrap, text="", image=banner_img).pack()

        overlay = ctk.CTkFrame(banner_wrap, fg_color=ORANGE, corner_radius=0)
        overlay.place(x=16, y=14)
        ctk.CTkLabel(
            overlay, text="Sewa Alat Jadi\nLebih Mudah!",
            font=ctk.CTkFont(size=16, weight="bold"), text_color="white", justify="left"
        ).pack(anchor="w")
        ctk.CTkLabel(
            overlay, text="Sewa Fleksibel Per 1 Jam • Hemat",
            font=ctk.CTkFont(size=10), text_color="#FFF7ED"
        ).pack(anchor="w", pady=(1, 4))
        ctk.CTkButton(
            overlay, text="Sewa Sekarang →", height=24, width=115, corner_radius=8,
            fg_color="white", text_color=ORANGE_HOVER, hover_color="#FFF7ED",
            font=ctk.CTkFont(size=10, weight="bold"),
            command=lambda: self.search_entry.focus()
        ).pack(anchor="w")

        sec_hdr = ctk.CTkFrame(scroll, fg_color="transparent")
        sec_hdr.pack(fill="x", pady=(4, 4))
        ctk.CTkLabel(
            sec_hdr, text="Rekomendasi Untukmu",
            font=ctk.CTkFont(size=14, weight="bold"), text_color=NAVY
        ).pack(side="left")
        ctk.CTkButton(
            sec_hdr, text="Lihat Semua >", fg_color="transparent", text_color=ORANGE,
            hover_color="#FFF7ED", width=85, height=22, font=ctk.CTkFont(size=11, weight="bold"),
            command=lambda: self.set_category("Semua")
        ).pack(side="right")

        grid_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        grid_frame.pack(fill="both", expand=True)
        self.render_tool_cards(grid_frame, scroll)

    def set_category(self, cat):
        self.selected_category = cat
        self.show_beranda()

    def render_tool_cards(self, parent, scroll_container):
        for w in parent.winfo_children():
            w.destroy()

        keyword = self.search_entry.get().strip() if hasattr(self, "search_entry") else ""
        tools = db.get_all_tools(self.selected_category, keyword)

        if not tools:
            ctk.CTkLabel(parent, text="Alat tidak ditemukan.", text_color=TEXT_MUTED).pack(pady=25)
            ui.bind_mousewheel_to_scrollframe(scroll_container)
            return

        for idx, tool in enumerate(tools):
            row = idx // 2
            col = idx % 2
            parent.grid_columnconfigure(col, weight=1)

            card = ctk.CTkFrame(parent, fg_color=CARD_BG, corner_radius=14, border_width=1, border_color="#E2E8F0")
            card.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")

            img_box = ctk.CTkFrame(card, fg_color="#F8FAFC", corner_radius=10)
            img_box.pack(fill="x", padx=8, pady=(8, 4))

            tool_img = ui.create_tool_image(tool["nama"], size=(115, 84))
            img_btn = ctk.CTkButton(
                img_box, text="", image=tool_img, fg_color="transparent", hover_color="#F1F5F9",
                command=lambda t=tool: self.show_detail_alat(t)
            )
            img_btn.pack(pady=4)

            badge = ctk.CTkLabel(
                img_box, text=" Sewa\n per jam ", fg_color="#FFE4E6", text_color="#BE123C",
                corner_radius=6, font=ctk.CTkFont(size=9, weight="bold")
            )
            badge.place(relx=0.96, rely=0.08, anchor="ne")

            ctk.CTkLabel(
                card, text=tool["nama"], font=ctk.CTkFont(size=12, weight="bold"),
                text_color=TEXT_DARK, anchor="w"
            ).pack(fill="x", padx=10)

            ctk.CTkLabel(
                card, text=f"★ {tool['rating']} ({tool['ulasan_count']})",
                font=ctk.CTkFont(size=10), text_color="#F59E0B", anchor="w"
            ).pack(fill="x", padx=10)

            bottom = ctk.CTkFrame(card, fg_color="transparent")
            bottom.pack(fill="x", padx=10, pady=(4, 10))

            ctk.CTkLabel(
                bottom, text=f"Rp {tool['harga_per_jam']:,}/jam".replace(",", "."),
                font=ctk.CTkFont(size=11, weight="bold"), text_color=NAVY
            ).pack(side="left")

            ctk.CTkButton(
                bottom, text="+", width=28, height=26, corner_radius=8,
                fg_color=ORANGE, hover_color=ORANGE_HOVER,
                font=ctk.CTkFont(size=14, weight="bold"),
                command=lambda t=tool: self.quick_add_cart(t)
            ).pack(side="right")

        ui.bind_mousewheel_to_scrollframe(scroll_container)

    def quick_add_cart(self, tool):
        if tool["stok"] <= 0:
            messagebox.showwarning("Stok Habis", f"Stok {tool['nama']} sedang habis.")
            return
        db.add_to_cart(self.user["id"], tool["id"], 1)
        self.update_cart_badge()
        messagebox.showinfo("Keranjang", f"{tool['nama']} (1 Jam) ditambahkan ke Keranjang Saya!")

    # =========================================================================
    # 2. DETAIL ALAT
    # =========================================================================
    def show_detail_alat(self, tool):
        self.clear_content()
        scroll = ctk.CTkScrollableFrame(self.content_area, fg_color=CARD_BG, corner_radius=16)
        scroll.pack(fill="both", expand=True)

        ctk.CTkButton(
            scroll, text="← Detail Alat", fg_color="transparent", text_color=NAVY,
            hover_color="#F1F5F9", anchor="w", font=ctk.CTkFont(size=15, weight="bold"),
            command=self.show_beranda
        ).pack(anchor="w", padx=10, pady=(6, 4))

        img_frame = ctk.CTkFrame(scroll, fg_color="#F8FAFC", corner_radius=14)
        img_frame.pack(fill="x", padx=14, pady=6)
        big_img = ui.create_tool_image(tool["nama"], size=(210, 155))
        ctk.CTkLabel(img_frame, text="", image=big_img).pack(pady=10)

        ctk.CTkLabel(scroll, text=tool["nama"], font=ctk.CTkFont(size=18, weight="bold"), text_color=NAVY).pack(anchor="w", padx=16, pady=(6, 2))
        ctk.CTkLabel(scroll, text=f"Rp {tool['harga_per_jam']:,} / jam".replace(",", "."), font=ctk.CTkFont(size=15, weight="bold"), text_color=ORANGE).pack(anchor="w", padx=16)

        stat_row = ctk.CTkFrame(scroll, fg_color="transparent")
        stat_row.pack(fill="x", padx=16, pady=4)
        ctk.CTkLabel(stat_row, text=f"★ {tool['rating']} ({tool['ulasan_count']})", font=ctk.CTkFont(size=12, weight="bold"), text_color="#F59E0B").pack(side="left")
        ctk.CTkLabel(stat_row, text=f" ● Tersedia ({tool['stok']})", font=ctk.CTkFont(size=12, weight="bold"), text_color="#16A34A").pack(side="left", padx=12)

        ctk.CTkLabel(scroll, text="Deskripsi & Tutorial", font=ctk.CTkFont(size=14, weight="bold"), text_color=NAVY).pack(anchor="w", padx=16, pady=(10, 4))
        ctk.CTkLabel(scroll, text=tool["deskripsi"], font=ctk.CTkFont(size=12), text_color=TEXT_DARK, wraplength=400, justify="left").pack(anchor="w", padx=16)

        ctk.CTkButton(
            scroll, text="▶ Lihat Video Tutorial", fg_color="#EFF6FF", text_color=NAVY,
            hover_color="#DBEAFE", border_width=1, border_color="#BFDBFE",
            font=ctk.CTkFont(size=12, weight="bold"), height=36,
            command=lambda: webbrowser.open(tool["tutorial_url"] or "https://youtube.com")
        ).pack(fill="x", padx=16, pady=14)

        ctk.CTkButton(
            scroll, text="Reservasi Sekarang (1 Jam) →", height=42, fg_color=ORANGE, hover_color=ORANGE_HOVER,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=lambda: self.show_pilih_jadwal(tool, durasi_jam=1, cart_id=None)
        ).pack(fill="x", padx=16, pady=(4, 16))

        ui.bind_mousewheel_to_scrollframe(scroll)

    # =========================================================================
    # 3. PILIH HARI & WAKTU (URUTAN KRONOLOGIS & DURASI PER 1 JAM)
    # =========================================================================
    def show_pilih_jadwal(self, tool, durasi_jam=1, cart_id=None):
        self.clear_content()
        box = ctk.CTkFrame(self.content_area, fg_color=CARD_BG, corner_radius=16)
        box.pack(fill="both", expand=True)

        ctk.CTkButton(
            box, text="← Pilih Hari & Waktu", fg_color="transparent", text_color=NAVY,
            anchor="w", font=ctk.CTkFont(size=15, weight="bold"),
            command=lambda: self.show_keranjang() if cart_id else self.show_detail_alat(tool)
        ).pack(anchor="w", padx=10, pady=(10, 4))

        ctk.CTkLabel(
            box, text=f"Alat: {tool['nama']}  •  Durasi Sewa: {durasi_jam} Jam",
            font=ctk.CTkFont(size=12, weight="bold"), text_color=ORANGE
        ).pack(anchor="w", padx=18, pady=(0, 8))

        now = datetime.now()
        days_list = []
        for offset in range(4):
            dt = now + timedelta(days=offset)
            full_str = format_tanggal_id(dt)
            card_label = f"{HARI_ID[dt.weekday()]},\n{dt.day}\n{dt.day} {BULAN_ID[dt.month]}"
            days_list.append((dt.date(), full_str, card_label))

        ctk.CTkLabel(box, text="Pilih Hari", font=ctk.CTkFont(size=13, weight="bold"), text_color=NAVY).pack(anchor="w", padx=18, pady=(4, 6))

        selected_date_obj = {"date": days_list[0][0], "label": days_list[0][1]}
        day_cards = {}
        hari_row = ctk.CTkFrame(box, fg_color="transparent")
        hari_row.pack(fill="x", padx=14, pady=4)

        ctk.CTkLabel(box, text=f"Pilih Jam (Urutan Kronologis • {durasi_jam} Jam)", font=ctk.CTkFont(size=13, weight="bold"), text_color=NAVY).pack(anchor="w", padx=18, pady=(14, 6))

        slots_container = ctk.CTkFrame(box, fg_color="transparent")
        slots_container.pack(fill="x", padx=20)

        ordered_hours = [8, 10, 13, 15, 17]
        selected_slot = {"start_h": 10}

        def render_slots_for_date(chosen_date):
            for w in slots_container.winfo_children():
                w.destroy()

            cur_now = datetime.now()
            is_today = (chosen_date == cur_now.date())
            slot_btns = {}
            first_available_h = None

            for h in ordered_hours:
                end_h = (h + durasi_jam) % 24
                is_past = is_today and (h <= cur_now.hour)
                if not is_past and first_available_h is None:
                    first_available_h = h

                status_tag = "  (Sudah Lewat)" if is_past else ""
                label_txt = f"🕒  {h:02d}.00 - {end_h:02d}.00 ({durasi_jam} Jam){status_tag}"

                def make_select(hour_val):
                    def _sel():
                        selected_slot["start_h"] = hour_val
                        for hv, b in slot_btns.items():
                            if hv == hour_val:
                                b.configure(fg_color="#FFF7ED", text_color=ORANGE_HOVER, border_color=ORANGE)
                            else:
                                b.configure(fg_color="#F8FAFC", text_color=TEXT_DARK, border_color="#CBD5E1")
                    return _sel

                btn = ctk.CTkButton(
                    slots_container, text=label_txt, height=36, corner_radius=10,
                    border_width=1, anchor="w",
                    state="disabled" if is_past else "normal",
                    fg_color="#F1F5F9" if is_past else "#F8FAFC",
                    text_color="#94A3B8" if is_past else TEXT_DARK,
                    border_color="#E2E8F0",
                    font=ctk.CTkFont(size=12, weight="bold"),
                    command=make_select(h)
                )
                btn.pack(fill="x", pady=3)
                if not is_past:
                    slot_btns[h] = btn

            if first_available_h is not None:
                selected_slot["start_h"] = first_available_h
                slot_btns[first_available_h].configure(fg_color="#FFF7ED", text_color=ORANGE_HOVER, border_color=ORANGE)

        def select_day(date_obj, full_str):
            selected_date_obj["date"] = date_obj
            selected_date_obj["label"] = full_str
            for k, btn in day_cards.items():
                if k == full_str:
                    btn.configure(fg_color=NAVY, text_color="white", border_color=NAVY)
                else:
                    btn.configure(fg_color="#F8FAFC", text_color=NAVY, border_color="#CBD5E1")
            render_slots_for_date(date_obj)

        for d_obj, full_str, c_lbl in days_list:
            btn = ctk.CTkButton(
                hari_row, text=c_lbl, width=92, height=66, corner_radius=12,
                border_width=1, font=ctk.CTkFont(size=12, weight="bold"),
                command=lambda do=d_obj, fs=full_str: select_day(do, fs)
            )
            btn.pack(side="left", expand=True, padx=4)
            day_cards[full_str] = btn

        select_day(days_list[0][0], days_list[0][1])

        def lanjut_konfirmasi():
            chosen_date = selected_date_obj["date"]
            sh = selected_slot["start_h"]
            start_dt = datetime(chosen_date.year, chosen_date.month, chosen_date.day, sh, 0, 0)
            end_dt = start_dt + timedelta(hours=durasi_jam)
            self.show_konfirmasi_sewa(
                tool=tool,
                tanggal_sewa=selected_date_obj["label"],
                slot_jam=f"{start_dt.strftime('%H.%M')} - {end_dt.strftime('%H.%M')}",
                durasi_jam=durasi_jam,
                waktu_selesai_str=end_dt.strftime("%Y-%m-%d %H:%M:%S"),
                cart_id=cart_id
            )

        ctk.CTkButton(
            box, text="Konfirmasi Jadwal →", height=44, fg_color=ORANGE, hover_color=ORANGE_HOVER,
            font=ctk.CTkFont(size=14, weight="bold"), command=lanjut_konfirmasi
        ).pack(fill="x", side="bottom", padx=18, pady=16)

    # =========================================================================
    # 4. KONFIRMASI SEWA
    # =========================================================================
    def show_konfirmasi_sewa(self, tool, tanggal_sewa, slot_jam, durasi_jam=1, waktu_selesai_str=None, cart_id=None):
        self.clear_content()
        scroll = ctk.CTkScrollableFrame(self.content_area, fg_color=CARD_BG, corner_radius=16)
        scroll.pack(fill="both", expand=True)

        ctk.CTkButton(
            scroll, text="← Konfirmasi Sewa", fg_color="transparent", text_color=NAVY,
            anchor="w", font=ctk.CTkFont(size=15, weight="bold"),
            command=lambda: self.show_pilih_jadwal(tool, durasi_jam, cart_id)
        ).pack(anchor="w", padx=10, pady=(8, 6))

        ctk.CTkLabel(scroll, text="Opsi Jasa", font=ctk.CTkFont(size=13, weight="bold"), text_color=NAVY).pack(anchor="w", padx=16)
        jasa_var = ctk.IntVar(value=0)
        asuransi_var = ctk.BooleanVar(value=True)
        total_lbl = ctk.CTkLabel(scroll, text="", font=ctk.CTkFont(size=16, weight="bold"), text_color=ORANGE)

        def hitung():
            tot = tool["harga_per_jam"] * durasi_jam
            if jasa_var.get() == 1:
                tot += 50000 * durasi_jam
            if asuransi_var.get():
                tot += 5000
            total_lbl.configure(text=f"Total Bayar: Rp {tot:,}".replace(",", "."))
            return tot

        ctk.CTkRadioButton(scroll, text="Dengan Jasa Operator (+ Rp 50.000/jam)", variable=jasa_var, value=1, command=hitung, fg_color=ORANGE).pack(anchor="w", padx=22, pady=4)
        ctk.CTkRadioButton(scroll, text="Tanpa Jasa (Hanya Alat)", variable=jasa_var, value=0, command=hitung, fg_color=ORANGE).pack(anchor="w", padx=22, pady=4)

        ctk.CTkLabel(scroll, text="Proteksi & Asuransi", font=ctk.CTkFont(size=13, weight="bold"), text_color=NAVY).pack(anchor="w", padx=16, pady=(10, 2))
        ctk.CTkCheckBox(scroll, text="Asuransi Kerusakan (+ Rp 5.000)", variable=asuransi_var, command=hitung, fg_color=ORANGE).pack(anchor="w", padx=22, pady=4)

        ctk.CTkLabel(scroll, text="Waktu & Tanggal Sewa", font=ctk.CTkFont(size=13, weight="bold"), text_color=NAVY).pack(anchor="w", padx=16, pady=(10, 2))
        ctk.CTkLabel(
            scroll, text=f"📅 {tanggal_sewa}   |   🕒 {slot_jam} ({durasi_jam} Jam)",
            font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_DARK
        ).pack(anchor="w", padx=22)

        ctk.CTkLabel(
            scroll,
            text=f"ℹ️ Jika melewati jam {slot_jam.split(' - ')[-1]}, keterlambatan dihitung Rp {tool['harga_per_jam']:,}/jam hingga dikonfirmasi selesai oleh Admin.".replace(",", "."),
            font=ctk.CTkFont(size=11), text_color="#B45309", wraplength=400, justify="left"
        ).pack(anchor="w", padx=22, pady=(4, 0))

        ctk.CTkLabel(scroll, text="Metode Pembayaran", font=ctk.CTkFont(size=13, weight="bold"), text_color=NAVY).pack(anchor="w", padx=16, pady=(10, 2))
        pay_var = ctk.StringVar(value="QRIS (Dana, GoPay, OVO, ShopeePay)")
        for m in ["E-Wallet", "QRIS (Dana, GoPay, OVO, ShopeePay)", "Virtual Account (VA)"]:
            ctk.CTkRadioButton(scroll, text=m, variable=pay_var, value=m, fg_color=ORANGE).pack(anchor="w", padx=22, pady=4)

        total_lbl.pack(anchor="w", padx=16, pady=12)
        hitung()

        def proses_bayar():
            self.user = db.get_user_by_id(self.user["id"])
            if self.user["KTP_status"] != "Terverifikasi":
                messagebox.showwarning(
                    "Verifikasi e-KTP Diperlukan",
                    "Silakan verifikasi e-KTP di menu Akun terlebih dahulu.\nBarang di Keranjang Anda tetap tersimpan aman!"
                )
                self.show_akun()
                return

            tot = hitung()
            if pay_var.get() == "E-Wallet":
                if self.user["saldo"] < tot:
                    messagebox.showerror(
                        "Saldo Tidak Cukup",
                        "Saldo Wallet Anda kurang. Silakan Top Up atau pilih QRIS/VA."
                    )
                    return
                db.update_saldo(self.user["id"], -tot)

            db.create_rental(
                user_id=self.user["id"],
                tool_id=tool["id"],
                tool_nama=tool["nama"],
                tanggal_sewa=tanggal_sewa,
                slot_jam=slot_jam,
                durasi_jam=durasi_jam,
                waktu_selesai_str=waktu_selesai_str,
                pakai_operator=jasa_var.get(),
                pakai_asuransi=1 if asuransi_var.get() else 0,
                metode_bayar=pay_var.get(),
                total_bayar=tot,
                cart_id=cart_id
            )
            self.update_cart_badge()
            messagebox.showinfo("Pembayaran Berhasil", f"Sewa {tool['nama']} ({durasi_jam} Jam) berhasil dipesan!\nCek jadwal Anda di tab Belum Digunakan pada menu Riwayat.")
            self.riwayat_filter = "Belum Digunakan"
            self.show_riwayat()

        ctk.CTkButton(
            scroll, text="Bayar Sekarang →", height=42, fg_color=ORANGE, hover_color=ORANGE_HOVER,
            font=ctk.CTkFont(size=14, weight="bold"), command=proses_bayar
        ).pack(fill="x", padx=16, pady=(4, 16))

        ui.bind_mousewheel_to_scrollframe(scroll)

    # =========================================================================
    # 5. KERANJANG SAYA
    # =========================================================================
    def show_keranjang(self):
        self.clear_content()
        box = ctk.CTkFrame(self.content_area, fg_color=CARD_BG, corner_radius=16)
        box.pack(fill="both", expand=True)

        hdr = ctk.CTkFrame(box, fg_color="transparent")
        hdr.pack(fill="x", padx=16, pady=(12, 6))
        ctk.CTkLabel(hdr, text="Keranjang Saya", font=ctk.CTkFont(size=16, weight="bold"), text_color=NAVY).pack(side="left")
        ctk.CTkButton(hdr, text="Hapus Semua", width=90, height=26, fg_color="transparent", text_color="#DC2626", command=self.clear_cart_ui).pack(side="right")

        items = db.get_cart_items(self.user["id"])
        scroll = ctk.CTkScrollableFrame(box, fg_color=BG_APP)
        scroll.pack(fill="both", expand=True, padx=12, pady=4)

        estimasi = 0
        if not items:
            ctk.CTkLabel(scroll, text="Keranjang Anda masih kosong.", text_color=TEXT_MUTED).pack(pady=40)
        else:
            for it in items:
                estimasi += it["harga_per_jam"] * it["durasi_jam"]
                row = ctk.CTkFrame(scroll, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color="#E2E8F0")
                row.pack(fill="x", pady=4, padx=4)

                t_img = ui.create_tool_image(it["nama"], size=(58, 48))
                ctk.CTkLabel(row, text="", image=t_img).pack(side="left", padx=8, pady=6)

                mid = ctk.CTkFrame(row, fg_color="transparent")
                mid.pack(side="left", fill="x", expand=True)
                ctk.CTkLabel(mid, text=it["nama"], font=ctk.CTkFont(size=12, weight="bold"), text_color=NAVY).pack(anchor="w")
                ctk.CTkLabel(mid, text=f"Rp {it['harga_per_jam']:,} / jam".replace(",", "."), font=ctk.CTkFont(size=11), text_color=ORANGE).pack(anchor="w")

                qbox = ctk.CTkFrame(row, fg_color="transparent")
                qbox.pack(side="right", padx=8)
                ctk.CTkButton(qbox, text="-", width=24, height=24, fg_color="#E2E8F0", text_color=NAVY, command=lambda c=it["cart_id"]: self.upd_qty(c, -1)).pack(side="left")
                ctk.CTkLabel(qbox, text=f" {it['durasi_jam']} jam ", font=ctk.CTkFont(size=11, weight="bold")).pack(side="left")
                ctk.CTkButton(qbox, text="+", width=24, height=24, fg_color=ORANGE, command=lambda c=it["cart_id"]: self.upd_qty(c, 1)).pack(side="left")

        ui.bind_mousewheel_to_scrollframe(scroll)

        footer = ctk.CTkFrame(box, fg_color="transparent")
        footer.pack(fill="x", padx=16, pady=12)
        ctk.CTkLabel(footer, text=f"Estimasi Rp {estimasi:,}".replace(",", "."), font=ctk.CTkFont(size=14, weight="bold"), text_color=NAVY).pack(side="left")
        ctk.CTkButton(
            footer, text="Lanjut Sewa", width=130, height=38, fg_color=ORANGE, hover_color=ORANGE_HOVER,
            font=ctk.CTkFont(size=13, weight="bold"),
            command=lambda: self.checkout_cart(items)
        ).pack(side="right")

    def upd_qty(self, cid, d):
        db.update_cart_qty(cid, d)
        self.update_cart_badge()
        self.show_keranjang()

    def clear_cart_ui(self):
        db.clear_cart(self.user["id"])
        self.update_cart_badge()
        self.show_keranjang()

    def checkout_cart(self, items):
        if not items:
            messagebox.showwarning("Kosong", "Keranjang masih kosong.")
            return
        first = items[0]
        self.show_pilih_jadwal(first, durasi_jam=first["durasi_jam"], cart_id=first["cart_id"])

    # =========================================================================
    # 6. RIWAYAT (BELUM DIGUNAKAN, SEDANG DIPAKAI, SELESAI)
    # =========================================================================
    def show_riwayat(self):
        self.highlight_nav("riwayat")
        self.clear_content()
        box = ctk.CTkFrame(self.content_area, fg_color=CARD_BG, corner_radius=16)
        box.pack(fill="both", expand=True)

        hdr = ctk.CTkFrame(box, fg_color="transparent")
        hdr.pack(fill="x", padx=16, pady=(12, 6))
        ctk.CTkLabel(hdr, text="Riwayat", font=ctk.CTkFont(size=16, weight="bold"), text_color=NAVY).pack(side="left")
        ctk.CTkButton(
            hdr, text="🔄 Refresh Waktu", width=105, height=26, fg_color="#EFF6FF",
            text_color=NAVY, font=ctk.CTkFont(size=11, weight="bold"),
            command=self.show_riwayat
        ).pack(side="right")

        tabs = ctk.CTkFrame(box, fg_color="transparent")
        tabs.pack(fill="x", padx=16, pady=(0, 6))
        for st in ["Belum Digunakan", "Sedang Dipakai", "Selesai"]:
            act = (self.riwayat_filter == st)
            ctk.CTkButton(
                tabs, text=st, width=128, height=30, corner_radius=8,
                fg_color=NAVY if act else "#F1F5F9",
                text_color="white" if act else TEXT_MUTED,
                font=ctk.CTkFont(size=11, weight="bold"),
                command=lambda s=st: self.set_riwayat(s)
            ).pack(side="left", padx=(0, 6))

        scroll = ctk.CTkScrollableFrame(box, fg_color=BG_APP)
        scroll.pack(fill="both", expand=True, padx=12, pady=6)

        rentals = db.get_user_rentals(self.user["id"], self.riwayat_filter)
        if not rentals:
            ctk.CTkLabel(scroll, text=f"Belum ada riwayat '{self.riwayat_filter}'.", text_color=TEXT_MUTED).pack(pady=35)

        for r in rentals:
            card = ctk.CTkFrame(scroll, fg_color=CARD_BG, corner_radius=12, border_width=1, border_color="#E2E8F0")
            card.pack(fill="x", pady=5, padx=4)

            t_img = ui.create_tool_image(r["tool_nama"], size=(64, 54))
            ctk.CTkLabel(card, text="", image=t_img).pack(side="left", padx=10, pady=8)

            mid = ctk.CTkFrame(card, fg_color="transparent")
            mid.pack(side="left", fill="x", expand=True, pady=8)

            ctk.CTkLabel(mid, text=r["tool_nama"], font=ctk.CTkFont(size=13, weight="bold"), text_color=NAVY).pack(anchor="w")

            jam_info = r["slot_jam"] if r["slot_jam"] else "-"
            ctk.CTkLabel(mid, text=f"📅 {r['tanggal_sewa']}", font=ctk.CTkFont(size=11), text_color=TEXT_MUTED).pack(anchor="w")
            ctk.CTkLabel(mid, text=f"🕒 Jam: {jam_info} ({r['durasi_jam']} Jam)", font=ctk.CTkFont(size=11, weight="bold"), text_color=TEXT_DARK).pack(anchor="w")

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
                        mid,
                        text=f"🗓️ {timer['label']}",
                        font=ctk.CTkFont(size=11, weight="bold"), text_color="#2563EB"
                    ).pack(anchor="w", pady=(2, 2))
                    ctk.CTkLabel(
                        mid, text=" Belum Digunakan (Terjadwal) ",
                        fg_color="#EFF6FF", text_color="#1D4ED8", corner_radius=6,
                        font=ctk.CTkFont(size=9, weight="bold")
                    ).pack(anchor="w", pady=(2, 0))
                else:
                    if timer["is_late"]:
                        ctk.CTkLabel(
                            mid,
                            text=f"⚠️ TERLAMBAT: {timer['label']} (Denda: Rp {timer['denda']:,})".replace(",", "."),
                            font=ctk.CTkFont(size=11, weight="bold"), text_color="#DC2626"
                        ).pack(anchor="w", pady=(2, 2))
                    else:
                        ctk.CTkLabel(
                            mid,
                            text=f"⏳ Sisa Waktu: {timer['label']}",
                            font=ctk.CTkFont(size=11, weight="bold"), text_color="#0284C7"
                        ).pack(anchor="w", pady=(2, 2))

                    ctk.CTkLabel(
                        mid, text=" Sedang Dipakai (Menunggu Admin Tandai Selesai) ",
                        fg_color="#FFF7ED", text_color=ORANGE_HOVER, corner_radius=6,
                        font=ctk.CTkFont(size=9, weight="bold")
                    ).pack(anchor="w", pady=(2, 0))

                ctk.CTkButton(
                    card, text="+1 Jam", width=56, height=30, fg_color=ORANGE,
                    font=ctk.CTkFont(size=11, weight="bold"),
                    command=lambda rid=r["id"]: self.extend_sewa(rid)
                ).pack(side="right", padx=10)
            else:
                denda_akhir = r.get("denda_telat") or 0
                if denda_akhir > 0:
                    ctk.CTkLabel(
                        mid, text=f"Denda Keterlambatan: Rp {denda_akhir:,}".replace(",", "."),
                        font=ctk.CTkFont(size=10, weight="bold"), text_color="#DC2626"
                    ).pack(anchor="w")
                ctk.CTkLabel(
                    mid, text=" Selesai (Dikonfirmasi Admin) ",
                    fg_color="#DCFCE7", text_color="#16A34A", corner_radius=6,
                    font=ctk.CTkFont(size=10, weight="bold")
                ).pack(anchor="w", pady=(2, 0))

        ui.bind_mousewheel_to_scrollframe(scroll)

    def set_riwayat(self, st):
        self.riwayat_filter = st
        self.show_riwayat()

    def extend_sewa(self, rid):
        if messagebox.askyesno("Perpanjang Sewa", "Perpanjang durasi sewa selama +1 Jam?"):
            db.extend_rental(rid, 1)
            messagebox.showinfo("Berhasil", "Durasi sewa diperpanjang +1 Jam!")
            self.show_riwayat()

    # =========================================================================
    # 7. PESAN & AI ASSISTANT
    # =========================================================================
    def show_pesan(self):
        self.highlight_nav("pesan")
        self.clear_content()
        box = ctk.CTkFrame(self.content_area, fg_color=CARD_BG, corner_radius=16)
        box.pack(fill="both", expand=True)

        ctk.CTkLabel(box, text="💬 Pesan & Asisten AI OmniTool", font=ctk.CTkFont(size=15, weight="bold"), text_color=NAVY).pack(anchor="w", padx=16, pady=(12, 4))
        chat = ctk.CTkTextbox(box, fg_color=BG_APP, font=ctk.CTkFont(size=12))
        chat.pack(fill="both", expand=True, padx=14, pady=6)
        chat.insert("end", "🤖 OmniTool AI: Halo! Ceritakan pekerjaan Anda, saya bantu pilihkan alat yang pas.\n\n")

        row = ctk.CTkFrame(box, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=(0, 12))
        inp = ctk.CTkEntry(row, placeholder_text="Ketik kebutuhan Anda...")
        inp.pack(side="left", fill="x", expand=True, padx=(0, 8))

        def reply():
            q = inp.get().strip()
            if not q:
                return
            chat.insert("end", f"Anda: {q}\n")
            ans = "Gunakan Bor Listrik 13mm (Rp 15.000/jam) untuk pengeboran dinding." if "bor" in q.lower() or "tembok" in q.lower() else "Cek kategori Alat Rumah atau Alat Berat di Beranda ya!"
            chat.insert("end", f"🤖 OmniTool AI: {ans}\n\n")
            inp.delete(0, "end")

        ctk.CTkButton(row, text="Kirim", width=70, fg_color=ORANGE, command=reply).pack(side="right")

    # =========================================================================
    # 8. AKUN
    # =========================================================================
    def show_akun(self):
        self.highlight_nav("akun")
        self.clear_content()
        self.user = db.get_user_by_id(self.user["id"])

        scroll = ctk.CTkScrollableFrame(self.content_area, fg_color=BG_APP)
        scroll.pack(fill="both", expand=True)

        prof = ctk.CTkFrame(scroll, fg_color=CARD_BG, corner_radius=14, border_width=1, border_color="#E2E8F0")
        prof.pack(fill="x", pady=4)
        ctk.CTkLabel(prof, text=f"👤 {self.user['nama']}", font=ctk.CTkFont(size=16, weight="bold"), text_color=NAVY).pack(anchor="w", padx=16, pady=(10, 0))
        ctk.CTkLabel(prof, text=f"{self.user['no_hp']}  •  🏅 {self.user['member_tier']}", font=ctk.CTkFont(size=11), text_color=TEXT_MUTED).pack(anchor="w", padx=16, pady=(0, 10))

        wal = ctk.CTkFrame(scroll, fg_color=CARD_BG, corner_radius=14, border_width=1, border_color="#E2E8F0")
        wal.pack(fill="x", pady=4)
        wl = ctk.CTkFrame(wal, fg_color="transparent")
        wl.pack(side="left", padx=16, pady=10)
        ctk.CTkLabel(wl, text="Saldo Wallet", font=ctk.CTkFont(size=11), text_color=TEXT_MUTED).pack(anchor="w")
        ctk.CTkLabel(wl, text=f"Rp {self.user['saldo']:,}".replace(",", "."), font=ctk.CTkFont(size=16, weight="bold"), text_color=NAVY).pack(anchor="w")
        ctk.CTkButton(wal, text="Top Up +", width=90, height=32, fg_color=ORANGE, font=ctk.CTkFont(size=12, weight="bold"), command=self.topup).pack(side="right", padx=16)

        menu = ctk.CTkFrame(scroll, fg_color=CARD_BG, corner_radius=14, border_width=1, border_color="#E2E8F0")
        menu.pack(fill="x", pady=4)

        items = [
            ("📦 Pesanan Saya", self.show_riwayat),
            ("📜 Riwayat Sewa", self.show_riwayat),
            (f"🪪 Keamanan Akun / e-KTP ({self.user['KTP_status']})", self.KTP_upload),
            ("🎧 Bantuan & Pusat Dukungan", self.show_pesan),
            ("⚙️ Pengaturan & Tentang OmniTool", lambda: messagebox.showinfo("Tentang OmniTool", "OMNITOOL - Rentals & Home Services v1.0")),
            ("🚪 Keluar Akun", self.on_logout)
        ]
        for lbl, cmd in items:
            col = "#DC2626" if "Keluar" in lbl else TEXT_DARK
            ctk.CTkButton(
                menu, text=f"{lbl}   >", anchor="w", fg_color="transparent",
                text_color=col, hover_color="#F1F5F9", height=36,
                font=ctk.CTkFont(size=12, weight="bold"), command=cmd
            ).pack(fill="x", padx=8, pady=1)

        ui.bind_mousewheel_to_scrollframe(scroll)

    def topup(self):
        d = ctk.CTkInputDialog(text="Nominal Top Up (Rp):", title="Top Up Saldo")
        v = d.get_input()
        if v and v.isdigit():
            db.update_saldo(self.user["id"], int(v))
            self.show_akun()

    def KTP_upload(self):
        if filedialog.askopenfilename(title="Pilih Foto e-KTP"):
            db.update_KTP(self.user["id"], "Terverifikasi")
            cart_items = db.get_cart_items(self.user["id"])
            if cart_items:
                if messagebox.askyesno(
                    "e-KTP Berhasil!",
                    "Akun Anda sudah terverifikasi! Barang di Keranjang Anda masih tersimpan.\n\nLanjutkan pembayaran di Keranjang sekarang?"
                ):
                    self.show_keranjang()
                    return
            else:
                messagebox.showinfo("Sukses", "e-KTP berhasil diverifikasi!")
            self.show_akun()