"""Uji scroll (roda mouse + geser layar) dan fitur Tanya AI (offline + OpenAI palsu).
Jalankan:  xvfb-run python tests/test_scroll_ai.py   (Linux)  atau  python tests/test_scroll_ai.py  (ada layar)"""
import http.server, json, os, socketserver, sys, tempfile, threading, time
home = tempfile.mkdtemp(); os.environ["OMNITOOL_HOME"] = home
os.environ.pop("OPENAI_API_KEY", None)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT); os.makedirs("shots", exist_ok=True)
import app as A, db, catalog as C, dialogs as D, ai_assistant as AI, widgets as W

a = A.App()
def pump(n=8, s=0.0):
    for _ in range(n): a.update_idletasks(); a.update(); time.sleep(s)
def shot(name):
    from PIL import ImageGrab; pump()
    x, y, w, h = a.winfo_rootx(), a.winfo_rooty(), a.winfo_width(), a.winfo_height()
    ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).crop((x, y, x + w, y + h)).save(f"shots/{name}.png")
def dialogs(): return [w for w in a.winfo_children() if isinstance(w, D.Dialog)]
def close_all():
    for w in dialogs(): w.destroy()
    pump()
ok = lambda c, m: (print(("OK   " if c else "GAGAL"), m), c or sys.exit(1))

# ---------------------------------------------------------------- scroll
pump(); canvas = a.page._parent_canvas
def y(): return canvas.yview()[0]
card = a.holder.winfo_children()[0]; target = card.winfo_children()[-1]       # widget di dalam kartu alat
y0 = y(); target.event_generate("<MouseWheel>", delta=-120, x=5, y=5); pump()
ok(y() > y0, f"roda mouse di atas kartu menggulir halaman ({y0:.3f} -> {y():.3f})")
y1 = y(); target.event_generate("<MouseWheel>", delta=120, x=5, y=5); pump()
ok(y() < y1, "roda ke atas menggulir kembali")
canvas.yview_moveto(0); pump(); y0 = y()
lbl = a.lbl_addr
lbl.event_generate("<ButtonPress-1>", x=3, y=3, rooty=500); lbl.event_generate("<B1-Motion>", x=3, y=3, rooty=380)
lbl.event_generate("<B1-Motion>", x=3, y=3, rooty=300); lbl.event_generate("<ButtonRelease-1>", x=3, y=3, rooty=300); pump()
ok(y() > y0 and W._DRAG["moved"], f"geser layar ke atas menggulir halaman ({y0:.3f} -> {y():.3f})")
# klik biasa membuka detail, geser dari gambar tidak
img = [w for w in card.winfo_children() if "CTkLabel" in w.__class__.__name__][0]._label    # label bagian dalam = yang diklik pengguna
n = len(dialogs()); img.event_generate("<ButtonPress-1>", x=3, y=3, rooty=400); img.event_generate("<B1-Motion>", x=3, y=3, rooty=330)
img.event_generate("<ButtonRelease-1>", x=3, y=3, rooty=330); pump()
ok(len(dialogs()) == n, "geser yang dimulai dari gambar alat TIDAK membuka detail")
img.event_generate("<ButtonPress-1>", x=3, y=3, rooty=400); img.event_generate("<ButtonRelease-1>", x=3, y=3, rooty=400); pump()
ok(len(dialogs()) == n + 1, "klik biasa pada gambar tetap membuka detail"); close_all()
# kolom pencarian: menggeser dari kolom teks tidak menggulir
canvas.yview_moveto(0); pump(); y0 = y()
inner = a.q_entry._entry
inner.event_generate("<ButtonPress-1>", x=3, y=3, rooty=500); inner.event_generate("<B1-Motion>", x=3, y=3, rooty=300)
inner.event_generate("<ButtonRelease-1>", x=3, y=3, rooty=300); pump()
ok(y() == y0, "geser dari kolom teks tidak menggulir (seleksi teks tetap bisa)")
# dialog: roda menggulir dialog, bukan halaman di belakangnya
a.show("home"); pump(); canvas = a.page._parent_canvas; page_y = canvas.yview()[0]
d = D.AIAssistantDialog(a); pump()
for i in range(12): d._message("pesan percobaan nomor %d " % i + "isi " * 12, "assistant")
pump(); dc = d.body._parent_canvas; dy0 = dc.yview()[0]
d.messages.winfo_children()[-1].event_generate("<MouseWheel>", delta=-120, x=5, y=5); pump()
ok(dc.yview()[0] > dy0 and a.page._parent_canvas.yview()[0] == page_y, "roda di dialog menggulir dialog, bukan halaman belakang"); close_all()

