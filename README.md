# Karyawan AI Konten (versi gratis)

Setiap hari jam 05:00 WIB, sistem ini otomatis:

1. Mencari ide fakta pengetahuan umum dan menulis naskah (Gemini).
2. Membuat gambar AI bergaya kartun 3D untuk tiap adegan (Cloudflare Workers AI).
3. Membuat suara bahasa Indonesia (suara Microsoft Edge) dan subtitle.
4. Merakit video vertikal 9:16 berdurasi sekitar 40–55 detik (FFmpeg).
5. Mengirim video ke Telegram Anda dengan tombol **✅ Posting / ❌ Tolak / 🔁 Buat video lain**.

Setelah Anda menekan ✅, paling lambat 30 menit kemudian (jam 05:00–23:00 WIB) video otomatis terposting ke
**Facebook Reels** dan **Instagram Reels**. Untuk **TikTok**, simpan video dari Telegram lalu
upload sendiri (caption-nya sudah disiapkan bot).

Semua berjalan gratis di GitHub Actions. Laptop tidak perlu menyala.

---

## Langkah setup (sekali saja, sekitar 45–60 menit)

> ⚠️ Jangan pernah kirim token/kunci rahasia di chat. Tempelkan hanya di GitHub Secrets (langkah 6).

### 1. Bot Telegram
1. Buka Telegram, cari **@BotFather**, kirim `/newbot`, lalu ikuti petunjuknya.
2. Simpan **token** yang diberikan, contohnya `123456:ABC-xyz`. Ini `TELEGRAM_BOT_TOKEN`.
3. Buka bot baru Anda, lalu tekan **Start** dan kirim pesan apa saja, misalnya "halo".
4. Buka di browser: `https://api.telegram.org/bot<TOKEN>/getUpdates` (ganti `<TOKEN>`).
   Cari `"chat":{"id":123456789` dan simpan angkanya. Ini `TELEGRAM_CHAT_ID`.

### 2. Gemini (penulis naskah)
1. Buka https://aistudio.google.com/apikey dan login dengan akun Google.
2. Klik **Create API key** dan simpan kuncinya. Ini `GEMINI_API_KEY`.

### 3. Cloudflare (pembuat gambar)
1. Daftar gratis di https://dash.cloudflare.com.
2. Di halaman utama dashboard, salin **Account ID**. Ini `CLOUDFLARE_ACCOUNT_ID`.
3. Buka **My Profile → API Tokens → Create Token**, pilih template **Workers AI**, lalu klik Create.
   Simpan tokennya. Ini `CLOUDFLARE_API_TOKEN`.

### 4. Instagram + Facebook
1. Di aplikasi Instagram buka **Pengaturan → Jenis akun → Beralih ke akun profesional**
   (pilih Kreator atau Bisnis).
2. Pastikan Anda punya **Halaman Facebook**, lalu hubungkan Instagram ke Halaman itu
   (Halaman Facebook → Pengaturan → Akun tertaut → Instagram).
3. Buka https://developers.facebook.com, login, lalu klik **My Apps → Create App**.
   Pilih kegunaan yang berhubungan dengan *Halaman* dan *Instagram*, dan beri nama bebas.
   Aplikasi boleh tetap dalam mode *Development* karena hanya dipakai untuk akun Anda sendiri.
