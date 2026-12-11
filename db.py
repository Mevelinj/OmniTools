"""Database & logika bisnis OmniTool (SQLite). Tidak ada admin: semua pengguna adalah pelanggan."""
import hashlib
import math
import os
import secrets
import sqlite3
from datetime import datetime, timedelta

import catalog as C

APP_DIR = os.environ.get("OMNITOOL_HOME") or os.path.join(os.path.expanduser("~"), ".omnitool")
os.makedirs(APP_DIR, exist_ok=True)
DB_PATH = os.path.join(APP_DIR, "omnitool.db")
FMT = "%Y-%m-%d %H:%M:%S"
ST_W, ST_P, ST_S = "w", "p", "s"          # menunggu diambil, dipakai, selesai


def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def q(sql, args=()):
    c = conn()
    try:
        return [dict(r) for r in c.execute(sql, args)]
    finally:
        c.close()


def x(sql, args=()):
    c = conn()
    try:
        cur = c.execute(sql, args)
        c.commit()
        return cur.lastrowid
    finally:
        c.close()


def init():
    c = conn()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL,
        salt TEXT NOT NULL, pw TEXT NOT NULL, nama TEXT NOT NULL, hp TEXT, ktp_path TEXT);
    CREATE TABLE IF NOT EXISTS cart(id INTEGER PRIMARY KEY AUTOINCREMENT, tool_id INTEGER NOT NULL,
        cabang_id INTEGER NOT NULL, mode TEXT NOT NULL, durasi INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS rentals(id INTEGER PRIMARY KEY AUTOINCREMENT, kode TEXT NOT NULL, user_id INTEGER NOT NULL,
        tool_id INTEGER NOT NULL, cabang_id INTEGER NOT NULL, mode TEXT NOT NULL, durasi INTEGER NOT NULL,
        tarif INTEGER NOT NULL, denda_per_jam INTEGER NOT NULL, tgl_ambil TEXT, jam_ambil TEXT, asuransi INTEGER DEFAULT 0,
        metode TEXT, status TEXT DEFAULT 'w', waktu_ambil TEXT, waktu_akhir TEXT, waktu_kembali TEXT,
        denda INTEGER DEFAULT 0, dibuat TEXT);
    CREATE TABLE IF NOT EXISTS extensions(id INTEGER PRIMARY KEY AUTOINCREMENT, rental_id INTEGER NOT NULL,
        unit TEXT NOT NULL, n INTEGER NOT NULL, tarif INTEGER NOT NULL, metode TEXT, dibuat TEXT);
    CREATE TABLE IF NOT EXISTS jasa(id INTEGER PRIMARY KEY AUTOINCREMENT, kode TEXT NOT NULL, user_id INTEGER NOT NULL,
        service_id INTEGER NOT NULL, cabang_id INTEGER NOT NULL, tanggal TEXT, jam TEXT, durasi INTEGER NOT NULL,
        tarif INTEGER NOT NULL, alamat TEXT, catatan TEXT, metode TEXT, status TEXT DEFAULT 't', dibuat TEXT);
    """)
    c.commit()
    c.close()


def _fd(s):
    b = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
    y, m, dd = s.split("-")
    return f"{int(dd)} {b[int(m) - 1]} {y}"


def now():
    return datetime.now()


def ts(d=None):
    return (d or now()).strftime(FMT)


def delta(mode, n=1):
    return timedelta(days=30 * n) if mode == "bulan" else timedelta(days=n) if mode == "hari" else timedelta(hours=n)


# ---------------------------------------------------------------- akun
def _hash(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 120_000).hex()


def register(username, pw, nama, hp):
    username = (username or "").strip().lower()
    if not (username and pw and (nama or "").strip() and (hp or "").strip()):
        return False, "Semua kolom wajib diisi.", None
    if len(pw) < 4:
        return False, "Password minimal 4 karakter.", None
    if q("SELECT 1 FROM users WHERE username=?", (username,)):
        return False, "Username sudah dipakai.", None
    salt = secrets.token_hex(16)
    uid = x("INSERT INTO users(username,salt,pw,nama,hp) VALUES(?,?,?,?,?)",
            (username, salt, _hash(pw, salt), nama.strip(), hp.strip()))
    return True, "Pendaftaran berhasil.", get_user(uid)


def login(username, pw):
    rows = q("SELECT * FROM users WHERE username=?", ((username or "").strip().lower(),))
    if rows and _hash(pw or "", rows[0]["salt"]) == rows[0]["pw"]:
        return rows[0]
    return None


def get_user(uid):
    r = q("SELECT * FROM users WHERE id=?", (uid,))
    return r[0] if r else None


def set_ktp(uid, path):
    x("UPDATE users SET ktp_path=? WHERE id=?", (path, uid))
    return get_user(uid)


# ---------------------------------------------------------------- stok & keranjang
def _stock(cur, tool_id, cab):
    base = 2 + ((tool_id - 1 + cab) % 4)
    used = cur.execute("SELECT COUNT(*) FROM rentals WHERE tool_id=? AND cabang_id=? AND status IN ('w','p')",
                       (tool_id, cab)).fetchone()[0]
    return base - used


def stock(tool_id, cab):
    c = conn()
    try:
        return _stock(c, tool_id, cab)
    finally:
        c.close()


def cart_add(tool_id, cab, mode, d):
    r = q("SELECT id,durasi FROM cart WHERE tool_id=? AND cabang_id=? AND mode=?", (tool_id, cab, mode))
    if r:
        x("UPDATE cart SET durasi=? WHERE id=?", (min(C.MAX_DURASI[mode], r[0]["durasi"] + d), r[0]["id"]))
    else:
        x("INSERT INTO cart(tool_id,cabang_id,mode,durasi) VALUES(?,?,?,?)", (tool_id, cab, mode, min(C.MAX_DURASI[mode], d)))


def cart_list():
    rows = q("SELECT * FROM cart ORDER BY id")
    for r in rows:
        r["tool"] = C.TOOL[r["tool_id"]]
        r["tarif"] = C.tarif(r["tool"], r["mode"])
        r["subtotal"] = r["tarif"] * r["durasi"]
    return rows


def cart_qty(cid, d):
    r = q("SELECT mode,durasi FROM cart WHERE id=?", (cid,))
    if r:
        x("UPDATE cart SET durasi=? WHERE id=?", (max(1, min(C.MAX_DURASI[r[0]["mode"]], r[0]["durasi"] + d)), cid))


def cart_mode(cid, mode):
    r = q("SELECT * FROM cart WHERE id=?", (cid,))
    if not r or r[0]["mode"] == mode:
        return
    r = r[0]
    dup = q("SELECT id,durasi FROM cart WHERE tool_id=? AND cabang_id=? AND mode=? AND id<>?",
            (r["tool_id"], r["cabang_id"], mode, cid))
    if dup:
        x("UPDATE cart SET durasi=? WHERE id=?", (min(C.MAX_DURASI[mode], dup[0]["durasi"] + r["durasi"]), dup[0]["id"]))
        x("DELETE FROM cart WHERE id=?", (cid,))
    else:
        x("UPDATE cart SET mode=?, durasi=? WHERE id=?", (mode, min(C.MAX_DURASI[mode], r["durasi"]), cid))


def cart_remove(cid):
    x("DELETE FROM cart WHERE id=?", (cid,))


def asuransi_for(tool, mode, d):
    return max(C.ASURANSI_MIN, int(C.tarif(tool, mode) * d * 0.05 / 1000 + 0.5) * 1000)


# ---------------------------------------------------------------- checkout, ambil, kembali, perpanjang
def checkout(uid, cart_ids, tgl, jam, asuransi, metode):
    """Menyewa HANYA item keranjang yang dipilih (cart_ids). Sisanya tetap di keranjang."""
    c = conn()
    try:
        items = [dict(r) for r in c.execute(
            f"SELECT * FROM cart WHERE id IN ({','.join('?' * len(cart_ids))})", list(cart_ids))] if cart_ids else []
        if not items:
            return False, "Belum ada alat yang dipilih.", None
        need = {}
        for it in items:
            k = (it["tool_id"], it["cabang_id"])
            need[k] = need.get(k, 0) + 1
            if _stock(c, *k) < need[k]:
                return False, f"Stok {C.name(C.TOOL[it['tool_id']])} di {C.BR[it['cabang_id']]} tidak cukup.", None
        kode = "INV-" + now().strftime("%y%m%d%H%M%S")
        n = 0
        while c.execute("SELECT 1 FROM rentals WHERE kode=?", (kode,)).fetchone():
            n += 1
            kode = f"INV-{now().strftime('%y%m%d%H%M%S')}-{n}"
        total = 0
        for it in items:
            t = C.TOOL[it["tool_id"]]
            tr = C.tarif(t, it["mode"])
            asr = asuransi_for(t, it["mode"], it["durasi"]) if asuransi else 0
            total += tr * it["durasi"] + asr
            c.execute("""INSERT INTO rentals(kode,user_id,tool_id,cabang_id,mode,durasi,tarif,denda_per_jam,tgl_ambil,
                         jam_ambil,asuransi,metode,status,dibuat) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,'w',?)""",
                      (kode, uid, t["id"], it["cabang_id"], it["mode"], it["durasi"], tr, t["j"], tgl, jam, asr, metode, ts()))
            c.execute("DELETE FROM cart WHERE id=?", (it["id"],))
        c.commit()
        return True, "Pembayaran berhasil.", kode
    finally:
        c.close()


def _ext(rid):
    return q("SELECT * FROM extensions WHERE rental_id=? ORDER BY id", (rid,))


def total_delta(r):
    d = delta(r["mode"], r["durasi"])
    for e in _ext(r["id"]):
        d += delta(e["unit"], e["n"])
    return d


def rentals(uid, status):
    rows = q("SELECT * FROM rentals WHERE user_id=? AND status=? ORDER BY id DESC", (uid, status))
    for r in rows:
        r["tool"] = C.TOOL[r["tool_id"]]
        r["ext"] = _ext(r["id"])
    return rows


def rental_state(r, at=None):
    at = at or now()
    st = dict(label="", late=False, denda=0, can_pickup=False, kind="info")
    if r["status"] == ST_W:
        st["can_pickup"] = r["tgl_ambil"] <= at.strftime("%Y-%m-%d")
        st["label"] = (f"Siap diambil - jadwal {r['jam_ambil']}" if st["can_pickup"]
                       else f"Bisa diambil mulai {_fd(r['tgl_ambil'])}")
    elif r["status"] == ST_P:
        end = datetime.strptime(r["waktu_akhir"], FMT)
        diff = int((end - at).total_seconds())
        if diff >= 0:
            st["label"] = "Sisa " + dur_text(diff)
        else:
            st.update(late=True, kind="bad", denda=max(1, math.ceil(-diff / 3600)) * r["denda_per_jam"],
                      label="Terlambat " + dur_text(-diff))
    return st


def dur_text(sec):
    d, rem = divmod(int(sec), 86400)
    h, rem = divmod(rem, 3600)
    m = rem // 60
    return (f"{d} hari " if d else "") + f"{h} jam {m} menit"


def pickup(rid, uid):
    r = q("SELECT * FROM rentals WHERE id=? AND user_id=?", (rid, uid))
    if not r or r[0]["status"] != ST_W:
        return False, "Alat ini sudah diambil."
    st = rental_state(r[0])
    if not st["can_pickup"]:
        return False, st["label"] + "."
    n = now()
    x("UPDATE rentals SET status='p', waktu_ambil=?, waktu_akhir=? WHERE id=?", (ts(n), ts(n + total_delta(r[0])), rid))
    return True, "Alat diambil. Timer sewa dimulai."


def return_item(rid, uid):
    r = q("SELECT * FROM rentals WHERE id=? AND user_id=?", (rid, uid))
    if not r or r[0]["status"] != ST_P:
        return False, 0
    denda = rental_state(r[0])["denda"]
    x("UPDATE rentals SET status='s', denda=?, waktu_kembali=? WHERE id=?", (denda, ts(), rid))
    return True, denda


def extend(rid, uid, unit, n, metode):
    """Perpanjang sewa (jam/hari/bulan) dengan pembayaran sendiri."""
    r = q("SELECT * FROM rentals WHERE id=? AND user_id=?", (rid, uid))
    if not r or r[0]["status"] == ST_S:
        return False
    t = C.TOOL[r[0]["tool_id"]]
    x("INSERT INTO extensions(rental_id,unit,n,tarif,metode,dibuat) VALUES(?,?,?,?,?,?)",
      (rid, unit, n, C.tarif(t, unit), metode, ts()))
    if r[0]["status"] == ST_P:
        end = datetime.strptime(r[0]["waktu_akhir"], FMT) + delta(unit, n)
        x("UPDATE rentals SET waktu_akhir=? WHERE id=?", (ts(end), rid))
    return True


def invoice(kode, uid):
    rows = q("SELECT * FROM rentals WHERE kode=? AND user_id=? ORDER BY id", (kode, uid))
    if not rows:
        return None
    for r in rows:
        r["tool"] = C.TOOL[r["tool_id"]]
        r["ext"] = _ext(r["id"])
    sewa = sum(r["tarif"] * r["durasi"] + sum(e["tarif"] * e["n"] for e in r["ext"]) for r in rows)
    asr = sum(r["asuransi"] for r in rows)
    den = sum(r["denda"] or 0 for r in rows)
    return dict(type="alat", kode=kode, lines=rows, sewa=sewa, asuransi=asr, denda=den, total=sewa + asr + den,
                metode=rows[0]["metode"], dibuat=rows[0]["dibuat"], tgl=rows[0]["tgl_ambil"], jam=rows[0]["jam_ambil"],
                done=all(r["status"] == ST_S for r in rows))


# ---------------------------------------------------------------- tenaga ahli (terpisah dari alat)
def jasa_book(uid, sid, cab, tanggal, jam, durasi, alamat, catatan, metode):
    s = C.SERVICE[sid]
    if durasi < s[3]:
        return False, f"Minimal pemesanan {s[3]} jam.", None
    if not (alamat or "").strip():
        return False, "Alamat pengerjaan wajib diisi.", None
    kode = "JSA-" + now().strftime("%y%m%d%H%M%S")
    x("""INSERT INTO jasa(kode,user_id,service_id,cabang_id,tanggal,jam,durasi,tarif,alamat,catatan,metode,status,dibuat)
         VALUES(?,?,?,?,?,?,?,?,?,?,?,'t',?)""",
      (kode, uid, sid, cab, tanggal, jam, durasi, s[2], alamat.strip(), (catatan or "").strip(), metode, ts()))
    return True, "Pemesanan berhasil.", kode


def jasa_list(uid):
    rows = q("SELECT * FROM jasa WHERE user_id=? ORDER BY id DESC", (uid,))
    for r in rows:
        r["svc"] = C.SERVICE[r["service_id"]]
    return rows


def jasa_done(jid, uid):
    x("UPDATE jasa SET status='s' WHERE id=? AND user_id=?", (jid, uid))


def jasa_invoice(kode, uid):
    r = q("SELECT * FROM jasa WHERE kode=? AND user_id=?", (kode, uid))
    if not r:
        return None
    r = r[0]
    r["svc"] = C.SERVICE[r["service_id"]]
    return dict(type="jasa", kode=kode, j=r, total=r["tarif"] * r["durasi"], metode=r["metode"], dibuat=r["dibuat"])


def invoice_list(uid):
    """Semua invoice (alat & tenaga ahli) milik pengguna, terbaru dulu."""
    out = []
    for r in q("SELECT kode, MIN(dibuat) AS dibuat FROM rentals WHERE user_id=? GROUP BY kode", (uid,)):
        inv = invoice(r["kode"], uid)
        out.append(dict(kode=r["kode"], dibuat=r["dibuat"], total=inv["total"], jenis="Sewa alat",
                        info=", ".join(C.name(l["tool"]) for l in inv["lines"]), done=inv["done"]))
    for j in q("SELECT * FROM jasa WHERE user_id=?", (uid,)):
        out.append(dict(kode=j["kode"], dibuat=j["dibuat"], total=j["tarif"] * j["durasi"], jenis="Tenaga ahli",
                        info=C.SERVICE[j["service_id"]][1], done=j["status"] == "s"))
    return sorted(out, key=lambda x: x["dibuat"], reverse=True)
