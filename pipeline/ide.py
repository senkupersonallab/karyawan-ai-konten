"""Theme scout: every morning send 5 topic ideas to Telegram (free).

Sources (each optional, a failing source is skipped): Google Trends Indonesia (trending today), Wikipedia
"on this day" events + observances. Gemini picks 5 ideas that fit the channel, with a reason and a sample hook.
When data/pola.json exists (written weekly by pipeline/analisis.py from the account's own statistics), its
pattern is the top rule for picking ideas. Ideas are saved to data/ide.json; the Telegram buttons ("ide:N") are handled by the Cloudflare worker, which replies
with the /prompt template pre-filled with that theme. The daily auto video uses idea 1 when no topic is given.
"""
import datetime as dt
import json
import re
import xml.etree.ElementTree as ET

import requests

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


PROMPT = """Kamu adalah tim riset tema untuk akun video pendek edukasi "Tau Dikit" (fakta unik, sejarah, sains, dunia,
alam, budaya; penonton Indonesia). Hari ini {tanggal}.

Bahan yang sedang ramai / relevan hari ini:
GOOGLE TRENDS INDONESIA (trending hari ini):
{trends}

HARI INI DALAM SEJARAH:
{events}

HARI PERINGATAN HARI INI:
{holidays}

Topik yang SUDAH pernah dibuat (jangan diulang): {recent}
{pola}
Pilih 5 IDE VIDEO terbaik. Aturan:
- Utamakan yang sedang ramai (Google Trends) TAPI hanya jika ada sudut fakta/sejarah/sains yang pasti benar dan awet
  (bukan gosip, skandal artis, politik praktis, kriminal, SARA, atau berita yang faktanya belum jelas).
- Sisanya dari peristiwa bersejarah hari ini atau hari peringatan nasional/internasional hari ini (kamu boleh menambah
  hari peringatan yang kamu tahu pasti jatuh hari ini).
- Setiap ide punya kaitan dengan Indonesia atau kehidupan sehari-hari jika memungkinkan.
- "hook": satu kalimat pembuka video sesuai aturan: pertanyaan yang jawabannya baru muncul di akhir, fakta mengejutkan
  yang spesifik, atau hubungan tak terduga dengan Indonesia. DILARANG hook umum ("mengubah dunia", "tahukah kamu",
  "fakta menarik").
- Urutkan dari yang paling berpotensi ramai.{aturan_pola}

Balas HANYA JSON:
{{"ide": [{{"tema": "topik singkat dan spesifik, maks 80 huruf", "alasan": "kenapa cocok dibuat hari ini, maks 100 huruf",
  "sumber": "Google Trends | Sejarah hari ini | Hari peringatan{sumber_pola}", "hook": "contoh kalimat hook"}}]}}"""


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


def cari_ide(today=None, log=print):
    today = today or dt.datetime.now(WIB).date()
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
    recent = [h.get("judul") for h in load_json(DATA / "history.json", [])][-40:]
    pola = pola_akun()
    log(f"pola statistik: {pola.get('tanggal') or 'belum ada'}")
    log(f"bahan: {len(tr)} trending, {len(otd.get('events', []))} peristiwa, {len(otd.get('holidays', []))} peringatan")
    d = gemini_json(PROMPT.format(
        tanggal=today.strftime("%d %B %Y"), trends="\n".join(tr) or "(tidak tersedia)",
        events="\n".join(otd.get("selected", []) + otd.get("events", []))[:5000] or "(tidak tersedia)",
        holidays="\n".join(otd.get("holidays", [])) or "(tidak tersedia)",
        recent=json.dumps(recent, ensure_ascii=False), pola=teks_pola(pola),
        aturan_pola=ATURAN_POLA if pola else "", sumber_pola=" | Pola penonton" if pola else ""), temperature=0.8)
    lst = d if isinstance(d, list) else (d.get("ide") or next((v for v in d.values() if isinstance(v, list)), []))
    ide = [i for i in lst if isinstance(i, dict) and i.get("tema")][:5]  # Gemini sometimes returns a bare list
    if not ide:
        raise RuntimeError("Gemini tidak memberi ide")
    return {"tanggal": today.isoformat(), "ide": ide, **({"pola": pola["tanggal"]} if pola.get("tanggal") else {})}


def kirim(data):
    em = {"Google Trends": "🔥", "Sejarah hari ini": "📜", "Hari peringatan": "📅", "Pola penonton": "📊"}
    lines = [f"💡 5 ide tema hari ini ({data['tanggal']})"
             + (f"\n📊 Mengikuti pola statistik akun ({data['pola']})" if data.get("pola") else "") + "\n"]
    for n, i in enumerate(data["ide"], 1):
        lines.append(f"{n}. {em.get(i.get('sumber'), '💡')} {i['tema']}\n   Kenapa: {i.get('alasan', '')}\n   Hook: \"{i.get('hook', '')}\"\n")
    lines.append("Pilih nomor di bawah. Bot akan mengirim template /prompt yang sudah terisi tema itu, tinggal salin ke Claude.")
    btn = [{"text": f"Pakai ide {n}", "callback_data": f"ide:{n}"} for n in range(1, len(data["ide"]) + 1)]
    tg("sendMessage", chat_id=env("TELEGRAM_CHAT_ID"), text="\n".join(lines)[:4000],
       reply_markup={"inline_keyboard": [row for row in (btn[:3], btn[3:]) if row]})


def ide_hari_ini():
    """Today's first idea (for the daily auto video), or None."""
    d = load_json(DATA / "ide.json", {})
    if d.get("tanggal") == dt.datetime.now(WIB).date().isoformat() and d.get("ide"):
        return d["ide"][0]["tema"]
    return None


def main():
    data = cari_ide()
    save_json(DATA / "ide.json", data)
    print(json.dumps(data, ensure_ascii=False, indent=1))
    kirim(data)


if __name__ == "__main__":
    main()
