"""OmniTool - Rentals & Home Services. Aplikasi native dengan tampilan HP (bukan web app)."""
import os
import tkinter as tk
from datetime import datetime

import customtkinter as ctk
from PIL import Image

import catalog as C
import db
import photos as P
from dialogs import (AuthDialog, BranchDialog, CheckoutDialog, DetailDialog, ExtendDialog, InvoiceDialog,
                     InvoiceListDialog, JasaDialog, KtpDialog, PhotoDialog, PickupDialog, AIAssistantDialog, AIKeyDialog,
                     ReturnDialog, clear)
from icons import icon
from widgets import *

ctk.set_appearance_mode("light")
PAGE = 12          # jumlah alat per "muat lebih banyak"
PX = 12            # margin horizontal halaman
SHORT_T = {"Semua": "Semua", "Apartemen": "Apartemen", "Keluarga Muda": "Keluarga", "Mahasiswa": "Mahasiswa"}


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        db.init()
        self.title("OmniTool")
        sh = self.winfo_screenheight()
        h = max(620, min(840, sh - 90))
        self.geometry(f"{PHONE_W}x{h}+{max(0, (self.winfo_screenwidth() - PHONE_W) // 2)}+{max(0, (sh - h) // 2 - 20)}")
        self.resizable(False, True)
        self.minsize(PHONE_W, 600)
        self.maxsize(PHONE_W, 1400)
        self.configure(fg_color=CREAM)
        try:
            self.iconbitmap(P.res("assets/icon.ico"))
        except Exception:
            pass
        self.user, self.cab, self.cat, self.tg, self.q = None, 0, "Semua", "Semua", ""
        self.sel, self.rt, self.view, self.page, self.foot = set(), "w", "home", None, None
        self.state_labels, self._deb, self.shown = [], None, PAGE
        self._build_top()
        self._build_nav()
        self.body = ctk.CTkFrame(self, fg_color=CREAM, corner_radius=0)
        self.body.pack(fill="both", expand=True)
        self.toast_lbl = ctk.CTkLabel(self, text="", fg_color=NAVY, text_color="white", corner_radius=14,
                                      font=font(12, True), wraplength=330)
        enable_screen_scroll(self)
        self.show("home")
        self.after(30000, self._tick)

    # ------------------------------------------------------------ kerangka
    def _build_top(self):
        top = ctk.CTkFrame(self, fg_color="white", height=58, corner_radius=0)
        top.pack(fill="x")
        top.pack_propagate(False)
        logo = Image.open(P.res("assets/logo.png"))
        self.logo = ctk.CTkImage(logo, size=(118, int(118 * logo.height / logo.width)))
        ctk.CTkLabel(top, image=self.logo, text="").pack(side="left", padx=(12, 6))
        self.cart_btn = ctk.CTkButton(top, text="", image=icon("cart", NAVY, 22), compound="left", width=56, height=38,
                                      corner_radius=19, fg_color=YL, hover_color=YL_D, text_color=BROWN,
                                      font=font(13, True), command=lambda: self.show("cart"))
        self.cart_btn.pack(side="right", padx=(4, 12))
        self.cab_btn = ctk.CTkButton(top, text="", image=icon("pin", BROWN, 16), compound="left", height=38,
                                     corner_radius=19, fg_color="white", hover_color=YL, text_color=NAVY,
                                     border_width=1, border_color=LINE, font=font(12, True),
                                     command=lambda: BranchDialog(self, self._set_cab, self.cab))
        self.cab_btn.pack(side="right", fill="x", expand=True, padx=4)
        ctk.CTkFrame(self, height=1, fg_color=LINE, corner_radius=0).pack(fill="x")

    def _build_nav(self):
        nav = ctk.CTkFrame(self, fg_color="white", height=62, corner_radius=0)
        nav.pack(side="bottom", fill="x")
        nav.pack_propagate(False)
        ctk.CTkFrame(self, height=1, fg_color=LINE, corner_radius=0).pack(side="bottom", fill="x")
        self.nav = {}
        for key, ic, txt in (("home", "home", "Beranda"), ("jasa", "tools", "Tenaga Ahli"),
                             ("riwayat", "clock", "Riwayat"), ("akun", "user", "Akun")):
            b = ctk.CTkButton(nav, text=txt, image=icon(ic, MUT, 24), compound="top", fg_color="transparent",
                              hover_color=YL, text_color=MUT, font=font(11, True), height=54, width=10, corner_radius=12,
                              command=lambda k=key: self.show(k))
            b.pack(side="left", expand=True, fill="both", padx=2, pady=4)
            self.nav[key] = (b, ic)

    def refresh_topbar(self):
        n = len(db.cart_list())
        self.cart_btn.configure(text=str(n) if n else "")
        short = C.BR[self.cab]
        self.cab_btn.configure(text=" " + (short if len(short) <= 20 else short[:19] + "…") + "  ▾")

    def set_user(self, u):
        self.user = u
        self.refresh_topbar()
        if self.view in ("riwayat", "akun"):
            self.show(self.view)

    def _set_cab(self, i):
        self.cab = i
        self.refresh_topbar()
        if self.view == "home":
            self.lbl_addr.configure(text=C.BA[i] + "  (alamat demo)")
            self._fill_grid()

    def toast(self, msg):
        self.toast_lbl.configure(text="  " + msg + "  ")
        self.toast_lbl.place(relx=0.5, rely=0.90, anchor="s")
        self.toast_lbl.lift()
        self.after(2200, self.toast_lbl.place_forget)

    def show(self, view, **kw):
        self.view = view
        self.state_labels = []
        for w in self.body.winfo_children():
            w.destroy()
        self.foot = ctk.CTkFrame(self.body, fg_color="white", corner_radius=0, border_width=1, border_color=LINE)
        self.page = SmoothScrollableFrame(self.body, fg_color=CREAM, corner_radius=0)
        self.page.pack(fill="both", expand=True)
        getattr(self, "v_" + view)(**kw)
        for k, (b, ic) in self.nav.items():
            on = k == view or (view == "cart" and False)
            b.configure(text_color=YEL if on else MUT, image=icon(ic, YEL if on else MUT, 24),
                        fg_color=YL if on else "transparent")
        self.refresh_topbar()

    def refresh(self):
        """Muat ulang halaman aktif tanpa lompat ke atas."""
        try:
            y = self.page._parent_canvas.yview()[0]
        except Exception:
            y = 0
        self.show(self.view)
        self.after(40, lambda: self.page._parent_canvas.yview_moveto(y))

    def need_auth(self, nxt):
        if not self.user:
            AuthDialog(self, nxt)
        elif not self.user.get("ktp_path"):
            KtpDialog(self, nxt)
        else:
            nxt()

    def need_login(self, nxt):
        if self.user:
            nxt()
        else:
            AuthDialog(self, nxt)

    def _tick(self):
        for lab, r in list(self.state_labels):
            try:
                st = db.rental_state(r)
                lab.configure(text=st["label"] + (f"  •  denda {rp(st['denda'])}" if st["late"] else ""),
                              text_color=RED if st["late"] else BROWN)
            except Exception:
                pass
        self.after(30000, self._tick)

    # ------------------------------------------------------------ beranda
    def v_home(self):
        p = self.page
        sb = ctk.CTkFrame(p, fg_color="white", corner_radius=14, border_width=1, border_color=LINE)
        sb.pack(fill="x", padx=PX, pady=(10, 6))
        ctk.CTkLabel(sb, text="", image=icon("search", MUT, 20)).pack(side="left", padx=(12, 0))
        self.q_entry = ctk.CTkEntry(sb, placeholder_text="Cari alat yang kamu butuhkan...", border_width=0,
                                    fg_color="transparent", height=42, text_color=NAVY, font=font(13))
        self.q_entry.pack(side="left", fill="x", expand=True, padx=6)
        if self.q:
            self.q_entry.insert(0, self.q)
        self.q_entry.bind("<KeyRelease>", lambda e: self._debounce())

        # tiga fitur utama: invoice, ambil alat, kembalikan alat (ubin kecil)
        n_w = n_p = 0
        if self.user:
            n_w = len(db.rentals(self.user["id"], "w"))
            n_p = len(db.rentals(self.user["id"], "p"))
        row = ctk.CTkFrame(p, fg_color="transparent")
        row.pack(fill="x", padx=PX - 3, pady=(2, 4))
        row.grid_columnconfigure((0, 1, 2), weight=1, uniform="q")
        for i, (ic, txt, n, tone, cmd) in enumerate((
                ("receipt", "Invoice", 0, ("#E0F2FE", "#0369A1"), lambda: self.need_login(lambda: InvoiceListDialog(self))),
                ("box", "Ambil Alat", n_w, (YL, BROWN), lambda: self.need_login(lambda: self._go_riwayat("w"))),
                ("return", "Kembalikan", n_p, ("#DCFCE7", "#15803D"), lambda: self.need_login(lambda: self._go_riwayat("p"))))):
            self._tile(row, i, ic, txt, n, tone, cmd)

        ban = ctk.CTkFrame(p, fg_color=YEL, corner_radius=16)
        ban.pack(fill="x", padx=PX, pady=6)
        label(ban, "Sewa Alat Jadi Lebih Mudah!", 17, True, "white").pack(anchor="w", padx=16, pady=(12, 0))
        label(ban, f"Per jam, hari, atau bulan  •  {len(C.TOOLS)} alat  •  {len(C.BR)} cabang", 12, color="#FFEDD5").pack(
            anchor="w", padx=16, pady=(0, 12))

        label(p, "Butuh rekomendasi alat?", 15, True).pack(anchor="w", padx=PX + 4, pady=(8, 2))
        ai_card = card(p)
        ai_card.pack(fill="x", padx=PX, pady=2)
        label(ai_card, "Tanya AI sesuai kebutuhanmu", 13, True).pack(anchor="w", padx=12, pady=(10, 4))
        self.ai_entry = entry(ai_card, "Contoh: bersihkan sofa bernoda")
        self.ai_entry.pack(fill="x", padx=10, pady=(0, 6))
        self.ai_entry.bind("<Return>", lambda event: self._ask_ai())
        button(ai_card, "Tanya AI", self._ask_ai, height=36).pack(fill="x", padx=10, pady=(0, 10))

        # filter
        label(p, "Semua Alat", 15, True).pack(anchor="w", padx=PX + 4, pady=(14, 2))
        tr = ctk.CTkFrame(p, fg_color="transparent")
        tr.pack(fill="x", padx=PX - 2)
        for i, tg in enumerate(["Semua"] + C.TARGETS):
            tr.grid_columnconfigure(i, weight=1, uniform="t")
            chip(tr, SHORT_T[tg], self.tg == tg, lambda tg=tg: self._set_tg(tg)).grid(row=0, column=i, padx=2, sticky="ew")
        cr = ctk.CTkFrame(p, fg_color="transparent")
        cr.pack(fill="x", padx=PX - 2, pady=(4, 0))
        cats = ["Semua"] + C.CATS
        for i, ct in enumerate(cats):
            cr.grid_columnconfigure(i % 3, weight=1, uniform="c")
            chip(cr, ct, self.cat == ct, lambda ct=ct: self._set_cat(ct)).grid(row=i // 3, column=i % 3, padx=2, pady=2, sticky="ew")
        self.lbl_addr = label(p, C.BA[self.cab] + "  (alamat demo)", 11, color=MUT)
        self.lbl_addr.pack(anchor="w", padx=PX + 4, pady=(6, 0))
        self.count = label(p, "", 11, color=MUT)
        self.count.pack(anchor="w", padx=PX + 4)
        self.holder = ctk.CTkFrame(p, fg_color="transparent")
        self.holder.pack(fill="x", padx=PX - 6)
        self._fill_grid()

    def _tile(self, parent, col, ic, txt, n, tone, cmd):
        """Ubin fitur kecil: ikon bulat berwarna + judul, lencana jumlah di pojok, efek sentuh saat kursor di atasnya."""
        f = ctk.CTkFrame(parent, fg_color="white", corner_radius=14, border_width=1, border_color=YEL if n else LINE,
                         height=62, cursor="hand2")
        f.grid(row=0, column=col, padx=3, sticky="ew")
        f.pack_propagate(False)
        bubble = ctk.CTkLabel(f, text="", image=icon(ic, tone[1], 17), width=30, height=30, corner_radius=15,
                              fg_color=tone[0])
        bubble.pack(pady=(7, 1))
        title = label(f, txt, 11, True)
        title.pack()
        if n:
            ctk.CTkLabel(f, text=str(n), width=18, height=18, corner_radius=9, fg_color=YEL, text_color="white",
                         font=font(10, True)).place(relx=1, x=-6, y=5, anchor="ne")
        for wdg in (f, bubble, title):
            tap(wdg, cmd)
            wdg.bind("<Enter>", lambda e: f.configure(fg_color=YL), add="+")
            wdg.bind("<Leave>", lambda e: f.configure(fg_color="white"), add="+")

    def _go_riwayat(self, tab):
        self.rt = tab
        self.show("riwayat")

    def _ask_ai(self):
        question = self.ai_entry.get().strip()
        self.ai_entry.delete(0, "end")
        AIAssistantDialog(self, question)

    def _set_tg(self, v):
        self.tg, self.shown = v, PAGE
        self.refresh()

    def _set_cat(self, v):
        self.cat, self.shown = v, PAGE
        self.refresh()

    def _debounce(self):
        if self._deb:
            self.after_cancel(self._deb)
        self._deb = self.after(250, self._search)

    def _search(self):
        self.q = self.q_entry.get().strip().lower()
        self.shown = PAGE
        self._fill_grid()

    def _filtered(self):
        out = []
        for t in C.TOOLS:
            hay = (C.name(t) + " " + t["y"] + " " + t["k"] + " " + " ".join(t["targets"])).lower()
            if self.cat in ("Semua", t["k"]) and (self.tg == "Semua" or self.tg in t["targets"]) and self.q in hay:
                out.append(t)
        return out

    def _fill_grid(self):
        clear(self.holder)
        tools = self._filtered()
        self.count.configure(text=f"{len(tools)} alat  •  harga estimasi")
        self.holder.grid_columnconfigure((0, 1), weight=1, uniform="g")
        for i, t in enumerate(tools[:self.shown]):
            self._tool_card(self.holder, t).grid(row=i // 2, column=i % 2, padx=5, pady=5, sticky="nsew")
        if not tools:
            label(self.holder, "Alat tidak ditemukan.", 13, color=MUT).grid(columnspan=2, padx=14, pady=20)
        elif len(tools) > self.shown:
            button(self.holder, f"Muat lebih banyak ({len(tools) - self.shown} lagi)", self._more, "ghost", height=40).grid(
                row=(self.shown + 1) // 2 + 1, column=0, columnspan=2, sticky="ew", padx=5, pady=8)

    def _more(self):
        self.shown += PAGE
        self._fill_grid()

    def _tool_card(self, parent, t):
        c = card(parent)
        st = db.stock(t["id"], self.cab)
        button(c, "+ Keranjang", lambda t=t: self._quick_add(t), height=32, font=font(12, True),
               state="normal" if st > 0 else "disabled").pack(side="bottom", fill="x", padx=10, pady=(4, 10))
        img = ctk.CTkImage(P.image(t, 150, 112), size=(150, 112))
        im = ctk.CTkLabel(c, image=img, text="", cursor="hand2")
        im.pack(padx=8, pady=(8, 2))
        tap(im, lambda t=t: DetailDialog(self, t))
        label(c, t["m"].upper(), 10, True, BROWN).pack(anchor="w", padx=10)
        n = label(c, t["n"], 13, True, wraplength=150, justify="left", cursor="hand2")
        n.pack(anchor="w", padx=10)
        tap(n, lambda t=t: DetailDialog(self, t))
        label(c, f"{rp(t['h'])}/hari", 13, True, BROWN).pack(anchor="w", padx=10, pady=(2, 0))
        label(c, f"{rp(t['j'])}/jam" + ("" if st > 0 else "  •  Habis"), 11, color=MUT if st > 0 else RED).pack(
            anchor="w", padx=10)
        return c

    def _quick_add(self, t):
        db.cart_add(t["id"], self.cab, "jam", 1)
        self.toast(C.name(t) + " masuk keranjang")
        self.refresh_topbar()

    # ------------------------------------------------------------ keranjang (pilih sebagian)
    def v_cart(self):
        items = db.cart_list()
        self.sel &= {i["id"] for i in items}
        p = self.page
        chosen = [i for i in items if i["id"] in self.sel]
        head = ctk.CTkFrame(p, fg_color="transparent")
        head.pack(fill="x", padx=PX + 4, pady=(12, 2))
        label(head, "Keranjang Saya", 20, True).pack(side="left")
        if items:
            button(head, "Hapus Semua", lambda: (self._clear_cart(), self.refresh()), "danger", height=28, width=96,
                   font=font(12, True)).pack(side="right")
        if not items:
            label(p, "Keranjang masih kosong.\nTambahkan alat dari Beranda.", 14, color=MUT, justify="left").pack(
                padx=PX + 4, pady=20, anchor="w")
            button(p, "Lihat Alat", lambda: self.show("home"), height=42).pack(fill="x", padx=PX + 4)
            return
        allv = tk.BooleanVar(value=len(chosen) == len(items))
        ctk.CTkCheckBox(p, text="Pilih semua", variable=allv, text_color=NAVY, fg_color=YEL, hover_color=YEL_D,
                        font=font(13, True), command=lambda: self._sel_all(items, allv.get())).pack(
            anchor="w", padx=PX + 4, pady=(2, 4))
        label(p, "Centang alat yang mau disewa sekarang. Yang tidak dicentang tetap di keranjang.", 11, color=MUT,
              wraplength=340, justify="left").pack(anchor="w", padx=PX + 4, pady=(0, 4))
        for it in items:
            t = it["tool"]
            on = it["id"] in self.sel
            c = ctk.CTkFrame(p, fg_color="white", corner_radius=16, border_width=2 if on else 1,
                             border_color=YEL if on else LINE)
            c.pack(fill="x", padx=PX, pady=5)
            top = ctk.CTkFrame(c, fg_color="transparent")
            top.pack(fill="x", padx=8, pady=(10, 4))
            v = tk.BooleanVar(value=on)
            ctk.CTkCheckBox(top, text="", width=24, checkbox_width=24, checkbox_height=24, variable=v, fg_color=YEL,
                            hover_color=YEL_D, command=lambda i=it["id"], v=v: self._sel(i, v.get())).pack(side="left", padx=(4, 6))
            img = ctk.CTkImage(P.image(t, 78, 58), size=(78, 58))
            ctk.CTkLabel(top, image=img, text="").pack(side="left", padx=4)
            info = ctk.CTkFrame(top, fg_color="transparent")
            info.pack(side="left", fill="x", expand=True, padx=4)
            label(info, t["m"].upper(), 10, True, BROWN).pack(anchor="w")
            label(info, t["n"], 13, True, wraplength=150, justify="left").pack(anchor="w")
            label(info, C.BR[it["cabang_id"]], 11, color=MUT).pack(anchor="w")
            label(info, rp(it["subtotal"]), 14, True, BROWN).pack(anchor="w")
            ctk.CTkButton(top, text="", image=icon("trash", RED, 20), width=34, height=34, corner_radius=17,
                          fg_color="transparent", hover_color="#FEE2E2",
                          command=lambda i=it["id"]: (db.cart_remove(i), self.refresh())).pack(side="right")
            ctrl = ctk.CTkFrame(c, fg_color="transparent")
            ctrl.pack(fill="x", padx=12, pady=(2, 12))
            seg(ctrl, ["Jam", "Hari", "Bulan"], it["mode"].capitalize(),
                lambda v, i=it["id"]: (db.cart_mode(i, v.lower()), self.refresh()), width=170, height=32).pack(side="left")
            s = Stepper(ctrl, it["durasi"], 1, C.MAX_DURASI[it["mode"]],
                        lambda v, i=it["id"], old=it["durasi"]: (db.cart_qty(i, v - old), self.refresh()))
            s.pack(side="right")
        # bilah bawah
        self.foot.pack(side="bottom", fill="x", before=self.page._parent_frame)
        r = ctk.CTkFrame(self.foot, fg_color="transparent")
        r.pack(fill="x", padx=PX + 2, pady=10)
        box = ctk.CTkFrame(r, fg_color="transparent")
        box.pack(side="left")
        label(box, f"{len(chosen)} alat dipilih", 11, color=MUT).pack(anchor="w")
        label(box, rp(sum(i["subtotal"] for i in chosen)), 18, True).pack(anchor="w")
        button(r, "Sewa yang Dipilih", lambda: self.need_auth(lambda: CheckoutDialog(self, chosen)), height=44,
               width=170, state="normal" if chosen else "disabled").pack(side="right")

    def _clear_cart(self):
        for i in db.cart_list():
            db.cart_remove(i["id"])
        self.sel.clear()

    def _sel(self, i, on):
        (self.sel.add if on else self.sel.discard)(i)
        self.refresh()

    def _sel_all(self, items, on):
        self.sel = {i["id"] for i in items} if on else set()
        self.refresh()

    # ------------------------------------------------------------ riwayat
    def v_riwayat(self):
        p = self.page
        label(p, "Riwayat", 20, True).pack(anchor="w", padx=PX + 4, pady=(12, 4))
        if not self.user:
            c = card(p)
            c.pack(fill="x", padx=PX, pady=10)
            label(c, "Masuk untuk melihat riwayat", 16, True).pack(padx=16, pady=(16, 2), anchor="w")
            label(c, "Invoice, pengambilan, dan pengembalian alat muncul setelah Anda menyewa.", 12, color=MUT,
                  wraplength=320, justify="left").pack(padx=16, anchor="w")
            button(c, "Masuk / Daftar", lambda: AuthDialog(self, None), height=42).pack(fill="x", padx=16, pady=16)
            return
        tabs = {"Menunggu": "w", "Dipakai": "p", "Selesai": "s", "Jasa": "j"}
        inv = {v: k for k, v in tabs.items()}
        seg(p, list(tabs), inv[self.rt], lambda v: (setattr(self, "rt", tabs[v]), self.show("riwayat")),
            height=36).pack(fill="x", padx=PX + 2, pady=(0, 6))
        hints = {"w": "Alat sudah dipesan, tinggal diambil di cabang.", "p": "Alat sedang Anda pakai. Kembalikan sebelum waktu habis.",
                 "s": "Sewa yang sudah dikembalikan.", "j": "Pesanan tenaga ahli (terpisah dari alat)."}
        label(p, hints[self.rt], 11, color=MUT, wraplength=340, justify="left").pack(anchor="w", padx=PX + 4, pady=(0, 4))
        if self.rt == "j":
            rows = db.jasa_list(self.user["id"])
            for j in rows:
                self._jasa_card(j)
            if not rows:
                label(p, "Belum ada pesanan tenaga ahli.", 13, color=MUT).pack(padx=PX + 4, pady=20, anchor="w")
            return
        rows = db.rentals(self.user["id"], self.rt)
        for r in rows:
            self._rental_card(r)
        if not rows:
            label(p, "Belum ada sewa di tab ini.", 13, color=MUT).pack(padx=PX + 4, pady=20, anchor="w")

    def _rental_card(self, r):
        t = r["tool"]
        c = card(self.page)
        c.pack(fill="x", padx=PX, pady=5)
        top = ctk.CTkFrame(c, fg_color="transparent")
        top.pack(fill="x", padx=10, pady=(10, 2))
        img = ctk.CTkImage(P.image(t, 96, 72), size=(96, 72))
        ctk.CTkLabel(top, image=img, text="").pack(side="left", padx=(0, 10))
        info = ctk.CTkFrame(top, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True)
        label(info, t["m"].upper(), 10, True, BROWN).pack(anchor="w")
        label(info, t["n"], 14, True, wraplength=210, justify="left").pack(anchor="w")
        ext = "".join(f" + {e['n']} {e['unit']}" for e in r["ext"])
        label(info, f"{r['kode']}\n{r['durasi']} {r['mode']}{ext} • {C.BR[r['cabang_id']]}", 11, color=MUT,
              justify="left", wraplength=210).pack(anchor="w")
        st = db.rental_state(r)
        if r["status"] == "s":
            d = datetime.strptime(r["waktu_kembali"], db.FMT)
            txt = f"Dikembalikan {fdt(d)}" + (f"  •  denda {rp(r['denda'])}" if r["denda"] else "  •  tepat waktu")
            label(c, txt, 12, True, GRN if not r["denda"] else RED, wraplength=340, justify="left").pack(
                anchor="w", padx=12, pady=(4, 0))
        else:
            lab = label(c, st["label"] + (f"  •  denda {rp(st['denda'])}" if st["late"] else ""), 13, True,
                        RED if st["late"] else BROWN, wraplength=340, justify="left")
            lab.pack(anchor="w", padx=12, pady=(4, 0))
            self.state_labels.append((lab, r))
            if r["status"] == "p":
                label(c, f"Mulai {fdt(datetime.strptime(r['waktu_ambil'], db.FMT))}\nBatas {fdt(datetime.strptime(r['waktu_akhir'], db.FMT))}",
                      11, color=MUT, justify="left").pack(anchor="w", padx=12)
        btns = [("Invoice", lambda: InvoiceDialog(self, r["kode"]), "ghost")]
        if r["status"] == "w":
            btns.append(("Ambil Alat", lambda: PickupDialog(self, r), "pri"))
        if r["status"] == "p":
            btns.append(("Kembalikan", lambda: ReturnDialog(self, r), "pri"))
        if r["status"] in ("w", "p"):
            btns.append(("Perpanjang", lambda: ExtendDialog(self, r), "sec"))
        row = ctk.CTkFrame(c, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(8, 12))
        for i, (txt, cmd, kind) in enumerate(btns):
            row.grid_columnconfigure(i, weight=1, uniform="b")
            button(row, txt, cmd, kind, height=36, font=font(12, True)).grid(row=0, column=i, padx=3, sticky="ew")

    def _jasa_card(self, j):
        c = card(self.page)
        c.pack(fill="x", padx=PX, pady=5)
        c.grid_columnconfigure(0, weight=1)
        label(c, j["svc"][1], 14, True, wraplength=230, justify="left").grid(row=0, column=0, sticky="w", padx=14, pady=(12, 0))
        done = j["status"] == "s"
        pill(c, "Selesai" if done else "Terjadwal", "#DCFCE7" if done else YL, GRN if done else BROWN).grid(
            row=0, column=1, padx=12, pady=(12, 0))
        label(c, f"{j['kode']}\n{fymd(j['tanggal'])}, {j['jam']} • {j['durasi']} jam\n{j['alamat']}\n{C.BR[j['cabang_id']]}", 11,
              color=MUT, justify="left", wraplength=330).grid(row=1, column=0, columnspan=2, sticky="w", padx=14, pady=2)
        row = ctk.CTkFrame(c, fg_color="transparent")
        row.grid(row=2, column=0, columnspan=2, sticky="ew", padx=10, pady=(6, 12))
        row.grid_columnconfigure((0, 1), weight=1, uniform="b")
        button(row, "Invoice", lambda: InvoiceDialog(self, j["kode"]), "ghost", height=36).grid(row=0, column=0, padx=3, sticky="ew")
        if not done:
            button(row, "Tandai Selesai", lambda: (db.jasa_done(j["id"], self.user["id"]), self.refresh()), height=36).grid(
                row=0, column=1, padx=3, sticky="ew")

    # ------------------------------------------------------------ tenaga ahli
    def v_jasa(self):
        p = self.page
        hero = ctk.CTkFrame(p, fg_color=NAVY, corner_radius=16)
        hero.pack(fill="x", padx=PX, pady=(12, 6))
        label(hero, "Tenaga Ahli", 20, True, "white").pack(anchor="w", padx=16, pady=(14, 0))
        label(hero, "Dipesan terpisah dari sewa alat. Tarif per jam.", 12, color="#FDBA74").pack(anchor="w", padx=16, pady=(0, 14))
        for s in C.SERVICES:
            c = card(p)
            c.pack(fill="x", padx=PX, pady=5)
            c.grid_columnconfigure(0, weight=1)
            label(c, s[1], 14, True, wraplength=225, justify="left").grid(row=0, column=0, sticky="w", padx=14, pady=(12, 0))
            label(c, s[4], 12, color=MUT, wraplength=225, justify="left").grid(row=1, column=0, sticky="w", padx=14)
            label(c, f"{rp(s[2])}/jam  •  min. {s[3]} jam", 12, True, BROWN).grid(row=2, column=0, sticky="w", padx=14, pady=(4, 12))
            button(c, "Pesan", lambda s=s: self.need_auth(lambda: JasaDialog(self, s)), height=36, width=74).grid(
                row=0, column=1, rowspan=3, padx=12)

    # ------------------------------------------------------------ akun
    def v_akun(self):
        p = self.page
        u = self.user
        c = card(p)
        c.pack(fill="x", padx=PX, pady=(12, 6))
        if not u:
            label(c, "Belum masuk", 17, True).pack(padx=16, pady=(16, 2), anchor="w")
            label(c, "Anda tetap bisa melihat semua alat. Masuk hanya perlu saat menyewa.", 12, color=MUT,
                  wraplength=320, justify="left").pack(padx=16, anchor="w")
            button(c, "Masuk / Daftar", lambda: AuthDialog(self, None), height=44).pack(fill="x", padx=16, pady=16)
        else:
            top = ctk.CTkFrame(c, fg_color="transparent")
            top.pack(fill="x", padx=16, pady=(16, 4))
            ctk.CTkLabel(top, text=u["nama"][:1].upper(), width=54, height=54, corner_radius=27, fg_color=YL,
                         text_color=BROWN, font=font(22, True)).pack(side="left")
            box = ctk.CTkFrame(top, fg_color="transparent")
            box.pack(side="left", padx=12)
            label(box, u["nama"], 17, True).pack(anchor="w")
            label(box, f"@{u['username']}  •  {u['hp']}", 12, color=MUT).pack(anchor="w")
            ok = bool(u["ktp_path"])
            k = ctk.CTkFrame(c, fg_color=YL if not ok else "#DCFCE7", corner_radius=12)
            k.pack(fill="x", padx=16, pady=(6, 16))
            label(k, ("KTP terverifikasi: " + os.path.basename(u["ktp_path"])) if ok else "KTP belum dipilih (wajib sebelum menyewa)",
                  12, True, GRN if ok else BROWN, wraplength=210, justify="left").pack(side="left", padx=12, pady=10)
            button(k, "Ganti" if ok else "Pilih KTP", lambda: KtpDialog(self, None), "ghost" if ok else "pri", height=32,
                   width=80).pack(side="right", padx=10)
        m = card(p)
        m.pack(fill="x", padx=PX, pady=6)
        items = [("receipt", "Invoice Saya", lambda: self.need_login(lambda: InvoiceListDialog(self))),
                 ("box", "Ambil Alat", lambda: self.need_login(lambda: self._go_riwayat("w"))),
                 ("return", "Kembalikan Alat", lambda: self.need_login(lambda: self._go_riwayat("p"))),
                 ("clock", "Riwayat Sewa", lambda: self.show("riwayat")),
                 ("tools", "Foto Produk", lambda: PhotoDialog(self)),
                 ("search", "Pengaturan AI", lambda: AIKeyDialog(self)),
                 ("pin", "Tentang OmniTool", lambda: self.toast("OmniTool - Rentals & Home Services v2.0"))]
        for i, (ic, txt, cmd) in enumerate(items):
            ctk.CTkButton(m, text="  " + txt, image=icon(ic, BROWN, 22), compound="left", anchor="w", height=46,
                          corner_radius=0, fg_color="transparent", hover_color=YL, text_color=NAVY, font=font(13, True),
                          command=cmd).pack(fill="x", padx=6, pady=(4 if i == 0 else 0, 4 if i == len(items) - 1 else 0))
            if i < len(items) - 1:
                ctk.CTkFrame(m, height=1, fg_color=LINE).pack(fill="x", padx=14)
        if u:
            button(p, "Keluar Akun", self._logout, "ghost", height=44, text_color=RED).pack(fill="x", padx=PX, pady=10)

    def _logout(self):
        self.user = None
        self.sel.clear()
        self.refresh_topbar()
        self.show("home")
        self.toast("Anda sudah keluar")


if __name__ == "__main__":
    App().mainloop()
