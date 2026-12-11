"""Foto produk: tampilkan foto asli bila ada, unduh otomatis lewat Google Custom Search API (gambar), atau placeholder.

Foto dicari di:  ~/.omnitool/photos/<slug>.jpg  (hasil unduhan / foto manual), lalu folder photos/ di samping aplikasi.
Nama berkas = slug dari "<merek> <model>", mis. bosch-gsb-550-impact-drill.jpg  (lihat photos/DAFTAR_FOTO.txt).
"""
import io
import json
import os
import re
import sys
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFont

import catalog as C
import db

EXTS = (".jpg", ".jpeg", ".png", ".webp")
USER_DIR = os.path.join(db.APP_DIR, "photos")
CONFIG = os.path.join(db.APP_DIR, "config.json")
os.makedirs(USER_DIR, exist_ok=True)
API = "https://www.googleapis.com/customsearch/v1"


def res(path):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, path)


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", C.name(t).lower()).strip("-")


def find(t):
    for folder in (USER_DIR, res("photos")):
        for e in EXTS:
            p = os.path.join(folder, slug(t) + e)
            if os.path.isfile(p):
                return p
    return None


def available():
    return sum(1 for t in C.TOOLS if find(t))


def _font(size):
    for f in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except Exception:
            pass
    return ImageFont.load_default()


def _wrap(draw, text, font, width):
    lines, cur = [], ""
    for w in text.split():
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=font) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    return lines + [cur]


def placeholder(t, w, h):
    im = Image.new("RGB", (w, h), "#FED7AA")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 6, w - 7, h - 7], radius=14, fill="#FFF7ED", outline="#FB923C", width=3)
    small = h < 100
    fb, fn = _font(9 if small else max(11, h // 11)), _font(11 if small else max(13, h // 8))
    y = h * (0.28 if small else 0.22)
    d.text((w / 2, y), t["m"].upper(), font=fb, fill="#C2410C", anchor="mm")
    y += h * 0.16
    for ln in _wrap(d, t["n"], fn, w - 30)[:3]:
        d.text((w / 2, y), ln, font=fn, fill="#0F294A", anchor="mm")
        y += h * (0.2 if small else 0.13)
    if not small:
        d.text((w / 2, h - h * 0.12), "foto belum ada", font=_font(max(9, h // 16)), fill="#94A3B8", anchor="mm")
    return im


_cache = {}


def image(t, w, h):
    """PIL image ukuran (w, h): foto asli (diletakkan di tengah, latar putih) atau placeholder."""
    key = (t["id"], w, h)
    if key in _cache:
        return _cache[key]
    p = find(t)
    im = None
    if p:
        try:
            src = Image.open(p).convert("RGB")
            src.thumbnail((w - 8, h - 8))
            im = Image.new("RGB", (w, h), "white")
            im.paste(src, ((w - src.width) // 2, (h - src.height) // 2))
        except Exception:
            im = None
    _cache[key] = im or placeholder(t, w, h)
    return _cache[key]


def clear_cache():
    _cache.clear()


# ------------------------------------------------------------------ unduh otomatis
def load_config():
    cfg = {}
    try:
        cfg = json.load(open(CONFIG))
    except Exception:
        pass
    return dict(key=os.environ.get("OMNITOOL_GOOGLE_KEY", cfg.get("key", "")),
                cx=os.environ.get("OMNITOOL_GOOGLE_CX", cfg.get("cx", "")))


def save_config(key, cx):
    json.dump(dict(key=key.strip(), cx=cx.strip()), open(CONFIG, "w"))


def _get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 OmniTool"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def fetch_one(t, key, cx, api=API):
    """Cari foto '<merek> <model> <jenis>' dan simpan ke USER_DIR. Mengembalikan (path|None, pesan)."""
    query = f"{t['m']} {t['n']} {t['y']}"
    url = api + "?" + urllib.parse.urlencode(dict(key=key, cx=cx, q=query, searchType="image", num=6,
                                                   safe="active", imgSize="large"))
    try:
        data = json.loads(_get(url))
    except Exception as e:
        return None, f"API gagal: {e}"
    for it in data.get("items", []):
        try:
            im = Image.open(io.BytesIO(_get(it["link"]))).convert("RGB")
            if min(im.size) < 200:
                continue
            im.thumbnail((900, 900))
            path = os.path.join(USER_DIR, slug(t) + ".jpg")
            im.save(path, "JPEG", quality=88)
            return path, it.get("link", "")
        except Exception:
            continue
    return None, "tidak ada gambar yang bisa diunduh"


def fetch_all(key, cx, progress=None, only_missing=True, api=API):
    ok = 0
    for i, t in enumerate(C.TOOLS, 1):
        if only_missing and find(t):
            res_ok, msg = True, "sudah ada"
        else:
            p, msg = fetch_one(t, key, cx, api)
            res_ok = bool(p)
        ok += res_ok
        if progress:
            progress(i, len(C.TOOLS), C.name(t), res_ok, msg)
    clear_cache()
    return ok
