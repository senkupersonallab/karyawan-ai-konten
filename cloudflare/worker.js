// Penerima tombol & perintah Telegram -> menjalankan GitHub Actions.
// Perintah: /naskah <JSON dari Claude> (atau kirim file .txt dengan caption /naskah), /topik <topik>,
//           /prompt [gaya], /ide [tema], /fullmotion [topik], /foto, /hapusfoto, /komentar, /bantuan
//           Balas komentar: tombol kk:<kunci> (kirim draf) / kl:<kunci> (lewati); membalas (reply) pesan draf
//           "💬 ..." dengan teks lain = kirim teks itu sebagai balasan (workflow komentar.yml, data/komentar.json).
//           Foto/gambar dengan caption "adegan 3" = dipakai di adegan 3 video /naskah berikutnya
//           (disimpan di data/foto-adegan.json, jadi GITHUB_TOKEN butuh Contents: Read and write).
//           Video pendek dengan caption "adegan 3" (atau "biasa 3") = klip bergerak di bingkai foto adegan 3 video biasa
//           (maks 20 MB, batas unduhan bot Telegram; tersimpan dengan "jenis": "video").
//           Video/GIF full motion: BALASAN ke pesan prompt gambar latar "🖼️ ... LATAR ADEGAN 3" atau caption "fm 3" =
//           latar bergerak adegan 3 (data/full-motion.json, "jenis": "video"; objek bergerak adegan itu tidak ditunggu lagi).
//           Video full motion (Selasa & Jumat, lihat config.json "full_motion"): tombol fm:* di Telegram, dan gambar
//           Gemini dikirim sebagai BALASAN (reply) ke pesan prompt gambar, atau dengan caption "fm 3".
//           Objek selingan (burung, awan, motor... yang bergerak di gambar adegan): /selingan mengirim prompt Gemini
//           (data/selingan-prompt.json); gambar yang dikirim sebagai BALASAN ke pesan "🎞️ SELINGAN ..." atau dengan
//           caption "selingan motor" disimpan di data/selingan.json.
//           Stiker milik ojan: gambar (sebaiknya satu benda di latar putih) dengan caption "stiker jam pasir" disimpan di
//           data/stiker-milik.json (maks 5 gambar per nama, tidak habis dipakai). Video biasa berikutnya memakainya kalau
//           objek adegannya benda yang sama (pipeline/stiker_milik.py). /stiker = daftar, /hapusstiker jam pasir = hapus.
//           Video stok milik ojan (1 Jan 2027): video dengan caption "stok ombak pantai" disimpan di data/stok-video.json
//           (maks 10 video per nama, tidak habis dipakai, dipakai bergantian). Video biasa memakainya untuk adegan yang
//           butuh klip bergerak bertema sama (pipeline/stok_video.py). /stok = daftar, /hapusstok ombak pantai = hapus.
//           Video panjang mendatar (16:9, 8-10 menit, workflow panjang.yml, status di data/panjang.json): kirim file naskah .txt
//           yang diawali "NASKAH TAU DIKIT" (caption /panjang boleh), lalu file suara dari Google AI Studio (WAV/MP3/M4A,
//           maks 20 MB per file, boleh beberapa file berurutan) atau link Google Drive untuk file yang lebih besar, lalu
//           tombol ▶️ Siapkan. Gaya animasi flat (motion/src/flat), musik latar dan efek suara. Tombol pj:render / pj:batal.
//           Klip bergerak per adegan (misal dari Google Flow): BALAS pesan prompt "🎨 GAMBAR GEMINI 5 VIDEO PANJANG" dengan
//           VIDEO-nya, atau kirim video dengan caption "pj 5" (maks 20 MB; lebih besar: kirim "pj 5 <link Google Drive>").
//           Disimpan di data/panjang.json "klip": {"5": {file_id} | {link}}. /hapusklip 5 = batal pakai klip itu.
//           Setelah render: foto thumbnail seri + tombol pj:yt (unggah ke YouTube, langsung publik, pipeline/yt_panjang.py).
// Jadwal (Settings -> Triggers -> Cron Triggers): "30 22 * * *" = kirim 5 ide tema jam 05:30 WIB,
//                                                "15 0 * * *"  = buat video harian jam 07:15 WIB
// Tempel seluruh isi file ini di Cloudflare Workers (Edit code), lalu Deploy.
//
// Secrets/variabel yang dibutuhkan di Cloudflare (Settings -> Variables and Secrets):
//   TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, GITHUB_TOKEN, WEBHOOK_SECRET (bebas, huruf+angka),
//   GITHUB_REPO = senkupersonallab/karyawan-ai-konten
//
// Setelah itu buka sekali: https://<nama-worker>.<akun>.workers.dev/setup?key=<WEBHOOK_SECRET>

const ghApi = (env) => (path, opts = {}) =>
  fetch(`https://api.github.com/repos/${env.GITHUB_REPO}/${path}`, {
    ...opts,
    headers: {
      Authorization: `Bearer ${(env.GITHUB_TOKEN || "").trim()}`,
      Accept: "application/vnd.github+json",
      "User-Agent": "karyawan-ai-worker",
      ...(opts.headers || {}),
    },
  });
const dispatch = (env, workflow, inputs = {}) =>
  ghApi(env)(`actions/workflows/${workflow}/dispatches`, { method: "POST", body: JSON.stringify({ ref: "main", inputs }) });

export default {
  // Cloudflare cron triggers (GitHub's own schedule is unreliable)
  async scheduled(event, env, ctx) {
    if (event.cron === "30 22 * * *") ctx.waitUntil(dispatch(env, "ide.yml"));
    else if (event.cron === "15 0 * * *") ctx.waitUntil(dispatch(env, "generate.yml"));
  },

  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const token = (env.TELEGRAM_BOT_TOKEN || "").trim().replace(/^bot/i, "");
    const tg = (method, body) =>
      fetch(`https://api.telegram.org/bot${token}/${method}`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify(body),
      }).then((r) => r.json());

    // One-time setup: point Telegram at this worker.
    if (request.method === "GET" && url.pathname === "/setup") {
      if (url.searchParams.get("key") !== env.WEBHOOK_SECRET) return new Response("Kunci salah", { status: 403 });
      const res = await tg("setWebhook", {
        url: `${url.origin}/telegram`,
        secret_token: env.WEBHOOK_SECRET,
        allowed_updates: ["callback_query", "message"],
        drop_pending_updates: false,
      });
      return new Response(res.ok ? "✅ Berhasil! Tombol Telegram sekarang langsung terhubung." : `Gagal: ${JSON.stringify(res)}`, {
        headers: { "content-type": "text/plain; charset=utf-8" },
      });
    }

    if (request.method !== "POST" || url.pathname !== "/telegram") return new Response("ok");
    if (request.headers.get("X-Telegram-Bot-Api-Secret-Token") !== env.WEBHOOK_SECRET) {
      return new Response("forbidden", { status: 403 });
    }

    // Answer Telegram at once and do the work afterwards. Telegram resends an update whose answer is slow or is not
    // a proper "ok" (each resend started another GitHub run: one press gave five "Menulis naskah" messages on
    // 15 Dec). Updates already seen by this worker are skipped too.
    const update = await request.json();
    if (sudahDiproses(update.update_id)) return new Response("ok");
    const kerja = proses(update, env, tg, token).catch((e) => console.log("gagal memproses update", update.update_id, e));
    if (ctx && ctx.waitUntil) ctx.waitUntil(kerja);
    else await kerja;
    return new Response("ok");
  },
};

const DIPROSES = new Map();
function sudahDiproses(id) {
  if (id === undefined || id === null) return false;
  const now = Date.now();
  for (const [k, t] of DIPROSES) if (now - t > 3600000) DIPROSES.delete(k);
  if (DIPROSES.has(id)) return true;
  DIPROSES.set(id, now);
  return false;
}

// Telegram refuses to answer a button press after a short while; a resent old press is skipped, not acted on again.
const terlambat = (ans) => ans && ans.ok === false && /too old|invalid/i.test(ans.description || "");

