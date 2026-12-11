"""Layar penuh ala HP: masuk/daftar, KTP, detail alat, cabang, masalah-solusi, checkout, invoice,
ambil alat, kembalikan alat, perpanjang, pesan tenaga ahli, foto produk."""
import os
import queue
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import filedialog

import customtkinter as ctk
from PIL import Image

import catalog as C
import db
import photos as P
import ai_assistant as AI
from icons import icon
from widgets import *

PAD = 14


def clear(frame):
    for w in frame.winfo_children():
        w.destroy()


def total_bar(dlg, text_left, btn_text, cmd, state="normal"):
    """Bilah bawah: total di kiri, tombol utama di kanan."""
    f = dlg.footer()
    row = ctk.CTkFrame(f, fg_color="transparent")
    row.pack(fill="x", padx=PAD, pady=10)
    box = ctk.CTkFrame(row, fg_color="transparent")
    box.pack(side="left")
    label(box, "Total", 11, color=MUT).pack(anchor="w")
    total = label(box, text_left, 18, True)
    total.pack(anchor="w")
    b = button(row, btn_text, cmd, height=44, width=190, state=state)
    b.pack(side="right")
    return total, b


def pay_methods(parent, var):
    label(parent, "Metode pembayaran", 13, True).pack(anchor="w", pady=(10, 4))
    for m in C.PAYMENTS:
        ctk.CTkRadioButton(parent, text=m, variable=var, value=m, text_color=NAVY, fg_color=YEL,
                           hover_color=YEL_D, font=font(13)).pack(anchor="w", pady=4)


def hours_for(day):
    n = datetime.now()
    return [f"{h:02d}.00" for h in range(8, 21) if day.date() != n.date() or h > n.hour]


def section(parent, title):
    c = card(parent)
    c.pack(fill="x", padx=PAD, pady=6)
    label(c, title, 14, True).pack(anchor="w", padx=14, pady=(12, 4))
    return c


# ------------------------------------------------------------------ akun
class AuthDialog(Dialog):
    def __init__(self, app, nxt=None):
        super().__init__(app, "Masuk / Daftar")
        self.configure(fg_color="white")
        self.body.configure(fg_color="white")
        self.nxt, self.mode, self.e = nxt, "Masuk", {}
        logo = Image.open(P.res("assets/logo.png"))
        self.logo = ctk.CTkImage(logo, size=(250, int(250 * logo.height / logo.width)))
        ctk.CTkLabel(self.body, image=self.logo, text="").pack(pady=(18, 8))
        self.title_l = label(self.body, "", 24, True)
        self.title_l.pack()
        self.sub = label(self.body, "", 13, color=MUT)
        self.sub.pack(pady=(0, 10))
        self.form = ctk.CTkFrame(self.body, fg_color="transparent")
        self.form.pack(fill="x", padx=22)
        self._build()

    def _build(self, err=""):
        clear(self.form)
        self.e = {}
        reg = self.mode == "Daftar"
        self.title_l.configure(text="Daftar Akun" if reg else "Login")
        self.sub.configure(text="Buat akun untuk mulai menyewa" if reg else "Masuk untuk melanjutkan")
        fields = ([("nama", "Nama lengkap"), ("hp", "Nomor HP")] if reg else []) + \
                 [("username", "Username"), ("pw", "Password")]
        for k, ph in fields:
            self.e[k] = entry(self.form, ph, show="*" if k == "pw" else "")
            self.e[k].pack(fill="x", pady=5)
            self.e[k].bind("<Return>", lambda ev: self._submit())
        self.show_pw = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(self.form, text="Tampilkan password", variable=self.show_pw, text_color=MUT, fg_color=YEL,
                        hover_color=YEL_D, font=font(12), checkbox_width=18, checkbox_height=18,
                        command=lambda: self.e["pw"].configure(show="" if self.show_pw.get() else "*")
                        ).pack(anchor="w", pady=4)
        self.err = label(self.form, err, 12, color=RED, wraplength=340, justify="left")
        self.err.pack(anchor="w", pady=2)
        button(self.form, "Daftar Sekarang" if reg else "Login  →", self._submit, "navy", height=46).pack(fill="x", pady=(6, 8))
        button(self.form, "Sudah punya akun? Login" if reg else "Daftar Akun", self._switch, "ghost", height=44,
               text_color=RED if not reg else NAVY, border_color=RED if not reg else LINE).pack(fill="x")

    def _switch(self):
        self.mode = "Masuk" if self.mode == "Daftar" else "Daftar"
        self._build()

    def _submit(self):
        g = lambda k: self.e[k].get() if k in self.e else ""
        if self.mode == "Daftar":
            ok, msg, user = db.register(g("username"), g("pw"), g("nama"), g("hp"))
        else:
            user = db.login(g("username"), g("pw"))
            ok, msg = bool(user), "Username atau password salah."
        if not ok:
            self.err.configure(text=msg)
            return
        self.app.set_user(user)
        self.destroy()
        if not user.get("ktp_path"):
            KtpDialog(self.app, self.nxt)
        elif self.nxt:
            self.app.after(60, self.nxt)


