"""Daily content plan (data/rencana.json): two planned videos per day with a fixed YouTube title, opening line,
opening formula and posting time.

Since 30 Dec 2026 the bot writes the plan itself (buat_otomatis, Gemini): the 05:30 WIB idea run fills any missing
slot for today pagi, today sore and tomorrow pagi, and a manual /ide does the same, so the plan never runs out.
Rules from the 23-29 Dec analysis (Doc "Kinerja Tau Dikit 23-29 Des 2026"): everyday topics and Indonesian territory
only, no sky events or holidays (they stalled under 20 views), the evening slot gets as strong a topic as the
morning, narration back to 70-80 s videos.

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
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
SIMPAN_HARI = 21  # plan items older than this many days are dropped from data/rencana.json


def semua():
    return [v for v in load_json(FILE, {}).get("video", []) if isinstance(v, dict) and v.get("kode")]


def hari_ini():
    return dt.datetime.now(WIB).date()


def untuk_tanggal(tanggal):
    t = tanggal.isoformat() if isinstance(tanggal, dt.date) else str(tanggal)
    return sorted([v for v in semua() if v.get("tanggal") == t], key=lambda v: v.get("jam", ""))


def hari_tawaran(now=None):
    """The day whose plan is offered now: today, or tomorrow once today's last slot (sore) has started. So after
    17:00 WIB /ide offers tomorrow pagi + sore (+ the day after's pagi), at the same data/ide.json positions the
    05:30 message uses next morning, and tonight's buttons keep pointing at the same videos."""
    now = now or dt.datetime.now(WIB)
    jam, menit = (int(x) for x in str((load_json(FILE, {}).get("jam") or {}).get("sore") or "17:00").split(":"))
    return now.date() + dt.timedelta(days=1) if (now.hour, now.minute) >= (jam, menit) else now.date()


def nama_slot(v, today, emoji=False):
    """"pagi" / "besok sore" / "Kamis pagi" relative to `today`."""
    d = dt.date.fromisoformat(v["tanggal"])
    slot = (NAMA_SLOT.get(v["slot"], v["slot"]) if emoji else v["slot"])
    if d == today:
        return slot
    hari = "besok" if d == today + dt.timedelta(days=1) else HARI[d.weekday()]
    return f"{'🌙 ' if emoji else ''}{hari.capitalize() if emoji else hari} {v['slot']}"


def tawaran(today=None):
    """Plan items offered on `today`: today's videos, then tomorrow's morning video (so it can be made the night
    before). Without `today`: hari_tawaran()."""
    today = today or hari_tawaran()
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
    return f"{HARI[d.weekday()]} {d.day} {BULAN[d.month - 1]}, {v['jam'].replace(':', '.')} WIB"


def video_berikutnya(v):
    """The plan item that posts right after `v` (same or next day), or None. Used for the follow-up promise at the
    end of the script, so the promise names a video that is really planned."""
    try:
        t = waktu_tayang(v)
    except (KeyError, ValueError):
        return None
    nanti = [x for x in semua() if x.get("kode") != v.get("kode") and x.get("tanggal") and x.get("judul")]
    nanti = [x for x in nanti if dt.timedelta(0) < waktu_tayang(x) - t <= dt.timedelta(days=1)]
    return min(nanti, key=waktu_tayang) if nanti else None


def ide_entri(v):
    """data/ide.json entry. The worker fills the /prompt template with tema + hook + alasan, so every rule for
    Claude goes into these three fields."""
    from . import rumus_hook

    r = rumus_hook.BY_ID.get(v.get("rumus"), {})
    berikut = video_berikutnya(v)
    penutup = (f"- Janji lanjutan di adegan terakhir: video berikutnya membahas \"{berikut['tema']}\". Sebut singkat dalam "
               f"satu kalimat yang dimulai \"Di video berikutnya,\". Jangan sebut jam atau hari.\n"
               if berikut else "- Topik video berikutnya belum ada, jadi JANGAN menulis janji lanjutan.\n")
    penutup += (f"- Pertanyaan pilihan di adegan terakhir (juga di akhir caption): \"{v['pilihan']}\" lalu \"Tulis di komentar!\"\n"
                if v.get("pilihan") else "- Adegan terakhir memuat SATU pertanyaan pilihan A atau B untuk penonton (maks 14 kata), "
                "lalu \"Tulis di komentar!\"\n")
    if v.get("bagikan"):
        penutup += f"- Adegan sebelum terakhir memuat kalimat ajakan berbagi ini (boleh disesuaikan sedikit): \"{v['bagikan']}\"\n"
    alasan = (f"{v.get('catatan', '')}\n"
              f"RENCANA MINGGUAN (wajib diikuti, menang dari aturan pemilihan hook di bawah):\n"
              f"- Isi field \"judul\" utama JSON PERSIS: \"{v['judul']}\" (judul layar di semua adegan).\n"
              f"- Tambahkan field utama \"pancing\": \"{v['pancing']}\" (teks pemancing, hanya muncul di adegan 1 dan sampul)\n"
              f"  dan field utama \"rencana\": \"{v['kode']}\" di JSON.\n"
              f"- Narasi adegan 1 PERSIS: \"{v['hook']}\" (rumus pembuka \"{r.get('nama', v.get('rumus'))}\").\n"
              f"- Adegan 1 langsung menyebut masalah atau pengalaman penonton sendiri (tetap maks 9 kata), bukan pengantar.\n"
              f"- Adegan 2 LANGSUNG memberi bukti ini: {v['bukti']}\n"
              f"- Judul YouTube sudah ditetapkan bot: \"{v['judul_youtube']}\". Isi naskah harus menepati janji judul itu.\n"
              f"- Kata pertama narasi adegan 1 langsung menyebut benda, tempat, atau masalahnya. Gambar adegan 1 menampilkan "
              f"benda atau masalah itu dari dekat, bukan pemandangan umum, peta, atau logo.\n"
              + penutup +
              f"- Panjang narasi: video jadi 70-80 detik. Total narasi 125-140 kata (tanpa kalimat follow), JANGAN lebih dari "
              f"140 kata. Kalimat penutup di atas ikut dihitung, jadi ringkas penjelasan lain. JANGAN menulis ajakan follow, "
              f"juga jangan sebagai adegan sendiri, karena maskot Diki mengucapkannya di klip penutup.\n"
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
        out.append({"text": f"Pakai rencana {nama_slot(v, today)}", "callback_data": f"ide:{i}"})
    return out


def pesan(items, today=None):
    """Telegram text + inline keyboard for the plan message."""
    from . import rumus_hook

    today = today or hari_ini()
    kapan = "hari ini" if today <= hari_ini() else "besok"
    baris = [f"📅 Rencana Tau Dikit {kapan} ({HARI[today.weekday()]} {today.day} {BULAN[today.month - 1]})",
             "Disusun bot dari pola penonton akun. /ide tetap bisa dijalankan kapan saja untuk 5 ide lain.\n"]
    for v in items:
        nama = nama_slot(v, today, emoji=True)
        r = rumus_hook.BY_ID.get(v.get("rumus"), {})
        if sudah_dibuat(v):
            baris.append(f"{nama}, tayang {label_waktu(v)}\n   ✅ Sudah dibuat: {v['judul_youtube']}\n")
            continue
        baris.append(f"{nama}, tayang {label_waktu(v)}\n"
                     f"   Topik: {v['tema']}\n"
                     + (f"   🔁 Lanjutan dari: {v['lanjutan_dari']}\n" if v.get("lanjutan_dari") else "")
                     + f"   ▶️ Judul YouTube: {v['judul_youtube']}\n"
                     f"   🪝 Pembuka ({r.get('nama', v.get('rumus'))}): \"{v['hook']}\"\n"
                     f"   🔎 Adegan 2: {v['bukti']}\n")
    baris.append("Tekan tombol untuk template /prompt yang sudah terisi. Kalau ✅ ditekan sebelum jam tayangnya, "
                 "bot menunggu jam itu (ada tombol untuk posting sekarang).")
    t = tombol(items, today)
    return "\n".join(baris)[:4000], {"inline_keyboard": [r for r in (t[:2], t[2:]) if r]}


# ---- daily plan made by the bot itself ----------------------------------------------------------------------------

def slot_kosong(today=None):
    """(tanggal, slot) pairs the bot offers today that have no plan item yet: today pagi, today sore, tomorrow pagi.
    Slots already filled (by the bot or written by hand) are never overwritten."""
    today = today or hari_tawaran()
    ada = {(v.get("tanggal"), v.get("slot")) for v in semua()}
    besok = today + dt.timedelta(days=1)
    return [(t.isoformat(), s) for t, s in ((today, "pagi"), (today, "sore"), (besok, "pagi"))
            if (t.isoformat(), s) not in ada]


PROMPT_RENCANA = """Kamu menyusun rencana video pendek akun edukasi "Tau Dikit" (fakta unik, sejarah, sains, alam,
budaya; penonton Indonesia; YouTube Shorts, Reels, TikTok; video 70-80 detik). Hari ini {tanggal}.

Buat {jumlah} video untuk slot ini (urutan sama):
{slot}

Topik yang SUDAH pernah dibuat (jangan diulang atau dibuat mirip): {recent}
{pola}
ATURAN TOPIK (dari statistik akun sendiri, paling penting):
- Penonton datang karena hal yang mereka alami sendiri ("ini aku banget"), bukan karena kalender.
- Yang ramai (tembus 1.000-2.000 views): (1) kejadian sehari-hari yang bikin penasaran atau kesal, misal tol macet
  padahal tidak ada kecelakaan, HP basah dimasukkan beras, charger cepat panas, nasi cepat basi di rice cooker;
  (2) wilayah, pulau, laut, batas, dan bencana di Indonesia, misal Natuna, Djuanda, Selat Malaka. Kejadian besar
  boleh asal dekat dan emosional bagi orang Indonesia, seperti Tsunami Aceh. SEMUA video di rencana ini wajib masuk
  kelompok (1) atau (2).
- Yang sepi (macet di bawah 20 views, 23-29 Des 2026): peristiwa langit (bulan purnama, supermoon, planet, gerhana,
  hujan meteor), hari raya dan hari peringatan (Natal, Sinterklas, tahun baru, kembang api), lembaga, sejarah
  perusahaan asing, istilah sains teknis. JANGAN pakai topik seperti itu, juga kalau tanggalnya pas.
- Slot sore sama pentingnya dengan pagi: beri sore topik yang SAMA KUAT. Jangan taruh topik cadangan di sore.
- Dua video di hari yang sama harus beda kelompok atau beda bidang (misal satu sehari-hari, satu wilayah).
- Utamakan topik yang membuat penonton ingin mengirimkannya ke orang lain: membantah kebiasaan keliru sehari-hari,
  info keselamatan, atau tips yang langsung bisa dipakai (follow dan share akun ini hampir nol, 16-29 Des 2026).
- Fakta harus pasti benar dan diterima luas. Bukan gosip, politik praktis, kriminal, SARA, mitos, atau hoaks.
{lanjutan}
ISI SETIAP VIDEO:
- "tema": topik singkat dan spesifik, maks 80 huruf.
- "judul_youtube": judul YouTube berbentuk PERTANYAAN yang diakhiri tanda "?", maks 60 huruf, kata kunci topik di
  depan, spesifik (angka, nama, tempat), tanpa kata kosong ("luar biasa", "gila", "rahasia besar", "fakta menarik").
- "judul": judul layar 2-5 kata yang jelas (bukan pertanyaan), misal "HP Basah dan Beras".
- "pancing": teks pemancing 1-3 kata untuk sampul, misal "Ternyata Salah".
- "hook": kalimat pembuka adegan 1, maksimal 9 kata, memakai rumus pembuka yang ditetapkan untuk slot itu, kata
  kunci judul ada di hook. Hook langsung menyebut masalah atau pengalaman penonton sendiri (penonton paling banyak
  pergi di detik 5-10), bukan pengantar. Jangan diawali "Kenapa" kecuali rumusnya "Pertanyaan penonton".
  Hook WAJIB fakta yang benar apa adanya: jangan mengarang niat, sebab, atau akibat yang dilebih-lebihkan (salah:
  "Cat trotoar sengaja dibuat mudah terkelupas", "Listrik statis di kabin meremangkan seluruh bulu roma").
- "bukti": 2-3 kalimat fakta pasti (angka, tahun, tempat) yang langsung diberikan di adegan 2 sebagai bukti hook.
- "kelompok": "sehari-hari" atau "wilayah".
- "catatan": maks 80 huruf, kenapa topik ini cocok dengan pola penonton.
- "lanjutan_dari": judul video pemenang yang dilanjutkan, hanya untuk slot bertanda LANJUTAN, selain itu "".
- "pilihan": SATU pertanyaan pilihan untuk penutup video, dua pilihan yang jelas (A atau B), maks 14 kata, diakhiri
  "?", misal "Kamu tim cabut charger atau biarkan menancap?". Harus bisa dijawab penonton dari pengalamannya sendiri.
- "bagikan": SATU kalimat ajakan mengirim video ke orang yang tepat, maks 14 kata, HANYA kalau topik membantah
  kebiasaan keliru yang masih dipercaya banyak orang atau berisi info keselamatan/tips praktis (misal "Kirim ke teman
  yang masih menaruh HP basah di beras."). Selain itu "".

Balas HANYA JSON: {{"video": [{{"tema": "", "judul_youtube": "", "judul": "", "pancing": "", "hook": "", "bukti": "",
"kelompok": "", "catatan": "", "lanjutan_dari": "", "pilihan": "", "bagikan": ""}}]}}"""

MIN_VIEWS_PEMENANG = 1000
ATURAN_LANJUTAN = """- VIDEO PEMENANG akun ini (YouTube, views terbanyak):
{daftar}
  Untuk slot bertanda LANJUTAN, buat LANJUTAN dari salah satu pemenang: topik baru yang dekat dan dialami penonton
  yang sama, bukan mengulang isinya. Contoh: HP basah dan beras -> HP kepanasan saat dicas atau HP jatuh ke kloset;
  tol macet -> kenapa lampu merah terasa lama. Slot lain tetap topik baru.
"""


def pemenang(log=print):
    """Proven winners: the account's YouTube Shorts with at least MIN_VIEWS_PEMENANG views (needs YT_API_KEY, about
    5 quota units), else the examples in data/pola.json. Lines like "HP Basah dan Beras... (1.234 views)"."""
    try:
        from .analisis import youtube

        vids = [v for v in youtube(None, log) if (v.get("durasi_detik") or 0) <= 180 and v["views"] >= MIN_VIEWS_PEMENANG]
        if vids:
            return [f"{v['judul'].replace('#Shorts', '').strip()} ({v['views']:,} views)".replace(",", ".")
                    for v in vids[:8]]
    except Exception as e:  # noqa: BLE001
        log(f"video pemenang tidak terbaca: {e}")
    cadangan = ["Macet di tol padahal tidak ada kecelakaan", "HP basah dimasukkan beras", "Tsunami Aceh sampai Afrika"]
    return cadangan + [str(x).replace("#Shorts", "").strip() for x in load_json(DATA / "pola.json", {}).get("contoh_laku", [])][:5]


def slot_lanjutan(tanggal, slot):
    """One slot per day is a follow-up of a winner, alternating between pagi and sore from day to day."""
    return (dt.date.fromisoformat(tanggal).toordinal() + (slot == "sore")) % 2 == 0


def _rumus_slot(jumlah):
    """One formula per new slot, none of the last 8 used (plan items + history), all different."""
    import random

    from . import rumus_hook

    dipakai = [v.get("rumus") for v in sorted(semua(), key=lambda v: v.get("kode", ""))][-8:]
    dipakai += rumus_hook.terakhir(load_json(DATA / "history.json", []), 4)
    calon = [r for r in rumus_hook.RUMUS_HOOK if r["id"] not in dipakai]
    if len(calon) < jumlah:
        calon = list(rumus_hook.RUMUS_HOOK)
    return random.sample(calon, jumlah)


def _rapi(v, tanggal, slot, rumus, jam):
    teks = lambda k, n: re.sub(r"\s+", " ", str(v.get(k) or "")).strip()[:n]  # noqa: E731
    out = {"kode": f"{tanggal}-{slot}", "tanggal": tanggal, "slot": slot, "jam": jam,
           "judul": teks("judul", 60), "tema": teks("tema", 100), "judul_youtube": teks("judul_youtube", 90),
           "rumus": rumus["id"], "hook": teks("hook", 120), "bukti": teks("bukti", 600),
           "catatan": teks("catatan", 120), "pancing": teks("pancing", 30), "kelompok": teks("kelompok", 20),
           "otomatis": True}
    if teks("lanjutan_dari", 120):
        out["lanjutan_dari"] = teks("lanjutan_dari", 120)
    for k in ("pilihan", "bagikan"):
        if teks(k, 140):
            out[k] = teks(k, 140)
    if not all(out[k] for k in ("judul", "tema", "judul_youtube", "hook", "bukti")):
        raise ValueError(f"rencana {out['kode']} tidak lengkap: {v}")
    if not out["judul_youtube"].endswith("?"):
        out["judul_youtube"] = out["judul_youtube"].rstrip(".!") + "?"
    out["pancing"] = out["pancing"] or "Tau Dikit"
    return out


def buat_otomatis(today=None, log=print, gemini=None):
    """Fill the empty slots (slot_kosong) with Gemini and save them to data/rencana.json. Returns the new items
    ([] when nothing was missing, None when Gemini failed; /ide then still sends its 5 ideas with a warning)."""
    import json

    from . import rumus_hook
    from .common import gemini_json, save_json

    today = today or hari_tawaran()
    kosong = slot_kosong(today)
    if not kosong:
        return []
    data = load_json(FILE, {})
    jam_slot = {"pagi": "06:30", "sore": "17:00", **(data.get("jam") or {})}
    rumus = _rumus_slot(len(kosong))
    menang = pemenang(log) if any(slot_lanjutan(t, s) for t, s in kosong) else []
    slot_teks = "\n".join(
        f"{n}. {HARI[dt.date.fromisoformat(t).weekday()]} {t}, slot {s} (tayang {jam_slot[s]} WIB), "
        f"rumus pembuka \"{r['nama']}\": {r['bentuk']} (contoh topik lain: \"{r['contoh']}\")"
        + (" [LANJUTAN]" if menang and slot_lanjutan(t, s) else "")
        for n, ((t, s), r) in enumerate(zip(kosong, rumus), 1))
    lanjutan = ATURAN_LANJUTAN.format(daftar="\n".join(f"  - {x}" for x in menang)) if menang else ""
    recent = [h.get("judul") for h in load_json(DATA / "history.json", [])][-40:] + [v.get("tema") for v in semua()][-20:]
    try:
        from .ide import pola_akun, teks_pola

        pola = teks_pola(pola_akun())
    except Exception:  # noqa: BLE001
        pola = ""
    prompt = PROMPT_RENCANA.format(tanggal=f"{today.day} {BULAN[today.month - 1]} {today.year}", jumlah=len(kosong),
                                   slot=slot_teks, recent=json.dumps(recent, ensure_ascii=False), pola=pola,
                                   lanjutan=lanjutan)
    import time

    baru = None
    for coba in range(2):  # Gemini is often "overloaded" for a minute: wait once and try the whole round again
        try:
            d = (gemini or (lambda p: gemini_json(p, temperature=0.8, tries=2, timeout=90, cadangan=True)))(prompt)
            lst = d.get("video") if isinstance(d, dict) else d
            baru = [_rapi(v, t, s, r, jam_slot[s]) for v, (t, s), r in zip(lst or [], kosong, rumus)]
            if baru:
                break
        except Exception as e:  # noqa: BLE001
            log(f"rencana otomatis gagal (percobaan {coba + 1}): {e}")
        if coba == 0 and gemini is None:
            time.sleep(30)
    if not baru:
        return None
    if len(baru) < len(kosong):
        log(f"rencana otomatis: Gemini hanya memberi {len(baru)} dari {len(kosong)} slot")
    batas = (today - dt.timedelta(days=SIMPAN_HARI)).isoformat()
    lama = [v for v in data.get("video", []) if str(v.get("tanggal", "")) >= batas]
    data.update({"jam": jam_slot, "video": lama + baru,
                 "sumber": "Rencana harian dibuat bot (pipeline/rencana.py buat_otomatis) dengan aturan topik dari "
                           "analisis 23-29 Des 2026; rumus pembuka bergilir, judul YouTube berupa pertanyaan."})
    save_json(FILE, data)
    log("rencana otomatis: " + "; ".join(f"{v['kode']} {v['judul_youtube']}" for v in baru))
    return baru
