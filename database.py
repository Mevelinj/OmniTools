import sqlite3
import math
import re
from datetime import datetime, timedelta

DB_NAME = "omnitool.db"

BULAN_MAP = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "mei": 5, "jun": 6,
    "jul": 7, "agu": 8, "sep": 9, "okt": 10, "nov": 11, "des": 12
}


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    # 1. Tabel Users
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            nama TEXT NOT NULL,
            no_hp TEXT,
            role TEXT DEFAULT 'pelanggan',
            member_tier TEXT DEFAULT 'Member Silver',
            saldo INTEGER DEFAULT 50000,
            kyc_status TEXT DEFAULT 'Belum Verifikasi'
        )
    """)

    # 2. Tabel Alat / Perkakas (CRUD Admin)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS tools (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama TEXT NOT NULL,
            kategori TEXT NOT NULL,
            harga_per_jam INTEGER NOT NULL,
            stok INTEGER NOT NULL,
            rating REAL DEFAULT 4.8,
            ulasan_count TEXT DEFAULT '1.2k',
            deskripsi TEXT,
            tutorial_url TEXT
        )
    """)

    # 3. Tabel Keranjang (1 unit = 1 jam)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS cart (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            tool_id INTEGER,
            durasi_jam INTEGER DEFAULT 1
        )
    """)

    # 4. Tabel Riwayat & Transaksi Sewa
    cur.execute("""
        CREATE TABLE IF NOT EXISTS rentals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kode_inv TEXT,
            user_id INTEGER,
            tool_id INTEGER,
            tool_nama TEXT,
            tanggal_sewa TEXT,
            slot_jam TEXT,
            durasi_jam INTEGER DEFAULT 1,
            waktu_selesai TEXT,
            pakai_operator INTEGER DEFAULT 0,
            pakai_asuransi INTEGER DEFAULT 1,
            metode_bayar TEXT,
            total_bayar INTEGER,
            denda_telat INTEGER DEFAULT 0,
            status TEXT DEFAULT 'Sedang Dipakai'
        )
    """)

    for col_sql in [
        "ALTER TABLE rentals ADD COLUMN waktu_selesai TEXT",
        "ALTER TABLE rentals ADD COLUMN denda_telat INTEGER DEFAULT 0"
    ]:
        try:
            cur.execute(col_sql)
        except sqlite3.OperationalError:
            pass

    # Data Awal User
    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        cur.execute("""
            INSERT INTO users (username, password, nama, no_hp, role, member_tier, saldo, kyc_status)
            VALUES 
            ('alexa', '123', 'Alexa', '0812 3456 7890', 'pelanggan', 'Member Silver', 50000, 'Terverifikasi'),
            ('admin', 'admin123', 'Admin OmniTool', '0811 0000 9999', 'admin', 'Administrator', 0, 'Terverifikasi')
        """)

    # Data Awal Alat
    cur.execute("SELECT COUNT(*) FROM tools")
    if cur.fetchone()[0] == 0:
        initial_tools = [
            ("Bor Listrik 13mm", "Alat Rumah", 15000, 10, 4.8, "2.5k",
             "Bor listrik berkualitas tinggi yang sangat ideal untuk berbagai kebutuhan rumah tangga dan konstruksi ringan. Kuat, praktis, dan mudah digunakan.",
             "https://www.youtube.com/results?search_query=cara+menggunakan+bor+listrik+13mm"),
            ("Tangga Aluminium 3m", "Alat Rumah", 12000, 8, 4.9, "1.2k",
             "Tangga lipat aluminium ringan namun kokoh dengan tinggi maksimal 3 meter. Anti slip dan aman untuk perbaikan plafon atau atap.",
             "https://www.youtube.com/results?search_query=tips+aman+menggunakan+tangga+aluminium"),
            ("Mesin Pressure Washer", "Alat Rumah", 18000, 6, 4.7, "876",
             "Mesin semprot air bertekanan tinggi untuk membersihkan lumut lantai, kendaraan, dan dinding halaman dengan cepat.",
             "https://www.youtube.com/results?search_query=cara+pakai+high+pressure+washer"),
            ("Toolbox Set Lengkap", "Alat Rumah", 10000, 15, 4.9, "743",
             "Set perkakas tangan lengkap (obeng, tang, kunci pas, palu, meteran) dalam koper ringkas.",
             "https://www.youtube.com/results?search_query=fungsi+alat+dalam+toolbox+set"),
            ("Circular Saw", "Alat Berat", 20000, 5, 4.8, "980",
             "Gergaji mesin sirkular presisi tinggi untuk memotong kayu balok, triplek, maupun papan proyek.",
             "https://www.youtube.com/results?search_query=cara+menggunakan+circular+saw+aman"),
            ("Genset 1.000 Watt", "Alat Berat", 30000, 4, 4.8, "622",
             "Generator listrik portabel 1.000 Watt hemat bahan bakar untuk kebutuhan listrik darurat atau proyek lapangan.",
             "https://www.youtube.com/results?search_query=cara+menyalakan+genset+1000+watt")
        ]
        cur.executemany("""
            INSERT INTO tools (nama, kategori, harga_per_jam, stok, rating, ulasan_count, deskripsi, tutorial_url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, initial_tools)

    # Data Awal Riwayat
    cur.execute("SELECT COUNT(*) FROM rentals")
    if cur.fetchone()[0] == 0:
        now = datetime.now()
        end_active = (now + timedelta(minutes=45)).strftime("%Y-%m-%d %H:%M:%S")
        tgl_hari_ini = now.strftime("%d %b %Y")
        jam_mulai = (now - timedelta(minutes=15)).strftime("%H.%M")
        jam_selesai = (now + timedelta(minutes=45)).strftime("%H.%M")

        cur.execute("""
            INSERT INTO rentals (kode_inv, user_id, tool_id, tool_nama, tanggal_sewa, slot_jam, durasi_jam, waktu_selesai, pakai_operator, pakai_asuransi, metode_bayar, total_bayar, denda_telat, status)
            VALUES 
            ('INV-001', 1, 1, 'Bor Listrik 13mm', ?, ?, 1, ?, 0, 1, 'QRIS', 20000, 0, 'Sedang Dipakai'),
            ('INV-002', 1, 2, 'Tangga Aluminium 3m', '16 Sep 2026', '09.00 - 10.00', 1, NULL, 0, 1, 'E-Wallet', 17000, 0, 'Selesai')
        """, (tgl_hari_ini, f"{jam_mulai} - {jam_selesai}", end_active))

    conn.commit()
    conn.close()


