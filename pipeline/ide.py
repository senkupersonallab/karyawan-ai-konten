"""Theme scout: every morning send 5 topic ideas to Telegram (free).

Sources (each optional, a failing source is skipped): Google Trends Indonesia (trending today), Wikipedia
"on this day" events + observances, and the most-viewed Indonesian YouTube Shorts of the past 7 days on Tau Dikit
topics (needs YT_API_KEY; about 404 of the 10,000 free daily quota units per run). Gemini picks 5 ideas that fit the channel, with a reason and a sample hook.
When data/pola.json exists (written weekly by pipeline/analisis.py from the account's own statistics), its
pattern is the top rule for picking ideas. Ideas are saved to data/ide.json; the Telegram buttons ("ide:N") are handled by the Cloudflare worker, which replies
with the /prompt template pre-filled with that theme. The daily auto video uses idea 1 when no topic is given.
"""
import datetime as dt
import json
import os
import re
import xml.etree.ElementTree as ET

import requests

from . import rumus_hook
from .common import DATA, env, gemini_json, load_json, save_json, tg

UA = {"User-Agent": "TauDikitVideoBot/1.0 (https://github.com/senkupersonallab/karyawan-ai-konten) python-requests"}
WIB = dt.timezone(dt.timedelta(hours=7))


def trends():
    r = requests.get("https://trends.google.com/trending/rss", params={"geo": "ID"}, headers=UA, timeout=30)
    r.raise_for_status()
    ns = {"ht": "https://trends.google.com/trending/rss"}
    out = []
    for it in ET.fromstring(r.content).iter("item"):
        news = [n.findtext("ht:news_item_title", default="", namespaces=ns) for n in it.findall("ht:news_item", ns)]
        out.append(f"{it.findtext('title')} ({it.findtext('ht:approx_traffic', default='', namespaces=ns)}): "
                   + " | ".join(x for x in news[:2] if x))
    return out[:20]


def onthisday(today):
    out = {}
    for kind in ("events", "holidays", "selected"):
        for lang in ("id", "en"):
            try:
                r = requests.get(f"https://{lang}.wikipedia.org/api/rest_v1/feed/onthisday/{kind}/{today:%m}/{today:%d}",
                                 headers=UA, timeout=30)
                items = r.json().get(kind, []) if r.ok else []
            except Exception:  # noqa: BLE001
                items = []
            if items:
                out[kind] = [f"{i.get('year', '')} {i.get('text', '')}".strip() for i in items][:15]
                break
    return out


YT = "https://www.googleapis.com/youtube/v3"
# One search per keyword costs 100 quota units; videos.list costs 1 unit per 50 videos.
KATA_KUNCI_SHORTS = ["fakta unik", "sejarah", "sains", "ternyata"]
MAKS_DETIK_SHORT = 180  # YouTube Shorts are at most 3 minutes