async function proses(update, env, tg, token) {
    const gh = ghApi(env);
    const generate = (inputs) =>
      gh("actions/workflows/generate.yml/dispatches", { method: "POST", body: JSON.stringify({ ref: "main", inputs }) });

    if (update.message) {
      await handleMessage(update.message, env, tg, gh, generate, token);
      return;
    }
    const cq = update.callback_query;
    if (!cq || String(cq.message?.chat?.id) !== String(env.TELEGRAM_CHAT_ID).trim()) return;

    const [action, videoId] = (cq.data || "").split(":");
    const chat = cq.message.chat.id;
    if (action === "fm") { await fullMotionTombol(videoId, cq, env, tg, gh); return; }
    if (action === "pj") { await panjangTombol(videoId, cq, env, tg, gh); return; }
    if (action === "kk" || action === "kl") { await komentarTombol(action, videoId, cq, tg, gh); return; }
    if (action === "pg") {
      // "which video is this picture for?" answered: pg:fm:3 or pg:vb:3
      const say = (text, extra = {}) => tg("sendMessage", { chat_id: chat, text, ...extra });
      if (terlambat(await tg("answerCallbackQuery", { callback_query_id: cq.id, text: "Disimpan…" }))) return;
      await tg("editMessageReplyMarkup", { chat_id: chat, message_id: cq.message.message_id, reply_markup: { inline_keyboard: [] } });
      const foto = cq.message.reply_to_message || {};
      const klip = foto.video || foto.animation || ((foto.document?.mime_type || "").startsWith("video/") ? foto.document : null);
      const gambar = klip || (foto.photo ? foto.photo[foto.photo.length - 1] : (foto.document?.mime_type || "").startsWith("image/") ? foto.document : null);
      const n = Number((cq.data || "").split(":")[2]);
      if (!gambar || !n) return say("⚠️ Gambarnya tidak ketemu. Kirim ulang dengan caption \"fm 3\" untuk full motion atau \"biasa 3\" untuk video biasa.");
      if (videoId === "fm") await fullMotionGambar(n, gambar, env, say, gh, 0, !!klip);
      else await simpanFotoBiasa(n, gambar, gh, say, !!klip);
      return;
    }
    if (action === "ide") {
      await tg("answerCallbackQuery", { callback_query_id: cq.id, text: `Menyiapkan template ide ${videoId}…` });
      const say = (text) => tg("sendMessage", { chat_id: chat, text });
      const raw = { headers: { Accept: "application/vnd.github.raw" } };
      const [ri, rp] = await Promise.all([gh("contents/data/ide.json", raw), gh("contents/docs/prompt-claude-scrapbook.txt", raw)]);
      if (ri.status !== 200 || rp.status !== 200) { await say(`⚠️ Gagal membaca ide/template dari GitHub (${ri.status}/${rp.status}).`); return; }
      const ide = (await ri.json()).ide?.[Number(videoId) - 1];
      if (!ide) { await say("⚠️ Ide tidak ditemukan. Ketik /ide untuk ide baru."); return; }
      const topik = `TOPIK: ${ide.tema}\nSudut/hook yang disarankan: ${ide.hook}\nKenapa dibuat sekarang: ${ide.alasan}`;
      const p = (await rp.text()).replace("TOPIK: [TULIS TOPIK ATAU IDE KAMU DI SINI]", topik);
      await say(`✅ Ide ${videoId}: ${ide.tema}\nSalin pesan berikut ke chat Claude atau Gemini (sudah terisi topiknya). Mereka akan memberi file .txt berisi JSON: kirim file itu ke sini (atau tempel JSON-nya dengan /naskah).`);
      for (let i = 0; i < p.length; i += 4000) await say(p.slice(i, i + 4000));
      return;
    }
    // image preview before rendering: bb:N toggles "drop scene N's pictures", ln:<run> renders, bt:<run> cancels
    if (action === "bb" || action === "ln" || action === "bt") {
      const kb = cq.message.reply_markup?.inline_keyboard || [];
      if (action === "bb") {
        for (const row of kb) for (const b of row) if (b.callback_data === cq.data) b.text = b.text.startsWith("🗑") ? `✓ ${videoId}` : `🗑 ${videoId}`;
        await tg("editMessageReplyMarkup", { chat_id: chat, message_id: cq.message.message_id, reply_markup: { inline_keyboard: kb } });
        await tg("answerCallbackQuery", { callback_query_id: cq.id, text: `Adegan ${videoId} ditandai` });
        return;
      }
      await tg("editMessageReplyMarkup", { chat_id: chat, message_id: cq.message.message_id, reply_markup: { inline_keyboard: [] } });
      if (action === "bt") {
        await tg("answerCallbackQuery", { callback_query_id: cq.id, text: "Dibatalkan" });
        await tg("sendMessage", { chat_id: chat, text: "❌ Video dibatalkan. Gambar kiriman yang belum dipakai tetap tersimpan." });
        return;
      }
      const buang = kb.flat().filter((b) => b.text.startsWith("🗑")).map((b) => b.callback_data.split(":")[1]).join(",");
      await tg("answerCallbackQuery", { callback_query_id: cq.id, text: "Render dimulai…" });
      const res = await generate({ lanjut: videoId, buang });
      await tg("sendMessage", { chat_id: chat, text: res.status === 204
        ? `🎬 Render dimulai${buang ? ` (gambar adegan ${buang} dibuang)` : ""}. Video siap ±8-10 menit.`
        : `⚠️ Gagal menghubungi GitHub (${res.status}).` });
      return;
    }
    const label = { ok: "Memposting…", no: "Ditolak", redo: "Membuat video lain…" }[action] || "Diproses…";

    if (terlambat(await tg("answerCallbackQuery", { callback_query_id: cq.id, text: label }))) return;
    // Remove the buttons so the same video cannot be pressed twice.
    await tg("editMessageReplyMarkup", { chat_id: chat, message_id: cq.message.message_id, reply_markup: { inline_keyboard: [] } });

    const res = await gh("actions/workflows/publish.yml/dispatches", {
      method: "POST",
      body: JSON.stringify({ ref: "main", inputs: { action, video_id: videoId } }),
    });
    if (res.status === 204) {
      if (action === "ok") await tg("sendMessage", { chat_id: chat, text: "⏳ Sedang memposting, hasilnya sekitar 2–3 menit lagi." });
    } else {
      await tg("sendMessage", { chat_id: chat, text: `⚠️ Gagal menghubungi GitHub (${res.status}). Cek GITHUB_TOKEN di Cloudflare.` });
    }
}

const BANTUAN = `Perintah bot Tau Dikit:
/prompt — kirim template untuk chat Claude (tambahkan nama gaya, misal /prompt kartun)
/naskah {JSON} — buat video dari naskah Claude (tempel jawaban Claude setelah /naskah). Atau kirim saja file .txt/.json naskahnya ke sini, tanpa caption juga bisa
/topik <topik> — Gemini menulis naskah dari topik kamu
/ide — cari 5 ide tema yang sedang ramai hari ini (otomatis juga tiap pagi jam 05:30). Tambahkan tema untuk ide soal satu hal, misal /ide mesir. Selasa & Jumat, /ide pertama hari itu juga menawarkan 1 ide video FULL MOTION
/fullmotion [topik] — minta ide video full motion kapan saja (atau langsung dengan topik kamu)
Gambar untuk video full motion: BALAS (reply) pesan prompt gambar dari bot dengan gambarnya, atau kirim dengan caption "fm 3" (latar adegan 3) atau "fm 3.1" (objek bergerak 1 di adegan 3)
Kirim gambar dengan caption "adegan 3" — gambar dari Gemini dipakai di adegan 3 (kirim sebelum /naskah, atau saat preview gambar sebelum tekan Lanjut). Kalau video full motion juga menunggu adegan itu, bot bertanya untuk video yang mana. Caption "fm 3" = full motion, "biasa 3" = video biasa
Kirim VIDEO pendek dengan caption "adegan 3" — klipnya diputar tanpa suara di bingkai foto adegan 3 video biasa (cukup beberapa detik, maksimal 20 MB). Bisa juga sebagai BALASAN ke pesan prompt gambar "📸 ... ADEGAN 3"
Video full motion yang sudah jadi bisa dirender ulang: kirim gambar/video baru dengan caption "fm 3", lalu tekan 🎬 Render ulang di balasan bot
Video full motion: BALAS pesan prompt gambar latar "🖼️ ... LATAR ADEGAN 3" dengan VIDEO atau GIF dari Gemini (tegak 9:16, maks 20 MB), atau kirim dengan caption "fm 3". Video jadi latar bergerak satu layar penuh tanpa suara, diulang sampai adegannya selesai. Objek bergerak dan selingan tetap pakai gambar
/selingan [nama] — kirim prompt Gemini untuk objek kecil yang bergerak (burung, awan, motor, perahu, orang...) yang belum ada gambarnya. BALAS tiap pesan prompt dengan gambarnya, atau kirim gambar dengan caption "selingan motor". Video full motion berikutnya menempelkan objek ini di gambar adegan yang cocok
Kirim gambar dengan caption "stiker jam pasir" — disimpan sebagai stiker milikmu (sebaiknya satu benda di latar putih). Video biasa berikutnya memakainya setiap kali ada adegan dengan benda itu, menggantikan stiker dari Pixabay. Satu nama bisa sampai 5 gambar (dipilih acak tiap video); kirim beberapa sekaligus cukup dengan caption di salah satunya
/stiker — lihat stiker milikmu yang tersimpan
/hapusstiker <nama> — hapus stiker milikmu dengan nama itu, misal /hapusstiker jam pasir
Kirim VIDEO dengan caption "stok ombak pantai" — disimpan sebagai video stok milikmu (maks 20 MB, cukup beberapa detik). Video biasa berikutnya memakainya untuk adegan yang butuh klip bergerak bertema sama, bergantian kalau satu nama punya beberapa video, menggantikan klip Pixabay. Satu nama bisa sampai 10 video; kirim beberapa sekaligus cukup dengan caption di salah satunya
/stok — lihat video stok milikmu
/hapusstok <nama> — hapus video stok dengan nama itu, misal /hapusstok ombak pantai
/foto — lihat gambar dan video adegan yang sudah tersimpan
/hapusfoto — hapus semua gambar dan video adegan yang tersimpan
Gambar objek untuk video biasa: BALAS pesan prompt "🔎 OBJEK 2 ADEGAN 4 (nelayan)" dengan gambarnya (latar putih), atau kirim gambar dengan caption "objek 4.2 nelayan". Objek muncul di baris bawah foto saat katanya diucapkan, dan gambarnya disimpan sebagai stiker supaya dipakai lagi
/komentar — baca komentar baru YouTube dan Instagram sekarang (otomatis juga 4x sehari). Tiap draf balasan Gemini datang dengan tombol ✅ Kirim / ❌ Lewati; balas (reply) pesan draf dengan teks lain untuk mengganti isinya
Video panjang YouTube (mendatar 16:9, 8-10 menit): kirim file naskah .txt dari Claude (diawali NASKAH TAU DIKIT), lalu file suara dari Google AI Studio (maks 20 MB per file, boleh beberapa file berurutan; file lebih besar kirim link Google Drive), lalu tekan ▶️ Siapkan. Bot mengirim foto pratinjau tiap adegan dan prompt gambar Gemini: BALAS tiap prompt dengan gambarnya (atau caption "pj 3"), lalu tekan 🎬 Render. Setelah jadi, bot mengirim thumbnail seri dan tombol 📤 Unggah ke YouTube (langsung publik)
/thumbteks A | B | C | D | E — ganti teks thumbnail video panjang (kata utama | baris kuning | pita merah | 2 baris kecil)
/thumb <nomor> — ganti latar thumbnail video panjang dengan gambar Gemini nomor itu, misal /thumb 7
Klip video untuk adegan video panjang (misal dari Google Flow): BALAS pesan prompt "🎨 GAMBAR GEMINI 5 VIDEO PANJANG" dengan videonya, atau kirim video dengan caption "pj 5". Klip diputar tanpa suara di adegan itu, menggantikan gambarnya. Maks 20 MB; lebih besar kirim "pj 5 <link Google Drive>"
/hapusklip <nomor> — batal pakai klip video untuk gambar nomor itu, misal /hapusklip 5
/bantuan — daftar perintah ini`;

