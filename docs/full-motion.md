# Video full motion (Selasa & Jumat)

Video animasi motion graphic 70-80 detik: tipografi kinetik, ilustrasi Gemini, peta, angka, langkah, perbandingan,
dan maskot Diki. Dibuat 1 kali di hari full motion, selalu dengan konfirmasi dari kamu dulu.

## Alurnya di Telegram
1. **Selasa dan Jumat pagi** (atau /ide pertama hari itu) bot mengirim 1 ide full motion, sebelum 5 ide biasa:
   - 🎬 **Buat full motion**: bot menulis naskahnya
   - 🔁 **Ide lain**: cari ide full motion lain
   - **Lewati**: hari ini tanpa full motion
   /ide berikutnya di hari yang sama hanya memberi ide biasa.
2. Setelah **Buat**, bot mengirim ringkasan naskah 8 adegan, lalu satu pesan per gambar yang perlu dibuat
   (biasanya 2-3). Salin prompt-nya ke Gemini, lalu **balas (reply) pesan itu dengan gambarnya**.
   Bisa juga kirim gambar dengan caption `fm 3` (untuk adegan 3).
3. Begitu semua gambar masuk, render mulai sendiri (±10-15 menit). Tombol 🎬 **Render sekarang** memulai render
   tanpa menunggu; adegan yang belum ada gambarnya memakai gambar koleksi.
4. Video datang dengan tombol ✅ Posting / ❌ Tolak seperti biasa.

`/fullmotion` meminta ide full motion kapan saja, `/fullmotion <topik>` langsung dengan topik kamu.

## Pengaturan (config.json)
```json
"full_motion": {"aktif": true, "hari": ["Selasa", "Jumat"], "suara": "ardi"}
```
`suara`: `ardi` (edge-tts, waktu kata paling pas) atau `reyy` (ElevenLabs lewat Classai).

## Koleksi gambar (assets/full-motion)
- `kota.jpg` kota ramai (lalu lintas bergerak di atasnya), `pantai.jpg` (burung camar, kilau laut, jalur evakuasi ke bukit
  bila adegan membahas evakuasi), `pantai_surut.jpg` (air laut surut beranimasi dari `pantai.jpg`), `lempeng.jpg`
  (penampang lempeng dengan panah dorongan dan titik tumbukan berdenyut), `ruang.jpg`, `peta.jpg`
- Adegan tanpa gambar Gemini otomatis memakai latar koleksi yang paling cocok dengan isinya (`fullmotion/latar.py`),
  tampil tajam dan bergerak, dengan Diki dan panah alur, bukan latar buram kosong. Latar yang sama dipakai berulang
  diambil dari sudut berbeda.
- `jalan.jpg` perempatan jalan aspal isometrik (latar "gedung": 6 gedung muncul di kavlingnya, kendaraan melaju di
  jalan diagonal, orang berjalan di trotoar)
- `gedung/` 6 gedung, `kendaraan/` mobil, angkot, bus, motor, ojek (dua arah), `orang/` pejalan kaki
Gambar dari Gemini, gaya garis navy + warna cerah siang hari. Video yang memakai ilustrasi AI menulis
"Ilustrasi: dibuat dengan AI (Gemini)" di layar penutup dan caption.

## Cadangan latar dari Gemini (18 Des)
- ojan membuat gambar latar sekali di Gemini untuk dipakai berulang: `/cadangan` di Telegram mengirim prompt
  (daftar di `pipeline/cadangan.py`, disalin ke `data/cadangan-prompt.json` lewat `python -m pipeline.cadangan`).
  BALAS tiap pesan prompt dengan gambarnya, atau kirim gambar dengan caption `cadangan laut`. Worker menyimpan
  file_id-nya di `data/cadangan-latar.json`. Gambar juga bisa ditaruh langsung di `assets/full-motion/cadangan/<suasana>/`.
- Suasana: langit, laut, pantai, bawah_air, hutan, gunung, sawah, desa, sungai, senja, malam, ruang.
- Naskah baru (tanda `"cadangan": true`) boleh memilih suasana yang sudah ada gambarnya sebagai `latar`. Saat render,
  adegan tanpa gambar sendiri memakai cadangan yang cocok (dari latar atau kata di narasi), yang paling lama tidak
  dipakai dulu, tidak dobel dalam satu video. Latar koleksi beranimasi (kota, gedung, lempeng, pantai_surut, peta)
  tetap dipakai. Waktu pakai dicatat di `data/cadangan-terpakai.json`.