class KtpDialog(Dialog):
    def __init__(self, app, nxt=None):
        super().__init__(app, "Verifikasi KTP")
        self.nxt = nxt
        c = card(self.body)
        c.pack(fill="x", padx=PAD, pady=14)
        label(c, "Pilih foto KTP", 18, True).pack(anchor="w", padx=16, pady=(14, 4))
        label(c, "Wajib sebelum menyewa. Pilih foto e-KTP (JPG/PNG). Berkas hanya disalin ke penyimpanan aplikasi "
                 "di perangkat ini dan tidak dikirim ke server.", 12, color=MUT, wraplength=320, justify="left"
              ).pack(anchor="w", padx=16)
        button(c, "Pilih Foto KTP...", self._pick, height=44).pack(fill="x", padx=16, pady=(14, 6))
        button(c, "Nanti saja", self.destroy, "ghost").pack(fill="x", padx=16, pady=(0, 16))

    def _pick(self):
        path = filedialog.askopenfilename(parent=self, title="Pilih foto KTP",
                                          filetypes=[("Gambar", "*.jpg *.jpeg *.png *.webp")])
        if not path:
            return
        d = os.path.join(db.APP_DIR, "ktp")
        os.makedirs(d, exist_ok=True)
        dest = os.path.join(d, f"user{self.app.user['id']}{os.path.splitext(path)[1].lower()}")
        shutil.copyfile(path, dest)
        self.app.set_user(db.set_ktp(self.app.user["id"], dest))
        self.app.toast("KTP dipilih: " + os.path.basename(path))
        self.destroy()
        if self.nxt:
            self.app.after(60, self.nxt)


# ------------------------------------------------------------------ cabang
class BranchDialog(Dialog):
    def __init__(self, app, on_pick, current):
        super().__init__(app, "Pilih Cabang")
        self.on_pick = on_pick
        label(self.body, "Alat diambil & dikembalikan di cabang yang dipilih. Tarif sama di semua cabang. "
                         "(Alamat cabang adalah data demo.)", 12, color=MUT, wraplength=350, justify="left"
              ).pack(anchor="w", padx=PAD + 2, pady=(10, 2))
        i = 0
        for kota, lst in C.KOTA:
            label(self.body, kota, 14, True).pack(anchor="w", padx=PAD + 2, pady=(10, 2))
            for s, a in lst:
                on = i == current
                b = ctk.CTkFrame(self.body, corner_radius=12, border_width=2 if on else 1,
                                 fg_color=YL if on else "white", border_color=YEL if on else LINE, cursor="hand2")
                b.pack(fill="x", padx=PAD, pady=3)
                l1 = label(b, C.BR[i], 13, True, anchor="w")
                l1.pack(fill="x", padx=12, pady=(8, 0))
                l2 = label(b, a, 11, color=MUT, anchor="w")
                l2.pack(fill="x", padx=12, pady=(0, 8))
                for wdg in (b, l1, l2):
                    tap(wdg, lambda i=i: self._pick(i))
                i += 1

    def _pick(self, i):
        self.destroy()
        self.on_pick(i)


# ------------------------------------------------------------------ detail alat
class DetailDialog(Dialog):
    def __init__(self, app, tool):
        super().__init__(app, "Detail Alat")
        self.t, self.cab, self.mode = tool, app.cab, "jam"
        b = self.body
        top = card(b)
        top.pack(fill="x", padx=PAD, pady=(10, 6))
        self.img = ctk.CTkImage(P.image(tool, 330, 230), size=(330, 230))
        ctk.CTkLabel(top, image=self.img, text="").pack(padx=8, pady=8)
        info = ctk.CTkFrame(b, fg_color="transparent")
        info.pack(fill="x", padx=PAD + 4)
        label(info, tool["m"].upper(), 12, True, BROWN).pack(anchor="w")
        label(info, C.name(tool), 20, True, wraplength=340, justify="left").pack(anchor="w")
        label(info, f"{tool['y']}  •  {tool['k']}", 12, color=MUT, wraplength=340, justify="left").pack(anchor="w")
        r = ctk.CTkFrame(info, fg_color="transparent")
        r.pack(anchor="w", pady=6)
        for tg in tool["targets"]:
            pill(r, tg).pack(side="left", padx=(0, 4))
        pr = section(b, "Tarif sewa")
        row = ctk.CTkFrame(pr, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=(0, 12))
        for i, (k, v) in enumerate((("Per jam", tool["j"]), ("Per hari", tool["h"]), ("Per bulan", tool["b"]))):
            row.grid_columnconfigure(i, weight=1)
            cell = ctk.CTkFrame(row, fg_color=YL, corner_radius=12)
            cell.grid(row=0, column=i, padx=3, sticky="ew")
            label(cell, k, 11, color=MUT).pack(pady=(6, 0))
            label(cell, rp(v), 12, True).pack(pady=(0, 6))
        sc = section(b, "Ambil di cabang")
        self.cab_btn = ctk.CTkButton(sc, text="", image=icon("pin", BROWN, 18), compound="left", anchor="w", height=42,
                                     corner_radius=12, fg_color=YL, hover_color=YL_D, text_color=NAVY,
                                     font=font(13, True), command=self._choose)
        self.cab_btn.pack(fill="x", padx=14)
        self.stock = label(sc, "", 12, True)
        self.stock.pack(anchor="w", padx=14, pady=(4, 12))
        dur = section(b, "Durasi sewa")
        seg(dur, ["Jam", "Hari", "Bulan"], "Jam", self._mode).pack(fill="x", padx=14, pady=(0, 8))
        row = ctk.CTkFrame(dur, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=(0, 12))
        self.step = Stepper(row, 1, 1, C.MAX_DURASI["jam"], lambda v: self._upd())
        self.step.pack(side="left")
        self.unit = label(row, "jam", 13, color=MUT)
        self.unit.pack(side="left", padx=4)
        self.total, self.add = total_bar(self, "", "Tambah ke Keranjang", self._add)
        self._upd()

    def _choose(self):
        BranchDialog(self.app, self._cab, self.cab)

    def _cab(self, i):
        self.cab = i
        self._upd()

    def _mode(self, v):
        self.mode = v.lower()
        self.step.limits(1, C.MAX_DURASI[self.mode])
        self.step.set(1)
        self.unit.configure(text=self.mode)

    def _upd(self):
        st = db.stock(self.t["id"], self.cab)
        self.cab_btn.configure(text="  " + C.BR[self.cab])
        self.stock.configure(text=(f"Stok tersedia: {st}  •  " + C.BA[self.cab]) if st > 0
                             else "Stok habis di cabang ini. Pilih cabang lain.",
                             text_color=NAVY if st > 0 else RED, wraplength=320, justify="left")
        self.add.configure(state="normal" if st > 0 else "disabled")
        self.total.configure(text=rp(C.tarif(self.t, self.mode) * self.step.v))

    def _add(self):
        db.cart_add(self.t["id"], self.cab, self.mode, self.step.v)
        self.app.toast(C.name(self.t) + " masuk keranjang")
        self.app.refresh_topbar()
        self.destroy()


