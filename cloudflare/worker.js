// Penerima tombol Telegram -> langsung menjalankan posting di GitHub.
// Tempel seluruh isi file ini di Cloudflare Workers (Edit code), lalu Deploy.
//
// Secrets/variabel yang dibutuhkan di Cloudflare (Settings -> Variables and Secrets):
//   TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, GITHUB_TOKEN, WEBHOOK_SECRET (bebas, huruf+angka),
//   GITHUB_REPO = senkupersonallab/karyawan-ai-konten
//
// Setelah itu buka sekali: https://<nama-worker>.<akun>.workers.dev/setup?key=<WEBHOOK_SECRET>

export default {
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
        allowed_updates: ["callback_query"],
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
    const cq = update.callback_query;
    if (!cq || String(cq.message?.chat?.id) !== String(env.TELEGRAM_CHAT_ID).trim()) return new Response("ok");

    const [action, videoId] = (cq.data || "").split(":");
    const chat = cq.message.chat.id;
    const label = { ok: "Memposting…", no: "Ditolak", redo: "Membuat video lain…" }[action] || "Diproses…";

    await tg("answerCallbackQuery", { callback_query_id: cq.id, text: label });
    // Remove the buttons so the same video cannot be pressed twice.
    await tg("editMessageReplyMarkup", { chat_id: chat, message_id: cq.message.message_id, reply_markup: { inline_keyboard: [] } });

    const gh = await fetch(
      `https://api.github.com/repos/${env.GITHUB_REPO}/actions/workflows/publish.yml/dispatches`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${(env.GITHUB_TOKEN || "").trim()}`,
          Accept: "application/vnd.github+json",
          "User-Agent": "karyawan-ai-worker",
        },
        body: JSON.stringify({ ref: "main", inputs: { action, video_id: videoId } }),
      },
    );
    if (gh.status === 204) {
      if (action === "ok") await tg("sendMessage", { chat_id: chat, text: "⏳ Sedang memposting, hasilnya sekitar 2–3 menit lagi." });
    } else {
      await tg("sendMessage", { chat_id: chat, text: `⚠️ Gagal menghubungi GitHub (${gh.status}). Cek GITHUB_TOKEN di Cloudflare.` });
    }
    return new Response("ok");
  },
};