## Bagian teknis
- `pipeline/fullmotion.py`: tahap `tawar`, `naskah`, `render`, `uji`; status di `data/full-motion.json`
- `fullmotion/`: renderer (skia + ffmpeg, 1080x1920, 30 fps); template adegan di `fullmotion/adegan.py`
- `.github/workflows/fullmotion.yml`: dijalankan Worker; push ke branch `full-motion` = uji render tanpa Telegram.
  Uji memakai naskah tetap `fullmotion/contoh-naskah.json` supaya hasilnya bisa dibandingkan; hapus file itu
  (atau set `UJI_NASKAH_BARU=1`) kalau ingin Gemini menulis naskah baru
- Worker Cloudflare: tombol `fm:*`, gambar lewat reply/caption `fm N`, perintah `/fullmotion`.
  Setelah digabung ke main, **tempel ulang isi `cloudflare/worker.js` ke Cloudflare** (sekali).

## Penutup (bumper Gemini)

- `assets/full-motion/penutup_gemini.mp4` adalah animasi penutup buatan ojan di Gemini (720x1280, tanpa suara). Diputar mulai detik 2 setelah kata "Follow", dan menahan frame terakhir kalau narasinya lebih panjang.
- Teks bawaan Gemini cacat (tulisan dobel, tanda + berubah jadi x), jadi kartu ajakan, tombol Follow, sumber, keterangan AI, label, dan nomor adegan ditimpa teks kita.
- Ekor video penutup 2,4 detik supaya bumper sempat terlihat.
- `FM_LOGO=blob|3d|lencana|neon` kembali ke logo gambar sendiri. Kalau file bumper tidak ada, otomatis pakai `blob`.

## Penutup bicara (bumper 2, 14 Des)
- `assets/full-motion/penutup_gemini_v2.mp4` (klip ojan, tanpa suara Gemini) diputar utuh 10 detik setelah narasi adegan terakhir.
- Ajakan follow dibuang dari narasi adegan terakhir; Diki mengucapkannya di klip (klip baru ojan, 14 Des): "Follow Tau Dikit Aja!" 0,55-1,98, "Biar makin tahu banyak hal!" 2,42-3,95, "Mulai dari sejarah, sampai sains," 4,72-6,45, "semua ada di sini!" 6,75-7,75 (detik klip, saat mulutnya bergerak). Suara sama dengan narasi (Ardi atau ElevenLabs), dipotong diamnya dan dipercepat/diperlambat sedikit supaya pas.
- Di atas klip hanya sumber dan kredit "Ilustrasi: dibuat dengan AI (Gemini)".
- Kalimat Diki di bumper selalu memakai suara yang sama dengan narasi dan dibuat baru di tiap video (permintaan ojan, 14 Des); `full_motion.suara_bumper` = `ardi` memaksanya tetap suara Ardi.
- Backsong full motion lebih keras dari video biasa supaya tetap terdengar di bawah narasi: volume 1,0 dan peredaman (ducking) rasio 1,6, sekitar 9 dB di bawah suara (0,7 masih terlalu lirih kata ojan, video biasa tetap 0,28). Bisa diubah lewat `full_motion.volume_musik` dan `full_motion.duck_musik`.
- Backsong: setelah render, lagu dari assets/music dipasang seperti video biasa (tenang untuk bencana, selain itu ceria), kredit lagu masuk caption.
- Uji dengan suara lain: jalankan workflow "Video full motion" dengan tahap `uji`, `suara` = `elevenlabs`, `model_eleven` = mis. `elevenlabs-v4-turbo`.

### Kirim video uji ke Telegram

Tahap `kirim_uji` (jalankan fullmotion.yml di cabang `full-motion` dengan `tahap=kirim_uji`) mengirim video uji terakhir dari cabang `fm-uji` ke Telegram seperti video full motion biasa: caption, cek fakta, dan tombol Posting / Tolak. Videonya juga disimpan sebagai artifact `video-<id>` supaya tombol Posting bisa mengambilnya.