# ------------------------------------------------------------------ tanya AI
class AIAssistantDialog(Dialog):
    EXAMPLES = ["Bersihkan sofa bernoda", "Pasang rak di dinding", "Perlengkapan untuk bayi", "Proyektor untuk presentasi"]

    def __init__(self, app, question=""):
        super().__init__(app, "Tanya AI")
        self.history = []
        self.responses = queue.Queue()
        self.mode = label(self.body, "", 11, color=MUT, wraplength=330, justify="left")
        self.mode.pack(anchor="w", padx=PAD + 2, pady=(8, 0))
        self._mode_text()
        button(self.body, "Atur kunci OpenAI", lambda: AIKeyDialog(self.app), "ghost", height=30).pack(
            anchor="w", padx=PAD + 2, pady=(4, 0))
        self.messages = ctk.CTkFrame(self.body, fg_color="transparent")
        self.messages.pack(fill="x", padx=PAD, pady=8)
        label(self.messages, "Ceritakan kebutuhanmu atau tanyakan cara menyewa. Contoh:", 12, color=MUT,
              wraplength=330, justify="left").pack(anchor="w", pady=(4, 4))
        self.examples = ctk.CTkFrame(self.messages, fg_color="transparent")
        self.examples.pack(fill="x")
        for ex in self.EXAMPLES:
            chip(self.examples, ex, False, lambda ex=ex: self._example(ex)).pack(fill="x", pady=2)
        footer = self.footer()
        row = ctk.CTkFrame(footer, fg_color="transparent")
        row.pack(fill="x", padx=PAD, pady=10)
        row.grid_columnconfigure(0, weight=1)
        self.question = entry(row, "Tulis pertanyaan...")
        self.question.grid(row=0, column=0, padx=(0, 6), sticky="ew")
        self.send_btn = button(row, "Kirim", self._send, height=42, width=78)
        self.send_btn.grid(row=0, column=1)
        self.question.bind("<Return>", lambda event: self._send())
        if question:
            self.question.insert(0, question)
            self._send()

    def _mode_text(self):
        if AI.get_key():
            self.mode.configure(text="Mode: OpenAI aktif. Pesan dikirim ke OpenAI, jangan masukkan data sensitif.")
        else:
            self.mode.configure(text="Mode: offline (katalog & aturan OmniTool). Pasang kunci OpenAI untuk jawaban "
                                     "yang lebih lengkap.")

    def _example(self, text):
        self.question.delete(0, "end")
        self.question.insert(0, text)
        self._send()

    def _send(self):
        question = self.question.get().strip()
        if not question or self.send_btn.cget("state") == "disabled":
            return
        self.examples.destroy() if self.examples.winfo_exists() else None
        self.question.delete(0, "end")
        self._mode_text()
        self._message(question, "user")
        self.send_btn.configure(text="...", state="disabled")
        history = list(self.history)
        threading.Thread(target=self._request, args=(question, history), daemon=True).start()
        self.after(100, self._poll_response)

    def _request(self, question, history):
        try:
            self.responses.put((question, AI.ask(question, history), None))
        except Exception as exc:                      # jaring pengaman: jangan pernah tanpa jawaban
            self.responses.put((question, None, f"Terjadi kesalahan: {exc}"))

    def _poll_response(self):
        try:
            question, result, error = self.responses.get_nowait()
        except queue.Empty:
            if self.winfo_exists():
                self.after(100, self._poll_response)
            return
        if not self.winfo_exists():
            return
        self.send_btn.configure(text="Kirim", state="normal")
        if error:
            self._message(error, "error")
            return
        if result.get("note"):
            self._message(result["note"] + " Menampilkan jawaban offline.", "error")
        answer = result["answer"]
        self.history.extend(({"role": "user", "content": question}, {"role": "assistant", "content": answer}))
        self._message(answer, "assistant")
        label(self.messages, "via OpenAI" if result["source"] == "openai" else "via katalog OmniTool (offline)", 10,
              color=MUT).pack(anchor="w", padx=4)
        for tool_id in result["tool_ids"]:
            self._recommend(C.TOOL[tool_id])
        self.after(120, lambda: self.winfo_exists() and self.body._parent_canvas.yview_moveto(1))

    def _message(self, text, role):
        color = YL if role == "user" else "#FEE2E2" if role == "error" else "white"
        fg = RED if role == "error" else NAVY
        label(self.messages, text, 13, color=fg, fg_color=color, corner_radius=12, anchor="w",
              wraplength=320, justify="left").pack(anchor="e" if role == "user" else "w",
                                                    fill="x", padx=(36, 0) if role == "user" else (0, 36),
                                                    pady=4, ipadx=10, ipady=8)

    def _recommend(self, tool):
        c = card(self.messages)
        c.pack(fill="x", padx=(12, 0), pady=4)
        label(c, C.name(tool), 13, True, wraplength=230, justify="left").pack(anchor="w", padx=10, pady=(8, 0))
        label(c, f"{rp(tool['j'])}/jam  •  {rp(tool['h'])}/hari", 11, color=MUT).pack(anchor="w", padx=10)
        row = ctk.CTkFrame(c, fg_color="transparent")
        row.pack(fill="x", padx=8, pady=8)
        button(row, "Detail", lambda t=tool: DetailDialog(self.app, t), "ghost", height=30,
               width=88).pack(side="left", padx=(0, 6))
        stock = db.stock(tool["id"], self.app.cab)
        button(row, "+ Keranjang", lambda t=tool: self._add_tool(t), height=30,
               state="normal" if stock > 0 else "disabled").pack(side="left")

    def _add_tool(self, tool):
        db.cart_add(tool["id"], self.app.cab, "jam", 1)
        self.app.toast(C.name(tool) + " masuk keranjang")
        self.app.refresh_topbar()


