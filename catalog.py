"""Data katalog OmniTool: alat, jasa, dan cabang (alamat cabang adalah data demo)."""

CATS = ["Kebersihan", "Perkakas Ringan", "Bayi & Anak", "Elektronik & Media", "Rumah & Kos"]
TARGETS = ["Apartemen", "Keluarga Muda", "Mahasiswa"]
_TG = {"A": "Apartemen", "K": "Keluarga Muda", "M": "Mahasiswa"}

# Merek | model | jenis | kategori | tarif per HARI (estimasi) | target (A/K/M)
# Tarif jam = 25% tarif hari (min Rp5.000). Tarif bulan = 9x tarif hari.
_RAW = """Philips|PowerPro Compact|Vacuum kabel ringan|Kebersihan|40000|AKM
Electrolux|Ergorapido|Vacuum stik baterai|Kebersihan|50000|AKM
Xiaomi|Mi Vacuum Cleaner G10|Vacuum stik baterai|Kebersihan|55000|AKM
Black+Decker|Dustbuster|Vacuum tangan|Kebersihan|30000|AKM
Xiaomi|Robot Vacuum S10|Robot vacuum|Kebersihan|70000|AK
LG|CordZero A9|Vacuum stik baterai|Kebersihan|90000|AK
Dyson|V8|Vacuum stik baterai|Kebersihan|100000|AK
Karcher|SC 2 Easyfix|Steam cleaner lantai & tembok|Kebersihan|65000|AK
Karcher|WV 2 Plus|Pembersih kaca (window vac)|Kebersihan|50000|AK
Karcher|FC 3|Pembersih lantai keras|Kebersihan|85000|AK
Bissell|Little Green|Pembersih karpet & sofa portabel|Kebersihan|80000|AK
Bosch|GSB 550 Impact Drill|Bor impact kabel|Perkakas Ringan|45000|AKM
Bosch|GSR 120-LI|Bor/obeng baterai|Perkakas Ringan|65000|AK
Bosch|IXO|Obeng baterai mini|Perkakas Ringan|40000|AKM
Bosch|GLM 50 C|Laser pengukur jarak|Perkakas Ringan|60000|AK
Hasegawa|Lucano|Tangga lipat aluminium|Perkakas Ringan|50000|AK
Krisbow|Tangga Lipat Aluminium 3 m|Tangga lipat aluminium|Perkakas Ringan|40000|AKM
Krisbow|Toolbox Set Perkakas|Obeng, tang, kunci pas, palu|Perkakas Ringan|35000|AKM
Medela|Swing Maxi|Pompa ASI elektrik|Bayi & Anak|40000|K
Medela|Freestyle Flex|Pompa ASI elektrik|Bayi & Anak|50000|K
Philips Avent|Electric Steam Sterilizer|Sterilizer botol bayi|Bayi & Anak|30000|K
Joie|Litetrax 4|Stroller|Bayi & Anak|55000|K
Joie|Every Stages FX|Car seat|Bayi & Anak|65000|K
Fisher-Price|Infant-to-Toddler Rocker|Kursi goyang bayi|Bayi & Anak|30000|K
Graco|Pack 'n Play|Box bayi portabel|Bayi & Anak|45000|K
BabyBjörn|Baby Carrier One|Gendongan bayi|Bayi & Anak|45000|K
Ergobaby|Omni 360|Gendongan bayi|Bayi & Anak|45000|K
Epson|EB-E01|Proyektor|Elektronik & Media|200000|AKM
Xiaomi|Mi Smart Compact Projector|Proyektor mini|Elektronik & Media|150000|AKM
Samsung|The Freestyle|Proyektor portabel|Elektronik & Media|250000|AK
JBL|PartyBox 110|Speaker pesta|Elektronik & Media|250000|M
JBL|Flip 6|Speaker portabel|Elektronik & Media|60000|AKM
DJI|OM 5|Gimbal smartphone|Elektronik & Media|90000|KM
DJI|Osmo Pocket 3|Kamera vlog|Elektronik & Media|200000|KM
Sony|ZV-E10|Kamera mirrorless vlog|Elektronik & Media|250000|M
Canon|EOS M50 Mark II|Kamera mirrorless|Elektronik & Media|225000|M
Rode|Wireless GO II|Mikrofon nirkabel|Elektronik & Media|120000|M
Neewer|Ring Light 18 inci|Lampu ring foto & video|Elektronik & Media|40000|KM
Joby|GorillaPod 3K|Tripod fleksibel|Elektronik & Media|25000|KM
Logitech|C920|Webcam|Elektronik & Media|40000|M
Xiaomi|Mi Air Purifier 3H|Pembersih udara|Rumah & Kos|60000|AK
Xiaomi|Mi Air Purifier 4 Lite|Pembersih udara|Rumah & Kos|45000|AKM
Philips|Handheld Steamer 3000 Series|Setrika uap tangan|Rumah & Kos|40000|AM
Philips|HD3110|Rice cooker|Rumah & Kos|25000|AM
Miyako|MCM-528|Rice cooker|Rumah & Kos|20000|M
Philips|HD9200 Air Fryer|Air fryer|Rumah & Kos|50000|AK
Philips|HD9350|Ketel listrik|Rumah & Kos|20000|AM
Maspion|Kipas Angin Berdiri|Kipas berdiri|Rumah & Kos|25000|M
Joyko|Whiteboard Portabel|Papan tulis belajar kelompok|Rumah & Kos|25000|M
Karcher|FP 303|Floor polisher (poles & bersihkan lantai)|Kebersihan|100000|AK
Karcher|K 2 Compact|Pressure washer (semprot lantai & tembok)|Kebersihan|80000|AK"""