// ---------------------------------------------------------------- long horizontal video (panjang.yml)
const PJ = "data/panjang.json";
const MAKS_UNDUH = 20 * 1024 * 1024; // Telegram lets a bot download files up to 20 MB only
const menit = (s) => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`;
const tombolSiapkan = { inline_keyboard: [[{ text: "▶️ Siapkan video", callback_data: "pj:siap" }, { text: "❌ Batal", callback_data: "pj:batal" }]] };

async function terimaNaskahPanjang(dok, body, gh, say) {
  const judul = (body.match(/^\s*NASKAH TAU DIKIT:\s*(.+)$/m) || [])[1] || "tanpa judul";
  const blok = (body.match(/^BLOK \d+\./gm) || []).length;
  if (!blok) return say("⚠️ Naskah video panjang harus punya baris \"BLOK 1. NAMA\" untuk tiap bagian.");
  const res = await ubahFoto(gh, () => ({ status: "menunggu_suara", naskah_file_id: dok.file_id, judul, blok, suara: [], durasi: 0, gemini: {}, klip: {}, buang: [], waktu: new Date().toISOString() }), PJ, "Naskah video panjang");
  if (res.error) return say(`⚠️ Naskah gagal disimpan (${res.error}).`);
  return say(`📜 Naskah video panjang "${judul}" diterima (${blok} blok).\n\nSekarang kirim suaranya dari Google AI Studio: file WAV/MP3/M4A, maksimal 20 MB per file. Boleh beberapa file berurutan (misalnya per blok), urutannya sesuai kiriman. File yang lebih besar dari 20 MB: unggah ke Google Drive, atur akses "Siapa saja yang memiliki link", lalu kirim link-nya ke sini.`);
}

async function terimaSuaraPanjang(a, gh, say) {
  if ((a.file_size || 0) > MAKS_UNDUH)
    return say(`⚠️ File suara ${(a.file_size / 1048576).toFixed(1)} MB, bot hanya bisa mengunduh sampai 20 MB. Pilihannya: kirim per bagian (misalnya per blok), atau unggah ke Google Drive dengan akses "Siapa saja yang memiliki link" lalu kirim link-nya ke sini.`);
  let tolak = "";
  const res = await ubahFoto(gh, (d) => {
    if (d.status !== "menunggu_suara") { tolak = "Belum ada naskah video panjang. Kirim dulu file naskah .txt-nya (diawali NASKAH TAU DIKIT)."; return d; }
    d.suara = [...(d.suara || []), a.file_id];
    d.durasi = (d.durasi || 0) + (a.duration || 0);
    return d;
  }, PJ, "Suara video panjang");
  if (tolak) return say(tolak);
  if (res.error) return say(`⚠️ Suara gagal disimpan (${res.error}).`);
  const n = res.data.suara.length + (res.data.suara_link ? 1 : 0);
  return say(`🎙️ Suara bagian ${n} diterima${a.duration ? ` (${menit(a.duration)})` : ""}. Total ${n} file${res.data.durasi ? `, ${menit(res.data.durasi)}` : ""}. Kirim bagian berikutnya kalau ada, atau tekan Siapkan.`, { reply_markup: tombolSiapkan });
}

async function terimaLinkPanjang(link, gh, say) {
  let tolak = "";
  const res = await ubahFoto(gh, (d) => {
    if (d.status !== "menunggu_suara") { tolak = "Link diterima, tapi belum ada naskah video panjang yang menunggu suara."; return d; }
    d.suara_link = link;
    return d;
  }, PJ, "Link suara video panjang");
  if (tolak) return say(tolak);
  if (res.error) return say(`⚠️ Link gagal disimpan (${res.error}).`);
  return say("🔗 Link Google Drive untuk suara disimpan. Pastikan aksesnya \"Siapa saja yang memiliki link\". Tekan Siapkan kalau suaranya sudah lengkap.", { reply_markup: tombolSiapkan });
}

async function simpanGeminiPanjang(n, gambar, gh, say) {
  const res = await ubahFoto(gh, (d) => { d.gemini = { ...(d.gemini || {}), [n]: gambar.file_id }; return d; }, PJ, "Gambar Gemini video panjang");
  if (res.error) return say(`⚠️ Gambar gagal disimpan (${res.error}).`);
  const ada = Object.keys(res.data.gemini).map(Number).sort((a, b) => a - b).join(", ");
  return say(`🖼️ Gambar Gemini ${n} untuk video panjang disimpan. Sudah ada: ${ada}.${Object.keys(res.data.klip || {}).length ? ` Klip video: ${Object.keys(res.data.klip).map(Number).sort((a, b) => a - b).join(", ")}.` : ""} Tekan 🎬 Render kalau sudah cukup.`);
}

const isiPanjang = (d) => {  // "Gambar: 1-4, 6. Klip: 3, 6." for the bot's replies
  const urut = (o) => Object.keys(o || {}).map(Number).sort((a, b) => a - b).join(", ") || "-";
  return `Gambar: ${urut(d.gemini)}. Klip video: ${urut(d.klip)}.`;
};

// ojan 29 Des ("bot video panjang bisa menerima adegan video, saya ada saldo google flow"): a moving clip for picture n's scene
async function simpanKlipPanjang(n, klip, gh, say) {
  if (klip.file_id && (klip.file_size || 0) > MAKS_VIDEO)
    return say(`⚠️ Klip terlalu besar (${(klip.file_size / 1048576).toFixed(1)} MB). Bot Telegram hanya bisa mengunduh sampai 20 MB.\n\nUnggah klipnya ke Google Drive (akses "Siapa saja yang memiliki link"), lalu kirim: pj ${n} <link>`);
  const isi = klip.file_id ? { file_id: klip.file_id, durasi: klip.duration || 0 } : { link: klip.link };
  let tolak = "";
  const res = await ubahFoto(gh, (d) => {
    if (!d.run_siapkan) { tolak = "Belum ada video panjang yang disiapkan. Klip dikirim setelah prompt gambar Gemini muncul."; return d; }
    d.klip = { ...(d.klip || {}), [n]: isi };
    return d;
  }, PJ, "Klip video panjang");
  if (tolak) return say(tolak);
  if (res.error) return say(`⚠️ Klip gagal disimpan (${res.error}).`);
  const pendek = isi.durasi && isi.durasi < 5 ? " Klipnya pendek, jadi diputar sedikit lebih pelan lalu berhenti di frame terakhir sampai adegan selesai." : "";
  return say(`🎥 Klip untuk gambar ${n} video panjang disimpan, diputar tanpa suara di adegannya.${pendek}\n${isiPanjang(res.data)} Tekan 🎬 Render kalau sudah cukup.`);
}

async function hapusKlipPanjang(n, gh, say) {
  const res = await ubahFoto(gh, (d) => { const k = { ...(d.klip || {}) }; delete k[n]; d.klip = k; return d; }, PJ, "Hapus klip video panjang");
  if (res.error) return say(`⚠️ Gagal (${res.error}).`);
  return say(`🗑 Klip gambar ${n} tidak dipakai lagi; adegannya kembali memakai gambar Gemini.\n${isiPanjang(res.data)}`);
}

async function simpanThumbPanjang(gambar, env, gh, say) {  // Gemini picture for the long video's YouTube thumbnail
  const res = await ubahFoto(gh, (d) => ({ ...d, thumb_file: gambar.file_id }), PJ, "Gambar thumbnail video panjang");
  if (res.error) return say(`⚠️ Gambar thumbnail gagal disimpan (${res.error}).`);
  const d = res.data;
  if (d.status === "selesai" && d.run_siapkan) {  // video already rendered: send the new thumbnail + upload button again
    const r2 = await dispatch(env, "panjang.yml", { tahap: "kartu", run: String(d.run_siapkan) });
    return say(r2.status === 204 ? "🖼️ Gambar thumbnail disimpan. Thumbnail baru dan tombol unggah dikirim ±2 menit lagi." : `⚠️ Gagal menghubungi GitHub (${r2.status}).`);
  }
  return say("🖼️ Gambar thumbnail video panjang disimpan. Teks, lencana seri, dan Diki ditambahkan setelah render.");
}

async function buangPanjang(text, gh, say) {
  const nomor = (text.match(/\d{1,3}/g) || []).map(Number);
  const res = await ubahFoto(gh, (d) => { d.buang = [...new Set([...(d.buang || []), ...nomor])].sort((a, b) => a - b); return d; }, PJ, "Buang foto video panjang");
  if (res.error) return say(`⚠️ Gagal disimpan (${res.error}).`);
  return say(`🗑 Foto adegan ${res.data.buang.join(", ")} tidak dipakai saat render (adegan itu tampil tanpa foto).`);
}

async function panjangTombol(aksi, cq, env, tg, gh) {
  const chat = cq.message.chat.id;
  const say = (text) => tg("sendMessage", { chat_id: chat, text });
  if (terlambat(await tg("answerCallbackQuery", { callback_query_id: cq.id, text: "Diproses…" }))) return;
  await tg("editMessageReplyMarkup", { chat_id: chat, message_id: cq.message.message_id, reply_markup: { inline_keyboard: [] } });
  const r = await gh(`contents/${PJ}?ref=main`);
  const d = r.status === 200 ? JSON.parse(unb64((await r.json()).content)) : {};
  if (aksi === "batal") {
    await ubahFoto(gh, (x) => ({ ...x, status: "batal" }), PJ, "Video panjang dibatalkan");
    return say("❌ Video panjang dibatalkan.");
  }
  if (aksi === "siap") {
    if (d.status !== "menunggu_suara" || !((d.suara || []).length || d.suara_link)) return say("⚠️ Belum ada naskah dan suara video panjang.");
    await ubahFoto(gh, (x) => ({ ...x, status: "disiapkan" }), PJ, "Video panjang disiapkan");
    const res = await dispatch(env, "panjang.yml", { tahap: "siapkan" });
    return say(res.status === 204 ? "⏳ Menyiapkan video panjang: mencocokkan suara dengan naskah dan menyusun adegan animasi. Foto pratinjau tiap adegan dan prompt gambar Gemini dikirim ±15-20 menit lagi." : `⚠️ Gagal menghubungi GitHub (${res.status}).`);
  }
  if (aksi === "render") {
    if (!d.run_siapkan) return say("⚠️ Video panjang belum disiapkan.");
    await ubahFoto(gh, (x) => ({ ...x, status: "render" }), PJ, "Video panjang dirender");
    const res = await dispatch(env, "panjang.yml", { tahap: "render", run: String(d.run_siapkan) });
    return say(res.status === 204 ? `🎬 Render video panjang dimulai${Object.keys(d.gemini || {}).length ? ` dengan ${Object.keys(d.gemini).length} gambar Gemini` : ""}${Object.keys(d.klip || {}).length ? ` dan ${Object.keys(d.klip).length} klip video` : ""}, lengkap dengan musik latar dan efek suara. Hasilnya dikirim ke sini ±15-20 menit lagi.` : `⚠️ Gagal menghubungi GitHub (${res.status}).`);
  }
  if (aksi === "yt") {  // upload the finished 1080p video to YouTube, public right away (ojan, 26 Des)
    if (d.status === "terunggah" && d.youtube_id) return say(`ℹ️ Video panjang ini sudah diunggah: https://youtu.be/${d.youtube_id}`);
    if (d.status !== "selesai" || !d.run_render || !d.run_siapkan) return say("⚠️ Belum ada video panjang yang selesai dirender untuk diunggah.");
    const res = await dispatch(env, "panjang.yml", { tahap: "unggah", run: String(d.run_siapkan), run_render: String(d.run_render) });
    return say(res.status === 204 ? `📤 Mengunggah "${d.judul || "video panjang"}" ke YouTube (langsung publik) dengan thumbnail seri. Link dikirim ke sini ±5-10 menit lagi.` : `⚠️ Gagal menghubungi GitHub (${res.status}).`);
  }
}