class AIKeyDialog(Dialog):
    """Isi kunci OpenAI langsung dari aplikasi (tidak perlu mengatur variabel lingkungan)."""

    def __init__(self, app):
        super().__init__(app, "Pengaturan AI")
        self.q = queue.Queue()
        label(self.body, "Kunci OpenAI", 16, True).pack(anchor="w", padx=PAD + 2, pady=(14, 2))
        label(self.body, "Tanpa kunci, Tanya AI tetap menjawab dari katalog OmniTool (offline). Dengan kunci, AI bisa "
                         "menjawab pertanyaan umum juga. Kunci disimpan di komputer ini (folder data OmniTool).",
              12, color=MUT, wraplength=340, justify="left").pack(anchor="w", padx=PAD + 2)
        cur = AI.get_key()
        if AI.key_from_env():
            txt = "Terbaca dari variabel lingkungan OPENAI_API_KEY."
        else:
            txt = f"Kunci tersimpan: {AI.mask(cur)}" if cur else "Belum ada kunci."
        label(self.body, txt, 12, True, GRN if cur else BROWN).pack(anchor="w", padx=PAD + 2, pady=8)
        self.key = entry(self.body, "sk-...", show="*")
        self.key.pack(fill="x", padx=PAD, pady=4)
        self.status = label(self.body, "", 12, color=MUT, wraplength=340, justify="left")
        self.status.pack(anchor="w", padx=PAD + 2, pady=4)
        button(self.body, "Simpan & Uji Kunci", self._save, height=44).pack(fill="x", padx=PAD, pady=(6, 4))
        button(self.body, "Hapus Kunci Tersimpan", self._clear, "ghost", height=40).pack(fill="x", padx=PAD, pady=4)

    def _save(self):
        key = self.key.get().strip()
        if not key:
            self.status.configure(text="Tempel kunci OpenAI dulu.", text_color=RED)
            return
        self.status.configure(text="Menguji kunci...", text_color=MUT)
        threading.Thread(target=lambda: self.q.put((key, AI.check_key(key))), daemon=True).start()
        self.after(150, self._poll)

    def _poll(self):
        try:
            key, (ok, msg) = self.q.get_nowait()
        except queue.Empty:
            if self.winfo_exists():
                self.after(150, self._poll)
            return
        if not self.winfo_exists():
            return
        if ok:
            AI.save_key(key)
            self.app.toast("Kunci OpenAI tersimpan")
        self.status.configure(text=msg + ("" if ok else " Kunci belum disimpan."), text_color=GRN if ok else RED)

    def _clear(self):
        AI.clear_key()
        self.app.toast("Kunci OpenAI dihapus")
        self.close()


