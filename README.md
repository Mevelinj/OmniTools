# OmniTool - aplikasi desktop

Aplikasi native (Python + CustomTkinter + SQLite), bukan web app. Tampilan **mode HP** (portrait 400 px, mengikuti prototipe PDF):
navigasi bawah, halaman penuh dengan tombol kembali, kartu 2 kolom, tombol aksi menempel di bawah. Tema oranye-navy sesuai logo.

## Menjalankan
```
pip install -r requirements.txt
python main.py
```
Windows .exe: klik `build_exe.bat` (hasil `dist\OmniTool.exe`).
Uji otomatis + screenshot semua halaman (Linux): `xvfb-run python tests/smoke_test.py`.

## Fitur
- Beranda: pintasan Invoice, Ambil Alat, dan Kembalikan; **Tanya AI** untuk rekomendasi alat dari katalog.
- Lihat 51 alat tanpa login (filter target Apartemen/Keluarga Muda/Mahasiswa, kategori, pencarian merek/model).
- Sewa per jam, hari, atau bulan. 22 cabang di 10 kota (alamat demo), stok per cabang.
- Keranjang dengan kotak centang: hanya alat terpilih yang disewa.
- Login/daftar + pilih foto KTP wajib saat menyewa (password di-hash PBKDF2). Tanpa admin, tanpa wallet.
- Checkout (pilih hari & jam seperti prototipe; QRIS/Virtual Account/Transfer Bank, simulasi), invoice (bisa disimpan .txt),
  layar Ambil Alat (kode pengambilan + konfirmasi), layar Kembalikan Alat (sisa waktu / denda telat + konfirmasi).
- Perpanjang sewa per jam/hari/bulan dengan pembayaran sendiri.
- 13 jenis tenaga ahli, dipesan terpisah dari alat, invoice sendiri.

## Tanya AI
Atur environment variable `OPENAI_API_KEY` sebelum menjalankan aplikasi. Opsional, pilih model dengan
`OMNITOOL_OPENAI_MODEL` (default `gpt-4o-mini`). Pertanyaan dan katalog alat dikirim ke OpenAI; jangan
masukkan informasi sensitif. Rekomendasi hanya menampilkan alat yang tercatat di katalog aplikasi.

## Foto produk asli
1. Otomatis: menu **Akun > Foto Produk**, isi Google API key (Custom Search API) dan Search Engine ID (cx, aktifkan Image search),
   klik **Simpan & Unduh Foto**. Aplikasi mencari "<merek> <model> <jenis>" dan menyimpan foto ke `~/.omnitool/photos`.
   Kuota gratis 100 permintaan/hari, cukup untuk 51 alat. Bisa juga lewat env `OMNITOOL_GOOGLE_KEY` dan `OMNITOOL_GOOGLE_CX`.
2. Manual: taruh foto di `photos/` sesuai nama di `photos/DAFTAR_FOTO.txt`.
Foto dari pencarian Google umumnya berhak cipta; untuk rilis publik pakai foto resmi merek atau foto sendiri.
Periksa hasil unduhan: pencarian otomatis bisa saja memilih gambar yang kurang tepat.

## Data
`~/.omnitool/omnitool.db` (akun, keranjang, sewa). Harga, merek, model, dan alamat cabang di `catalog.py` adalah estimasi/demo.

## Catatan pembaruan (cabang app)
- **Scroll**: roda mouse/touchpad bekerja di mana pun kursor berada di halaman, dan layar bisa digeser (tarik ke atas/bawah)
  seperti HP. Geser yang dimulai dari gambar alat tidak ikut membuka detail. Kolom teks tetap bisa diseleksi.
- **Tanya AI** selalu menjawab: dengan kunci OpenAI (Akun > Pengaturan AI, atau variabel `OPENAI_API_KEY`) jawabannya dari
  OpenAI; tanpa kunci atau jika OpenAI gagal, dijawab dari katalog dan aturan sewa OmniTool (offline) beserta alasan gagalnya.
- Ubin **Invoice / Ambil Alat / Kembalikan** di Beranda dibuat kecil dengan ikon berwarna dan lencana jumlah.
- Tes: `xvfb-run python tests/smoke_test.py` dan `xvfb-run python tests/test_scroll_ai.py`.
