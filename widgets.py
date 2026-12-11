"""Tema OmniTool (oranye & navy, mengikuti prototipe HP) dan komponen UI.

Aplikasi berbentuk HP: satu kolom, halaman penuh (Dialog = layar penuh yang menumpuk di atas
halaman utama, tombol kembali di kiri atas), navigasi bawah, tombol aksi menempel di bawah.
"""
import sys

import customtkinter as ctk

NAVY, YEL, YEL_D, CREAM, YL = "#0F294A", "#F97316", "#EA580C", "#F8FAFC", "#FFF7ED"
YL_D = "#FFEDD5"
MUT, RED, GRN, LINE, BROWN = "#64748B", "#DC2626", "#16A34A", "#E2E8F0", "#C2410C"
BL = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
HR = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
PHONE_W = 400


def rp(n):
    return "Rp " + f"{int(round(n)):,}".replace(",", ".")


def fday(d):
    return f"{HR[d.weekday()]}, {d.day} {BL[d.month - 1]} {d.year}"


def fdt(d):
    return f"{d.day} {BL[d.month - 1]} {d.year}, {d.strftime('%H.%M')}"


def fymd(s):
    """'2026-12-09' -> '9 Des 2026'; '2026-12-09 07:12:32' -> '9 Des 2026, 07.12'"""
    from datetime import datetime
    try:
        d = datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S") if len(s) > 10 else datetime.strptime(s, "%Y-%m-%d")
        return fdt(d) if len(s) > 10 else f"{d.day} {BL[d.month - 1]} {d.year}"
    except Exception:
        return s


def font(size=13, bold=False):
    return ctk.CTkFont(size=size, weight="bold" if bold else "normal")


def label(parent, text="", size=13, bold=False, color=NAVY, **kw):
    return ctk.CTkLabel(parent, text=text, font=font(size, bold), text_color=color, **kw)


def button(parent, text, cmd=None, kind="pri", **kw):
    st = {"pri": dict(fg_color=YEL, hover_color=YEL_D, text_color="white"),
          "navy": dict(fg_color=NAVY, hover_color="#1E3A8A", text_color="white"),
          "sec": dict(fg_color=YL, hover_color=YL_D, text_color=BROWN),
          "ghost": dict(fg_color="white", hover_color=YL, text_color=NAVY, border_width=1, border_color=LINE),
          "danger": dict(fg_color="transparent", hover_color="#FEE2E2", text_color=RED)}[kind]
    st.update(height=38, corner_radius=12, font=font(13, True))
    st.update(kw)
    return ctk.CTkButton(parent, text=text, command=cmd, **st)


def card(parent, **kw):
    return ctk.CTkFrame(parent, fg_color="white", corner_radius=16, border_width=1, border_color=LINE, **kw)


def seg(parent, values, cur, cmd, **kw):
    kw.setdefault("height", 34)
    s = ctk.CTkSegmentedButton(parent, values=values, command=cmd, fg_color=YL, selected_color=YEL,
                               selected_hover_color=YEL_D, unselected_color=YL, unselected_hover_color=YL_D,
                               text_color=NAVY, font=font(12, True), corner_radius=12, **kw)
    s.set(cur)
    return s


def chip(parent, text, active, cmd, **kw):
    kw.setdefault("height", 32)
    kw.setdefault("width", 10)
    return ctk.CTkButton(parent, text=text, command=cmd, corner_radius=12, font=font(11, True),
                         fg_color=NAVY if active else "white", hover_color="#1E3A8A" if active else YL,
                         text_color="white" if active else NAVY, border_width=1,
                         border_color=NAVY if active else LINE, **kw)


def entry(parent, placeholder="", **kw):
    kw.setdefault("height", 42)
    return ctk.CTkEntry(parent, placeholder_text=placeholder, corner_radius=12, fg_color="white",
                        border_color=LINE, text_color=NAVY, font=font(13), **kw)


def pill(parent, text, bg=YL, fg=BROWN):
    return ctk.CTkLabel(parent, text=f" {text} ", font=font(11, True), text_color=fg, fg_color=bg, corner_radius=8)