# ------------------------------------------------------------------ checkout & invoice
class CheckoutDialog(Dialog):
    def __init__(self, app, items):
        super().__init__(app, "Checkout")
        self.items = items
        today = datetime.now()
        self.days = [d for d in (today + timedelta(days=i) for i in range(7)) if hours_for(d)]
        b = self.body
        sc = section(b, "Alat yang disewa")
        for it in items:
            t = it["tool"]
            r = ctk.CTkFrame(sc, fg_color="transparent")
            r.pack(fill="x", padx=14, pady=3)
            label(r, f"{C.name(t)}\n{it['durasi']} {it['mode']} • {C.BR[it['cabang_id']]}", 12, color=MUT,
                  justify="left", wraplength=230).pack(side="left")
            label(r, rp(it["subtotal"]), 13, True).pack(side="right", anchor="n")
        label(sc, "", 2).pack()
        sd = section(b, "Pilih hari & jam ambil")
        self.slot = SlotPicker(sd, self.days, hours_for)
        self.slot.pack(fill="x", padx=10, pady=(0, 12))
        places = {}
        for i in items:
            places[i["cabang_id"]] = C.BA[i["cabang_id"]]
        sp = section(b, "Lokasi pengambilan")
        for cid, addr in places.items():
            label(sp, f"{C.BR[cid]}\n{addr}", 12, color=MUT, wraplength=330, justify="left").pack(anchor="w", padx=14, pady=(0, 10))
        sa = section(b, "Proteksi & pembayaran")
        self.asr = tk.BooleanVar(value=True)
        ctk.CTkCheckBox(sa, text="Asuransi kerusakan (5%, min Rp 5.000/alat)", variable=self.asr, command=self._upd,
                        text_color=NAVY, fg_color=YEL, hover_color=YEL_D, font=font(12)).pack(anchor="w", padx=14, pady=4)
        self.pay = tk.StringVar(value=C.PAYMENTS[0])
        pm = ctk.CTkFrame(sa, fg_color="transparent")
        pm.pack(fill="x", padx=14, pady=(0, 6))
        pay_methods(pm, self.pay)
        label(sa, "Telat mengembalikan dikenai denda sebesar tarif per jam alat.", 11, color=MUT, wraplength=330,
              justify="left").pack(anchor="w", padx=14, pady=(2, 12))
        self.total, _ = total_bar(self, "", "Bayar Sekarang", self._pay)
        self._upd()

    def _upd(self):
        t = sum(i["subtotal"] + (db.asuransi_for(i["tool"], i["mode"], i["durasi"]) if self.asr.get() else 0)
                for i in self.items)
        self.total.configure(text=rp(t))

    def _pay(self):
        d, jam = self.slot.value()
        ok, msg, kode = db.checkout(self.app.user["id"], [i["id"] for i in self.items], d.strftime("%Y-%m-%d"),
                                    jam, self.asr.get(), self.pay.get())
        if not ok:
            self.app.toast(msg)
            return
        self.destroy()
        self.app.sel.clear()
        self.app.rt = "w"
        self.app.refresh_topbar()
        self.app.show("riwayat")
        InvoiceDialog(self.app, kode)


def invoice_text(inv, nama):
    L = ["=" * 40, "OMNITOOL - INVOICE " + inv["kode"], "=" * 40,
         f"Tanggal   : {inv['dibuat']}", f"Pelanggan : {nama}", f"Pembayaran: {inv['metode']}", "-" * 40]
    if inv["type"] == "jasa":
        j = inv["j"]
        L += [j["svc"][1], f"{j['durasi']} jam x {rp(j['tarif'])}", f"{j['tanggal']} {j['jam']}", j["alamat"]]
    else:
        for r in inv["lines"]:
            L += [C.name(r["tool"]), f"  {r['durasi']} {r['mode']} x {rp(r['tarif'])} = {rp(r['tarif'] * r['durasi'])}",
                  f"  {C.BR[r['cabang_id']]} - {C.BA[r['cabang_id']]}"]
            L += [f"  + perpanjang {e['n']} {e['unit']} = {rp(e['tarif'] * e['n'])}" for e in r["ext"]]
        if inv["asuransi"]:
            L.append(f"Asuransi  : {rp(inv['asuransi'])}")
        if inv["denda"]:
            L.append(f"Denda     : {rp(inv['denda'])}")
        L.append(f"Ambil     : {inv['tgl']} {inv['jam']}")
    L += ["-" * 40, f"TOTAL     : {rp(inv['total'])}"]
    return "\n".join(L)


class InvoiceDialog(Dialog):
    def __init__(self, app, kode):
        uid = app.user["id"]
        inv = db.invoice(kode, uid) if kode.startswith("INV") else db.jasa_invoice(kode, uid)
        super().__init__(app, "Invoice")
        self.inv = inv
        c = card(self.body)
        c.pack(fill="x", padx=PAD, pady=10)
        label(c, "INVOICE", 11, True, MUT).pack(anchor="w", padx=16, pady=(14, 0))
        label(c, kode, 18, True).pack(anchor="w", padx=16)
        label(c, f"{fymd(inv['dibuat'])}  •  {inv['metode']}\n{app.user['nama']}", 12, color=MUT, justify="left").pack(
            anchor="w", padx=16, pady=(0, 6))
        ctk.CTkFrame(c, height=1, fg_color=LINE).pack(fill="x", padx=16, pady=4)
        if inv["type"] == "jasa":
            j = inv["j"]
            self._line(c, f"{j['svc'][1]}\n{j['durasi']} jam × {rp(j['tarif'])}", rp(j["tarif"] * j["durasi"]))
            label(c, f"{fymd(j['tanggal'])}, {j['jam']}\n{j['alamat']}\nCabang: {C.BR[j['cabang_id']]}"
                  + (f"\nCatatan: {j['catatan']}" if j["catatan"] else ""), 12, color=MUT, justify="left",
                  wraplength=320).pack(anchor="w", padx=16, pady=4)
        else:
            for r in inv["lines"]:
                self._line(c, f"{C.name(r['tool'])}\n{r['durasi']} {r['mode']} × {rp(r['tarif'])}\n"
                              f"{C.BR[r['cabang_id']]}", rp(r["tarif"] * r["durasi"]))
                for e in r["ext"]:
                    self._line(c, f"+ Perpanjang {e['n']} {e['unit']} ({e['metode']})", rp(e["tarif"] * e["n"]), MUT, 11)
            for txt, v, col in (("Asuransi kerusakan", inv["asuransi"], MUT), ("Denda keterlambatan", inv["denda"], RED)):
                if v:
                    self._line(c, txt, rp(v), col, 12)
            box = ctk.CTkFrame(c, fg_color=YL, corner_radius=12)
            box.pack(fill="x", padx=16, pady=8)
            label(box, f"Ambil: {fymd(inv['tgl'])}, {inv['jam']}\nTunjukkan kode invoice ini ke petugas cabang.", 12,
                  color=BROWN, justify="left", wraplength=310).pack(anchor="w", padx=12, pady=8)
        ctk.CTkFrame(c, height=1, fg_color=LINE).pack(fill="x", padx=16, pady=4)
        g = ctk.CTkFrame(c, fg_color="transparent")
        g.pack(fill="x", padx=16, pady=(4, 14))
        label(g, "Total", 14).pack(side="left")
        label(g, rp(inv["total"]), 20, True).pack(side="right")
        f = self.footer()
        row = ctk.CTkFrame(f, fg_color="transparent")
        row.pack(fill="x", padx=PAD, pady=10)
        row.grid_columnconfigure((0, 1), weight=1, uniform="b")
        button(row, "Simpan (.txt)", self._save, "ghost", height=44).grid(row=0, column=0, padx=(0, 4), sticky="ew")
        button(row, "Selesai", self.destroy, height=44).grid(row=0, column=1, padx=(4, 0), sticky="ew")

    def _line(self, parent, left, right, color=NAVY, size=13):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(fill="x", padx=16, pady=4)
        label(f, left, size, color=color, justify="left", wraplength=230).pack(side="left")
        label(f, right, size, True, color).pack(side="right", anchor="n")

    def _save(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".txt", initialfile=self.inv["kode"] + ".txt",
                                            filetypes=[("Teks", "*.txt")])
        if path:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(invoice_text(self.inv, self.app.user["nama"]))
            self.app.toast("Invoice disimpan")