const jsonOk = (t) => {
  try { JSON.parse(t.replace(/[“”]/g, '"').replace(/’/g, "'")); return true; } catch { return false; }
};
const FOTO = "data/foto-adegan.json";
const b64 = (t) => btoa(String.fromCharCode(...new TextEncoder().encode(t)));
const unb64 = (t) => new TextDecoder().decode(Uint8Array.from(atob(t.replace(/\n/g, "")), (c) => c.charCodeAt(0)));

// read-modify-write of a JSON file in the repo (retries when two photos arrive at once)
async function ubahFoto(gh, fn, FOTO = "data/foto-adegan.json", pesan = "Foto adegan dari Telegram") {
  for (let i = 0; i < 5; i++) {
    const r = await gh(`contents/${FOTO}?ref=main`);
    let data = {}, sha;
    if (r.status === 200) {
      const j = await r.json();
      sha = j.sha;
      try { data = JSON.parse(unb64(j.content)); } catch { data = {}; }
    } else if (r.status !== 404) return { error: r.status };
    const baru = fn(data);
    const w = await gh(`contents/${FOTO}`, {
      method: "PUT",
      body: JSON.stringify({ message: pesan, content: b64(JSON.stringify(baru, null, 1) + "\n"), branch: "main", ...(sha ? { sha } : {}) }),
    });
    if (w.status === 200 || w.status === 201) return { data: baru };
    if (w.status !== 409 && w.status !== 422) return { error: w.status };
    await new Promise((ok) => setTimeout(ok, 400 + Math.random() * 800));
  }
  return { error: 409 };
}
const daftarFoto = (d) => Object.keys(d.adegan || {}).map(Number).sort((a, b) => a - b);
// "adegan 2, 3 (video), 5" for the bot's messages
const daftarIsi = (d) => "adegan " + daftarFoto(d).map((n) => (d.adegan[n]?.jenis === "video" ? `${n} (video)` : `${n}`)).join(", ");

async function handleMessage(msg, env, tg, gh, generate, token) {
  const chat = msg.chat?.id;
  if (String(chat) !== String(env.TELEGRAM_CHAT_ID).trim()) return;
  const say = (text, extra = {}) => tg("sendMessage", { chat_id: chat, text, ...extra });
  let text = (msg.text || msg.caption || "").trim();

  // a short video clip for a regular video's scene: video, GIF-like animation or video sent as file, caption "adegan 3"
  // voice for the long horizontal video: audio file, voice note, or an audio file sent as document
  const suara = msg.audio || msg.voice || ((msg.document?.mime_type || "").startsWith("audio/") || /\.(wav|mp3|m4a|aac|ogg|flac)$/i.test(msg.document?.file_name || "") ? msg.document : null);
  if (suara) return terimaSuaraPanjang(suara, gh, say);
  const drive = text.match(/https:\/\/(?:drive|docs)\.google\.com\/\S+/);
  const balasPj = msg.reply_to_message?.text || "";
  const gPj = (balasPj.startsWith("🎨") && balasPj.match(/GAMBAR GEMINI (\d{1,2}) VIDEO PANJANG/)) || text.match(/^pj\s*(\d{1,2})\b/i);
  if (drive && gPj && !msg.photo && !msg.video) return simpanKlipPanjang(Number(gPj[1]), { link: drive[0] }, gh, say);  // big clip on Drive
  if (drive && !text.startsWith("/")) return terimaLinkPanjang(drive[0], gh, say);
  const gbrPj = msg.photo ? msg.photo[msg.photo.length - 1] : (msg.document?.mime_type || "").startsWith("image/") ? msg.document : null;
  if (gPj && gbrPj) return simpanGeminiPanjang(Number(gPj[1]), gbrPj, gh, say);
  if (gbrPj && (balasPj.startsWith("🖼️ PROMPT THUMBNAIL VIDEO PANJANG") || /^pj\s*thumb/i.test(text))) return simpanThumbPanjang(gbrPj, env, gh, say);
  if (balasPj.startsWith("Setelah gambar Gemini terkirim") && /^buang/i.test(text)) return buangPanjang(text, gh, say);
  const video = msg.video || msg.animation || ((msg.document?.mime_type || "").startsWith("video/") ? msg.document : null);
  if (video && gPj) return simpanKlipPanjang(Number(gPj[1]), video, gh, say);  // long video: clip for picture N's scene
  if (video) return terimaVideo(msg, video, text, gh, say, tg);

  // an image for a scene: photo (or image sent as file) with caption "adegan 3"
  const gambar = msg.photo ? msg.photo[msg.photo.length - 1] : (msg.document?.mime_type || "").startsWith("image/") ? msg.document : null;
  if (gambar) {
    // full motion: a reply to the bot's picture prompt ("... ADEGAN 3 ..." or "... ADEGAN 3 OBJEK 1 ..."),
    // or caption "fm 3" (background of scene 3) / "fm 3.1" (moving object 1 of scene 3)
    const balas = msg.reply_to_message?.text || "";
    // a small reserve object: a reply to the bot's "🎞️ SELINGAN motor ..." prompt, or caption "selingan motor"
    const sel = (balas.startsWith("🎞️") && balas.match(/SELINGAN ([a-z0-9-]+)/)) || text.match(/^selingan\s+([a-z0-9 -]+)/i);
    if (sel) return simpanSelingan(sel[1], gambar, gh, say);
    // ojan's own sticker kept for later videos: caption "stiker jam pasir", a reply to the bot's "🧩 Stiker ..." message,
    // or a picture without caption in the same album as one captioned "stiker ..."
    const stk = text.match(/^stiker\s+(.+)/i) || (balas.startsWith("🧩") && balas.match(/^🧩 Stiker "([^"]+)"/));
    if (stk) return simpanStiker(stk[1], gambar, msg.media_group_id, gh, say);
    if (/^stok\s/i.test(text)) return say("⚠️ Video stok harus berupa video, bukan gambar. Untuk gambar benda, pakai caption \"stiker ...\".");
    if (!text && msg.media_group_id) {
      const nama = await grupStiker(gh, msg.media_group_id);
      if (nama) return simpanStiker(nama, gambar, null, gh, say);
    }
    // ojan 1 Jan: a narration object (e.g. "nelayan") for a regular video: a reply to the bot's "🔎 OBJEK 2 ADEGAN 4"
    // prompt, or caption "objek 4.2" (scene 4, object 2)
    const obB = balas.startsWith("🔎") && balas.match(/OBJEK (\d) ADEGAN (\d{1,2}) \(([^)]+)\)/);
    const obC = text.match(/^objek\s*(\d{1,2})\s*[.,-]\s*(\d)\s*(.*)$/i);
    if (obB || obC) return simpanObjek(obB ? Number(obB[2]) : Number(obC[1]), obB ? Number(obB[1]) : Number(obC[2]), gambar, gh, say,
      ((obB ? obB[3] : obC[3]) || "").trim());
    // a regular video: a reply to the bot's "📸 Gambar k/5 VIDEO BIASA ADEGAN 3" Gemini prompt
    const vb = balas.startsWith("📸") && balas.match(/ADEGAN (\d{1,2})/);
    if (vb) return simpanFotoBiasa(Number(vb[1]), gambar, gh, say);
    const fm = (balas.startsWith("🖼️") && balas.match(/ADEGAN (\d{1,2})(?: OBJEK (\d))?/)) || text.match(/^fm\s*(\d{1,2})(?:\s*(?:\.|objek)\s*(\d))?/i);
    if (fm) return fullMotionGambar(Number(fm[1]), gambar, env, say, gh, fm[2] ? Number(fm[2]) : 0);
    const m = text.match(/(?:adegan|biasa)\s*(\d{1,2})/i);
    if (!m) return say('Gambar diterima, tapi untuk adegan berapa? Kirim ulang dengan caption, misal: adegan 3');
    const n = Number(m[1]);
    // a full-motion video is still waiting for this scene and the photo is not a reply to a regular video's preview card:
    // ask which video it is for instead of guessing (the buttons read the photo back from the reply)
    const keBiasa = balas.includes("Cek gambar") || /^biasa\s*\d/i.test(text);
    if (!keBiasa && (await fmMenunggu(gh, n)))
      return tg("sendMessage", {
        chat_id: chat,
        text: `Gambar adegan ${n} ini untuk video yang mana? Video full motion juga sedang menunggu gambar adegan ${n}.`,
        reply_parameters: { message_id: msg.message_id },
        reply_markup: { inline_keyboard: [[{ text: "🎞️ Full motion", callback_data: `pg:fm:${n}` }, { text: "📹 Video biasa", callback_data: `pg:vb:${n}` }]] },
      });
    return simpanFotoBiasa(n, gambar, gh, say);
  }
  // a reply to a comment draft ("💬 ... #k<kunci>") = send this text as the reply instead of Gemini's draft
  const draf = msg.reply_to_message?.text || "";
  const k = draf.startsWith("💬") && draf.match(/#k([0-9a-f]{10})\s*$/);
  if (k && text && !text.startsWith("/")) return kirimKomentar(gh, k[1], text, say);
  return handleTeks(msg, text, chat, env, tg, gh, generate, token, say);
}

