import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import customtkinter as ctk
from tkinter import messagebox
import database as db
import assets_ui as ui
from pelanggan import PelangganDashboard
from admin import AdminDashboard

ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("blue")

NAVY = "#0F294A"
ORANGE = "#F97316"
ORANGE_HOVER = "#EA580C"


class OmniToolApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        db.init_db()

        self.title("OMNITOOL - Rentals & Home Services")
        self.geometry("1020x740")
        self.minsize(560, 680)

        self.active_frame = None
        self.show_login_page()

    def switch_frame(self, new_frame):
        if self.active_frame is not None:
            self.active_frame.destroy()
        self.active_frame = new_frame
        self.active_frame.pack(fill="both", expand=True)

    # =========================================================================
    # HALAMAN LOGIN (SESUAI HALAMAN 1 PDF + LOGO ASLI)
    # =========================================================================
    def show_login_page(self):
        container = ctk.CTkFrame(self, fg_color="#E2E8F0")

        card = ctk.CTkFrame(
            container, width=420, height=580, corner_radius=24,
            fg_color="white", border_width=2, border_color="#CBD5E1"
        )
        card.place(relx=0.5, rely=0.5, anchor="center")
        card.pack_propagate(False)

        # Logo Resmi OmniTool dari File Gambar Anda
        logo_img = ui.get_official_logo(size=(310, 95))
        if logo_img:
            ctk.CTkLabel(card, text="", image=logo_img).pack(pady=(45, 25))
        else:
            ctk.CTkLabel(card, text="OMNITOOL", font=ctk.CTkFont(size=28, weight="bold"), text_color=NAVY).pack(pady=(45, 0))
            ctk.CTkLabel(card, text="RENTALS & HOME SERVICES", font=ctk.CTkFont(size=11, weight="bold"), text_color=ORANGE).pack(pady=(0, 25))

        ctk.CTkLabel(card, text="Login", font=ctk.CTkFont(size=22, weight="bold"), text_color=NAVY).pack(anchor="w", padx=35)
        ctk.CTkLabel(card, text="Masuk untuk melanjutkan", font=ctk.CTkFont(size=12), text_color="#64748B").pack(anchor="w", padx=35, pady=(0, 18))

        user_entry = ctk.CTkEntry(card, placeholder_text="Username / Email", width=350, height=42, corner_radius=12)
        user_entry.pack(padx=35, pady=6)

        pass_entry = ctk.CTkEntry(card, placeholder_text="Password", show="*", width=350, height=42, corner_radius=12)
        pass_entry.pack(padx=35, pady=6)

        def do_login():
            user = db.login_user(user_entry.get().strip(), pass_entry.get().strip())
            if not user:
                messagebox.showerror("Login Gagal", "Username atau Password salah!")
                return
            if user["role"] == "admin":
                self.switch_frame(AdminDashboard(self, user, self.show_login_page))
            else:
                self.switch_frame(PelangganDashboard(self, user, self.show_login_page))

        ctk.CTkButton(
            card, text="Login", width=350, height=44, corner_radius=12,
            fg_color=NAVY, hover_color="#1E3A8A",
            font=ctk.CTkFont(size=14, weight="bold"), command=do_login
        ).pack(padx=35, pady=(18, 10))

        ctk.CTkButton(
            card, text="Daftar Akun", width=350, height=36, fg_color="transparent",
            text_color=ORANGE, hover_color="#FFF7ED",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.show_register_page
        ).pack(padx=35, pady=(0, 15))

        ctk.CTkLabel(
            card,
            text="Akun Uji Coba:\nPelanggan: alexa / 123   |   Admin CRUD: admin / admin123",
            font=ctk.CTkFont(size=11), text_color="#64748B"
        ).pack(side="bottom", pady=20)

        self.switch_frame(container)

    def show_register_page(self):
        container = ctk.CTkFrame(self, fg_color="#E2E8F0")
        card = ctk.CTkFrame(container, width=420, height=540, corner_radius=24, fg_color="white", border_width=2, border_color="#CBD5E1")
        card.place(relx=0.5, rely=0.5, anchor="center")
        card.pack_propagate(False)

        ctk.CTkLabel(card, text="Daftar Akun Baru", font=ctk.CTkFont(size=20, weight="bold"), text_color=NAVY).pack(pady=(35, 18))

        nama_e = ctk.CTkEntry(card, placeholder_text="Nama Lengkap", width=350, height=40)
        nama_e.pack(padx=35, pady=6)
        hp_e = ctk.CTkEntry(card, placeholder_text="Nomor HP", width=350, height=40)
        hp_e.pack(padx=35, pady=6)
        user_e = ctk.CTkEntry(card, placeholder_text="Username", width=350, height=40)
        user_e.pack(padx=35, pady=6)
        pass_e = ctk.CTkEntry(card, placeholder_text="Password", show="*", width=350, height=40)
        pass_e.pack(padx=35, pady=6)

        def do_reg():
            ok, msg = db.register_user(user_e.get().strip(), pass_e.get().strip(), nama_e.get().strip(), hp_e.get().strip())
            if ok:
                messagebox.showinfo("Berhasil", msg)
                self.show_login_page()
            else:
                messagebox.showerror("Gagal", msg)

        ctk.CTkButton(card, text="Daftar Sekarang", width=350, height=42, fg_color=ORANGE, hover_color=ORANGE_HOVER, font=ctk.CTkFont(weight="bold"), command=do_reg).pack(padx=35, pady=(18, 8))
        ctk.CTkButton(card, text="← Kembali ke Login", width=350, height=34, fg_color="transparent", text_color=NAVY, command=self.show_login_page).pack(padx=35)

        self.switch_frame(container)


if __name__ == "__main__":
    app = OmniToolApp()
    app.mainloop()