class InvoiceListDialog(Dialog):
    def __init__(self, app):
        super().__init__(app, "Invoice Saya")
        rows = db.invoice_list(app.user["id"])
        if not rows:
            label(self.body, "Belum ada invoice. Invoice muncul setelah Anda menyewa.", 13, color=MUT,
                  wraplength=330).pack(padx=PAD + 4, pady=24)
        for r in rows:
            c = card(self.body)
            c.pack(fill="x", padx=PAD, pady=5)
            c.grid_columnconfigure(0, weight=1)
            label(c, r["kode"], 14, True).grid(row=0, column=0, sticky="w", padx=14, pady=(10, 0))
            pill(c, "Selesai" if r["done"] else "Aktif", "#DCFCE7" if r["done"] else YL, GRN if r["done"] else BROWN).grid(
                row=0, column=1, padx=14, pady=(10, 0))
            label(c, f"{r['jenis']} • {fymd(r['dibuat'])}\n{r['info']}", 11, color=MUT, justify="left", wraplength=300).grid(
                row=1, column=0, columnspan=2, sticky="w", padx=14)
            label(c, rp(r["total"]), 14, True).grid(row=2, column=0, sticky="w", padx=14, pady=(2, 10))
            button(c, "Lihat", lambda k=r["kode"]: InvoiceDialog(app, k), "sec", height=30, width=80).grid(
                row=2, column=1, padx=14, pady=(2, 10))


# ------------------------------------------------------------------ ambil & kembalikan alat
class PickupDialog(Dialog):
    def __init__(self, app, r):
        super().__init__(app, "Ambil Alat")
        self.r = r
        t = r["tool"]
        st = db.rental_state(r)
        c = card(self.body)
        c.pack(fill="x", padx=PAD, pady=10)
        im = ctk.CTkImage(P.image(t, 200, 140), size=(200, 140))
        ctk.CTkLabel(c, image=im, text="").pack(pady=(12, 4))
        label(c, C.name(t), 17, True, wraplength=320).pack()
        label(c, f"{r['durasi']} {r['mode']}", 12, color=MUT).pack()
        box = ctk.CTkFrame(c, fg_color=NAVY, corner_radius=14)
        box.pack(fill="x", padx=16, pady=12)
        label(box, "Kode pengambilan", 11, color="#FDBA74").pack(pady=(10, 0))
        label(box, r["kode"], 20, True, "white").pack(pady=(0, 10))
        label(c, f"Jadwal ambil: {fymd(r['tgl_ambil'])}, {r['jam_ambil']}\n{C.BR[r['cabang_id']]}\n{C.BA[r['cabang_id']]}", 12,
              color=MUT, wraplength=320, justify="center").pack(pady=(0, 6))
        self.ok_v = tk.BooleanVar(value=False)
        if st["can_pickup"]:
            ctk.CTkCheckBox(c, text="Alat sudah saya terima & cek kondisinya", variable=self.ok_v, command=self._chk,
                            text_color=NAVY, fg_color=YEL, hover_color=YEL_D, font=font(12)).pack(anchor="w", padx=16, pady=(4, 14))
        else:
            label(c, st["label"] + ".", 13, True, RED, wraplength=320).pack(pady=(0, 14))
        f = self.footer()
        self.btn = button(f, "Konfirmasi Pengambilan", self._go, height=46, state="disabled")
        self.btn.pack(fill="x", padx=PAD, pady=10)

    def _chk(self):
        self.btn.configure(state="normal" if self.ok_v.get() else "disabled")

    def _go(self):
        ok, msg = db.pickup(self.r["id"], self.app.user["id"])
        self.app.toast(msg)
        self.destroy()
        if ok:
            self.app.rt = "p"
            self.app.show("riwayat")