// Telegram lets a bot download files up to 20 MB only (getFile); a bigger clip is refused right away.
const MAKS_VIDEO = 20 * 1024 * 1024;
async function terimaVideo(msg, video, text, gh, say, tg) {
  const balas = msg.reply_to_message?.text || "";
  if (/^selingan/i.test(text) || balas.startsWith("🎞️"))
    return say("⚠️ Objek selingan harus berupa gambar (lembar 6 pose), bukan video.");
  if (/^stiker/i.test(text) || balas.startsWith("🧩"))
    return say("⚠️ Stiker harus berupa gambar (sebaiknya satu benda di latar putih), bukan video.");
  // ojan's own stock clip kept for later videos (ojan 1 Jan: the same beach/waves clip kept coming back):
  // caption "stok ombak pantai", a reply to the bot's "🎬 Stok ..." message, or a video without caption in the same album
  let stok = text.match(/^stok\s+(.+)/i)?.[1] || (balas.startsWith("🎬 Stok") && balas.match(/^🎬 Stok "([^"]+)"/)?.[1]);
  if (!stok && !text && msg.media_group_id) stok = await grupStok(gh, msg.media_group_id);
  if (stok) {
    if ((video.file_size || 0) > MAKS_VIDEO)
      return say(`⚠️ Video terlalu besar (${(video.file_size / 1048576).toFixed(1)} MB). Bot Telegram hanya bisa mengunduh sampai 20 MB. Potong jadi beberapa detik saja, lalu kirim lagi.`);
    return simpanStok(stok, video, msg.media_group_id, gh, say);
  }
  // full motion: a reply to the bot's "🖼️ ... LATAR ADEGAN 3" prompt, or caption "fm 3"
  const fm = (balas.startsWith("🖼️") && balas.match(/ADEGAN (\d{1,2})(?: OBJEK (\d))?/)) || text.match(/^fm\s*(\d{1,2})(?:\s*(?:\.|objek)\s*(\d))?/i);
  if (fm && fm[2]) return say("⚠️ Objek bergerak harus berupa gambar (lembar pose). Video hanya untuk latar adegan: balas pesan prompt LATAR ADEGAN, atau caption \"fm 3\".");
  const vb = balas.startsWith("📸") && balas.match(/ADEGAN (\d{1,2})/);
  const m = fm || vb || text.match(/(?:adegan|biasa)\s*(\d{1,2})/i);
  if (!m) return say('Video diterima, tapi untuk adegan berapa? Kirim ulang dengan caption, misal: adegan 3 (video biasa) atau fm 3 (full motion)');
  if ((video.file_size || 0) > MAKS_VIDEO)
    return say(`⚠️ Video terlalu besar (${(video.file_size / 1048576).toFixed(1)} MB). Bot Telegram hanya bisa mengunduh sampai 20 MB. Potong jadi beberapa detik saja, lalu kirim lagi.`);
  const n = Number(m[1]);
  if (fm) return fullMotionGambar(n, video, null, say, gh, 0, true);
  // "adegan 3" while a full-motion video also waits for scene 3: ask which video it is for (as for a picture)
  const keBiasa = vb || balas.includes("Cek gambar") || /^biasa\s*\d/i.test(text);
  if (!keBiasa && (await fmMenunggu(gh, n)))
    return tg("sendMessage", {
      chat_id: msg.chat.id,
      text: `Video adegan ${n} ini untuk video yang mana? Video full motion juga sedang menunggu adegan ${n}.`,
      reply_parameters: { message_id: msg.message_id },
      reply_markup: { inline_keyboard: [[{ text: "🎞️ Full motion", callback_data: `pg:fm:${n}` }, { text: "📹 Video biasa", callback_data: `pg:vb:${n}` }]] },
    });
  return simpanFotoBiasa(n, video, gh, say, true);
}

// is the full-motion job waiting for a picture for scene n?
async function fmMenunggu(gh, n) {
  const r = await gh(`contents/${FM}?ref=main`);
  if (r.status !== 200) return false;
  try {
    const d = JSON.parse(unb64((await r.json()).content));
    return d.status === "menunggu_gambar" && (d.butuh || []).includes(n) && !(d.gambar || {})[n];
  } catch { return false; }
}

async function simpanObjek(n, k, gambar, gh, say, nama = "") {
  if (n < 1 || n > 14 || k < 1 || k > 3) return say("Nomor objek tidak dikenal. Balas pesan prompt 🔎 OBJEK dari bot, atau caption misal: objek 4.2");
  const res = await ubahFoto(gh, (d) => {
    d.objek = d.objek || {};
    d.objek[`${n}.${k}`] = { file_id: gambar.file_id, waktu: new Date().toISOString() };
    return d;
  }, FOTO, "Gambar objek dari Telegram");
  if (res.error === 403 || res.error === 404) return say("⚠️ Gambar tidak bisa disimpan: GITHUB_TOKEN di Cloudflare perlu izin Contents: Read and write.");
  if (res.error) return say(`⚠️ Gambar objek gagal disimpan (${res.error}). Coba kirim lagi.`);
  const ada = Object.keys(res.data.objek || {}).sort().join(", ");
  // ojan 1 Jan: the picture is also kept as his sticker under the object's word, so later videos reuse it without a prompt
  nama = nama.toLowerCase().replace(/\s+/g, " ").slice(0, 40);
  const id = nama ? idStiker(nama) : "";
  let simpan = "";
  if (id) {
    const st = await ubahFoto(gh, (d) => {
      d.stiker = d.stiker || {};
      const s = d.stiker[id] || { nama, gambar: [] };
      s.gambar = (s.gambar || []).filter((g) => g.file_id !== gambar.file_id);
      s.gambar.push({ file_id: gambar.file_id, waktu: new Date().toISOString() });
      s.gambar = s.gambar.slice(-MAKS_STIKER);
      d.stiker[id] = s;
      return d;
    }, STIKER, `Stiker milik ojan dari objek: ${id}`);
    if (!st.error) simpan = ` Juga disimpan sebagai stiker "${nama}", jadi video berikutnya memakainya lagi.`;
  }
  return say(`🔎 Gambar objek ${k} adegan ${n} disimpan (tersimpan: ${ada}).${simpan} Setelah semua masuk, tekan ✅ Lanjut render di kartu Cek gambar.`);
}