def _detik(iso):
    """ISO 8601 duration (PT1M18S) -> seconds."""
    m = re.fullmatch(r"P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    return (int(m[1] or 0) * 3600 + int(m[2] or 0) * 60 + int(m[3] or 0)) if m else None


def shorts_viral(today=None, log=print, jumlah=15):
    """Most-viewed Indonesian Shorts of the last 7 days on Tau Dikit topics, as text lines ([] without YT_API_KEY)."""
    key = env("YT_API_KEY", required=False)
    if not key:
        log("Shorts viral dilewati: YT_API_KEY belum diisi")
        return []
    today = today or dt.datetime.now(WIB).date()
    sejak = dt.datetime.combine(today - dt.timedelta(days=7), dt.time(), WIB).astimezone(dt.timezone.utc)
    ids, unit = [], 0
    for q in KATA_KUNCI_SHORTS:
        r = requests.get(f"{YT}/search", timeout=30, params={
            "part": "id", "type": "video", "q": q, "videoDuration": "short", "order": "viewCount",
            "regionCode": "ID", "relevanceLanguage": "id", "maxResults": 50,
            "publishedAfter": sejak.strftime("%Y-%m-%dT%H:%M:%SZ"), "key": key})
        unit += 100
        if not r.ok:
            log(f"Pencarian Shorts '{q}' gagal: {r.status_code} {r.text[:200]}")
            if r.status_code == 403:  # quota used up or key not allowed: the other keywords would fail too
                break
            continue
        ids += [i["id"]["videoId"] for i in r.json().get("items", []) if i.get("id", {}).get("videoId")]
    ids = list(dict.fromkeys(ids))
    out = []
    for i in range(0, len(ids), 50):
        r = requests.get(f"{YT}/videos", timeout=30, params={
            "part": "snippet,statistics,contentDetails", "id": ",".join(ids[i:i + 50]), "key": key})
        unit += 1
        if not r.ok:
            log(f"Statistik Shorts gagal: {r.status_code} {r.text[:200]}")
            continue
        for v in r.json().get("items", []):
            sn, st = v.get("snippet", {}), v.get("statistics", {})
            detik = _detik(v.get("contentDetails", {}).get("duration"))
            bahasa = (sn.get("defaultAudioLanguage") or sn.get("defaultLanguage") or "id").lower()
            if detik is None or detik > MAKS_DETIK_SHORT or not bahasa.startswith("id"):
                continue
            out.append({"judul": sn.get("title", ""), "kanal": sn.get("channelTitle", ""),
                        "views": int(st.get("viewCount", 0) or 0), "detik": detik})
    out.sort(key=lambda v: -v["views"])
    log(f"Shorts viral: {len(out)} cocok dari {len(ids)} hasil, kuota terpakai {unit} unit (gratis 10.000/hari)")
    return [f"{v['judul']} ({v['kanal']}, {v['views']:,} views, {v['detik']} detik)".replace(f"{v['views']:,}",
            f"{v['views']:,}".replace(",", ".")) for v in out[:jumlah]]


PROMPT = """Kamu adalah tim riset tema untuk akun video pendek edukasi "Tau Dikit" (fakta unik, sejarah, sains, dunia,
alam, budaya; penonton Indonesia). Hari ini {tanggal}.

Bahan yang sedang ramai / relevan hari ini:
GOOGLE TRENDS INDONESIA (trending hari ini):
{trends}

HARI INI DALAM SEJARAH:
{events}

HARI PERINGATAN HARI INI:
{holidays}

SHORTS YANG SEDANG VIRAL DI YOUTUBE INDONESIA (7 hari terakhir, paling banyak ditonton di atas):
{shorts}

Topik yang SUDAH pernah dibuat (jangan diulang): {recent}
{pola}
Pilih 5 IDE VIDEO terbaik. Aturan:
- Utamakan yang sedang ramai (Google Trends) TAPI hanya jika ada sudut fakta/sejarah/sains yang pasti benar dan awet
  (bukan gosip, skandal artis, politik praktis, kriminal, SARA, atau berita yang faktanya belum jelas).
- Sisanya dari peristiwa bersejarah hari ini atau hari peringatan nasional/internasional hari ini (kamu boleh menambah
  hari peringatan yang kamu tahu pasti jatuh hari ini).
- SHORTS VIRAL menunjukkan topik dan sudut yang sedang disukai penonton Indonesia minggu ini. Pakai sebagai bahan:
  ambil topik atau rasa penasaran yang sama lalu cari fakta/sejarah/sains yang pasti benar di baliknya (sumber
  "Shorts viral"). JANGAN menyalin judul atau isi video orang lain, dan lewati yang gosip, prank, atau hoaks.
- Setiap ide punya kaitan dengan Indonesia atau kehidupan sehari-hari jika memungkinkan.
- "hook": satu kalimat pembuka video, maksimal 9 kata, yang memakai salah satu rumus pembuka ini (pakai rumus yang
  berbeda-beda untuk 5 ide):
{rumus_hook}
  Kata kunci tema ada di hook. DILARANG hook umum ("mengubah dunia", "tahukah kamu", "fakta menarik").
  Hook WAJIB fakta yang benar apa adanya: jangan mengarang niat, sebab, atau akibat yang dilebih-lebihkan (salah:
  "Cat trotoar sengaja dibuat mudah terkelupas", "Listrik statis di kabin meremangkan seluruh bulu roma").
  Hook tidak harus pertanyaan, dan JANGAN diawali kata "Kenapa" kecuali rumusnya "Pertanyaan penonton".
- POLA TETAP DARI STATISTIK AKUN (10-16 Des 2026, 18 video, 4 platform): rata-rata views per video paling tinggi
  untuk (1) hal sehari-hari yang dialami banyak orang, misal kenapa udara gerah, rumput stadion, jadwal pesawat
  (sekitar 2.100 views), dan (2) wilayah, pulau, laut, dan batas Indonesia, misal Es Papua, Djuanda, Natuna, Selat
  Malaka (sekitar 1.700). Topik hari peringatan, lembaga, sejarah perusahaan asing, dan istilah sains teknis hanya
  sekitar 590. Jadi minimal 4 dari 5 ide harus masuk kelompok (1) atau (2). Hari peringatan atau lembaga hanya boleh
  kalau sudutnya diubah jadi hal sehari-hari atau wilayah Indonesia.
- Urutkan dari yang paling berpotensi ramai.{aturan_pola}

Balas HANYA JSON:
{{"ide": [{{"tema": "topik singkat dan spesifik, maks 80 huruf", "alasan": "kenapa cocok dibuat hari ini, maks 100 huruf",
  "sumber": "Google Trends | Shorts viral | Sejarah hari ini | Hari peringatan{sumber_pola}", "hook": "contoh kalimat hook"}}]}}"""


def pola_akun():
    """Pattern from the weekly statistics analysis (data/pola.json), or {} if there is none yet."""
    p = load_json(DATA / "pola.json", {})
    return p if p.get("arahan_ide") else {}


def teks_pola(p):
    if not p:
        return ""
    baris = lambda xs: "\n".join(f"- {x}" for x in xs or [])  # noqa: E731
    return (f"\nPOLA DARI STATISTIK AKUN SENDIRI (analisis {p.get('tanggal', '?')}, data: {p.get('sumber', '?')}):\n"
            f"Yang ramai:\n{baris(p.get('laku'))}\nYang sepi:\n{baris(p.get('kurang'))}\n"
            f"ARAHAN MEMILIH IDE:\n{baris(p.get('arahan_ide'))}\n")


ATURAN_POLA = """
- POLA DARI STATISTIK AKUN di atas adalah aturan PALING PENTING. Kalau bertentangan dengan aturan lain di sini,
  ikuti pola itu. Setiap ide harus cocok dengan pola "Yang ramai" dan menjauhi pola "Yang sepi".
- Boleh memberi ide yang tidak terkait hari ini (sumber "Pola penonton") kalau bahan hari ini tidak ada yang cocok
  dengan pola. Lebih baik ide awet yang cocok pola daripada ide hari ini yang mirip video yang sepi.
- Di "alasan", sebut singkat pola mana yang diikuti."""


def tema_khusus():
    """Optional theme from the workflow input (e.g. "Mesir"): all 5 ideas are about it."""
    return (os.environ.get("TEMA_KHUSUS") or "").strip()[:100]


def aturan_tema(tema):
    if not tema:
        return ""
    return (f"\n\nPERMINTAAN KHUSUS (paling penting, mengalahkan aturan di atas): kelima ide WAJIB tentang \"{tema}\". "
            "Bahan hari ini hanya dipakai kalau memang terkait tema itu. Pilih fakta yang pasti benar dan diterima luas "
            "(bukan mitos atau teori konspirasi), dengan sudut yang mengejutkan dan kaitan ke Indonesia kalau ada. "
            "Isi \"sumber\" dengan \"Tema pilihan\".")


def cari_ide(today=None, log=print):
    today = today or dt.datetime.now(WIB).date()
    tema = tema_khusus()
    if tema:
        log(f"tema khusus: {tema}")
    try:
        tr = trends()
    except Exception as e:  # noqa: BLE001
        log(f"Google Trends gagal: {e}")
        tr = []
    try:
        otd = onthisday(today)
    except Exception as e:  # noqa: BLE001
        log(f"Wikipedia gagal: {e}")
        otd = {}
    try:
        sv = shorts_viral(today, log)
    except Exception as e:  # noqa: BLE001
        log(f"Shorts viral gagal: {e}")
        sv = []
    recent = [h.get("judul") for h in load_json(DATA / "history.json", [])][-40:]
    pola = pola_akun()
    log(f"pola statistik: {pola.get('tanggal') or 'belum ada'}")
    log(f"bahan: {len(tr)} trending, {len(sv)} Shorts viral, {len(otd.get('events', []))} peristiwa, "
        f"{len(otd.get('holidays', []))} peringatan")
    d = gemini_json(PROMPT.format(
        tanggal=today.strftime("%d %B %Y"), trends="\n".join(tr) or "(tidak tersedia)",
        events="\n".join(otd.get("selected", []) + otd.get("events", []))[:5000] or "(tidak tersedia)",
        holidays="\n".join(otd.get("holidays", [])) or "(tidak tersedia)",
        shorts="\n".join(sv) or "(tidak tersedia)",
        recent=json.dumps(recent, ensure_ascii=False), pola=teks_pola(pola),
        aturan_pola=ATURAN_POLA if pola else "", sumber_pola=" | Pola penonton" if pola else "",
        rumus_hook=rumus_hook.daftar(contoh=False))
        + aturan_tema(tema), temperature=0.8,
        tries=2, timeout=90, cadangan=True)  # the workflow stops at 10 minutes: give up early so the failure notice can go out
    lst = d if isinstance(d, list) else (d.get("ide") or next((v for v in d.values() if isinstance(v, list)), []))
    ide = [i for i in lst if isinstance(i, dict) and i.get("tema")][:5]  # Gemini sometimes returns a bare list
    if not ide:
        raise RuntimeError("Gemini tidak memberi ide")
    return {"tanggal": today.isoformat(), "ide": ide, "shorts_viral": len(sv), **({"tema": tema} if tema else {}),
            **({"pola": pola["tanggal"]} if pola.get("tanggal") else {})}


def kirim(data):
    em = {"Google Trends": "🔥", "Shorts viral": "🎬", "Sejarah hari ini": "📜", "Hari peringatan": "📅",
          "Pola penonton": "📊", "Tema pilihan": "🎯"}
    lines = [(f"💡 5 ide tema soal {data['tema']} ({data['tanggal']})" if data.get("tema") else f"💡 5 ide tema hari ini ({data['tanggal']})")
             + (f"\n📊 Mengikuti pola statistik akun ({data['pola']})" if data.get("pola") else "")
             + (f"\n🎬 Bahan: {data['shorts_viral']} Shorts viral minggu ini" if data.get("shorts_viral") else "") + "\n"]
    ide = [i for i in data["ide"][:5] if i]
    for n, i in enumerate(ide, 1):
        lines.append(f"{n}. {em.get(i.get('sumber'), '💡')} {i['tema']}\n   Kenapa: {i.get('alasan', '')}\n   Hook: \"{i.get('hook', '')}\"\n")
    lines.append("Pilih nomor di bawah. Bot akan mengirim template /prompt yang sudah terisi tema itu, tinggal salin ke Claude.")
    btn = [{"text": f"Pakai ide {n}", "callback_data": f"ide:{n}"} for n in range(1, len(ide) + 1)]
    from . import rencana

    rows = [row for row in (btn[:3], btn[3:]) if row]
    if data.get("tanggal") and len(data["ide"]) > rencana.PLAN_MULAI:  # plan videos (data/rencana.json) stay one tap away
        t = rencana.tombol([rencana.cocokkan({"rencana": i["rencana"]}) for i in data["ide"][rencana.PLAN_MULAI:]],
                           dt.date.fromisoformat(data["tanggal"]))
        if t:  # plan videos already made have no button
            rows.append(t)
            lines.append("📅 Video rencana hari ini ada di tombol paling bawah.")
    if data.get("rencana_gagal"):
        lines.append("⚠️ Rencana pagi/sore belum bisa dibuat karena Gemini sedang sibuk. Ketik /ide lagi beberapa menit lagi.")
    tg("sendMessage", chat_id=env("TELEGRAM_CHAT_ID"), text="\n".join(lines)[:4000],
       reply_markup={"inline_keyboard": rows})


def ide_hari_ini():
    """Today's first idea (for the daily auto video), or None."""
    d = load_json(DATA / "ide.json", {})
    if d.get("tanggal") == dt.datetime.now(WIB).date().isoformat() and d.get("ide") and d["ide"][0]:
        return d["ide"][0]["tema"]
    return None


def _dengan_rencana(data, items):
    """Gemini ideas at positions 1-5, the plan's videos after them (fixed positions, see pipeline/rencana.py), so the
    plan buttons sent in the morning keep working after a manual /ide."""
    from .rencana import PLAN_MULAI, ide_entri

    if not items:
        return data
    ide = list(data.get("ide") or [])[:PLAN_MULAI]
    ide += [None] * (PLAN_MULAI - len(ide))
    return {**data, "ide": ide + [ide_entri(v) for v in items]}


def kirim_rencana():
    """The day's first idea run on a plan day sends the plan instead of 5 Gemini ideas. Returns True when sent."""
    from . import rencana

    if tema_khusus():
        return False
    today = rencana.hari_ini()
    lama = load_json(DATA / "ide.json", {})
    if lama.get("rencana_terkirim") == today.isoformat():
        return False
    if rencana.buat_otomatis(today) is None:  # the bot writes the day's plan itself when a slot is still empty
        print("rencana hari ini belum bisa dibuat, /ide biasa dikirim")
    items = rencana.tawaran(today)
    if not rencana.untuk_tanggal(today):
        return False
    data = _dengan_rencana({"tanggal": today.isoformat(), "ide": [], "rencana_terkirim": today.isoformat()}, items)
    save_json(DATA / "ide.json", data)
    print(json.dumps(data, ensure_ascii=False, indent=1))
    try:  # full-motion days still get their one full-motion offer from the day's first run
        from .fullmotion import tawarkan

        tawarkan([{"tema": v["tema"], "alasan": v.get("catatan", ""), "hook": v["hook"]} for v in items])
    except Exception as e:  # noqa: BLE001
        print(f"tawaran full motion dilewati: {e}")
    teks, kb = rencana.pesan(items, today)
    tg("sendMessage", chat_id=env("TELEGRAM_CHAT_ID"), text=teks, reply_markup=kb)
    return True


def kirim_rencana_saja():
    """Workflow input hanya_rencana: send only the plan message for the offered day (rencana.hari_tawaran), no
    Gemini. Positions 1-5 of data/ide.json (the last 5 ideas) stay; the plan items take 6.. as usual."""
    from . import rencana

    hari = rencana.hari_tawaran()
    items = rencana.tawaran(hari)
    if not items:
        tg("sendMessage", chat_id=env("TELEGRAM_CHAT_ID"), text="Belum ada rencana untuk dikirim.")
        return
    lama = load_json(DATA / "ide.json", {})
    data = _dengan_rencana({**lama, "ide": list(lama.get("ide") or [])[:rencana.PLAN_MULAI]}, items)
    save_json(DATA / "ide.json", data)
    teks, kb = rencana.pesan(items, hari)
    tg("sendMessage", chat_id=env("TELEGRAM_CHAT_ID"), text=teks, reply_markup=kb)


def main():
    if os.environ.get("HANYA_RENCANA") == "1":
        kirim_rencana_saja()
        return
    if kirim_rencana():
        return
    from . import rencana

    data = cari_ide()
    if not tema_khusus() and rencana.buat_otomatis() is None:  # e.g. /ide in the evening: tomorrow morning's too
        data["rencana_gagal"] = True
    lama = load_json(DATA / "ide.json", {})
    if lama.get("rencana_terkirim") == data["tanggal"]:
        data["rencana_terkirim"] = data["tanggal"]
    data = _dengan_rencana(data, rencana.tawaran())
    save_json(DATA / "ide.json", data)
    print(json.dumps(data, ensure_ascii=False, indent=1))
    # full-motion days (config full_motion.hari, default Tuesday and Friday): the day's first idea run also offers
    # ONE full-motion idea, sent before the 5 regular ideas; later /ide runs that day give regular ideas only
    try:
        if data.get("tema"):
            raise RuntimeError("ide bertema khusus")
        from .fullmotion import tawarkan

        tawarkan([i for i in data.get("ide", [])[:5] if i])
    except Exception as e:  # noqa: BLE001
        print(f"tawaran full motion dilewati: {e}")
    kirim(data)


if __name__ == "__main__":
    main()