# --- HELPER WAKTU MULAI, SISA WAKTU & KETERLAMBATAN ---
def _parse_start_end_dt(tanggal_sewa, slot_jam, waktu_selesai_str=None, durasi_jam=1):
    end_dt = None
    if waktu_selesai_str:
        try:
            end_dt = datetime.strptime(str(waktu_selesai_str), "%Y-%m-%d %H:%M:%S")
        except Exception:
            end_dt = None

    if end_dt is not None:
        dur = int(durasi_jam) if durasi_jam else 1
        start_dt = end_dt - timedelta(hours=dur)
        return start_dt, end_dt

    start_dt = None
    try:
        matches = re.findall(r"(\d{1,2})\s+([A-Za-z]{3})\s+(\d{4})", str(tanggal_sewa))
        if matches:
            day_s, mon_s, year_s = matches[-1]
            mon_num = BULAN_MAP.get(mon_s.lower(), 1)

            start_h, start_m = 0, 0
            end_h, end_m = 23, 59
            if slot_jam and "-" in str(slot_jam):
                parts = str(slot_jam).split("-")
                hm_start = re.findall(r"(\d{1,2})[.:](\d{2})", parts[0].strip())
                hm_end = re.findall(r"(\d{1,2})[.:](\d{2})", parts[-1].strip())
                if hm_start:
                    start_h, start_m = int(hm_start[0][0]), int(hm_start[0][1])
                if hm_end:
                    end_h, end_m = int(hm_end[0][0]), int(hm_end[0][1])

            start_dt = datetime(int(year_s), mon_num, int(day_s), start_h, start_m, 0)
            end_dt = datetime(int(year_s), mon_num, int(day_s), end_h, end_m, 0)
    except Exception:
        pass

    return start_dt, end_dt


def evaluate_rental_timer(waktu_selesai_str, harga_per_jam=15000, tanggal_sewa=None, slot_jam=None, durasi_jam=1):
    start_dt, end_dt = _parse_start_end_dt(tanggal_sewa, slot_jam, waktu_selesai_str, durasi_jam)
    now = datetime.now()

    # 1. Belum mencapai jam mulai -> Belum Digunakan
    if start_dt is not None and now < start_dt:
        wait_sec = int((start_dt - now).total_seconds())
        hari = wait_sec // 86400
        jam = (wait_sec % 86400) // 3600
        menit = (wait_sec % 3600) // 60
        mulai_txt = f"{hari} Hari {jam} Jam" if hari > 0 else f"{jam} Jam {menit} Menit"
        return {
            "not_started": True,
            "is_late": False,
            "label": f"Mulai dalam {mulai_txt}",
            "denda": 0
        }

    if end_dt is None:
        return {"not_started": False, "is_late": False, "label": "1 Jam 0 Menit", "denda": 0}

    # 2. Sedang dipakai (dalam durasi sewa)
    diff_sec = int((end_dt - now).total_seconds())
    if diff_sec >= 0:
        jam = diff_sec // 3600
        menit = (diff_sec % 3600) // 60
        return {
            "not_started": False,
            "is_late": False,
            "label": f"{jam} Jam {menit} Menit",
            "denda": 0
        }

    # 3. Terlambat dikembalikan
    late_sec = abs(diff_sec)
    hari = late_sec // 86400
    jam = (late_sec % 86400) // 3600
    menit = (late_sec % 3600) // 60
    jam_tagih = max(1, math.ceil(late_sec / 3600))
    denda = jam_tagih * (harga_per_jam or 15000)
    teks_telat = f"{hari} Hari {jam} Jam {menit} Menit" if hari > 0 else f"{jam} Jam {menit} Menit"
    return {
        "not_started": False,
        "is_late": True,
        "label": teks_telat,
        "denda": denda
    }


