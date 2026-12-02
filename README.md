# 50 Kosakata Bahasa Inggris

Situs belajar 50 kosakata akademik bahasa Inggris untuk mahasiswa Indonesia. Isinya kartu belajar yang bisa dibalik dan digeser, audio pelafalan, ikon dan foto untuk setiap arti, serta kuis 10 soal pilihan ganda.

## Isi proyek

| File / folder | Isi |
|---|---|
| `index.html` | Halaman utama: kartu belajar dan kuis |
| `icons.js` | Data ikon (SVG) untuk setiap kata |
| `audio/` | 50 file MP3 pelafalan |
| `api/photo.py` | Fungsi backend yang mencari foto di Unsplash (dipakai Vercel dan `server.py`) |
| `server.py` | Server lokal untuk mencoba situs di komputer |
| `vercel.json` | Pengaturan rute untuk Vercel |
| `tools/` | Skrip pembuat audio dan pengambil ikon |
| `ICON-CREDITS.md` | Sumber dan lisensi setiap ikon |
| `.env.example` | Contoh file pengaturan (tanpa nilai rahasia) |

## Variabel lingkungan

| Nama | Isi |
|---|---|
| `UNSPLASH_ACCESS_KEY` | Access Key dari https://unsplash.com/oauth/applications (rahasia, hanya di server) |
| `SUPABASE_URL` | Project URL Supabase, misalnya `https://<project-ref>.supabase.co` (publik) |
| `SUPABASE_PUBLISHABLE_KEY` | Publishable key Supabase, `sb_publishable_...` (publik) |

Key Unsplash hanya dipakai di sisi server (`api/photo.py`). Browser hanya menerima alamat foto dan nama fotografer. Nilai Supabase dikirim ke browser lewat `/config.js` (dibuat oleh `api/config.py` atau `server.py`), yang menolak secret key atau service_role key. File `.env` dan `.env.local` tidak ikut diunggah ke GitHub (lihat `.gitignore`).

## Menjalankan di komputer

1. Salin `.env.example` menjadi `.env`, lalu isi `UNSPLASH_ACCESS_KEY`.
2. Buat lingkungan Python dan pasang edge-tts (hanya perlu untuk membuat audio baru):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install edge-tts
   ```
3. Jalankan server, lalu buka http://127.0.0.1:8000
   ```powershell
   .\.venv\Scripts\python.exe server.py
   ```

Membuat audio untuk kata yang belum punya audio: `.\.venv\Scripts\python.exe tools\generate_audio.py`

## Deploy ke Vercel

- Framework Preset: `Other`, tanpa build command.
- Tambahkan `UNSPLASH_ACCESS_KEY` di **Settings → Environment Variables**.
- `api/photo.py` otomatis menjadi fungsi serverless di `/api/photo/<kata>`.

## Atribusi & lisensi pihak ketiga

- **Ikon:** [Phosphor Icons](https://phosphoricons.com/), Copyright (c) 2023 Phosphor Icons, Lisensi MIT. Diambil melalui [Iconify](https://iconify.design/). Teks lisensi lengkap ada di [`licenses/phosphor-icons-LICENSE.txt`](licenses/phosphor-icons-LICENSE.txt), dan sumber setiap ikon ada di [`ICON-CREDITS.md`](ICON-CREDITS.md).
- **Foto:** dari [Unsplash](https://unsplash.com/) melalui Unsplash API, di bawah [Unsplash License](https://unsplash.com/license). Foto ditampilkan langsung dari server Unsplash, dan nama fotografer beserta tautan ke Unsplash ditampilkan di setiap foto sesuai [pedoman API Unsplash](https://help.unsplash.com/en/articles/2511315-guideline-attribution).
- **Audio pelafalan:** dibuat dengan [edge-tts](https://github.com/rany2/edge-tts) (LGPL-3.0 dan MIT) memakai suara `en-US-AriaNeural` dari layanan text-to-speech Microsoft Edge. Library edge-tts tidak disertakan di repo ini, hanya file MP3 hasilnya.