TOOLS = []
for _i, _l in enumerate(_RAW.split("\n"), 1):
    _m, _n, _y, _k, _hr, _tg = _l.split("|")
    _hr = int(_hr)
    TOOLS.append(dict(
        id=_i, m=_m, n=_n, y=_y, k=_k,
        j=max(5000, round(_hr * 0.25 / 1000) * 1000), h=_hr,
        b=round(_hr * 9 / 5000) * 5000,
        targets=[_TG[c] for c in _tg],
    ))
TOOL = {t["id"]: t for t in TOOLS}

KOTA = [["Surabaya",[["Pusat","Jl. Raya Gubeng No. 45"],["Timur","Jl. Raya Rungkut Industri No. 21"],["Barat","Jl. Raya Citraland Utama No. 18"]]],
["Jakarta",[["Selatan","Jl. Wolter Monginsidi No. 30, Kebayoran Baru"],["Pusat","Jl. Wahid Hasyim No. 22, Menteng"],["Barat","Jl. Puri Indah Raya No. 9, Kembangan"]]],
["Bandung",[["Dago","Jl. Ir. H. Juanda No. 77"],["Buah Batu","Jl. Buah Batu No. 140"]]],
["Yogyakarta",[["Sleman","Jl. Kaliurang Km 5 No. 12"],["Kota","Jl. Jenderal Sudirman No. 31"]]],
["Semarang",[["Simpang Lima","Jl. Pandanaran No. 55"],["Tembalang","Jl. Prof. Soedarto No. 8"]]],
["Malang",[["Dinoyo","Jl. MT. Haryono No. 66"],["Klojen","Jl. Basuki Rahmat No. 14"]]],
["Medan",[["Petisah","Jl. Gatot Subroto No. 90"],["Johor","Jl. Karya Jaya No. 28"]]],
["Makassar",[["Panakkukang","Jl. Boulevard No. 37"],["Tamalate","Jl. Metro Tanjung Bunga No. 6"]]],
["Denpasar",[["Renon","Jl. Raya Puputan No. 52"],["Sanur","Jl. Danau Tamblingan No. 19"]]],
["Balikpapan",[["Klandasan","Jl. Jenderal Sudirman No. 40"],["Selatan","Jl. MT. Haryono No. 11"]]]]
BR, BA = [], []          # nama cabang & alamat (indeks = id cabang)
for _k, _l in KOTA:
    for _s, _a in _l:
        BR.append(f"{_k} {_s}")
        BA.append(f"{_a}, {_k}")

# (id, nama, tarif per jam, minimal jam, deskripsi)
SERVICES = [
    (1,'Tukang Serbaguna',45000,2,'Pasang rak & gorden, bor dinding, rakit furnitur, perbaikan ringan.'),
    (2,'Jasa Cleaning Rumah/Apartemen',40000,2,'Lantai, dinding, kamar mandi, dapur. Alat bisa disewa terpisah.'),
    (3,'Teknisi Listrik Rumah',60000,1,'Stopkontak, saklar, lampu, cek korsleting ringan.'),
    (4,'Tukang Cat Dinding',50000,3,'Cat ulang dinding dan dempul. Cat disediakan pemesan.'),
    (5,'Teknisi AC (Cuci & Servis)',75000,1,'Cuci AC, cek freon, dan servis ringan.'),
    (6,'Tukang Pipa & Saluran Air',55000,1,'Keran bocor, saluran mampet, pasang kran dan shower.'),
    (7,'Perakit Furnitur',45000,2,'Rakit lemari, ranjang, dan meja. Membawa alat sendiri.'),
    (8,'Pengasuh Anak (Babysitter)',35000,4,'Menjaga anak di rumah oleh pengasuh berpengalaman.'),
    (9,'Jasa Pindahan Apartemen/Kos',90000,3,'Tenaga angkut, bantu bongkar dan pasang barang.'),
    (10,'Fotografer & Videografer',150000,2,'Foto dan video wisuda, acara keluarga, atau produk.'),
    (11,'Teknisi Wi-Fi & Elektronik',60000,1,'Setting router, TV, proyektor, dan CCTV ringan.'),
    (12,'Operator Alat (Pendamping)',50000,1,'Membantu mengoperasikan alat sewa seperti steam cleaner, proyektor, atau kamera.'),
    (13,'Pemasang Pengaman Rumah Bayi',55000,2,'Pasang baby gate, pengaman sudut, dan kunci laci.')
]
SERVICE = {s[0]: s for s in SERVICES}

ASURANSI_MIN = 5000
MAX_DURASI = {"jam": 24, "hari": 14, "bulan": 12}
PAYMENTS = ["QRIS", "Virtual Account", "Transfer Bank"]


def name(t):
    return f"{t['m']} {t['n']}"


def tarif(t, mode):
    return t["b"] if mode == "bulan" else t["h"] if mode == "hari" else t["j"]




def find(brand, model):
    """Cari alat berdasarkan merek & model (huruf besar/kecil diabaikan)."""
    for t in TOOLS:
        if t["m"].lower() == brand.lower() and t["n"].lower().startswith(model.lower()):
            return t
    raise KeyError(f"{brand} {model}")