async function simpanFotoBiasa(n, gambar, gh, say, video = false) {
    if (n < 1 || n > 14) return say("Nomor adegan harus 1 sampai 14.");
    const apa = video ? "Video" : "Gambar";
    const res = await ubahFoto(gh, (d) => {
      d.adegan = d.adegan || {};
      d.adegan[n] = { file_id: gambar.file_id, waktu: new Date().toISOString(), ...(video ? { jenis: "video" } : {}) };
      return d;
    });
    if (res.error === 403 || res.error === 404)
      return say(`⚠️ ${apa} tidak bisa disimpan: GITHUB_TOKEN di Cloudflare perlu izin Contents: Read and write.`);
    if (res.error) return say(`⚠️ ${apa} gagal disimpan (${res.error}). Coba kirim lagi.`);
    return say(`${video ? "🎬" : "🖼️"} ${apa} adegan ${n} disimpan untuk video biasa. Tersimpan: ${daftarIsi(res.data)}.\nSetelah semua terkirim, kirim naskahnya dengan /naskah, atau tekan ✅ Lanjut render di kartu Cek gambar.`);
}

async function handleTeks(msg, text, chat, env, tg, gh, generate, token, say) {

  // a .txt/.json file (e.g. the naskah.txt Claude or Gemini made): read its content, caption /naskah optional
  let dariFile = false;
  const dok = msg.document;
  const teksFile = dok && (/^text\//.test(dok.mime_type || "") || /json/.test(dok.mime_type || "") || /\.(txt|json)$/i.test(dok.file_name || ""));
  if (teksFile) {
    // Telegram lets a bot download files up to 20 MB only
    if ((dok.file_size || 0) > 20 * 1024 * 1024) return say("⚠️ File lebih dari 20 MB, bot tidak bisa mengunduhnya. Naskah JSON biasanya jauh lebih kecil: cek lagi filenya.");
    const f = await tg("getFile", { file_id: dok.file_id });
    if (!f.ok) return say("⚠️ File tidak bisa dibaca.");
    const body = (await fetch(`https://api.telegram.org/file/bot${token}/${f.result.file_path}`).then((r) => r.text())).replace(/^\uFEFF/, "");
    if (text.startsWith("/panjang") || (/^\s*NASKAH TAU DIKIT/.test(body) && /^BLOK \d+\./m.test(body))) return terimaNaskahPanjang(dok, body, gh, say);
    if (text.startsWith("/naskah") || body.includes('"adegan"')) { text = "/naskah " + body; dariFile = true; }
    else return say("⚠️ File ini bukan naskah JSON (tidak ada bagian \"adegan\"). Kirim file .txt berisi JSON dari Claude/Gemini.");
  }
  const cmd = (text.match(/^\/(\w+)/) || [])[1]?.toLowerCase();
  const arg = text.replace(/^\/\w+(@\w+)?/, "").trim();

  if (cmd === "naskah" || (!cmd && text.startsWith("{") && text.includes('"adegan"'))) {
    const naskah = cmd ? arg : text;
    if (!naskah.includes("{")) return say("Tempel JSON dari Claude setelah /naskah. Ketik /prompt untuk ambil template-nya.");
    const json = naskah.slice(naskah.indexOf("{"), naskah.lastIndexOf("}") + 1);
    if (dariFile && !jsonOk(json))
      return say("⚠️ JSON di file belum lengkap atau rusak. Minta Claude/Gemini kirim ulang file .txt berisi JSON LENGKAP.");
    if (!json.includes('"adegan"') || (naskah.length > 3900 && !jsonOk(json)))
      return say("⚠️ Naskah sepertinya terpotong. Telegram memotong pesan panjang: salin blok JSON saja, atau kirim sebagai file .txt dengan caption /naskah.");
    const res = await generate({ naskah: json.slice(0, 60000) });
    return say(res.status === 204 ? "📥 Naskah diterima, sedang dicek & dibuat videonya (±10-15 menit)." : `⚠️ Gagal menghubungi GitHub (${res.status}).`);
  }
  if (cmd === "topik") {
    if (!arg) return say("Tulis topiknya, misal: /topik kenapa langit berwarna biru");
    const res = await generate({ topic: arg.slice(0, 300) });
    return say(res.status === 204 ? `📥 Topik "${arg}" diterima. Video dibuat Gemini (±10-15 menit).` : `⚠️ Gagal menghubungi GitHub (${res.status}).`);
  }
  if (cmd === "thumb") {  // "/thumb 7" = long-video thumbnail background from Gemini picture 7, then resend card + button
    const n = parseInt(arg, 10);
    if (!n) return say("Tulis nomor gambar Gemini untuk latar thumbnail, misal /thumb 7");
    const res = await ubahFoto(gh, (d) => ({ ...d, thumb_gambar: n, thumb_file: null }), PJ, "Latar thumbnail video panjang");
    if (res.error) return say(`⚠️ Gagal menyimpan (${res.error}).`);
    const d = res.data;
    if (!d.run_siapkan || !(d.gemini || {})[String(n)]) return say(`⚠️ Gambar Gemini ${n} tidak ada di video panjang yang sekarang.`);
    const r2 = await dispatch(env, "panjang.yml", { tahap: "kartu", run: String(d.run_siapkan) });
    return say(r2.status === 204 ? `🖼️ Membuat ulang thumbnail dengan gambar Gemini ${n} (±2 menit).` : `⚠️ Gagal menghubungi GitHub (${r2.status}).`);
  }
  if (cmd === "hapusklip") {  // "/hapusklip 5" = picture 5's scene goes back to the still picture
    const n = parseInt(arg, 10);
    if (!n) return say("Tulis nomor klipnya, misal /hapusklip 5");
    return hapusKlipPanjang(n, gh, say);
  }
  if (cmd === "thumbteks") {  // "/thumbteks MERDEKA! | 1945 | ATAU MATI! | PERTEMPURAN | AMBARAWA" = long-video thumbnail text
    const p = arg.split("|").map((x) => x.trim().toUpperCase());
    if (!p[0]) return say("Tulis teks thumbnail dipisah garis tegak, misal:\n/thumbteks MERDEKA! | 1945 | ATAU MATI! | PERTEMPURAN | AMBARAWA\nBagian yang dikosongkan tidak ditampilkan.");
    const teks = { utama: p[0].slice(0, 16), kedua: (p[1] || "").slice(0, 14), pukul: (p[2] || "").slice(0, 18), sub: p.slice(3, 5).filter(Boolean).map((x) => x.slice(0, 22)) };
    const res = await ubahFoto(gh, (d) => ({ ...d, thumb_teks: teks }), PJ, "Teks thumbnail video panjang");
    if (res.error) return say(`⚠️ Gagal menyimpan (${res.error}).`);
    const d = res.data;
    if (d.status !== "selesai" || !d.run_siapkan) return say("📝 Teks thumbnail disimpan. Dipakai saat thumbnail dibuat setelah render.");
    const r2 = await dispatch(env, "panjang.yml", { tahap: "kartu", run: String(d.run_siapkan) });
    return say(r2.status === 204 ? "📝 Teks thumbnail disimpan. Thumbnail baru dan tombol unggah dikirim ±2 menit lagi." : `⚠️ Gagal menghubungi GitHub (${r2.status}).`);
  }
  if (cmd === "ide") {
    const tema = arg.trim().slice(0, 100);  // "/ide mesir" = 5 ideas all about Mesir
    const res = await gh("actions/workflows/ide.yml/dispatches", { method: "POST", body: JSON.stringify({ ref: "main", inputs: tema ? { tema } : {} }) });
    const pesan = tema ? `🔎 Sedang mencari 5 ide tema soal ${tema} (±1-2 menit)…` : "🔎 Sedang mencari 5 ide tema yang ramai hari ini (±1-2 menit)…";
    return say(res.status === 204 ? pesan : `⚠️ Gagal menghubungi GitHub (${res.status}).`);
  }
  if (cmd === "fullmotion") {
    const res = await gh("actions/workflows/fullmotion.yml/dispatches", { method: "POST", body: JSON.stringify({ ref: "main", inputs: { tahap: "tawar", topik: arg.slice(0, 200) } }) });
    return say(res.status === 204 ? (arg ? `🎬 Menyiapkan ide full motion "${arg}"…` : "🎬 Mencari 1 ide video full motion (±1 menit)…") : `⚠️ Gagal menghubungi GitHub (${res.status}).`);
  }
  if (cmd === "prompt") {
    const gaya = (arg || "scrapbook").toLowerCase().replace(/[^a-z]/g, "");
    const r = await gh(`contents/docs/prompt-claude-${gaya}.txt`, { headers: { Accept: "application/vnd.github.raw" } });
    if (r.status !== 200) return say(`Template gaya "${gaya}" tidak ada. Coba: scrapbook, motion, info, cerita, kartun, gelap.`);
    const p = await r.text();
    await say(`Salin pesan berikut ke chat Claude atau Gemini, ganti bagian TOPIK. Mereka akan memberi file .txt berisi JSON: kirim file itu ke sini (atau tempel JSON-nya dengan /naskah).`);
    for (let i = 0; i < p.length; i += 4000) await say(p.slice(i, i + 4000));
    return;
  }
  if (cmd === "selingan") return kirimPromptSelingan(arg, gh, say);
  if (cmd === "stiker") return daftarStiker(gh, say);
  if (cmd === "hapusstiker") return hapusStiker(arg, gh, say);
  if (cmd === "stok") return daftarStok(gh, say);
  if (cmd === "hapusstok") return hapusStok(arg, gh, say);
  if (cmd === "foto") {
    const r = await gh(`contents/${FOTO}?ref=main`, { headers: { Accept: "application/vnd.github.raw" } });
    const d = r.status === 200 ? JSON.parse((await r.text()) || "{}") : {};
    const n = daftarFoto(d);
    return say(n.length ? `🖼️ Gambar/video tersimpan untuk ${daftarIsi(d)}. Dipakai di video /naskah berikutnya.` : "Belum ada gambar adegan tersimpan.");
  }
  if (cmd === "hapusfoto") {
    const res = await ubahFoto(gh, () => ({}));
    return say(res.error ? `⚠️ Gagal menghapus (${res.error}).` : "🗑️ Semua gambar dan video adegan dihapus.");
  }
  if (cmd === "komentar") {
    const res = await gh("actions/workflows/komentar.yml/dispatches", { method: "POST", body: JSON.stringify({ ref: "main", inputs: { aksi: "baca", manual: "1" } }) });
    return say(res.status === 204 ? "💬 Sedang membaca komentar baru YouTube dan Instagram (±1-2 menit)…" : `⚠️ Gagal menghubungi GitHub (${res.status}).`);
  }
  if (cmd === "bantuan" || cmd === "help" || cmd === "start") return say(BANTUAN);
}

// ------------------------------------------------------------------ full motion (state in data/full-motion.json)
const FM = "data/full-motion.json";
const fmDispatch = (gh, tahap) =>
  gh("actions/workflows/fullmotion.yml/dispatches", { method: "POST", body: JSON.stringify({ ref: "main", inputs: { tahap } }) });

async function fullMotionTombol(aksi, cq, env, tg, gh) {
  const chat = cq.message.chat.id;
  const say = (text) => tg("sendMessage", { chat_id: chat, text });
  await tg("editMessageReplyMarkup", { chat_id: chat, message_id: cq.message.message_id, reply_markup: { inline_keyboard: [] } });
  const jawab = { buat: "Menulis naskah…", ganti: "Mencari ide lain…", lewat: "Dilewati", render: "Render dimulai…", batal: "Dibatalkan" };
  const ans = await tg("answerCallbackQuery", { callback_query_id: cq.id, text: jawab[aksi] || "Diproses…" });
  if (terlambat(ans)) return; // a press Telegram resent long after it happened: it was handled the first time
  if (aksi === "buat" || aksi === "ganti" || aksi === "render") {
    if (aksi === "render") {
      let jalan = false;
      await ubahFoto(gh, (d) => {
        jalan = renderJalan(d);
        return jalan ? d : { ...d, status: "render", render_mulai: new Date().toISOString() };
      }, FM, "Full motion: render");
      if (jalan) return say("⏳ Render full motion sudah berjalan. Hasilnya dikirim begitu selesai.");
    }
    const res = await fmDispatch(gh, { buat: "naskah", ganti: "tawar", render: "render" }[aksi]);
    if (res.status !== 204) return say(`⚠️ Gagal menghubungi GitHub (${res.status}).`);
    if (aksi === "buat") return say("✍️ Menulis naskah full motion (±1-2 menit). Setelah itu bot mengirim prompt gambar Gemini untuk adegan yang butuh gambar baru.");
    if (aksi === "render") return say("🎬 Render full motion dimulai (±10-15 menit).");
    return;
  }
  const status = aksi === "lewat" ? "dilewati" : "batal";
  const res = await ubahFoto(gh, (d) => ({ ...d, status }), FM, `Full motion: ${status}`);
  if (res.error) return say(`⚠️ Gagal menyimpan (${res.error}).`);
  return say(aksi === "lewat" ? "Oke, hari ini tanpa video full motion. /ide berikutnya memberi ide biasa." : "❌ Video full motion dibatalkan.");
}

// a render started less than 25 minutes ago is still running (a failed run leaves "render": after 25 min it may go again)
const renderJalan = (d) => d.status === "render" && d.render_mulai && Date.now() - Date.parse(d.render_mulai) < 25 * 60 * 1000;
const TOMBOL_ULANG = { reply_markup: { inline_keyboard: [[{ text: "🎬 Render ulang", callback_data: "fm:render" }]] } };

async function fullMotionGambar(n, gambar, env, say, gh, objek = 0, video = false) {
  if (n < 1 || n > 14) return say("Nomor adegan full motion harus 1 sampai 14.");
  const kunci = objek ? `${n}.${objek}` : String(n);
  const nama = (k) => (String(k).includes(".") ? `adegan ${String(k).replace(".", " objek ")}` : `adegan ${k}`);
  let mulai = false;
  const res = await ubahFoto(gh, (d) => {
    d.gambar = d.gambar || {};
    d.gambar[kunci] = { file_id: gambar.file_id, waktu: new Date().toISOString(), ...(video ? { jenis: "video" } : {}) };
    // a moving background needs no moving objects drawn on it: stop waiting for that scene's object pictures
    if (video && Array.isArray(d.butuh)) d.butuh = d.butuh.filter((k) => !String(k).startsWith(`${n}.`));
    const butuh = d.butuh || [];
    mulai = d.status === "menunggu_gambar" && butuh.length > 0 && butuh.every((k) => d.gambar[k]);
    if (mulai) { d.status = "render"; d.render_mulai = new Date().toISOString(); }
    return d;
  }, FM, `Full motion: ${video ? "video" : "gambar"} ${nama(kunci)}`);
  if (res.error === 403 || res.error === 404)
    return say("⚠️ Gambar tidak bisa disimpan: GITHUB_TOKEN di Cloudflare perlu izin Contents: Read and write.");
  if (res.error) return say(`⚠️ Gambar gagal disimpan (${res.error}). Coba kirim lagi.`);
  const d = res.data;
  const apa = video ? "🎬 Video" : "🖼️ Gambar";
  if (!d.naskah) return say(`${apa} ${nama(kunci)} disimpan, tapi belum ada naskah full motion. Ketik /fullmotion untuk mulai.`);
  const kurang = (d.butuh || []).filter((k) => !d.gambar[k]);
  if (mulai) {
    const r = await fmDispatch(gh, "render");
    return say(r.status === 204 ? `${apa} ${nama(kunci)} masuk. Semua gambar lengkap, render dimulai (±10-15 menit).` : `⚠️ ${video ? "Video" : "Gambar"} tersimpan, tapi render gagal dimulai (${r.status}). Tekan 🎬 Render sekarang.`);
  }
  // the video was already made (ojan 22 Des: new clips for a finished video had no render button): offer a new render
  if (d.status === "selesai")
    return say(`${apa} ${nama(kunci)} masuk untuk "${d.naskah.judul}", yang sudah pernah dirender. Kirim dulu semua gambar/video baru, lalu tekan 🎬 Render ulang (sekali saja).`, TOMBOL_ULANG);
  return say(`${apa} ${nama(kunci)} masuk.` + (kurang.length ? ` Masih kurang: ${kurang.map(nama).join(", ")}.` : ""));
}

// ------------------------------------------------------------------ small reserve objects (data/selingan.json)
const SELINGAN = "data/selingan.json";
const bacaJson = async (gh, path) => {
  const r = await gh(`contents/${path}?ref=main`, { headers: { Accept: "application/vnd.github.raw" } });
  if (r.status !== 200) return null;
  try { return JSON.parse(await r.text()); } catch { return null; }
};

async function kirimPromptSelingan(arg, gh, say) {
  const p = await bacaJson(gh, "data/selingan-prompt.json");
  if (!p) return say("⚠️ Daftar prompt objek selingan tidak terbaca dari GitHub.");
  const ada = ((await bacaJson(gh, SELINGAN)) || {}).objek || {};
  const cari = arg.toLowerCase().trim();
  const semua = p.prompt.filter((x) => !cari || x.id.includes(cari.replace(/\s+/g, "-")) || x.apa.includes(cari) || x.jenis === cari);
  if (!semua.length) return say(`Objek "${arg}" tidak ada. Pilihan: ${p.prompt.map((x) => x.id).join(", ")}.`);
  const kurang = semua.filter((x) => !ada[x.id] && !x.ada); // x.ada: its picture is already kept in the repo
  if (!kurang.length)
    return say(`✅ Semua objek${cari ? ` "${arg}"` : ""} sudah ada gambarnya (${p.prompt.filter((x) => ada[x.id] || x.ada).length} objek tersimpan). Mau mengganti? Kirim gambar dengan caption "selingan motor" (ganti motor dengan nama objeknya).`);
  await say(`🎞️ ${kurang.length} objek selingan belum ada gambarnya. Salin tiap prompt ke Gemini, lalu BALAS (reply) pesan prompt itu dengan gambarnya. Tidak harus sekaligus: /selingan lagi mengirim yang belum ada.`);
  // one message per object, at most 12 per command (the worker may only make ~50 requests per message)
  for (const x of kurang.slice(0, 12)) await say(`🎞️ SELINGAN ${x.id}: ${x.apa}\n\n${x.prompt}`.slice(0, 4000));
  if (kurang.length > 12) await say(`Masih ada ${kurang.length - 12} lagi. Ketik /selingan setelah yang ini selesai.`);
}

async function simpanSelingan(nama, gambar, gh, say) {
  const p = (await bacaJson(gh, "data/selingan-prompt.json")) || { prompt: [] };
  const cari = nama.toLowerCase().trim().replace(/\s+/g, "-");
  const x = p.prompt.find((y) => y.id === cari) || p.prompt.find((y) => y.id.includes(cari) || y.apa.replace(/\s+/g, "-").includes(cari));
  if (!x) return say(`Objek "${nama}" tidak ada. Pilihan: ${p.prompt.map((y) => y.id).join(", ")}.`);
  const res = await ubahFoto(gh, (d) => {
    d.objek = d.objek || {};
    d.objek[x.id] = { file_id: gambar.file_id, waktu: new Date().toISOString() };
    return d;
  }, SELINGAN, `Objek selingan: ${x.id}`);
  if (res.error === 403 || res.error === 404)
    return say("⚠️ Gambar tidak bisa disimpan: GITHUB_TOKEN di Cloudflare perlu izin Contents: Read and write.");
  if (res.error) return say(`⚠️ Gambar objek gagal disimpan (${res.error}). Coba kirim lagi.`);
  const n = Object.keys(res.data.objek).length;
  return say(`🎞️ ${x.apa} (${x.id}) disimpan. Sekarang ada ${n} dari ${p.prompt.length} objek selingan.`);
}

// ------------------------------------------------------------------ ojan's own stickers (data/stiker-milik.json)
// {"stiker": {"jam-pasir": {"nama": "jam pasir", "gambar": [{"file_id", "waktu"}]}}, "grup": {media_group_id: id}}
const STIKER = "data/stiker-milik.json";
const MAKS_STIKER = 5;
const idStiker = (nama) => nama.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40);