class SmoothScrollableFrame(ctk.CTkScrollableFrame):
    """Bingkai gulir. Roda mouse & geser-di-layar ditangani satu pengendali global (enable_screen_scroll),
    jadi scroll berfungsi di mana pun kursor berada di dalam layar, bukan hanya di bilah scroll kanan."""

    def _mouse_wheel_all(self, event):      # pengendali bawaan CustomTkinter dimatikan (diganti yang global)
        return


_DRAG = {"on": False, "moved": False, "y0": 0, "y": 0, "acc": 0.0, "canvas": None}
_NO_DRAG = ("Entry", "Text", "Scrollbar", "Listbox", "Scale", "TCombobox", "Spinbox")
_installed = []


def _resolve(root, w):
    if isinstance(w, str):
        try:
            return root.nametowidget(w)
        except Exception:
            return None
    return w


def _canvas_of(w):
    """Kanvas bingkai gulir terdekat di atas widget ini (None jika widget bukan bagian dari area gulir)."""
    while w is not None:
        if isinstance(w, ctk.CTkScrollableFrame):
            return w._parent_canvas
        w = getattr(w, "master", None)
    return None


def _scroll_px(canvas, px):
    try:
        if not canvas.winfo_exists():
            return
        inc = int(float(canvas.cget("yscrollincrement"))) or 1
        _DRAG["acc"] += px / inc
        n = int(_DRAG["acc"])
        if n:
            _DRAG["acc"] -= n
            canvas.yview_scroll(n, "units")
    except Exception:
        pass


def enable_screen_scroll(root):
    """Pasang sekali: roda mouse/touchpad + tarik layar ke atas/bawah (seperti HP) di seluruh area halaman."""
    if _installed:
        return
    _installed.append(root)

    def wheel(e):
        w = _resolve(root, e.widget)
        if w is not None and w.winfo_class() in ("Text", "Listbox"):
            return
        canvas = _canvas_of(w)
        if canvas is None:
            return
        num = getattr(e, "num", 0)
        if num == 4:
            px = -90
        elif num == 5:
            px = 90
        elif sys.platform == "darwin":
            px = -e.delta * 10
        else:
            px = -e.delta * 0.75            # satu "klik" roda (120) = 90 piksel; touchpad halus ikut proporsional
        _DRAG["acc"] = 0.0
        _scroll_px(canvas, px)

    def press(e):
        w = _resolve(root, e.widget)
        canvas = _canvas_of(w)
        on = canvas is not None
        try:
            if w.winfo_class() in _NO_DRAG:
                on = False
        except Exception:
            on = False
        _DRAG.update(on=on, moved=False, y0=e.y_root, y=e.y_root, acc=0.0, canvas=canvas)

    def motion(e):
        if not _DRAG["on"]:
            return
        if not _DRAG["moved"]:
            if abs(e.y_root - _DRAG["y0"]) < 6:
                return
            _DRAG["moved"] = True
        _scroll_px(_DRAG["canvas"], _DRAG["y"] - e.y_root)
        _DRAG["y"] = e.y_root

    def release(e):
        _DRAG["on"] = False

    root.bind_all("<MouseWheel>", wheel, add="+")
    root.bind_all("<Button-4>", wheel, add="+")
    root.bind_all("<Button-5>", wheel, add="+")
    root.bind_all("<ButtonPress-1>", press, add="+")
    root.bind_all("<B1-Motion>", motion, add="+")
    root.bind_all("<ButtonRelease-1>", release, add="+")


def tap(widget, fn):
    """Klik via lepas-tombol: tidak terpicu bila pengguna sedang menggeser layar."""
    widget.bind("<ButtonRelease-1>", lambda e: None if _DRAG["moved"] else fn(), add="+")


class Stepper(ctk.CTkFrame):
    def __init__(self, parent, value=1, vmin=1, vmax=24, cmd=None):
        super().__init__(parent, fg_color="transparent")
        self.v, self.min, self.max, self.cmd = value, vmin, vmax, cmd
        button(self, "−", lambda: self.add(-1), "sec", width=34, height=34, corner_radius=17).pack(side="left")
        self.l = label(self, str(value), 15, True, width=38)
        self.l.pack(side="left", padx=2)
        button(self, "+", lambda: self.add(1), "sec", width=34, height=34, corner_radius=17).pack(side="left")

    def add(self, d):
        self.set(max(self.min, min(self.max, self.v + d)))

    def set(self, v):
        self.v = v
        self.l.configure(text=str(v))
        if self.cmd:
            self.cmd(v)

    def limits(self, vmin, vmax):
        self.min, self.max = vmin, vmax