class ReturnDialog(Dialog):
    def __init__(self, app, r):
        super().__init__(app, "Kembalikan Alat")
        self.r = r
        t = r["tool"]
        st = db.rental_state(r)
        c = card(self.body)
        c.pack(fill="x", padx=PAD, pady=10)
        im = ctk.CTkImage(P.image(t, 200, 140), size=(200, 140))
        ctk.CTkLabel(c, image=im, text="").pack(pady=(12, 4))
        label(c, C.name(t), 17, True, wraplength=320).pack()
        label(c, f"Kembalikan ke {C.BR[r['cabang_id']]}\n{C.BA[r['cabang_id']]}", 12, color=MUT, wraplength=320,
              justify="center").pack(pady=4)
        late = st["late"]
        box = ctk.CTkFrame(c, fg_color="#FEE2E2" if late else "#DCFCE7", corner_radius=14)
        box.pack(fill="x", padx=16, pady=10)
        label(box, st["label"], 14, True, RED if late else GRN).pack(pady=(10, 0))
        label(box, f"Denda {rp(st['denda'])}" if late else "Tepat waktu, tanpa denda", 13, True,
              RED if late else GRN).pack(pady=(0, 10))
        self.ok_v = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(c, text="Alat & kelengkapannya sudah saya serahkan", variable=self.ok_v, command=self._chk,
                        text_color=NAVY, fg_color=YEL, hover_color=YEL_D, font=font(12)).pack(anchor="w", padx=16, pady=(4, 14))
        f = self.footer()
        self.btn = button(f, "Konfirmasi Pengembalian", self._go, height=46, state="disabled")
        self.btn.pack(fill="x", padx=PAD, pady=10)

    def _chk(self):
        self.btn.configure(state="normal" if self.ok_v.get() else "disabled")

    def _go(self):
        ok, denda = db.return_item(self.r["id"], self.app.user["id"])
        self.destroy()
        if ok:
            self.app.rt = "s"
            self.app.show("riwayat")
            InvoiceDialog(self.app, self.r["kode"])


class ExtendDialog(Dialog):
    def __init__(self, app, rental):
        super().__init__(app, "Perpanjang Sewa")
        self.r, self.t, self.unit = rental, rental["tool"], "jam"
        b = self.body
        c = section(b, C.name(self.t))
        label(c, f"Sewa saat ini {rental['durasi']} {rental['mode']}" + "".join(f" + {e['n']} {e['unit']}" for e in rental["ext"]),
              12, color=MUT).pack(anchor="w", padx=14)
        label(c, f"Jam {rp(self.t['j'])}  •  Hari {rp(self.t['h'])}  •  Bulan {rp(self.t['b'])}", 12, True).pack(
            anchor="w", padx=14, pady=(4, 12))
        d = section(b, "Tambah durasi")
        seg(d, ["Jam", "Hari", "Bulan"], "Jam", self._unit).pack(fill="x", padx=14, pady=(0, 8))
        self.step = Stepper(d, 1, 1, C.MAX_DURASI["jam"], lambda v: self._upd())
        self.step.pack(anchor="w", padx=14)
        self.newend = label(d, "", 12, color=MUT)
        self.newend.pack(anchor="w", padx=14, pady=(6, 12))
        p = section(b, "Pembayaran")
        self.pay = tk.StringVar(value=C.PAYMENTS[0])
        pm = ctk.CTkFrame(p, fg_color="transparent")
        pm.pack(fill="x", padx=14, pady=(0, 12))
        for m in C.PAYMENTS:
            ctk.CTkRadioButton(pm, text=m, variable=self.pay, value=m, text_color=NAVY, fg_color=YEL, hover_color=YEL_D,
                               font=font(13)).pack(anchor="w", pady=4)
        self.total, _ = total_bar(self, "", "Bayar Perpanjangan", self._pay)
        self._upd()

    def _unit(self, v):
        self.unit = v.lower()
        self.step.limits(1, C.MAX_DURASI[self.unit])
        self.step.set(1)

    def _upd(self):
        self.total.configure(text=rp(C.tarif(self.t, self.unit) * self.step.v))
        if self.r["status"] == db.ST_P:
            end = datetime.strptime(self.r["waktu_akhir"], db.FMT) + db.delta(self.unit, self.step.v)
            self.newend.configure(text="Batas baru: " + fdt(end))

    def _pay(self):
        db.extend(self.r["id"], self.app.user["id"], self.unit, self.step.v, self.pay.get())
        self.destroy()
        self.app.toast("Perpanjangan dibayar")
        self.app.show("riwayat")
        InvoiceDialog(self.app, self.r["kode"])


