"""Weekly content plan (data/rencana.json): two planned videos per day with a fixed YouTube title, opening line,
opening formula and posting time.

The plan for 23-29 Dec 2026 was made with the youtube-agent-skill method (https://github.com/Jakeschincariol/
youtube-agent-skill, MIT): titles checked with /yt-package's rules, one different hook formula (pipeline/rumus_hook.py)
per video, posting times 06:30 and 17:00 WIB from the account's own posting-hour data.

How the bot uses it:
- ide.py: the day's first idea run (the 05:30 WIB cron) sends the plan instead of 5 Gemini ideas. /ide run by hand
  afterwards gives the usual 5 ideas. The plan's videos sit at fixed positions in data/ide.json (PLAN_MULAI + 1 ...),
  so the plan buttons keep working after a manual /ide.
- The "ide:N" button sends the /prompt template with the plan's topic, hook, scene-2 proof and the exact top-level
  "judul" (clear on-screen title, all scenes), "pancing" (short teaser, scene 1 and cover only) and "rencana" code.
- motion.py: the teaser goes to the Kolase props ("pancing"), from the JSON or from the plan entry.
- seo.py: a video that matches a plan item gets the plan's YouTube title (Gemini's goes to the alternatives).
- publish.py: ✅ on a planned video before its slot waits for the slot (posting-terjadwal.yml posts it); a
  "Posting sekarang" button posts right away. After the slot, ✅ posts right away as before.
"""
import datetime as dt
import re

from .common import DATA, load_json

WIB = dt.timezone(dt.timedelta(hours=7))
FILE = DATA / "rencana.json"
PLAN_MULAI = 5  # data/ide.json: positions 1-5 = Gemini ideas, 6.. = plan (today pagi, today sore, tomorrow pagi)
NAMA_SLOT = {"pagi": "🌅 Pagi", "sore": "🌇 Sore"}
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def semua():
    return [v for v in load_json(FILE, {}).get("video", []) if isinstance(v, dict) and v.get("kode")]


def hari_ini():
    return dt.datetime.now(WIB).date()


def untuk_tanggal(tanggal):
    t = tanggal.isoformat() if isinstance(tanggal, dt.date) else str(tanggal)
    return sorted([v for v in semua() if v.get("tanggal") == t], key=lambda v: v.get("jam", ""))


def tawaran(today=None):
    """Plan items offered on `today`: today's videos, then tomorrow's morning video (so it can be made the night
    before)."""
    today = today or hari_ini()
    besok = [v for v in untuk_tanggal(today + dt.timedelta(days=1)) if v.get("slot") == "pagi"]
    return untuk_tanggal(today) + besok


def _norm(s):
    return re.sub(r"[^a-z0-9]+", "", str(s or "").lower())


def cocokkan(script_or_judul):
    """The plan item for a script (dict with "rencana"/"judul") or a title, or None."""
    if isinstance(script_or_judul, dict):
        kode, judul = str(script_or_judul.get("rencana") or "").strip(), script_or_judul.get("judul")
    else:
        kode, judul = "", script_or_judul
    items = semua()
    if kode:
        for v in items:
            if v["kode"] == kode:
                return v
    n = _norm(judul)
    if n:
        for v in items:
            if n in (_norm(v.get("judul")), _norm(v.get("pancing"))):
                return v
    return None


def waktu_tayang(v):
    """Planned posting time (aware datetime, WIB)."""
    jam, menit = (int(x) for x in str(v.get("jam") or "17:00").split(":"))
    return dt.datetime.combine(dt.date.fromisoformat(v["tanggal"]), dt.time(jam, menit), WIB)


def label_waktu(v):
    d = dt.date.fromisoformat(v["tanggal"])
    return f"{HARI[d.weekday()]} {d.day} Des, {v['jam'].replace(':', '.')} WIB"