async function simpanStiker(nama, gambar, grup, gh, say) {
  nama = nama.trim().toLowerCase().replace(/\s+/g, " ").slice(0, 40);
  const id = idStiker(nama);
  if (!id) return say('Nama stikernya belum ada. Kirim ulang dengan caption, misal: stiker jam pasir');
  const res = await ubahFoto(gh, (d) => {
    d.stiker = d.stiker || {};
    const s = d.stiker[id] || { nama, gambar: [] };
    s.gambar = (s.gambar || []).filter((g) => g.file_id !== gambar.file_id);
    s.gambar.push({ file_id: gambar.file_id, waktu: new Date().toISOString() });
    s.gambar = s.gambar.slice(-MAKS_STIKER); // the oldest goes when a 6th arrives
    d.stiker[id] = s;
    if (grup) {  // the other pictures of this album come without caption: they find the name here
      d.grup = d.grup || {};
      d.grup[grup] = id;
      const k = Object.keys(d.grup);
      for (const x of k.slice(0, Math.max(0, k.length - 10))) delete d.grup[x];
    }
    return d;
  }, STIKER, `Stiker milik ojan: ${id}`);
  if (res.error === 403 || res.error === 404)
    return say("⚠️ Stiker tidak bisa disimpan: GITHUB_TOKEN di Cloudflare perlu izin Contents: Read and write.");
  if (res.error) return say(`⚠️ Stiker gagal disimpan (${res.error}). Coba kirim lagi.`);
  const s = res.data.stiker[id];
  return say(`🧩 Stiker "${s.nama}" disimpan (${s.gambar.length} gambar). Video biasa berikutnya memakainya setiap kali ada adegan dengan benda ini. Balas pesan ini dengan gambar lain untuk menambah pilihan.`);
}

