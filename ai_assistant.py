"""Asisten AI OmniTool.

Selalu memberi jawaban:
  * Jika ada kunci OpenAI (variabel lingkungan OPENAI_API_KEY atau diisi di Akun > Pengaturan AI) -> jawaban dari OpenAI.
  * Jika tidak ada kunci, atau OpenAI gagal (kunci salah, saldo habis, offline) -> jawaban dari katalog & aturan sewa
    OmniTool secara lokal, lengkap dengan alasan kegagalannya agar mudah diperbaiki.
"""
import json
import os
import re
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import catalog as C
import db

KEY_FILE = os.path.join(db.APP_DIR, "ai.json")
API = "https://api.openai.com/v1"


class AIAssistantError(RuntimeError):
    """Kesalahan konfigurasi atau API OpenAI yang bisa dijelaskan ke pengguna."""


# ------------------------------------------------------------------ kunci
def get_key():
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if key:
        return key
    try:
        with open(KEY_FILE) as f:
            return json.load(f).get("openai_key", "").strip()
    except Exception:
        return ""


def key_from_env():
    return bool(os.environ.get("OPENAI_API_KEY", "").strip())


def save_key(key):
    with open(KEY_FILE, "w") as f:
        json.dump({"openai_key": key.strip()}, f)


def clear_key():
    try:
        os.remove(KEY_FILE)
    except OSError:
        pass


def mask(key):
    return key[:3] + "..." + key[-4:] if len(key) > 8 else "(tersimpan)"


def _api_error(exc):
    """Ubah HTTPError OpenAI menjadi pesan yang menjelaskan penyebab sebenarnya."""
    detail, code = "", ""
    try:
        err = json.loads(exc.read().decode("utf-8", "replace")).get("error", {})
        detail, code = err.get("message", ""), err.get("code") or err.get("type") or ""
    except Exception:
        pass
    if exc.code == 401:
        return "Kunci OpenAI tidak valid atau sudah dicabut."
    if exc.code == 429 and "quota" in (code + detail).lower():
        return "Saldo/kuota akun OpenAI habis. Isi saldo di platform.openai.com/billing."
    if exc.code == 429:
        return "Terlalu banyak permintaan ke OpenAI. Coba lagi sebentar lagi."
    if exc.code == 404:
        return "Model OpenAI tidak tersedia untuk kunci ini. Ubah dengan variabel OMNITOOL_OPENAI_MODEL."
    return f"OpenAI menolak permintaan (HTTP {exc.code}): {detail[:160]}"


def check_key(key):
    """Uji kunci dengan memanggil daftar model. Mengembalikan (ok, pesan)."""
    req = Request(API + "/models", headers={"Authorization": "Bearer " + key})
    try:
        with urlopen(req, timeout=20):
            return True, "Kunci valid. Jawaban AI online aktif."
    except HTTPError as exc:
        return False, _api_error(exc)
    except (HTTPException, URLError, TimeoutError, OSError) as exc:
        return False, f"Tidak dapat menghubungi OpenAI: {exc}"


# ------------------------------------------------------------------ OpenAI
def _facts():
    ex = ", ".join(s[1] for s in C.SERVICES[:5])
    return (
        f"Aturan OmniTool: lihat alat tanpa login; saat menyewa wajib masuk/daftar dan memilih foto KTP. "
        f"Sewa per jam, hari, atau bulan (maks {C.MAX_DURASI['jam']} jam, {C.MAX_DURASI['hari']} hari, "
        f"{C.MAX_DURASI['bulan']} bulan per sewa; bisa diperpanjang dengan membayar lagi). Pembayaran: "
        f"{', '.join(C.PAYMENTS)} (simulasi). Alur: keranjang -> centang alat -> checkout -> invoice -> Ambil Alat "
        f"(menu Riwayat, timer mulai saat diambil) -> Kembalikan Alat. Telat dikenai denda sebesar tarif per jam alat "
        f"untuk tiap jam keterlambatan. Asuransi opsional 5% dari sewa, minimal Rp {C.ASURANSI_MIN:,}".replace(",", ".")
        + f" per alat. {len(C.BR)} cabang di {len(C.KOTA)} kota, stok per cabang (alamat demo). Tenaga ahli dipesan "
        f"terpisah dari alat, tarif per jam ({len(C.SERVICES)} jenis, mis. {ex})."
    )