# ---------------------------------------------------------------- AI offline
for q, must in (("bersihkan sofa bernoda", "Bissell"), ("pasang rak di dinding", "Bosch"), ("perlengkapan bayi", "Medela"),
                ("proyektor untuk presentasi", "Epson"), ("rekam video vlog", "Sony")):
    r = AI.ask(q); names = " ".join(C.name(C.TOOL[i]) for i in r["tool_ids"])
    ok(r["source"] == "offline" and r["answer"] and must in names, f"offline '{q}' -> {names}")
for q, kw in (("bagaimana cara mengembalikan alat?", "Kembalikan"), ("kalau telat kena denda berapa", "denda"),
              ("apa itu perpanjang", "Perpanjang"), ("halo", "Halo"), ("zzzz qqqq", "belum menemukan")):
    r = AI.ask(q); ok(kw.lower() in r["answer"].lower(), f"offline '{q}' menjawab")

# ---------------------------------------------------------------- AI via OpenAI palsu
MODE = {"m": "ok"}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *x): pass
    def _send(self, code, obj):
        b = json.dumps(obj).encode(); self.send_response(code); self.send_header("Content-Type", "application/json")
        self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        self._send(200 if self.headers.get("Authorization") == "Bearer sk-good" else 401, {"data": []})
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        m = MODE["m"]
        if m == "401": return self._send(401, {"error": {"message": "bad key"}})
        if m == "quota": return self._send(429, {"error": {"message": "You exceeded your current quota", "code": "insufficient_quota"}})
        if m == "newparam" and "max_tokens" in body:
            return self._send(400, {"error": {"message": "Unsupported parameter: 'max_tokens'. Use 'max_completion_tokens'."}})
        content = {"ok": json.dumps({"answer": "Gunakan Bissell Little Green untuk sofa.", "tool_ids": [11, 999, "x"]}),
                   "plain": "Ini jawaban teks biasa tanpa JSON.", "newparam": json.dumps({"answer": "Berhasil setelah retry.", "tool_ids": []})}[m]
        self._send(200, {"choices": [{"message": {"content": content}}]})
srv = socketserver.TCPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
AI.API = f"http://127.0.0.1:{srv.server_address[1]}"; os.environ["OPENAI_API_KEY"] = "sk-good"
r = AI.ask("sofa saya bernoda"); ok(r["source"] == "openai" and r["tool_ids"] == [11], f"OpenAI: jawaban + id valid saja {r['tool_ids']}")
MODE["m"] = "plain"; r = AI.ask("apa saja"); ok(r["source"] == "openai" and "teks biasa" in r["answer"], "OpenAI membalas teks biasa tetap ditampilkan")
MODE["m"] = "newparam"; r = AI.ask("tes"); ok("retry" in r["answer"] and r["source"] == "openai", "parameter max_completion_tokens otomatis dicoba ulang")
MODE["m"] = "401"; r = AI.ask("bersihkan sofa"); ok(r["source"] == "offline" and "tidak valid" in r["note"] and r["tool_ids"], "kunci salah -> jawaban offline + alasan")
MODE["m"] = "quota"; r = AI.ask("bersihkan sofa"); ok("Saldo" in r["note"] and r["answer"], "saldo habis -> alasan jelas + tetap menjawab")
AI.API = "http://127.0.0.1:1"; r = AI.ask("bersihkan sofa"); ok(r["source"] == "offline" and "Tidak dapat menghubungi" in r["note"], "tanpa internet -> tetap menjawab")
AI.API = f"http://127.0.0.1:{srv.server_address[1]}"; MODE["m"] = "ok"
# dialog end-to-end
d = D.AIAssistantDialog(a, "sofa saya bernoda")
for _ in range(60):
    pump(2, 0.05)
    if len(d.messages.winfo_children()) > 4: break
texts = [w.cget("text") for w in d.messages.winfo_children() if "CTkLabel" in w.__class__.__name__]
ok(any("Bissell" in t for t in texts), "dialog menampilkan jawaban AI"); shot("22_tanya_ai_jawaban"); close_all()
# dialog pengaturan kunci
os.environ.pop("OPENAI_API_KEY"); k = D.AIKeyDialog(a); k.key.insert(0, "sk-good"); k._save()
for _ in range(40):
    pump(2, 0.05)
    if os.path.exists(AI.KEY_FILE): break
ok(AI.get_key() == "sk-good", "kunci diisi dari aplikasi tersimpan & dipakai tanpa variabel lingkungan"); shot("23_pengaturan_ai"); close_all()
a.show("home"); pump(); shot("24_beranda"); srv.shutdown(); a.destroy(); print("SEMUA OK")