# --- AUTHENTICATION ---
def login_user(username, password):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password))
    user = cur.fetchone()
    conn.close()
    return dict(user) if user else None


def register_user(username, password, nama, no_hp):
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO users (username, password, nama, no_hp, role) VALUES (?, ?, ?, ?, 'pelanggan')",
            (username, password, nama, no_hp)
        )
        conn.commit()
        conn.close()
        return True, "Pendaftaran berhasil! Silakan login."
    except sqlite3.IntegrityError:
        return False, "Username sudah digunakan, pilih username lain."


def get_user_by_id(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    u = cur.fetchone()
    conn.close()
    return dict(u) if u else None


def update_saldo(user_id, tambah_nominal):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE users SET saldo = saldo + ? WHERE id = ?", (tambah_nominal, user_id))
    conn.commit()
    conn.close()


def update_kyc(user_id, status="Terverifikasi"):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE users SET kyc_status = ? WHERE id = ?", (status, user_id))
    conn.commit()
    conn.close()


# --- CRUD BARANG ---
def get_all_tools(kategori="Semua", keyword=""):
    conn = get_connection()
    cur = conn.cursor()
    query = "SELECT * FROM tools WHERE 1=1"
    params = []
    if kategori != "Semua":
        query += " AND kategori = ?"
        params.append(kategori)
    if keyword:
        query += " AND nama LIKE ?"
        params.append(f"%{keyword}%")
    cur.execute(query, params)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def add_tool(nama, kategori, harga_per_jam, stok, deskripsi, tutorial_url):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO tools (nama, kategori, harga_per_jam, stok, deskripsi, tutorial_url)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (nama, kategori, harga_per_jam, stok, deskripsi, tutorial_url))
    conn.commit()
    conn.close()


