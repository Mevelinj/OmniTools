"""Uji asap: jalankan seluruh alur di layar virtual (Linux: xvfb-run python tests/smoke_test.py)
dan simpan screenshot tiap halaman ke folder shots/."""
import os, sys, tempfile, subprocess
home = tempfile.mkdtemp(); os.environ["OMNITOOL_HOME"] = home
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.makedirs("shots", exist_ok=True)
from datetime import datetime, timedelta
from PIL import Image
import app as A, db, catalog as C, photos as P
import dialogs as D

a = App = A.App()
def pump(n=8):
    for _ in range(n): a.update_idletasks(); a.update()
def shot(name):
    pump(); a.update()
    x, y, w, h = a.winfo_rootx(), a.winfo_rooty(), a.winfo_width(), a.winfo_height()
    subprocess.run(["import", "-window", "root", "-crop", f"{w}x{h}+{x}+{y}", f"shots/{name}.png"], check=True)
def close_all():
    for w in list(a.winfo_children()):
        if isinstance(w, D.Dialog): w.destroy()
    pump()

shot("01_home")
a.page._parent_canvas.yview_moveto(0.35); shot("02_home_tanya_ai")
D.AIAssistantDialog(a); shot("03_tanya_ai"); close_all()
D.DetailDialog(a, C.find("Karcher", "FP 303")); shot("04_detail"); close_all()
D.BranchDialog(a, a._set_cab, a.cab); shot("05_cabang"); close_all()
db.cart_add(50, 0, "jam", 2); db.cart_add(1, 0, "hari", 1); db.cart_add(12, 3, "bulan", 1)
a.show("cart"); items = db.cart_list(); a._sel(items[0]["id"], True); a._sel(items[1]["id"], True); shot("06_keranjang")
print("dipilih:", len(a.sel), "| di keranjang:", len(db.cart_list()))
D.AuthDialog(a, None); shot("07_login"); close_all()
ok, msg, u = db.register("mev", "abcd", "Mevelin J", "08123"); assert ok, msg
a.set_user(u)
k = os.path.join(home, "ktp.jpg"); Image.new("RGB", (80, 50), "gray").save(k); a.set_user(db.set_ktp(u["id"], k))
chosen = [i for i in db.cart_list() if i["id"] in a.sel]
co = D.CheckoutDialog(a, chosen); shot("08_checkout"); co.body._parent_canvas.yview_moveto(1); shot("08b_checkout_bawah")
co._pay(); pump(); close_all()
print("sisa keranjang:", len(db.cart_list()), "| menunggu:", len(db.rentals(u["id"], "w")))
a.rt = "w"; a.show("riwayat"); shot("09_riwayat_menunggu")
kode = db.rentals(u["id"], "w")[0]["kode"]; D.InvoiceDialog(a, kode); shot("10_invoice"); close_all()
D.InvoiceListDialog(a); shot("11_daftar_invoice"); close_all()
# jadwal ambil hari ini supaya bisa diambil
db.x("UPDATE rentals SET tgl_ambil=?", (datetime.now().strftime("%Y-%m-%d"),))
r = db.rentals(u["id"], "w")[0]
pk = D.PickupDialog(a, r); shot("12_ambil_alat"); pk.ok_v.set(True); pk._chk(); pk._go(); pump(); close_all()
a.rt = "p"; a.show("riwayat"); shot("13_riwayat_dipakai")
r = db.rentals(u["id"], "p")[0]
ex = D.ExtendDialog(a, r); ex.unit = "hari"; ex.step.set(1); shot("14_perpanjang"); ex._pay(); pump(); close_all()
db.x("UPDATE rentals SET waktu_akhir=? WHERE id=?", (db.ts(datetime.now() - timedelta(hours=2, minutes=5)), r["id"]))
r = db.rentals(u["id"], "p")[0]
rt = D.ReturnDialog(a, r); shot("15_kembalikan_telat"); rt.ok_v.set(True); rt._chk(); rt._go(); pump(); shot("16_invoice_denda"); close_all()
print("denda:", db.invoice(r["kode"], u["id"])["denda"])
s = C.SERVICES[4]; jd = D.JasaDialog(a, s); jd.al.insert(0, "Apartemen X tower B no 12"); shot("17_pesan_ahli"); jd._go(); pump(); close_all()
print("jasa:", [j["kode"] for j in db.jasa_list(u["id"])])
a.show("jasa"); shot("18_tenaga_ahli"); a.show("akun"); shot("19_akun"); D.PhotoDialog(a); shot("20_foto_produk"); close_all()
a.show("home"); shot("21_home_login")
a.destroy(); print("SEMUA OK")