class SlotPicker(ctk.CTkFrame):
    """Pilih hari (kartu 7 hari) dan jam (grid), seperti layar 'Pilih Hari & Waktu' di prototipe."""

    def __init__(self, parent, days, hours_fn):
        super().__init__(parent, fg_color="transparent")
        self.days, self.hours_fn, self.di, self.hour = days, hours_fn, 0, None
        self.row = ctk.CTkFrame(self, fg_color="transparent")
        self.row.pack(fill="x")
        for c in range(len(days)):
            self.row.grid_columnconfigure(c, weight=1, uniform="d")
        self.grid_f = ctk.CTkFrame(self, fg_color="transparent")
        self.grid_f.pack(fill="x", pady=(8, 0))
        self._render()

    def _render(self):
        for w in self.row.winfo_children():
            w.destroy()
        for i, d in enumerate(self.days):
            on = i == self.di
            ctk.CTkButton(self.row, text=f"{HR[d.weekday()]}\n{d.day}\n{BL[d.month - 1]}", height=62, width=10,
                          corner_radius=10, font=font(11, True), border_width=1,
                          fg_color=NAVY if on else "white", hover_color=NAVY if on else YL,
                          text_color="white" if on else NAVY, border_color=NAVY if on else LINE,
                          command=lambda i=i: self._pick_day(i)).grid(row=0, column=i, padx=2, sticky="ew")
        for w in self.grid_f.winfo_children():
            w.destroy()
        hs = self.hours_fn(self.days[self.di])
        if self.hour not in hs:
            self.hour = hs[0] if hs else None
        for c in range(4):
            self.grid_f.grid_columnconfigure(c, weight=1, uniform="h")
        for i, h in enumerate(hs):
            on = h == self.hour
            ctk.CTkButton(self.grid_f, text=h, height=36, corner_radius=10, font=font(12, True), border_width=1,
                          fg_color=YEL if on else "white", hover_color=YEL_D if on else YL,
                          text_color="white" if on else NAVY, border_color=YEL if on else LINE,
                          command=lambda h=h: self._pick_hour(h)).grid(row=i // 4, column=i % 4, padx=3, pady=3, sticky="ew")

    def _pick_day(self, i):
        self.di = i
        self._render()

    def _pick_hour(self, h):
        self.hour = h
        self._render()

    def value(self):
        return self.days[self.di], self.hour


class Dialog(ctk.CTkFrame):
    """Layar penuh di atas halaman utama (bukan jendela terpisah). Tutup dengan tombol kembali."""

    def __init__(self, app, title, w=0, h=0):
        super().__init__(app, fg_color=CREAM, corner_radius=0)
        self.app = app
        self.place(x=0, y=0, relwidth=1, relheight=1)
        self.lift()
        head = ctk.CTkFrame(self, fg_color="white", height=56, corner_radius=0)
        head.pack(fill="x")
        head.pack_propagate(False)
        from icons import icon
        ctk.CTkButton(head, text="", image=icon("back", NAVY, 22), width=44, height=40, fg_color="transparent",
                      hover_color=YL, corner_radius=20, command=self.close).pack(side="left", padx=(8, 4))
        label(head, title, 16, True, wraplength=300, anchor="w").pack(side="left", fill="x", expand=True)
        self.body = SmoothScrollableFrame(self, fg_color=CREAM, corner_radius=0)
        self.body.pack(fill="both", expand=True)
        self._foot = None

    def footer(self):
        """Bilah aksi yang menempel di bawah layar (tombol utama selalu terlihat)."""
        if self._foot is None:
            self._foot = ctk.CTkFrame(self, fg_color="white", corner_radius=0, border_width=1, border_color=LINE)
            self._foot.pack(side="bottom", fill="x", before=self.body._parent_frame)
        return self._foot

    def close(self):
        self.destroy()
