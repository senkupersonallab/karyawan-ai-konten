// Penerima tombol & perintah Telegram -> menjalankan GitHub Actions.
// Perintah: /naskah <JSON dari Claude> (atau kirim file .txt dengan caption /naskah), /topik <topik>,
//           /prompt [gaya], /ide, /bantuan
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

  async fetch(request, env) {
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

    const update = await request.json();
    const gh = ghApi(env);
    const generate = (inputs) =>
      gh("actions/workflows/generate.yml/dispatches", { method: "POST", body: JSON.stringify({ ref: "main", inputs }) });

    if (update.message) {
      await handleMessage(update.message, env, tg, gh, generate, token);
      return new Response("ok");
    }
    const cq = update.callback_query;
    if (!cq || String(cq.message?.chat?.id) !== String(env.TELEGRAM_CHAT_ID).trim()) return new Response("ok");

    const [action, videoId] = (cq.data || "").split(":");
    const chat = cq.message.chat.id;
    if (action === "ide") {
      await tg("answerCallbackQuery", { callback_query_id: cq.id, text: `Menyiapkan template ide ${videoId}…` });
      const say = (text) => tg("sendMessage", { chat_id: chat, text });
      const raw = { headers: { Accept: "application/vnd.github.raw" } };
      const [ri, rp] = await Promise.all([gh("contents/data/ide.json", raw), gh("contents/docs/prompt-claude-scrapbook.txt", raw)]);
      if (ri.status !== 200 || rp.status !== 200) { await say(`⚠️ Gagal membaca ide/template dari GitHub (${ri.status}/${rp.status}).`); return new Response("ok"); }
      const ide = (await ri.json()).ide?.[Number(videoId) - 1];
      if (!ide) { await say("⚠️ Ide tidak ditemukan. Ketik /ide untuk ide baru."); return new Response("ok"); }
      const topik = `TOPIK: ${ide.tema}\nSudut/hook yang disarankan: ${ide.hook}\nKenapa dibuat sekarang: ${ide.alasan}`;
      const p = (await rp.text()).replace("TOPIK: [TULIS TOPIK ATAU IDE KAMU DI SINI]", topik);
      await say(`✅ Ide ${videoId}: ${ide.tema}\nSalin pesan berikut ke chat Claude (sudah terisi topiknya), lalu kirim jawabannya ke sini dengan /naskah.`);
      for (let i = 0; i < p.length; i += 4000) await say(p.slice(i, i + 4000));
      return new Response("ok");
    }
    const label = { ok: "Memposting…", no: "Ditolak", redo: "Membuat video lain…" }[action] || "Diproses…";

    await tg("answerCallbackQuery", { callback_query_id: cq.id, text: label });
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
    return new Response("ok");
  },
};

const BANTUAN = `Perintah bot Tau Dikit:
/prompt — kirim template untuk chat Claude (tambahkan nama gaya, misal /prompt kartun)
/naskah {JSON} — buat video dari naskah Claude (tempel jawaban Claude setelah /naskah). Kalau terlalu panjang, kirim sebagai file .txt dengan caption /naskah
/topik <topik> — Gemini menulis naskah dari topik kamu
/ide — cari 5 ide tema yang sedang ramai hari ini (otomatis juga tiap pagi jam 05:30)
/bantuan — daftar perintah ini`;

async function handleMessage(msg, env, tg, gh, generate, token) {
  const chat = msg.chat?.id;
  if (String(chat) !== String(env.TELEGRAM_CHAT_ID).trim()) return;
  const say = (text) => tg("sendMessage", { chat_id: chat, text });
  let text = (msg.text || msg.caption || "").trim();

  // a .txt/.json file: read its content (caption /naskah, or a file that looks like a script)
  if (msg.document) {
    const f = await tg("getFile", { file_id: msg.document.file_id });
    if (!f.ok) return say("⚠️ File tidak bisa dibaca.");
    const body = await fetch(`https://api.telegram.org/file/bot${token}/${f.result.file_path}`).then((r) => r.text());
    if (text.startsWith("/naskah") || body.includes('"adegan"')) text = "/naskah " + body;
  }
  const cmd = (text.match(/^\/(\w+)/) || [])[1]?.toLowerCase();
  const arg = text.replace(/^\/\w+(@\w+)?/, "").trim();

  if (cmd === "naskah" || (!cmd && text.startsWith("{") && text.includes('"adegan"'))) {
    const naskah = cmd ? arg : text;
    if (!naskah.includes("{")) return say("Tempel JSON dari Claude setelah /naskah. Ketik /prompt untuk ambil template-nya.");
    if (!naskah.trim().endsWith("}") && !naskah.trim().endsWith("```"))
      return say("⚠️ Naskah sepertinya terpotong (tidak diakhiri }). Telegram memotong pesan panjang: kirim sebagai file .txt dengan caption /naskah.");
    const res = await generate({ naskah: naskah.slice(0, 60000) });
    return say(res.status === 204 ? "📥 Naskah diterima, sedang dicek & dibuat videonya (±10-15 menit)." : `⚠️ Gagal menghubungi GitHub (${res.status}).`);
  }
  if (cmd === "topik") {
    if (!arg) return say("Tulis topiknya, misal: /topik kenapa langit berwarna biru");
    const res = await generate({ topic: arg.slice(0, 300) });
    return say(res.status === 204 ? `📥 Topik "${arg}" diterima. Video dibuat Gemini (±10-15 menit).` : `⚠️ Gagal menghubungi GitHub (${res.status}).`);
  }
  if (cmd === "ide") {
    const res = await gh("actions/workflows/ide.yml/dispatches", { method: "POST", body: JSON.stringify({ ref: "main", inputs: {} }) });
    return say(res.status === 204 ? "🔎 Sedang mencari 5 ide tema yang ramai hari ini (±1-2 menit)…" : `⚠️ Gagal menghubungi GitHub (${res.status}).`);
  }
  if (cmd === "prompt") {
    const gaya = (arg || "scrapbook").toLowerCase().replace(/[^a-z]/g, "");
    const r = await gh(`contents/docs/prompt-claude-${gaya}.txt`, { headers: { Accept: "application/vnd.github.raw" } });
    if (r.status !== 200) return say(`Template gaya "${gaya}" tidak ada. Coba: scrapbook, motion, info, cerita, kartun, gelap.`);
    const p = await r.text();
    await say(`Salin pesan berikut ke chat Claude, ganti bagian TOPIK, lalu kirim jawabannya ke sini dengan /naskah.`);
    for (let i = 0; i < p.length; i += 4000) await say(p.slice(i, i + 4000));
    return;
  }
  if (cmd === "bantuan" || cmd === "help" || cmd === "start") return say(BANTUAN);
}