// a picture without caption in an album: wait a moment for the captioned one ("stiker ...") to be saved
async function grupStiker(gh, grup) {
  for (let i = 0; i < 4; i++) {
    await new Promise((ok) => setTimeout(ok, 1500));
    const d = await bacaJson(gh, STIKER);
    const id = d?.grup?.[grup];
    if (id && d.stiker?.[id]) return d.stiker[id].nama || id;
  }
  return null;
}

async function daftarStiker(gh, say) {
  const s = ((await bacaJson(gh, STIKER)) || {}).stiker || {};
  const k = Object.keys(s);
  if (!k.length) return say('Belum ada stiker milikmu. Kirim gambar (satu benda di latar putih) dengan caption "stiker jam pasir".');
  return say("🧩 Stiker milikmu:\n" + k.map((x) => `• ${s[x].nama || x} (${(s[x].gambar || []).length} gambar)`).join("\n")
    + "\nHapus dengan /hapusstiker <nama>.");
}

async function hapusStiker(arg, gh, say) {
  const id = idStiker(arg || "");
  if (!id) return say("Tulis nama stikernya, misal: /hapusstiker jam pasir");
  let ada = false;
  const res = await ubahFoto(gh, (d) => {
    ada = !!d.stiker?.[id];
    if (ada) delete d.stiker[id];
    return d;
  }, STIKER, `Hapus stiker milik ojan: ${id}`);
  if (res.error) return say(`⚠️ Gagal menghapus (${res.error}).`);
  return say(ada ? `🗑️ Stiker "${arg.trim()}" dihapus.` : `Stiker "${arg.trim()}" tidak ada. Ketik /stiker untuk melihat daftarnya.`);
}

// ------------------------------------------------------------------ ojan's own stock clips (data/stok-video.json)
// {"stok": {"ombak-pantai": {"nama": "ombak pantai", "video": [{"file_id", "waktu"}]}}, "grup": {media_group_id: id}}
const STOK = "data/stok-video.json";
const MAKS_STOK = 10;

async function simpanStok(nama, video, grup, gh, say) {
  nama = nama.trim().toLowerCase().replace(/\s+/g, " ").slice(0, 40);
  const id = idStiker(nama);
  if (!id) return say('Nama video stoknya belum ada. Kirim ulang dengan caption, misal: stok ombak pantai');
  const res = await ubahFoto(gh, (d) => {
    d.stok = d.stok || {};
    const s = d.stok[id] || { nama, video: [] };
    s.video = (s.video || []).filter((v) => v.file_id !== video.file_id);
    s.video.push({ file_id: video.file_id, waktu: new Date().toISOString() });
    s.video = s.video.slice(-MAKS_STOK); // the oldest goes when an 11th arrives
    d.stok[id] = s;
    if (grup) {  // the other videos of this album come without caption: they find the name here
      d.grup = d.grup || {};
      d.grup[grup] = id;
      const k = Object.keys(d.grup);
      for (const x of k.slice(0, Math.max(0, k.length - 10))) delete d.grup[x];
    }
    return d;
  }, STOK, `Video stok milik ojan: ${id}`);
  if (res.error === 403 || res.error === 404)
    return say("⚠️ Video stok tidak bisa disimpan: GITHUB_TOKEN di Cloudflare perlu izin Contents: Read and write.");
  if (res.error) return say(`⚠️ Video stok gagal disimpan (${res.error}). Coba kirim lagi.`);
  const s = res.data.stok[id];
  return say(`🎬 Stok "${s.nama}" disimpan (${s.video.length} video). Video biasa berikutnya memakainya bergantian untuk adegan yang butuh klip bertema ini. Balas pesan ini dengan video lain untuk menambah pilihan.`);
}

// a video without caption in an album: wait a moment for the captioned one ("stok ...") to be saved
async function grupStok(gh, grup) {
  for (let i = 0; i < 4; i++) {
    await new Promise((ok) => setTimeout(ok, 1500));
    const d = await bacaJson(gh, STOK);
    const id = d?.grup?.[grup];
    if (id && d.stok?.[id]) return d.stok[id].nama || id;
  }
  return null;
}

async function daftarStok(gh, say) {
  const s = ((await bacaJson(gh, STOK)) || {}).stok || {};
  const k = Object.keys(s);
  if (!k.length) return say('Belum ada video stok milikmu. Kirim video pendek dengan caption, misal "stok ombak pantai".');
  return say("🎬 Video stok milikmu:\n" + k.map((x) => `• ${s[x].nama || x} (${(s[x].video || []).length} video)`).join("\n")
    + "\nHapus dengan /hapusstok <nama>.");
}

async function hapusStok(arg, gh, say) {
  const id = idStiker(arg || "");
  if (!id) return say("Tulis nama video stoknya, misal: /hapusstok ombak pantai");
  let ada = false;
  const res = await ubahFoto(gh, (d) => {
    ada = !!d.stok?.[id];
    if (ada) delete d.stok[id];
    return d;
  }, STOK, `Hapus video stok milik ojan: ${id}`);
  if (res.error) return say(`⚠️ Gagal menghapus (${res.error}).`);
  return say(ada ? `🗑️ Video stok "${arg.trim()}" dihapus.` : `Video stok "${arg.trim()}" tidak ada. Ketik /stok untuk melihat daftarnya.`);
}

// ------------------------------------------------------------------ comment replies (state in data/komentar.json)
const KOMENTAR = "data/komentar.json";
const kirimKomentar = (gh, kunci, teks, say) =>
  gh("actions/workflows/komentar.yml/dispatches", {
    method: "POST",
    body: JSON.stringify({ ref: "main", inputs: { aksi: "kirim", kunci, teks: (teks || "").slice(0, 1000) } }),
  }).then((res) => say(res.status === 204
    ? (teks ? "⏳ Mengirim teks kamu sebagai balasan…" : "⏳ Mengirim balasan…")
    : `⚠️ Gagal menghubungi GitHub (${res.status}).`));

async function komentarTombol(aksi, kunci, cq, tg, gh) {
  const chat = cq.message.chat.id;
  const say = (text) => tg("sendMessage", { chat_id: chat, text });
  const ans = await tg("answerCallbackQuery", { callback_query_id: cq.id, text: aksi === "kk" ? "Mengirim…" : "Dilewati" });
  if (terlambat(ans)) return;
  // remove the buttons so the same reply cannot be sent twice
  await tg("editMessageReplyMarkup", { chat_id: chat, message_id: cq.message.message_id, reply_markup: { inline_keyboard: [] } });
  if (aksi === "kk") return kirimKomentar(gh, kunci, "", say);
  const res = await ubahFoto(gh, (d) => {
    d.selesai = d.selesai || {};
    d.draf = d.draf || {};
    if ((d.selesai[kunci] || {}).status !== "dibalas") d.selesai[kunci] = { status: "dilewati", waktu: new Date().toISOString() };
    delete d.draf[kunci];
    return d;
  }, KOMENTAR, "Komentar dilewati");
  if (res.error) return say(`⚠️ Gagal menyimpan (${res.error}). Komentar ini bisa muncul lagi di jadwal berikutnya.`);
}