def ide_entri(v):
    """data/ide.json entry. The worker fills the /prompt template with tema + hook + alasan, so every rule for
    Claude goes into these three fields."""
    from . import rumus_hook

    r = rumus_hook.BY_ID.get(v.get("rumus"), {})
    alasan = (f"{v.get('catatan', '')}\n"
              f"RENCANA MINGGUAN (wajib diikuti, menang dari aturan pemilihan hook di bawah):\n"
              f"- Isi field \"judul\" utama JSON PERSIS: \"{v['judul']}\" (judul layar di semua adegan).\n"
              f"- Tambahkan field utama \"pancing\": \"{v['pancing']}\" (teks pemancing, hanya muncul di adegan 1 dan sampul)\n"
              f"  dan field utama \"rencana\": \"{v['kode']}\" di JSON.\n"
              f"- Narasi adegan 1 PERSIS: \"{v['hook']}\" (rumus pembuka \"{r.get('nama', v.get('rumus'))}\").\n"
              f"- Adegan 2 LANGSUNG memberi bukti ini: {v['bukti']}\n"
              f"- Judul YouTube sudah ditetapkan bot: \"{v['judul_youtube']}\". Isi naskah harus menepati janji judul itu.\n"
              f"- Tayang {label_waktu(v)}.")
    return {"tema": v["tema"], "hook": v["hook"], "alasan": alasan, "sumber": "Rencana", "rencana": v["kode"]}


def sudah_dibuat(v):
    """True when a video for this plan item is already made (waiting, scheduled or posted; not rejected/failed).
    Its button is hidden so the same video is not made twice; its place in data/ide.json stays, so older buttons
    keep pointing at the right item."""
    for h in load_json(DATA / "history.json", []):
        if h.get("status") in ("ditolak", "gagal"):
            continue
        if h.get("rencana") == v["kode"] or (not h.get("rencana") and _norm(h.get("judul")) in (_norm(v.get("judul")), _norm(v.get("pancing")))):
            return True
    return False


def tombol(items, today=None):
    today = today or hari_ini()
    out = []
    for i, v in enumerate(items, PLAN_MULAI + 1):
        if not v or sudah_dibuat(v):
            continue
        besok = v["tanggal"] != today.isoformat()
        out.append({"text": f"Pakai rencana {'besok pagi' if besok else v['slot']}", "callback_data": f"ide:{i}"})
    return out


def pesan(items, today=None):
    """Telegram text + inline keyboard for the plan message."""
    from . import rumus_hook

    today = today or hari_ini()
    baris = [f"📅 Rencana Tau Dikit hari ini ({HARI[today.weekday()]} {today.day} Des)",
             "Dari analisis skill YouTube. /ide tetap bisa dijalankan kapan saja untuk 5 ide lain.\n"]
    for v in items:
        besok = v["tanggal"] != today.isoformat()
        nama = ("🌙 Besok pagi" if besok else NAMA_SLOT.get(v["slot"], v["slot"]))
        r = rumus_hook.BY_ID.get(v.get("rumus"), {})
        if sudah_dibuat(v):
            baris.append(f"{nama}, tayang {label_waktu(v)}\n   ✅ Sudah dibuat: {v['judul_youtube']}\n")
            continue
        baris.append(f"{nama}, tayang {label_waktu(v)}\n"
                     f"   Topik: {v['tema']}\n"
                     f"   ▶️ Judul YouTube: {v['judul_youtube']}\n"
                     f"   🪝 Pembuka ({r.get('nama', v.get('rumus'))}): \"{v['hook']}\"\n"
                     f"   🔎 Adegan 2: {v['bukti']}\n")
    baris.append("Tekan tombol untuk template /prompt yang sudah terisi. Kalau ✅ ditekan sebelum jam tayangnya, "
                 "bot menunggu jam itu (ada tombol untuk posting sekarang).")
    t = tombol(items, today)
    return "\n".join(baris)[:4000], {"inline_keyboard": [r for r in (t[:2], t[2:]) if r]}