4. Buka **Graph API Explorer** (https://developers.facebook.com/tools/explorer/):
   - Pilih aplikasi Anda, lalu pilih **User Token**.
   - Centang izin `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`,
     `instagram_basic`, `instagram_content_publish`, dan `business_management`.
   - Klik **Generate Access Token**, lalu izinkan Halaman dan akun Instagram Anda.
5. Klik ikon ⓘ di samping token, pilih **Open in Access Token Tool**, lalu klik
   **Extend Access Token** dan salin token panjangnya.
6. Kembali ke Explorer, tempel token panjang itu, lalu jalankan `GET me/accounts`.
   Dari hasilnya, salin:
   - `id` Halaman Anda sebagai `FB_PAGE_ID`
   - `access_token` Halaman sebagai `FB_PAGE_TOKEN` (token ini tidak kedaluwarsa)
7. Jalankan `GET <FB_PAGE_ID>?fields=instagram_business_account`, lalu salin `id`-nya sebagai `IG_USER_ID`.

### 5. GitHub (tempat sistem berjalan)
1. Daftar gratis di https://github.com.
2. Buat repository baru yang **Private**, misalnya bernama `karyawan-ai-konten`.
3. Upload semua file proyek ini, termasuk folder `.github`.
   (Atau sambungkan GitHub ke Claude supaya Claude yang mengunggahnya.)

### 6. Isi kunci rahasia di GitHub
Di repository buka **Settings → Secrets and variables → Actions → New repository secret**, lalu tambahkan:

| Nama | Isi |
|---|---|
| `TELEGRAM_BOT_TOKEN` | dari langkah 1 |
| `TELEGRAM_CHAT_ID` | dari langkah 1 |
| `GEMINI_API_KEY` | dari langkah 2 |
| `CLOUDFLARE_ACCOUNT_ID` | dari langkah 3 |
| `CLOUDFLARE_API_TOKEN` | dari langkah 3 |
| `FB_PAGE_ID` | dari langkah 4 |
| `FB_PAGE_TOKEN` | dari langkah 4 |
| `IG_USER_ID` | dari langkah 4 |

### 7. Coba jalankan
Buka tab **Actions → Buat video → Run workflow**. Sekitar 5–10 menit kemudian video masuk ke Telegram.
Tekan ✅ Posting. Kalau tidak mau menunggu jadwal per jam, buka **Actions → Cek persetujuan & posting → Run workflow**.

---

## Tambahan: YouTube Shorts otomatis (gratis, opsional)
1. Buka https://console.cloud.google.com, lalu buat project baru (misalnya `karyawan-ai`).
2. Buka **APIs & Services → Library**, cari **YouTube Data API v3**, lalu klik **Enable**.
3. Buka **OAuth consent screen** dan pilih **External**. Isi nama aplikasi dan email Anda, lalu di bagian
   *Audience* klik **Publish app** supaya statusnya **In production**. Dengan status ini, token tidak kedaluwarsa tiap 7 hari.
4. Buka **Credentials → Create Credentials → OAuth client ID**, lalu pilih jenis **Web application**.
   Di *Authorized redirect URIs* tambahkan `https://developers.google.com/oauthplayground`.
   Simpan **Client ID** dan **Client secret**.
5. Buka https://developers.google.com/oauthplayground:
   - Klik ikon ⚙️ di kanan atas, centang **Use your own OAuth credentials**, lalu isi Client ID dan secret tadi.
   - Di kolom kiri ketik `https://www.googleapis.com/auth/youtube.upload`, lalu klik **Authorize APIs**.
     Login dengan akun yang punya channel YouTube. Kalau muncul peringatan "aplikasi belum diverifikasi",
     klik **Advanced → Go to ... (unsafe)**. Aman, karena ini aplikasi Anda sendiri.
   - Klik **Exchange authorization code for tokens**, lalu salin **Refresh token**.
6. Tambahkan 3 secret di GitHub: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, dan `YT_REFRESH_TOKEN`.

> Catatan: aplikasi API YouTube yang belum diaudit hanya boleh meng-upload video sebagai **Private**.
> Sampai audit disetujui, ubah videonya ke **Publik** di aplikasi YouTube Studio (sekali klik).
> Ajukan audit gratis di https://support.google.com/youtube/contact/yt_api_form.
> Pilih tujuan "upload konten sendiri ke channel sendiri".

## Tambahan: analisis statistik mingguan untuk /ide (gratis, opsional)
Tiap Minggu pagi workflow **Analisis statistik mingguan** membaca statistik YouTube dan Instagram, meminta Gemini
merangkum topik mana yang ramai dan mana yang sepi, menyimpan hasilnya ke `data/pola.json`, lalu mengirim
laporannya ke Telegram. `/ide` (dan ide pagi) memakai pola itu saat memilih 5 ide.

- **YouTube:** di project Google Cloud yang sama dengan langkah YouTube di atas, buka **APIs & Services → Credentials →
  Create Credentials → API key**. Batasi kuncinya ke **YouTube Data API v3**, lalu simpan sebagai secret `YT_API_KEY`.
  (Opsional, untuk data lama tonton: buat ulang refresh token di OAuth Playground dengan 3 scope sekaligus:
  `youtube.upload`, `youtube.readonly`, dan `yt-analytics.readonly`, lalu ganti isi `YT_REFRESH_TOKEN`.)
- **Instagram:** memakai `FB_PAGE_TOKEN` dan `IG_USER_ID` yang sudah ada (like dan komentar). Jumlah views butuh izin
  tambahan `instagram_manage_insights` saat membuat token.
- **TikTok:** belum ada API gratis, jadi tidak ikut dibaca.
- **Shorts viral:** dengan `YT_API_KEY` yang sama, `/ide` juga mencari Shorts berbahasa Indonesia 7 hari terakhir
  yang paling banyak ditonton (kata kunci: fakta unik, sejarah, sains, ternyata) dan memakainya sebagai bahan ide.
  Sekali jalan memakai sekitar 404 dari 10.000 unit kuota gratis per hari. Kata kunci bisa diubah di
  `KATA_KUNCI_SHORTS` (`pipeline/ide.py`); setiap kata kunci memakai 100 unit.

Jalankan pertama kali dari **Actions → Analisis statistik mingguan → Run workflow**.

## Tambahan: balas komentar dengan Gemini (gratis, opsional)
Workflow **Balas komentar** membaca komentar baru di YouTube, Instagram dan TikTok 4x sehari (±08.00, 12.00, 16.00,
20.00 WITA), atau saat Anda mengetik `/komentar` di Telegram. Gemini menulis draf balasan untuk tiap komentar, lalu draf
dikirim ke Telegram dengan tombol **✅ Kirim / ❌ Lewati**. Untuk mengganti isinya, **balas (reply) pesan draf** dengan
teks Anda sendiri, dan teks itu yang terkirim. Spam, promosi dan komentar kasar dilewati Gemini dan dilaporkan di Telegram.
Komentar yang menyinggung politik, agama, bencana, atau menanyakan hal di luar isi video ditandai ⚠️ supaya Anda cek dulu.

Cara kirim diatur di `config.json` bagian `balas_komentar`:
- `"mode": "telegram"` (bawaan): semua draf dicek dulu di Telegram.
- `"mode": "campuran"`: komentar ringan langsung dibalas, yang bertanda ⚠️ tetap masuk Telegram.
- `"mode": "otomatis"`: semua draf langsung dibalas, kecuali yang dilewati.
- `maks_per_jalan` (15) dan `maks_umur_hari` (14): batas jumlah komentar per jalan dan umur komentar yang dibalas.

Setiap platform butuh izin membalas. Platform yang belum disiapkan dilewati saja.
1. **Instagram:** buat ulang token seperti langkah 4, tapi centang juga izin **`instagram_manage_comments`**. Ganti isi
   secret `FB_PAGE_TOKEN` dengan token Halaman yang baru. (Tanpa izin ini Instagram menolak dengan "Missing Permission".)
2. **YouTube:** di OAuth Playground (seperti bagian YouTube di atas), isi scope
   `https://www.googleapis.com/auth/youtube.force-ssl`, lalu Authorize dan Exchange. Simpan refresh token-nya sebagai
   secret baru **`YT_REFRESH_TOKEN_KOMENTAR`** (`YT_REFRESH_TOKEN` untuk upload tidak perlu diubah). Membaca komentar
   memakai `YT_API_KEY` yang sudah ada.
3. **TikTok (lewat Windsor.ai):** TikTok hanya membuka API komentar untuk aplikasi bisnis yang disetujui, jadi bot memakai
   akun TikTok yang sudah tersambung di Windsor.ai. Di dashboard Windsor salin **API key** dan simpan sebagai secret
   **`WINDSOR_API_KEY`**, lalu nyalakan *write actions* di **Settings → API Access**. Data komentar dari Windsor bisa
   tertinggal beberapa jam.
4. **Cloudflare:** tempel ulang isi `cloudflare/worker.js` yang baru di Cloudflare Workers lalu Deploy, supaya tombol
   komentar dan perintah `/komentar` dikenali.

Pemakaian GitHub Actions: sekitar 1 menit per jalan, jadi ±120 menit/bulan untuk jadwal 4x sehari, ditambah ±1 menit
per balasan yang dikirim. Komentar yang sudah dibalas atau dilewati dicatat di `data/komentar.json` dan tidak muncul lagi.

## Mengubah pengaturan
Edit `config.json` langsung di GitHub (ikon pensil):
- `tema`: daftar tema konten yang dipilih acak setiap hari
- `suara`: `id-ID-ArdiNeural` (pria) atau `id-ID-GadisNeural` (wanita)
- `gaya_gambar`: gaya visual gambar AI
- `jumlah_adegan`, `durasi_detik`: panjang video

**Musik latar (opsional):** upload file MP3 bebas royalti (misalnya dari YouTube Audio Library)
ke `assets/music.mp3`.

**Jam posting:** ubah baris `cron` di `.github/workflows/generate.yml` (dalam UTC; WIB = UTC+7).

## Batas versi gratis
- Gemini gratis: naskah boleh dipakai Google untuk melatih AI. Untuk konten publik ini aman.
- Cloudflare gratis: sekitar 200 gambar/hari, jauh lebih dari cukup.
- GitHub private gratis: 2.000 menit/bulan. Sistem ini memakai sekitar 1.300 menit untuk 1 video/hari.
- Suara Edge tidak resmi. Kalau suatu hari berhenti, sistem otomatis memakai suara Gemini.
- Video disimpan 7 hari. Lewat dari itu, tombol ✅ tidak bisa dipakai lagi.
- Kalau ada yang gagal, bot mengirim pesan ⚠️ ke Telegram.