def _system_prompt():
    tools = [dict(id=t["id"], name=C.name(t), type=t["y"], category=t["k"], for_=t["targets"],
                  per_hour=t["j"], per_day=t["h"], per_month=t["b"]) for t in C.TOOLS]
    return (
        "Anda asisten AI aplikasi sewa alat OmniTool. Jawab dalam bahasa Indonesia, ramah, langsung ke inti, "
        "dan selalu berikan jawaban (jangan menolak hanya karena pertanyaan di luar katalog; jawab dengan "
        "pengetahuan umum yang relevan). Untuk hal tentang OmniTool gunakan hanya fakta di bawah ini dan jangan "
        "mengarang stok, kebijakan, atau harga. Isi tool_ids hanya dengan id alat katalog yang benar-benar relevan "
        "(maksimal 3, kosongkan jika tidak ada). Balas HANYA sebagai JSON: "
        '{"answer":"jawaban","tool_ids":[id]}. ' + _facts() + " Katalog: " + json.dumps(tools, ensure_ascii=False))


def _openai(question, history, key):
    model = os.environ.get("OMNITOOL_OPENAI_MODEL", "gpt-4o-mini")
    messages = [{"role": "system", "content": _system_prompt()}, *list(history)[-8:],
                {"role": "user", "content": question}]
    payload = {"model": model, "messages": messages, "response_format": {"type": "json_object"},
               "max_tokens": 800}

    def call(body):
        req = Request(API + "/chat/completions", data=json.dumps(body).encode("utf-8"), method="POST",
                      headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        with urlopen(req, timeout=40) as r:
            return json.loads(r.read().decode("utf-8"))

    try:
        try:
            data = call(payload)
        except HTTPError as exc:
            body = exc.read().decode("utf-8", "replace") if exc.code == 400 else ""
            if "max_completion_tokens" in body:          # model baru memakai nama parameter lain
                payload["max_completion_tokens"] = payload.pop("max_tokens")
                data = call(payload)
            else:
                if exc.code == 400:
                    exc.read = lambda body=body: body.encode()  # isi sudah terbaca; sediakan lagi untuk _api_error
                raise
    except HTTPError as exc:
        raise AIAssistantError(_api_error(exc)) from exc
    except (HTTPException, URLError, TimeoutError, OSError) as exc:
        raise AIAssistantError(f"Tidak dapat menghubungi OpenAI: {exc}") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AIAssistantError("Respons OpenAI tidak dapat dibaca.") from exc

    try:
        content = (data["choices"][0]["message"]["content"] or "").strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise AIAssistantError("Respons OpenAI kosong.") from exc
    obj = None
    for cand in (content, (re.search(r"\{.*\}", content, re.S) or [None])[0] if content else None):
        try:
            obj = json.loads(cand) if cand else None
        except (json.JSONDecodeError, TypeError):
            obj = None
        if isinstance(obj, dict):
            break
    if isinstance(obj, dict) and isinstance(obj.get("answer"), str) and obj["answer"].strip():
        answer, ids = obj["answer"].strip(), obj.get("tool_ids") or []
    elif content:
        answer, ids = content, []                       # model membalas teks biasa: tetap tampilkan
    else:
        raise AIAssistantError("OpenAI tidak memberi jawaban.")
    valid, out = {t["id"] for t in C.TOOLS}, []
    for i in ids if isinstance(ids, list) else []:
        try:
            i = int(i)
        except (TypeError, ValueError):
            continue
        if i in valid and i not in out:
            out.append(i)
    if not out:                                         # alat yang disebut langsung di jawaban
        low = answer.lower()
        out = [t["id"] for t in C.TOOLS if C.name(t).lower() in low]
    return {"answer": answer, "tool_ids": out[:3]}


# ------------------------------------------------------------------ mesin lokal (offline)
STOP = {"yang", "untuk", "dengan", "saya", "aku", "mau", "ingin", "bisa", "apa", "dan", "atau", "dari", "alat", "sewa",
        "menyewa", "butuh", "perlu", "cari", "nya", "ada", "yg", "buat", "tolong", "dong", "gimana", "bagaimana"}
SYN = {
    "sofa": "karpet sofa", "karpet": "karpet sofa", "noda": "karpet sofa pembersih", "lantai": "lantai floor steam",
    "kaca": "kaca window", "jendela": "kaca window", "debu": "vacuum", "sedot": "vacuum", "vacum": "vacuum",
    "bersih": "pembersih vacuum steam", "bersihin": "pembersih vacuum steam", "kotor": "pembersih vacuum",
    "bor": "bor impact obeng", "lubang": "bor impact", "dinding": "bor impact laser", "tembok": "bor impact",
    "rak": "bor obeng laser", "gantung": "bor laser", "pasang": "bor obeng", "rakit": "obeng bor toolbox",
    "sekrup": "obeng bor", "ukur": "laser pengukur", "meteran": "laser pengukur", "plafon": "tangga",
    "tinggi": "tangga", "tangga": "tangga", "bayi": "bayi pompa stroller gendongan", "anak": "bayi stroller",
    "asi": "pompa asi", "menyusui": "pompa asi", "pompa": "pompa asi", "stroller": "stroller", "kereta": "stroller",
    "mobil": "car seat", "gendong": "gendongan", "presentasi": "proyektor", "nobar": "proyektor speaker",
    "film": "proyektor", "nonton": "proyektor", "vlog": "kamera vlog gimbal tripod", "konten": "kamera vlog lampu tripod",
    "foto": "kamera lampu tripod", "video": "kamera gimbal mikrofon", "wisuda": "kamera", "youtube": "kamera mikrofon",
    "podcast": "mikrofon", "rekam": "mikrofon kamera", "mic": "mikrofon", "zoom": "webcam", "meeting": "webcam",
    "kelas": "webcam proyektor", "online": "webcam", "pesta": "speaker", "musik": "speaker", "acara": "speaker proyektor",
    "udara": "pembersih udara", "alergi": "pembersih udara", "asap": "pembersih udara", "masak": "rice cooker air fryer ketel",
    "nasi": "rice cooker", "goreng": "air fryer", "kos": "rice cooker kipas ketel", "gerah": "kipas", "panas": "kipas",
    "setrika": "setrika uap", "baju": "setrika uap", "kusut": "setrika uap", "belajar": "whiteboard", "tulis": "whiteboard",
}
TARGET_WORDS = {"apartemen": "Apartemen", "keluarga": "Keluarga Muda", "mahasiswa": "Mahasiswa", "kuliah": "Mahasiswa",
                "kos": "Mahasiswa", "kost": "Mahasiswa"}


def _faq(q):
    n = {"jam": C.MAX_DURASI["jam"], "hari": C.MAX_DURASI["hari"], "bulan": C.MAX_DURASI["bulan"]}
    rules = [
        (("denda", "telat", "terlambat"),
         "Jika alat dikembalikan setelah waktu sewa habis, dikenai denda sebesar tarif per jam alat itu untuk tiap jam "
         "keterlambatan (dibulatkan ke atas). Tekan Kembalikan Alat di Riwayat > Dipakai sebelum waktu habis, atau "
         "Perpanjang jika masih butuh."),
        (("kembali", "balik", "pengembalian"),
         "Untuk mengembalikan: buka Riwayat > Dipakai (atau ubin Kembalikan di Beranda), lalu tekan Kembalikan Alat dan "
         "serahkan alat di cabang pengambilan. Tepat waktu = tanpa denda."),
        (("perpanjang", "tambah waktu", "extend"),
         "Tekan Perpanjang pada sewa di Riwayat, pilih jam/hari/bulan dan jumlahnya, lalu bayar lagi. Batas waktu baru "
         "langsung ditampilkan sebelum Anda membayar."),
        (("ambil", "pickup", "pengambilan"),
         "Setelah bayar, buka Riwayat > Belum Diambil (atau ubin Ambil Alat di Beranda) lalu tekan Ambil Alat pada "
         "tanggal jadwal. Timer sewa baru mulai saat alat diambil."),
        (("invoice", "struk", "bukti bayar"),
         "Invoice muncul otomatis setelah pembayaran. Lihat lagi kapan saja lewat ubin Invoice di Beranda atau tombol "
         "Invoice di Riwayat."),
        (("ktp", "login", "daftar", "masuk", "akun"),
         "Anda bisa melihat semua alat tanpa akun. Saat menyewa, masuk atau daftar lalu pilih foto KTP (wajib sekali saja)."),
        (("bayar", "pembayaran", "qris", "transfer"),
         "Metode pembayaran: " + ", ".join(C.PAYMENTS) + " (simulasi, belum tersambung ke penyedia pembayaran sungguhan)."),
        (("asuransi",), f"Asuransi kerusakan bersifat opsional: 5% dari nilai sewa, minimal Rp {C.ASURANSI_MIN:,} per alat."
         .replace(",", ".")),
        (("bulanan", "per bulan", "sebulan", "harian", "per hari", "per jam", "durasi"),
         f"Sewa bisa per jam (maks {n['jam']}), per hari (maks {n['hari']}), atau per bulan (maks {n['bulan']}) per transaksi, "
         "dan bisa diperpanjang. Sewa bulanan jauh lebih hemat daripada harian."),
        (("cabang", "lokasi", "alamat", "kota"),
         f"Ada {len(C.BR)} cabang di {len(C.KOTA)} kota ({', '.join(k for k, _ in C.KOTA)}). Pilih cabang di bagian atas "
         "aplikasi; stok dihitung per cabang. Alamat cabang saat ini data demo."),
        (("tenaga ahli", "jasa", "tukang", "teknisi", "babysitter"),
         f"Tenaga ahli dipesan terpisah dari alat lewat menu Tenaga Ahli, tarif per jam. Ada {len(C.SERVICES)} jenis, "
         "mis. " + ", ".join(s[1] for s in C.SERVICES[:6]) + "."),
        (("stok", "tersedia", "habis"),
         "Stok dihitung per cabang dan berkurang saat alat disewa, bertambah lagi setelah dikembalikan. Pilih cabang lain "
         "bila stok di cabang Anda habis."),
    ]
    for keys, ans in rules:
        if any(k in q for k in keys):
            return ans
    return None


def _score(q):
    words = [w for w in re.findall(r"[a-z0-9]+", q) if len(w) >= 3 and w not in STOP]
    terms = list(words)
    for w in words:
        terms += SYN.get(w, "").split()
    targets = {TARGET_WORDS[w] for w in words if w in TARGET_WORDS}
    scored = []
    for t in C.TOOLS:
        hay = f"{C.name(t)} {t['y']} {t['k']}".lower()
        s = sum(3 for term in set(terms) if term in hay)
        if s:
            s += sum(1 for g in targets if g in t["targets"])
            scored.append((s, -t["h"], t))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return scored


def _local(question):
    q = question.lower().strip()
    faq = _faq(q)
    scored = _score(q)
    top = [t for s, _, t in scored[:3] if s >= 3]
    if re.fullmatch(r"(halo|hai|hi|hello|selamat \w+|assalamualaikum)[ !.]*", q):
        return {"answer": "Halo! Saya asisten OmniTool. Ceritakan kebutuhanmu, mis. 'bersihkan sofa', 'pasang rak di dinding', "
                          "'rekam video presentasi', atau tanya cara ambil/kembalikan alat.", "tool_ids": []}
    if re.search(r"terima kasih|makasih|thanks", q):
        return {"answer": "Sama-sama! Kalau ada kebutuhan alat lain, tanya saja.", "tool_ids": []}
    if faq:
        extra = [t["id"] for s, _, t in scored[:3] if s >= 6]
        return {"answer": faq, "tool_ids": extra}
    if top:
        lines = [f"- {C.name(t)}: {t['y'].lower()}, {_rp(t['h'])}/hari ({_rp(t['j'])}/jam)" for t in top]
        return {"answer": "Untuk kebutuhan itu, alat yang cocok:\n" + "\n".join(lines) +
                          "\nTekan Detail untuk memilih cabang dan lama sewa (jam/hari/bulan).",
                "tool_ids": [t["id"] for t in top]}
    return {"answer": "Saya belum menemukan alat yang pas untuk itu. Coba jelaskan pekerjaannya, mis. 'bersihkan sofa bernoda', "
                      "'pasang rak di tembok', 'perlengkapan bayi', atau 'proyektor untuk presentasi'. Kategori yang ada: "
                      + ", ".join(C.CATS) + ". Untuk pertanyaan di luar sewa alat, pasang kunci OpenAI di Akun > Pengaturan AI.",
            "tool_ids": []}


def _rp(n):
    return "Rp " + f"{int(n):,}".replace(",", ".")


# ------------------------------------------------------------------ pintu masuk
def ask(question, history=()):
    """Selalu mengembalikan {'answer', 'tool_ids', 'source' ('openai'|'offline'), 'note' (alasan gagal, bila ada)}."""
    key = get_key()
    if key:
        try:
            r = _openai(question, history, key)
            r.update(source="openai", note="")
            return r
        except AIAssistantError as exc:
            r = _local(question)
            r.update(source="offline", note=str(exc))
            return r
    r = _local(question)
    r.update(source="offline", note="")
    return r