def update_tool(tool_id, nama, kategori, harga_per_jam, stok, deskripsi, tutorial_url):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE tools 
        SET nama = ?, kategori = ?, harga_per_jam = ?, stok = ?, deskripsi = ?, tutorial_url = ?
        WHERE id = ?
    """, (nama, kategori, harga_per_jam, stok, deskripsi, tutorial_url, tool_id))
    conn.commit()
    conn.close()


def delete_tool(tool_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM tools WHERE id = ?", (tool_id,))
    conn.commit()
    conn.close()


# --- KERANJANG ---
def add_to_cart(user_id, tool_id, durasi_jam=1):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM cart WHERE user_id = ? AND tool_id = ?", (user_id, tool_id))
    existing = cur.fetchone()
    if existing:
        cur.execute("UPDATE cart SET durasi_jam = durasi_jam + ? WHERE id = ?", (durasi_jam, existing["id"]))
    else:
        cur.execute("INSERT INTO cart (user_id, tool_id, durasi_jam) VALUES (?, ?, ?)", (user_id, tool_id, durasi_jam))
    conn.commit()
    conn.close()


def get_cart_items(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT c.id as cart_id, c.durasi_jam, t.* 
        FROM cart c 
        JOIN tools t ON c.tool_id = t.id 
        WHERE c.user_id = ?
    """, (user_id,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def update_cart_qty(cart_id, delta):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT durasi_jam FROM cart WHERE id = ?", (cart_id,))
    row = cur.fetchone()
    if row:
        new_qty = row["durasi_jam"] + delta
        if new_qty <= 0:
            cur.execute("DELETE FROM cart WHERE id = ?", (cart_id,))
        else:
            cur.execute("UPDATE cart SET durasi_jam = ? WHERE id = ?", (new_qty, cart_id))
    conn.commit()
    conn.close()


def clear_cart(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM cart WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()


# --- TRANSAKSI SEWA & RIWAYAT ---
def create_rental(user_id, tool_id, tool_nama, tanggal_sewa, slot_jam, durasi_jam, waktu_selesai_str, pakai_operator, pakai_asuransi, metode_bayar, total_bayar, cart_id=None):
    conn = get_connection()
    cur = conn.cursor()
    kode_inv = f"INV-{datetime.now().strftime('%H%M%S')}"
    cur.execute("""
        INSERT INTO rentals (kode_inv, user_id, tool_id, tool_nama, tanggal_sewa, slot_jam, durasi_jam, waktu_selesai, pakai_operator, pakai_asuransi, metode_bayar, total_bayar, denda_telat, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 'Sedang Dipakai')
    """, (kode_inv, user_id, tool_id, tool_nama, tanggal_sewa, slot_jam, durasi_jam, waktu_selesai_str, pakai_operator, pakai_asuransi, metode_bayar, total_bayar))
    cur.execute("UPDATE tools SET stok = MAX(0, stok - 1) WHERE id = ?", (tool_id,))

    if cart_id is not None:
        cur.execute("DELETE FROM cart WHERE id = ?", (cart_id,))

    conn.commit()
    conn.close()


def get_user_rentals(user_id, status_filter=None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT r.*, COALESCE(t.harga_per_jam, 15000) as harga_per_jam
        FROM rentals r
        LEFT JOIN tools t ON r.tool_id = t.id
        WHERE r.user_id = ?
        ORDER BY r.id DESC
    """, (user_id,))
    all_rows = [dict(r) for r in cur.fetchall()]
    conn.close()

    if not status_filter:
        return all_rows

    filtered = []
    for r in all_rows:
        st = r.get("status", "")
        if status_filter == "Selesai":
            if st == "Selesai":
                filtered.append(r)
        elif st != "Selesai":
            timer = evaluate_rental_timer(
                r.get("waktu_selesai"),
                r.get("harga_per_jam", 15000),
                tanggal_sewa=r.get("tanggal_sewa"),
                slot_jam=r.get("slot_jam"),
                durasi_jam=r.get("durasi_jam", 1)
            )
            if status_filter == "Belum Digunakan" and timer["not_started"]:
                filtered.append(r)
            elif status_filter == "Sedang Dipakai" and not timer["not_started"]:
                filtered.append(r)
    return filtered


def get_all_rentals():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT r.*, u.nama as nama_pelanggan, COALESCE(t.harga_per_jam, 15000) as harga_per_jam
        FROM rentals r 
        LEFT JOIN users u ON r.user_id = u.id 
        LEFT JOIN tools t ON r.tool_id = t.id
        ORDER BY r.id DESC
    """)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def complete_rental_by_admin(rental_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT r.*, COALESCE(t.harga_per_jam, 15000) as harga_per_jam
        FROM rentals r
        LEFT JOIN tools t ON r.tool_id = t.id
        WHERE r.id = ?
    """, (rental_id,))
    r = cur.fetchone()
    if r and r["status"] != "Selesai":
        timer = evaluate_rental_timer(
            r["waktu_selesai"],
            r["harga_per_jam"],
            tanggal_sewa=r["tanggal_sewa"],
            slot_jam=r["slot_jam"],
            durasi_jam=r["durasi_jam"]
        )
        denda = timer["denda"] if timer["is_late"] else 0
        cur.execute("""
            UPDATE rentals 
            SET status = 'Selesai',
                denda_telat = ?,
                total_bayar = total_bayar + ?
            WHERE id = ?
        """, (denda, denda, rental_id))
        cur.execute("UPDATE tools SET stok = stok + 1 WHERE id = ?", (r["tool_id"],))
    conn.commit()
    conn.close()


def extend_rental(rental_id, tambah_jam=1):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT r.waktu_selesai, r.slot_jam, r.tanggal_sewa, r.durasi_jam, COALESCE(t.harga_per_jam, 15000) as harga_per_jam
        FROM rentals r
        LEFT JOIN tools t ON r.tool_id = t.id
        WHERE r.id = ?
    """, (rental_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return

    biaya_tambahan = tambah_jam * row["harga_per_jam"]
    _, old_end = _parse_start_end_dt(row["tanggal_sewa"], row["slot_jam"], row["waktu_selesai"], row["durasi_jam"])
    new_end_str = None
    new_slot = row["slot_jam"] or ""

    if old_end is not None:
        new_end = old_end + timedelta(hours=tambah_jam)
        new_end_str = new_end.strftime("%Y-%m-%d %H:%M:%S")
        if " - " in new_slot:
            start_part = new_slot.split(" - ")[0]
            new_slot = f"{start_part} - {new_end.strftime('%H.%M')}"

    cur.execute("""
        UPDATE rentals 
        SET durasi_jam = durasi_jam + ?, 
            total_bayar = total_bayar + ?,
            waktu_selesai = COALESCE(?, waktu_selesai),
            slot_jam = ?
        WHERE id = ?
    """, (tambah_jam, biaya_tambahan, new_end_str, new_slot, rental_id))
    conn.commit()
    conn.close()