# ------------------------------------------------------------------ tenaga ahli (terpisah dari alat)
class JasaDialog(Dialog):
    def __init__(self, app, svc):
        super().__init__(app, "Pesan Tenaga Ahli")
        self.s, self.cab_i = svc, app.cab
        self.days = [datetime.now() + timedelta(days=i) for i in range(1, 8)]
        b = self.body
        c = section(b, svc[1])
        label(c, svc[4], 12, color=MUT, wraplength=330, justify="left").pack(anchor="w", padx=14)
        label(c, f"{rp(svc[2])}/jam  •  minimal {svc[3]} jam", 13, True).pack(anchor="w", padx=14, pady=(4, 12))
        sc = section(b, "Cabang yang melayani")
        self.cab_btn = ctk.CTkButton(sc, text="", image=icon("pin", BROWN, 18), compound="left", anchor="w", height=42,
                                     corner_radius=12, fg_color=YL, hover_color=YL_D, text_color=NAVY, font=font(13, True),
                                     command=lambda: BranchDialog(app, self._cab, self.cab_i))
        self.cab_btn.pack(fill="x", padx=14, pady=(0, 12))
        self._cab(self.cab_i)
        sd = section(b, "Pilih hari & jam mulai")
        self.slot = SlotPicker(sd, self.days, lambda d: [f"{h:02d}.00" for h in range(8, 17)])
        self.slot.pack(fill="x", padx=10, pady=(0, 12))
        sa = section(b, "Detail pekerjaan")
        self.al = entry(sa, "Alamat pengerjaan (mis. Apartemen X tower B no. 12)")
        self.al.pack(fill="x", padx=14, pady=4)
        self.cat = entry(sa, "Catatan pekerjaan (opsional)")
        self.cat.pack(fill="x", padx=14, pady=(4, 6))
        row = ctk.CTkFrame(sa, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=(4, 12))
        label(row, "Durasi", 13, True).pack(side="left", padx=(0, 10))
        self.step = Stepper(row, svc[3], svc[3], 12, lambda v: self.total.configure(text=rp(v * svc[2])))
        self.step.pack(side="left")
        label(row, "jam", 13, color=MUT).pack(side="left", padx=4)
        sp = section(b, "Pembayaran")
        self.pay = tk.StringVar(value=C.PAYMENTS[0])
        pm = ctk.CTkFrame(sp, fg_color="transparent")
        pm.pack(fill="x", padx=14, pady=(0, 12))
        for m in C.PAYMENTS:
            ctk.CTkRadioButton(pm, text=m, variable=self.pay, value=m, text_color=NAVY, fg_color=YEL, hover_color=YEL_D,
                               font=font(13)).pack(anchor="w", pady=4)
        self.total, _ = total_bar(self, rp(svc[3] * svc[2]), "Pesan & Bayar", self._go)

    def _cab(self, i):
        self.cab_i = i
        self.cab_btn.configure(text="  " + C.BR[i])

    def _go(self):
        d, jam = self.slot.value()
        ok, msg, kode = db.jasa_book(self.app.user["id"], self.s[0], self.cab_i, d.strftime("%Y-%m-%d"), jam,
                                     self.step.v, self.al.get(), self.cat.get(), self.pay.get())
        if not ok:
            self.app.toast(msg)
            return
        self.destroy()
        self.app.rt = "j"
        self.app.show("riwayat")
        InvoiceDialog(self.app, kode)


# ------------------------------------------------------------------ foto produk
class PhotoDialog(Dialog):
    def __init__(self, app):
        super().__init__(app, "Foto Produk")
        cfg = P.load_config()
        c = card(self.body)
        c.pack(fill="x", padx=PAD, pady=10)
        self.photo_lbl = label(c, "", 14, True)
        self.photo_lbl.pack(anchor="w", padx=16, pady=(14, 4))
        self._count()
        label(c, "Foto asli diunduh lewat Google Custom Search API (pencarian gambar) memakai kunci milik Anda. "
                 "Buat API key dan Search Engine ID (cx) dengan 'Image search' aktif; kuota gratis 100 permintaan/hari. "
                 "Foto manual: taruh di folder foto dengan nama sesuai photos/DAFTAR_FOTO.txt.", 12, color=MUT,
              wraplength=320, justify="left").pack(anchor="w", padx=16, pady=4)
        self.key_e = entry(c, "Google API key", show="*")
        self.key_e.pack(fill="x", padx=16, pady=4)
        self.cx_e = entry(c, "Search Engine ID (cx)")
        self.cx_e.pack(fill="x", padx=16, pady=4)
        if cfg["key"]:
            self.key_e.insert(0, cfg["key"])
        if cfg["cx"]:
            self.cx_e.insert(0, cfg["cx"])
        self.dl_btn = button(c, "Simpan & Unduh Foto", self._start, height=42)
        self.dl_btn.pack(fill="x", padx=16, pady=(8, 4))
        button(c, "Buka Folder Foto", self._open, "sec", height=38).pack(fill="x", padx=16, pady=4)
        self.msg = label(c, "", 12, color=MUT, wraplength=320, justify="left")
        self.msg.pack(anchor="w", padx=16, pady=(4, 14))

    def _count(self):
        n = P.available()
        self.photo_lbl.configure(text=f"{n} dari {len(C.TOOLS)} alat punya foto asli",
                                 text_color=GRN if n == len(C.TOOLS) else BROWN)

    def _open(self):
        try:
            if sys.platform.startswith("win"):
                os.startfile(P.USER_DIR)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", P.USER_DIR])
            else:
                subprocess.Popen(["xdg-open", P.USER_DIR])
        except Exception:
            self.app.toast(P.USER_DIR)

    def _start(self):
        key, cx = self.key_e.get().strip(), self.cx_e.get().strip()
        if not (key and cx):
            self.app.toast("Isi API key dan Search Engine ID dulu")
            return
        P.save_config(key, cx)
        self.dl_btn.configure(state="disabled")
        self.fq = queue.Queue()

        def work():
            P.fetch_all(key, cx, lambda i, n, name, ok, msg: self.fq.put(("p", i, n, name, ok, msg)))
            self.fq.put(("done",))
        threading.Thread(target=work, daemon=True).start()
        self.after(200, self._poll)

    def _poll(self):
        done = False
        try:
            while True:
                m = self.fq.get_nowait()
                if m[0] == "done":
                    done = True
                else:
                    self.msg.configure(text=f"{m[1]}/{m[2]}  {m[3]}  {'OK' if m[4] else 'gagal: ' + m[5]}")
        except queue.Empty:
            pass
        except tk.TclError:
            return
        if done:
            P.clear_cache()
            self.dl_btn.configure(state="normal")
            self._count()
            self.app.toast("Selesai mengunduh foto")
        else:
            self.after(200, self._poll)
