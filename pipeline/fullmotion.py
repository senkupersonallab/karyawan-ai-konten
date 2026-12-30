"""Full-motion video (Tau Dikit motion graphic), 1-2 times a week, with ojan's confirmation first.

Flow (all through Telegram):
  1. tawarkan: on a full-motion day (config "full_motion.hari", default Tuesday and Friday WIB) the first idea
     run of the day (05:30 cron or /ide) also offers ONE full-motion idea with buttons 🎬 Buat / 🔁 Ide lain /
     Lewati. Later /ide runs that day give regular ideas only. /fullmotion [topik] offers one on any day.
  2. naskah (button 🎬 Buat): Gemini writes a script of full_motion.jumlah_adegan scenes (default 8) built from the scene templates in
     fullmotion/adegan.py and marks the scenes that need a new picture (full_motion.gambar_baru, default 3). Each picture prompt is sent as its own message: ojan makes the
     picture in Gemini and replies to that message with it (or sends it with caption "fm 3").
  3. render: starts by itself once every picture is in (the Cloudflare worker checks), or with 🎬 Render sekarang
     (scenes without a picture use the reusable library). Voice: Ardi (edge-tts, exact word times) or Reyy
     (config "full_motion.suara"). The video comes back with the usual ✅ Posting / ❌ Tolak buttons.
State lives in data/full-motion.json (read and written by this module and the worker).
"""
import argparse
import datetime as dt
import json
import os
import random
import re
import subprocess
import sys
import time
from pathlib import Path

import requests

from fullmotion.latar import LATAR as LATAR_KOLEKSI, tebak_latar, teks_adegan

from . import rumus_hook
from .common import DATA, ROOT, env, gemini_json, load_config, load_json, pendekkan_pembuka, save_json, teks_prompt, tg, tg_say

WIB = dt.timezone(dt.timedelta(hours=7))
STATE = DATA / "full-motion.json"
OUT = ROOT / "out"
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
TIPE = ["pembuka", "gambar", "peta", "angka", "langkah", "banding", "diki", "penutup"]
LATAR = ["kota", "gedung", "pantai", "pantai_surut", "lempeng", "ruang", "peta", "gambar"]
POSE = ["diam", "menjelaskan", "jempol", "ide", "mencari", "menyapa", "terkejut", "kaget", "berpikir", "angkat_kanan"]
STYLE = ("STYLE: clean flat 2.5D vector illustration, crisp dark navy line art (#1b2b55) with even line weight, soft "
         "cel shading with one light source from the upper right, bright daytime palette (sky blue #7fd0fb to "
         "#2c6ccc, fresh green #2fd08a, warm sand #f2d28b, coral accent #ff7a6b, sunflower yellow #ffd34d), clean "
         "edges, gentle gradients, no grain, no photorealism, no 3D render look, friendly and modern explainer-video "
         "style. Absolutely no text, letters, numbers, signs with words, logos or watermarks anywhere in the image.")


def hari_ini():
    return dt.datetime.now(WIB).date()


def cfg_fm(cfg):
    d = {"aktif": True, "hari": ["Selasa", "Jumat"], "suara": "ardi"}
    d.update(cfg.get("full_motion") or {})
    return d


def jumlah_adegan(cfg):
    """Scenes per full-motion video (config full_motion.jumlah_adegan, 6-12, default 8)."""
    try:
        return max(6, min(12, int(cfg_fm(cfg).get("jumlah_adegan") or 8)))
    except (TypeError, ValueError):
        return 8


def maks_gambar_baru(cfg, n=None):
    """How many scenes may ask ojan for a new Gemini picture (config full_motion.gambar_baru, default 3)."""
    n = n or jumlah_adegan(cfg)
    try:
        return max(1, min(n, int(cfg_fm(cfg).get("gambar_baru") or 3)))
    except (TypeError, ValueError):
        return 3


def aturan_adegan(cfg):
    """Numbers for the script prompt: scene count, words per scene (165-180 words in all), new pictures."""
    n = jumlah_adegan(cfg)
    g = maks_gambar_baru(cfg, n)
    if g >= n - 1:  # (nearly) every scene gets its own picture made in Gemini
        aturan = (f'- Adegan yang butuh gambar baru (tipe "gambar" atau latar "gambar") boleh sampai {g}: pakai latar '
                  '"gambar" (gambar baru dari Gemini) di semua adegan yang punya latar, KECUALI adegan "peta" dan adegan '
                  'yang isinya benar-benar cocok dengan latar koleksi (stok lama) di atas, yang memakai latar koleksi itu.')
    else:
        aturan = (f'- Adegan yang butuh gambar baru (tipe "gambar" atau latar "gambar") HANYA '
                  f'{(str(g - 1) if g > 3 else "2") + " sampai " + str(g) if g > 2 else g}. Sisanya pakai latar koleksi.')
    # scene 1 is the hook only (max 9 words), the other scenes share the rest of the 165-180 words
    return {"n": n, "kata_min": round(157 / (n - 1) * 0.85), "kata_maks": round(171 / (n - 1) * 1.15), "aturan_gambar": aturan}


def hari_full_motion(cfg, today=None):
    today = today or hari_ini()
    c = cfg_fm(cfg)
    return bool(c["aktif"]) and HARI[today.weekday()] in [str(h).strip().capitalize() for h in c["hari"]]


def muat_state():
    return load_json(STATE, {})


# ------------------------------------------------------------------ 1. the offer
IDE_PROMPT = """Kamu tim riset tema akun video pendek edukasi "Tau Dikit" (penonton Indonesia). Hari ini {tanggal}.
Cari SATU ide untuk video FULL MOTION GRAPHIC (animasi infografis 70-80 detik dengan ilustrasi, peta, angka besar,
langkah-langkah, perbandingan, dan maskot Diki).

Ide yang cocok untuk full motion punya salah satu dari ini:
- PROSES atau cara kerja (bagaimana sesuatu terjadi, langkah demi langkah)
- SEBAB-AKIBAT (kenapa sesuatu terjadi dan dampaknya)
- LOKASI/PETA di Indonesia (wilayah, sebaran, jalur, titik-titik penting)
Contoh yang bagus: kenapa gempa megathrust berbahaya dan apa yang harus dilakukan, bagaimana tsunami terbentuk,
kenapa Jakarta tenggelam, bagaimana hujan asam terjadi, jalur rempah Nusantara.

Aturan:
- Fakta harus pasti benar dan awet (bukan gosip, politik praktis, kriminal, SARA, atau berita yang belum jelas).
- Ada kaitan dengan Indonesia atau kehidupan sehari-hari.
- Boleh memakai bahan yang sedang ramai di bawah kalau ada sudut proses/sebab-akibat/peta yang kuat.
- Jangan mengulang topik yang sudah pernah dibuat: {recent}
{bahan}
Balas HANYA JSON:
{{"tema": "topik singkat dan spesifik, maks 80 huruf", "alasan": "kenapa cocok dibuat full motion, maks 120 huruf",
  "hook": "contoh kalimat pembuka yang bikin penasaran, maks 9 kata, tidak diawali kata Kenapa"}}"""


def cari_ide_full(bahan_ide=None, cfg=None):
    recent = [h.get("judul") for h in load_json(DATA / "history.json", [])][-60:]
    bahan = ""
    if bahan_ide:
        bahan = "\nIde video biasa hari ini (boleh dipakai kalau cocok untuk full motion):\n" + "\n".join(
            f"- {i.get('tema')}" for i in bahan_ide[:5])
    d = gemini_json(IDE_PROMPT.format(tanggal=hari_ini().strftime("%d %B %Y"), recent=json.dumps(recent, ensure_ascii=False),
                                      bahan=bahan), temperature=0.9, tries=1, timeout=90)  # inside the 10-minute idea run
    if isinstance(d, list):
        d = d[0] if d else {}
    if not d.get("tema"):
        raise RuntimeError(f"Gemini tidak memberi ide full motion: {d}")
    return {k: str(d.get(k, ""))[:200] for k in ("tema", "alasan", "hook")}


def kirim_tawaran(ide, alasan_hari=True):
    t = hari_ini()
    teks = ((f"🎬 Hari ini {HARI[t.weekday()]}, jadwal video FULL MOTION.\n\n" if alasan_hari else "🎬 Ide video FULL MOTION\n\n")
            + f"💡 {ide['tema']}\n   Kenapa: {ide.get('alasan', '')}\n   Hook: \"{ide.get('hook', '')}\"\n\n"
            "Tekan 🎬 Buat kalau mau. Bot menulis naskahnya dan mengirim prompt gambar Gemini untuk adegan yang butuh "
            "gambar baru. Belum ada yang dibuat sebelum kamu menekan tombol.")
    tg("sendMessage", chat_id=env("TELEGRAM_CHAT_ID"), text=teks, reply_markup={"inline_keyboard": [
        [{"text": "🎬 Buat full motion", "callback_data": "fm:buat"}],
        [{"text": "🔁 Ide lain", "callback_data": "fm:ganti"}, {"text": "Lewati", "callback_data": "fm:lewat"}]]})


def tawarkan(bahan_ide=None, paksa=False, topik=None, log=print):
    """Offer one full-motion idea when today is a full-motion day and none was offered yet (or when forced).
    Returns True when an offer was sent. Never raises: the regular ideas must still go out."""
    cfg = load_config()
    st = muat_state()
    today = hari_ini().isoformat()
    if not paksa:
        if not hari_full_motion(cfg):
            return False
        if st.get("tanggal") == today:
            log(f"full motion hari ini sudah ditawarkan (status {st.get('status')}), /ide memberi ide biasa")
            return False
        lama = (hari_ini() - dt.date.fromisoformat(st["tanggal"])).days if st.get("tanggal") else 99
        if st.get("status") in ("menunggu_gambar", "render") and lama <= 2:
            log("full motion sebelumnya masih menunggu gambar/render; tidak menawarkan yang baru")
            return False
    try:
        ide = {"tema": topik[:200], "alasan": "topik dari kamu", "hook": ""} if topik else cari_ide_full(bahan_ide, cfg)
        kirim_tawaran(ide, alasan_hari=not paksa)
    except Exception as e:  # noqa: BLE001
        log(f"tawaran full motion gagal: {e}")
        return False
    save_json(STATE, {"tanggal": today, "status": "ditawarkan", "ide": ide})
    return True


# ------------------------------------------------------------------ 2. the script
NASKAH_PROMPT = """Kamu penulis naskah video pendek edukasi "Tau Dikit" (TikTok/Reels/Shorts, penonton Indonesia).
Tulis naskah VIDEO FULL MOTION GRAPHIC tentang: {tema}
{hook}
Bahasa Indonesia santai tapi sopan, untuk semua umur. Fakta harus BENAR dan diterima luas; jangan memakai angka yang
tidak pasti. Narator membaca ±2,3 kata per detik.

ATURAN NASKAH
- Tepat {n} adegan, total narasi 165-180 kata (jangan lebih dari 185). Adegan 1 maks 9 kata, adegan lain {kata_min}-{kata_maks} kata.
- Adegan 1 HANYA berisi HOOK: SATU kalimat yang memakai rumus pembuka di atas, maks 9 kata (sekitar 3-4 detik, supaya gambar
  pertama cepat berganti), kata kunci topik di 6 kata pertama. Penjelasan dimulai di adegan 2.
  Jawabannya baru lengkap di akhir. Dilarang hook umum ("tahukah kamu", "fakta menarik", "mengubah dunia").
{aturan_hook}
- Tulis angka dengan HURUF di narasi kecuali tahun (contoh: "lima belas menit", "tahun 1883").
- Adegan {n} menutup dengan kesimpulan singkat, janji lanjutan bila ada, pertanyaan pilihan, lalu persis: "{ajakan}"

VIDEO DIRAKIT DARI TEMPLATE. Untuk tiap adegan pilih "tipe" yang paling cocok dengan isinya:
- "pembuka": judul besar. Isi "teks_besar" (1-3 kata, kata kunci topik), "teks_kecil" (inti hook, maks 6 kata),
  "kata_kejut" (satu kata di narasi saat maskot kaget), "latar".
- "gambar": ilustrasi KHUSUS topik ini yang dibuat di Gemini (penampang, proses, benda, peristiwa). Isi
  "judul_layar" (maks 5 kata), "label" (1-3 objek {{"teks": maks 3 kata, "kata": kata di narasi saat label muncul}}),
  "apa" (1 kalimat bahasa Indonesia: isi gambarnya), "prompt_gambar" (bahasa Inggris, rinci: LATAR adegan saja,
  sudut pandang, komposisi vertikal 9:16, ruang kosong di atas untuk judul; TANPA tulisan/angka di gambar; JANGAN
  gambar benda yang bergerak di "objek", sisakan tempat kosong untuk mereka; JANGAN tulis burung, pesawat, perahu, kapal,
  mobil, motor, bus, hewan, ikan, kupu-kupu atau orang kecil berjalan di latar kecuali benda itu inti topiknya, karena
  bot menambahkannya nanti sebagai animasi kecil yang bergerak), "objek" (lihat di bawah).
- "peta": lokasi nyata, peta asli dengan batas negara (paling sering di Indonesia, boleh di negara lain). Isi "judul_layar", "titik" (1-4 {{"nama", "lon", "lat", "kata"}}, koordinat benar,
  sebaiknya dalam satu wilayah).
- "angka": satu angka penting. Isi "angka" (digit, contoh "15", "1.757", "9,2"), "satuan" (contoh "menit"),
  "keterangan" (maks 8 kata), "kata" (kata di narasi saat angka disebut), "judul_layar", "latar".
- "langkah": proses atau tips berurutan. Isi "judul_layar", "langkah" (3-4 {{"teks": maks 5 kata, "kata"}}), "latar".
- "banding": dua hal dibandingkan. Isi "judul_layar", "kiri" dan "kanan" ({{"label": maks 4 kata,
  "nilai": maks 2 kata, "kata"}}), "latar".
- "diki": maskot Diki menjelaskan. Isi "judul_layar", "pesan" (1-3 {{"teks": maks 4 kata, "kata"}}), "latar", "pose".
- "penutup": adegan {n} saja. Isi "judul_layar" (kesimpulan maks 6 kata).
"latar" pilih dari: kota (kota Indonesia yang ramai, ada kendaraan bergerak), gedung (deretan gedung: kantor, apartemen, ruko, rumah,
masjid, sekolah), pantai (pantai dan bukit), pantai_surut (pantai saat air laut surut), lempeng (penampang lempeng bumi di
bawah laut), ruang (ruangan di dalam gedung), peta (peta Indonesia buram). Usahakan latar bervariasi antar adegan,
atau gambar (lalu isi "apa" dan "prompt_gambar" seperti tipe gambar).
"pose" Diki pilih dari: {pose}.

OBJEK BERGERAK. Tiap adegan yang butuh gambar baru (tipe "gambar" atau latar "gambar") punya "objek": 1-2 benda
yang bergerak di atas latarnya dan cocok dengan narasi adegan itu (burung terbang, orang berjalan, orang berbicara,
kapal berlayar, kendaraan melaju, hewan berjalan). Tiap objek digambar terpisah di Gemini sebagai 4 pose berjajar
supaya gerakannya halus. Isi tiap objek:
{{"jenis": salah satu dari {jenis_objek}, "apa": maks 6 kata bahasa Indonesia,
  "prompt": bahasa Inggris, rupa benda itu SAJA (bentuk, warna, pakaian, zaman), tanpa latar dan tanpa gerakan,
  "posisi": [x0, y0, x1, y1] pecahan lebar/tinggi gambar 9:16 tempat benda itu (y1 = kaki, roda atau garis air;
  burung di langit; jangan di sepertiga atas karena ada judul; ukuran sebanding dengan latar: satu orang
  lebar 0.08-0.16, burung 0.05-0.12, kendaraan 0.2-0.4, kapal 0.3-0.6),
  "ke": [dx, dy] pergeseran selama adegan dalam pecahan gambar (jalan/kendaraan/kapal misalnya [0.15, 0];
  orang berbicara [0, 0])}}
Usahakan jenis objek berbeda antar adegan, jangan gerakan yang sama di dua adegan. Maksimal 5 objek per video.

Aturan tipe:
- Adegan 1 "pembuka", adegan {n} "penutup". Pakai minimal 4 tipe berbeda. Jangan dua adegan berurutan bertipe sama.
{aturan_gambar}
- Semua "kata" harus kata yang benar-benar ada di narasi adegan itu.

Topik yang sudah pernah dibuat (jangan mirip): {recent}

Balas HANYA JSON:
{{"judul": "judul video maks 60 huruf", "tema": "{tema_raw}", "caption": "caption 1-2 kalimat + ajakan komentar",
  "hashtag": ["#..."], "sumber": "lembaga/sumber fakta, dipisah ' · ', maks 4", "catatan_fakta": "fakta mana yang
  perlu dicek manusia", "adegan": [{{"tipe": "...", "narasi": "...", ...isian tipe}}]}}"""


def _kata_ada(narasi, kata):
    if not kata:
        return False
    n = re.sub(r"[^0-9a-z ]", "", narasi.lower()).split()
    k = re.sub(r"[^0-9a-z]", "", str(kata).lower().split()[0]) if str(kata).split() else ""
    return bool(k) and any(w.startswith(k[:max(3, len(k) - 2)]) for w in n)


def butuh_gambar(sc):
    return sc.get("tipe") == "gambar" or sc.get("latar") == "gambar"


# moving objects drawn apart from their background: 4 poses in one row on magenta, keyed out and played as a loop
JENIS_OBJEK = ["burung", "jalan", "orang", "kapal", "kendaraan", "hewan"]
GERAK_OBJEK = {
    "burung": "a wing-flap cycle in flight (wings up, wings level, wings down, wings level)",
    "jalan": "a walking cycle (left foot forward, legs passing, right foot forward, legs passing)",
    "orang": "a small talking gesture while standing (hand low, hand rising, hand raised, hand lowering)",
    "kapal": "gentle rocking on calm water, flags and smoke shifting a little in the wind",
    "kendaraan": "driving, the wheels turned a quarter further in each frame",
    "hewan": "a walking cycle (four steps of one stride)",
}
# widest a moving object may be, as a share of the picture's width (one person, one bird, one ship...)
LEBAR_MAKS = {"burung": 0.14, "jalan": 0.16, "orang": 0.2, "kapal": 0.6, "kendaraan": 0.4, "hewan": 0.25}
LEMBAR = ("Object: {apa}. A sprite sheet: exactly 4 frames side by side in ONE horizontal row, showing this same "
          "object 4 times in 4 consecutive poses of {gerak}. {arah} Every frame is the same size and the same scale, evenly spaced with "
          "a wide empty gap between frames, nothing touching or overlapping, the whole figure inside each frame. "
          "Plain flat solid magenta background (#FF00FF) everywhere, no shadow, no ground, no floor line, no water, "
          "no scenery, no frame borders. Do not use pink or magenta in the object itself. Landscape 16:9.")


def prompt_objek(o):
    dx = float((o.get("ke") or [0, 0])[0])
    arah = ("Facing the viewer in all 4 frames." if o["jenis"] == "orang" else
            f"Seen from the side, facing {'left' if dx < 0 else 'right'} in all 4 frames.")
    return LEMBAR.format(apa=o["prompt"].rstrip(". "), gerak=GERAK_OBJEK[o["jenis"]], arah=arah)


def _rapikan_objek(a, sisa):
    """The scene's moving objects, checked: a known kind, a prompt, a sane box; at most 2 and at most `sisa`."""
    ok = []
    for o in a.get("objek") or []:
        if not isinstance(o, dict) or len(ok) >= min(2, sisa):
            continue
        j = str(o.get("jenis") or "").lower().strip()
        if j not in JENIS_OBJEK or not str(o.get("prompt") or "").strip():
            continue
        try:
            x0, y0, x1, y1 = [float(v) for v in o.get("posisi")]
            dx, dy = [float(v) for v in (o.get("ke") or [0, 0])][:2]
        except (TypeError, ValueError):
            continue
        if not (-0.5 <= x0 < x1 <= 1.5 and 0 <= y0 < y1 <= 1 and 0.05 <= x1 - x0 <= 0.8):
            continue
        ok.append({"jenis": j, "apa": str(o.get("apa") or j)[:60], "prompt": str(o["prompt"]).strip(),
                   "posisi": [round(v, 3) for v in (x0, y0, x1, y1)],
                   "ke": [round(max(-0.6, min(0.6, dx)), 3), round(max(-0.3, min(0.3, dy)), 3)]})
    return ok


def rapikan(d, cfg):
    """Check and repair Gemini's plan. Returns (plan, problems that make it unusable)."""
    masalah = []
    ad = [a for a in (d.get("adegan") or []) if isinstance(a, dict) and str(a.get("narasi", "")).strip()]
    n_adegan = jumlah_adegan(cfg)
    if len(ad) < n_adegan - 2:
        return d, [f"hanya {len(ad)} adegan"]
    ad = ad[:n_adegan]
    for i, a in enumerate(ad):
        a["narasi"] = re.sub(r"\s+", " ", str(a["narasi"])).strip()
        if a.get("tipe") not in TIPE:
            a["tipe"] = "diki"
        if a.get("latar") not in LATAR:
            a["latar"] = None
        if a.get("pose") not in POSE:
            a.pop("pose", None)
    pendekkan_pembuka(ad)  # hook only in scene 1: the second picture comes at about second 3-4
    ad[0]["tipe"] = "pembuka"
    ad[-1]["tipe"] = "penutup"
    for a in ad[1:-1]:
        if a["tipe"] in ("pembuka", "penutup"):
            a["tipe"] = "diki"
        if a["tipe"] == "peta":
            ok = []
            for p in a.get("titik") or []:
                try:
                    lon, lat = float(p.get("lon")), float(p.get("lat"))
                except (TypeError, ValueError, AttributeError):
                    continue
                # the map is real now (ojan 22 Des), so any place on Earth works; pins far from the first one would
                # not fit on one map, so they are dropped
                if -180 <= lon <= 180 and -80 <= lat <= 80 and (
                        not ok or (abs(lon - float(ok[0]["lon"])) <= 40 and abs(lat - float(ok[0]["lat"])) <= 30)):
                    ok.append(p)
            a["titik"] = ok[:4]
            if not ok:
                a["tipe"] = "diki"
        if a["tipe"] == "gambar" and not str(a.get("prompt_gambar", "")).strip():
            a["tipe"] = "diki"
    # new pictures: full_motion.gambar_baru at most (4 when it is 3, as before; later ones fall back to the library)
    batas = max(maks_gambar_baru(cfg, len(ad)), 4)
    n = 0
    for a in ad:
        if butuh_gambar(a) and str(a.get("prompt_gambar", "")).strip():
            n += 1
            if n > batas:
                if a["tipe"] == "gambar":
                    a["tipe"] = "diki"
                a["latar"] = "kota"
        elif a.get("latar") == "gambar":
            a["latar"] = "kota"
    sisa = 5
    for a in ad:
        a["objek"] = _rapikan_objek(a, sisa) if butuh_gambar(a) else []
        sisa -= len(a["objek"])
        if not a["objek"]:
            a.pop("objek")
    ajakan = cfg.get("ajakan_follow") or "Follow Tau Dikit Aja biar makin tahu banyak hal!"
    if "follow" not in ad[-1]["narasi"].lower():
        ad[-1]["narasi"] = f"{ad[-1]['narasi'].rstrip()} {ajakan}"
    d["ajakan"] = ajakan
    kata = sum(len(a["narasi"].split()) for a in ad)
    if kata < 140 or kata > 200:
        masalah.append(f"{kata} kata (target 165-180)")
    d["adegan"] = ad
    return d, masalah


def tulis_naskah(tema, hook, cfg):
    recent = [h.get("judul") for h in load_json(DATA / "history.json", [])][-60:]
    ajakan = cfg.get("ajakan_follow") or "Follow Tau Dikit Aja biar makin tahu banyak hal!"
    riwayat = load_json(DATA / "history.json", [])
    rumus = rumus_hook.pilih(riwayat)  # opening formula rotates (pipeline/rumus_hook.py)
    hook = rumus_hook.instruksi(rumus, rumus_hook.terakhir(riwayat))[2:] + (f"\nContoh hook dari ide (ubah kalau tidak cocok dengan rumus): {hook}" if hook else "")
    prompt = NASKAH_PROMPT.format(tema=tema, tema_raw=tema.replace('"', "'"), ajakan=ajakan,
                                  hook=hook, aturan_hook=rumus_hook.ATURAN_UMUM + "\n" + rumus_hook.ATURAN_FLSR, pose=", ".join(POSE),
                                  jenis_objek=" | ".join(JENIS_OBJEK), **aturan_adegan(cfg),
                                  recent=json.dumps(recent, ensure_ascii=False))
    last = None
    for _ in range(3):
        d = gemini_json(prompt, temperature=0.8)
        if isinstance(d, list):
            d = d[0] if d else {}
        d, masalah = rapikan(d, cfg)
        if not masalah:
            d["tema"] = tema
            d["selingan"] = True  # new scripts get small reserve objects moving on their pictures (pipeline/selingan)
            d["pola_hook"] = rumus["id"]
            return d
        last = masalah
        print("naskah full motion ditolak:", masalah)
    raise RuntimeError(f"Naskah full motion belum layak setelah 3 kali: {last}")


def kirim_rencana(d):
    """Send the script summary and one message per picture to make; returns {message_id: scene number}."""
    kata = sum(len(a["narasi"].split()) for a in d["adegan"])
    baris = [f"✍️ Naskah full motion: \"{d['judul']}\" ({len(d['adegan'])} adegan, {kata} kata, ±{round(kata / 2.3)} detik)\n"]
    for n, a in enumerate(d["adegan"], 1):
        tanda = " 🖼️" if butuh_gambar(a) else ""
        baris.append(f"{n}. [{a['tipe']}]{tanda} {a['narasi']}")
    if d.get("catatan_fakta"):
        baris.append(f"\n🔎 Cek fakta: {d['catatan_fakta']}")
    tg_say("\n".join(baris))
    pesan, butuh = kirim_prompt_gambar(d, [n for n, a in enumerate(d["adegan"], 1) if butuh_gambar(a)])
    akhir = ("Begitu semua gambar masuk, render mulai sendiri (±10-15 menit). Kalau mau render sekarang, latar yang "
             "belum ada memakai gambar koleksi dan objek yang belum ada tidak tampil." if butuh
             else "Naskah ini tidak butuh gambar baru.")
    tg("sendMessage", chat_id=env("TELEGRAM_CHAT_ID"), text=akhir, reply_markup={"inline_keyboard": [[
        {"text": "🎬 Render sekarang", "callback_data": "fm:render"}, {"text": "❌ Batal", "callback_data": "fm:batal"}]]})
    return pesan, butuh


# the small moving "selingan" objects (pipeline/selingan) are pasted over the picture later, so the
# picture itself leaves them out; a still painted bird or boat next to moving ones looks wrong (ojan, 18 Des)
SELINGAN_KOSONG = (" Do not draw any birds, airplanes, boats, ships, cars, motorbikes, buses, animals, fish,"
                   " butterflies or small walking people, unless one of them is the main subject of this scene;"
                   " keep the sky, water, roads and paths empty of them, because they are added later as animation.")


def kirim_prompt_gambar(d, nomor):
    """One message per picture to make for scenes `nomor`: each scene's background first, then each of its moving
    objects. Returns ({message_id: key}, [keys])."""
    chat = env("TELEGRAM_CHAT_ID")
    pesan = {}
    adegan = [(n, d["adegan"][n - 1]) for n in nomor]
    butuh = []
    # one message per picture: each scene's background first, then each moving object as a sheet of 4 poses
    tugas = []
    for n, a in adegan:
        tugas.append((n, None, a))
        tugas += [(n, i, o) for i, o in enumerate(a.get("objek") or [], 1)]
    for k, (n, i, x) in enumerate(tugas, 1):
        if i is None:
            tanpa = ", ".join(o["prompt"].split(",")[0] for o in x.get("objek") or [])
            kepala = (f"🖼️ Gambar {k}/{len(tugas)} LATAR ADEGAN {n}: {x.get('apa') or x.get('judul_layar') or ''}\n\n"
                      f"Ketuk prompt di bawah untuk menyalin, tempel di Gemini, lalu BALAS (reply) pesan ini dengan gambarnya. "
                      f"Bisa juga kirim gambar dengan caption \"fm {n}\". Mau bergerak? Jadikan video atau GIF tegak "
                      f"9:16 di Gemini, lalu balas pesan ini dengan video itu (maks 20 MB).")
            teks = (f"{STYLE}\n\n{x['prompt_gambar']}\n"
                    "Vertical 9:16. Leave calm space in the top third for a title."
                    + (f" Do not draw these, they are added later as separate animated objects: {tanpa}." if tanpa else "")
                    # anything drawn in the picture stays still; the moving reserve objects are added later (ojan, 18 Des)
                    + (SELINGAN_KOSONG if d.get("selingan") else ""))
            kunci = n
        else:
            kepala = (f"🖼️ Gambar {k}/{len(tugas)} ADEGAN {n} OBJEK {i}: {x['apa']} (bergerak, 4 pose)\n\n"
                      f"Ketuk prompt di bawah untuk menyalin, tempel di Gemini, lalu BALAS (reply) pesan ini dengan gambarnya. "
                      f"Bisa juga kirim gambar dengan caption \"fm {n}.{i}\".")
            teks = f"{STYLE}\n\n{prompt_objek(x)}"
            kunci = f"{n}.{i}"
        r = tg("sendMessage", chat_id=chat, **teks_prompt(kepala, teks))
        pesan[str(r["message_id"])] = kunci
        butuh.append(kunci)
    return pesan, butuh


def tahap_minta_gambar(nomor, log=print):
    """Revision of a finished video: new backgrounds for some scenes (ojan 17 Des, Garis Wallace: scenes 1, 5, 7 and 8
    used library backgrounds seen in many videos). The scenes' "prompt_gambar" must already be in the saved script
    (written by hand or by Claude). Sends one Gemini prompt per scene; the pictures already in are kept, and once the
    new ones are in the worker starts the render by itself, the same as a new script."""
    st = muat_state()
    d = st.get("naskah")
    if not d:
        raise SystemExit("tidak ada naskah full motion")
    nomor = [n for n in nomor if 1 <= n <= len(d["adegan"])]
    kurang = [n for n in nomor if not str(d["adegan"][n - 1].get("prompt_gambar") or "").strip()]
    if kurang:
        raise SystemExit(f"adegan {kurang} belum punya prompt_gambar di data/full-motion.json")
    for n in nomor:
        a = d["adegan"][n - 1]
        if a.get("tipe") != "gambar":
            a["latar"] = "gambar"
        st.get("gambar", {}).pop(str(n), None)
    tg_say(f"🔁 Revisi \"{d['judul']}\": gambar latar baru untuk adegan {', '.join(map(str, nomor))}. "
           "Gambar lain yang sudah masuk tetap dipakai.")
    pesan, butuh = kirim_prompt_gambar(d, nomor)
    tg("sendMessage", chat_id=env("TELEGRAM_CHAT_ID"),
       text="Begitu gambar-gambar ini masuk, render ulang mulai sendiri (±10-15 menit).",
       reply_markup={"inline_keyboard": [[{"text": "🎬 Render sekarang", "callback_data": "fm:render"}]]})
    st["naskah"] = d
    st["pesan"] = {**(st.get("pesan") or {}), **pesan}
    st["butuh"] = list(dict.fromkeys(list(st.get("butuh") or []) + butuh))
    st["status"] = "menunggu_gambar"
    st["dibuat"] = dt.datetime.now(dt.timezone.utc).isoformat()
    save_json(STATE, st)
    log(f"prompt gambar revisi dikirim: {butuh}")


def baru_saja(st, status, menit):
    """True when the saved state is `status` and was written less than `menit` minutes ago (a repeated run)."""
    if st.get("status") != status or not st.get("dibuat"):
        return False
    try:
        t = dt.datetime.fromisoformat(st["dibuat"])
    except ValueError:
        return False
    return dt.datetime.now(dt.timezone.utc) - t < dt.timedelta(minutes=menit)


def tahap_naskah(topik=None, log=print):
    cfg = load_config()
    st = muat_state()
    ide = st.get("ide") or {}
    tema = (topik or ide.get("tema") or "").strip()
    if not tema:
        tg_say("⚠️ Belum ada ide full motion. Ketik /fullmotion atau /fullmotion <topik>.")
        return
    if baru_saja(st, "menunggu_gambar", menit=20) and (st.get("ide") or {}).get("tema") == tema:
        log("naskah untuk ide ini baru saja ditulis; run ganda dilewati")  # one press must give one script
        return
    d = tulis_naskah(tema, ide.get("hook", ""), cfg)
    pesan, butuh = kirim_rencana(d)
    save_json(STATE, {"tanggal": st.get("tanggal") or hari_ini().isoformat(), "status": "menunggu_gambar",
                      "ide": ide or {"tema": tema}, "naskah": d, "butuh": butuh, "pesan": pesan, "gambar": {},
                      "dibuat": dt.datetime.now(dt.timezone.utc).isoformat()})
    log(f"naskah \"{d['judul']}\" dikirim; butuh gambar adegan {butuh}")
    if not butuh:
        mulai_render_sendiri()


def mulai_render_sendiri():
    """No picture needed: start the render workflow right away."""
    repo, tok = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_TOKEN")
    if not repo or not tok:
        return
    ref = os.environ.get("GITHUB_REF_NAME") or "main"
    requests.post(f"https://api.github.com/repos/{repo}/actions/workflows/fullmotion.yml/dispatches", timeout=30,
                  headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"},
                  json={"ref": ref, "inputs": {"tahap": "render"}})


# ------------------------------------------------------------------ 3. render
VIDEO_EXT = (".mp4", ".mov", ".webm", ".gif", ".m4v", ".mkv")
KLIP_MAKS = 10  # seconds kept of a sent clip (Gemini makes ~8 s); a longer scene loops it


def siapkan_video_latar(src, out):
    """A sent clip (video or GIF) -> 1080x1920 silent 30 fps mp4 `out`, cropped to fill the screen, plus its poster
    frame out.with_suffix('.jpg') (Gemini looks at it for labels; blurred backgrounds use it). Returns str(out)."""
    out = Path(out)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-t", str(KLIP_MAKS), "-an", "-vf",
                    "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,fps=30,format=yuv420p",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(out)], check=True, timeout=300)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "0.5", "-i", str(out), "-frames:v", "1", "-q:v", "2",
                    str(out.with_suffix(".jpg"))], check=True, timeout=60)
    if not out.with_suffix(".jpg").exists():  # a clip shorter than half a second: its first frame
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out), "-frames:v", "1", "-q:v", "2",
                        str(out.with_suffix(".jpg"))], check=True, timeout=60)
    return str(out)


def unduh_video(file_id, out):
    """A clip ojan sent to the bot -> siapkan_video_latar()."""
    token = env("TELEGRAM_BOT_TOKEN")
    raw = Path(out).with_name(Path(out).stem + "_raw")
    for coba in range(3):
        try:
            f = tg("getFile", file_id=file_id)
            r = requests.get(f"https://api.telegram.org/file/bot{token}/{f['file_path']}", timeout=180)
            r.raise_for_status()
            raw.write_bytes(r.content)
            try:
                return siapkan_video_latar(raw, out)
            finally:
                raw.unlink(missing_ok=True)
        except Exception:  # noqa: BLE001
            if coba == 2:
                raise
            time.sleep(3 * (coba + 1))


def unduh_gambar(file_id, path):
    token = env("TELEGRAM_BOT_TOKEN")
    from PIL import Image
    import io

    for coba in range(3):
        try:
            f = tg("getFile", file_id=file_id)
            r = requests.get(f"https://api.telegram.org/file/bot{token}/{f['file_path']}", timeout=120)
            r.raise_for_status()
            im = Image.open(io.BytesIO(r.content)).convert("RGB")
            im.thumbnail((2800, 2800))
            im.save(path, quality=92)
            return path
        except Exception:  # noqa: BLE001
            if coba == 2:
                raise
            time.sleep(3 * (coba + 1))


def pakai_eleven(cfg):
    """ElevenLabs (Classai) or Ardi. FM_SUARA / FM_MODEL_ELEVEN (workflow inputs) override config for a test run."""
    pilihan = str(os.environ.get("FM_SUARA") or cfg_fm(cfg).get("suara") or "ardi").lower()
    if os.environ.get("FM_MODEL_ELEVEN"):
        cfg["model_elevenlabs"] = os.environ["FM_MODEL_ELEVEN"].strip()
    return pilihan in ("reyy", "elevenlabs") and bool(os.environ.get("CLASSAI_API_KEY", "").strip())


# ojan's talking closing clip (new clip 14 Dec, replaces the "Hai! ... Sampai jumpa!" one): Diki's mouth moves at these
# clip seconds (measured frame by frame and checked against the clip's own Gemini voice), so each line is said there.
# ojan's words for the clip: "follow tau dikit aja, biar makin tahu banyak hal. Mulai dari sejarah sampai sains, semua
# ada disini". His mouth nearly closes at 5.5-5.8 s, which the comma in the third line follows.
BUMPER2 = ROOT / "assets" / "full-motion" / "penutup_gemini_v2.mp4"
BUMPER2_BARIS = [
    (0.55, 1.98, "Follow Tau Dikit Aja!"),
    (2.42, 3.95, "Biar makin tahu banyak hal!"),
    (4.72, 6.45, "Mulai dari sejarah, sampai sains,"),
    (6.75, 7.75, "semua ada di sini!"),
]


def bumper_eleven(cfg):
    """Diki's closing lines are said in the same voice as the narration, made fresh for every video (ojan, 14 Dec:
    "buat semua dengan suara baru tiap buat video, termasuk dengan bumper"). full_motion.suara_bumper = "ardi"
    keeps them in Ardi's voice whatever the narration uses."""
    return str(cfg_fm(cfg).get("suara_bumper") or "narasi").lower() != "ardi" and pakai_eleven(cfg)


def bumper_bicara():
    return BUMPER2.exists() and os.environ.get("FM_LOGO", "gemini") == "gemini"


def tanpa_ajakan(d):
    """The talking closing clip says the follow call, so the last scene's narration leaves it out."""
    a = d["adegan"][-1]
    a["narasi"] = re.sub(r"\s*Follow Tau Dikit Aja\b[^.!?]*[.!?]?", "", a["narasi"], flags=re.I).strip()
    return d


def suara_bumper(cfg, work, eleven, log=print):
    """One wav as long as the closing clip, each line said inside its mouth window: the speech is cut from its
    silence and sped up (up to 25%, ElevenLabs 40%) or slowed (up to 12%) to fit, then centred in the window.
    The words are always BUMPER2_BARIS; previous_text/next_text are context only and are not spoken."""
    from .generate import duration, ffmpeg, make_voice

    ins, filt, mix = [], [], ""
    smg = dict(cfg.get("bumper_semangat") or {}) if eleven else {}
    naik = float(smg.pop("naik_nada", 1.0) or 1.0)
    semua = [t for _, _, t in BUMPER2_BARIS]
    for k, (a, b, teks) in enumerate(BUMPER2_BARIS):
        extra = None
        if smg:
            # ojan 17 Des: bumper "kurang semangat, ga kaya nada ajakan". Each line is its own request, so the voice
            # reads it as a lone flat sentence; the neighbouring lines as context plus livelier settings fix that.
            extra = {"voice_settings": smg}
            if k:
                extra["previous_text"] = " ".join(semua[:k])
            if k + 1 < len(semua):
                extra["next_text"] = " ".join(semua[k + 1:])
        def buat(ext, nama):
            path, words = make_voice(teks, cfg, work / nama, eleven=eleven, extra=ext)
            bersih = work / f"{nama}_bersih.wav"
            if words:
                s0, s1 = max(0.0, words[0][0] - 0.03), words[-1][1] + 0.05
                ffmpeg("-ss", f"{s0:.3f}", "-t", f"{s1 - s0:.3f}", "-i", str(path), "-ar", "48000", "-ac", "1", str(bersih))
            else:
                ffmpeg("-i", str(path), "-af", "silenceremove=start_periods=1:start_threshold=-42dB,areverse,"
                       "silenceremove=start_periods=1:start_threshold=-42dB,areverse", "-ar", "48000", "-ac", "1", str(bersih))
            return bersih, duration(bersih)

        w = b - a
        # the ElevenLabs line may run up to 40% fast (Ardi 25%) so it ends when Diki's mouth closes
        # (ojan 17 Des: "pastikan bumper tetap pas dengan gerakan mulut, dan kata-katanya sama")
        maks = 1.4 if eleven else 1.25
        bersih, d = buat(extra, f"bumper{k}")
        if extra and d > maks * w:
            # the livelier read came out too long for the mouth window: make the plain read and keep the shorter
            b2, d_2 = buat(None, f"bumper{k}_polos")
            log(f"bumper: \"{teks}\" versi semangat {d:.2f} s terlalu panjang, versi biasa {d_2:.2f} s")
            if d_2 < d:
                bersih, d = b2, d_2
        tempo = min(d / w, maks) if d > w else (max(d / (0.9 * w), 0.88) if d < 0.8 * w else 1.0)
        d2 = d / tempo
        mulai = a + max(0.0, (w - d2) / 2)
        ins += ["-i", str(bersih)]
        ms = int(mulai * 1000)
        nada = f"asetrate={48000 * naik:.0f},aresample=48000,atempo={tempo / naik:.4f}" if naik != 1.0 else f"atempo={tempo:.4f}"
        filt.append(f"[{k}:a]{nada},afade=t=in:d=0.02,afade=t=out:st={max(0.0, d2 - 0.05):.3f}:d=0.05,"
                    f"adelay={ms}|{ms}[b{k}]")
        mix += f"[b{k}]"
        log(f"bumper: \"{teks}\" {d:.2f} s, tempo {tempo:.2f}, nada x{naik:.2f}, detik {mulai:.2f}-{mulai + d2:.2f} (mulut {a}-{b})")
    out = work / "bumper_suara.wav"
    ffmpeg(*ins, "-filter_complex", ";".join(filt) + f";{mix}amix=inputs={len(BUMPER2_BARIS)}:normalize=0,apad",
           "-t", "10", "-ar", "48000", "-ac", "1", str(out))
    return str(out)


BENCANA = re.compile(r"tsunami|gempa|banjir|longsor|letusan|erupsi|bencana|tragedi|korban|perang|kematian|wabah|kecelakaan", re.I)


def suasana_musik(d):
    """Mood of the background track, as in the normal videos: tenang for disasters and sad topics, else ceria."""
    m = str(d.get("musik") or "").lower()
    if m in ("ceria", "tenang", "misteri"):
        return m
    teks = " ".join([d.get("judul", ""), d.get("tema", "")] + [a.get("narasi", "") for a in d.get("adegan", [])])
    return "tenang" if BENCANA.search(teks) else "ceria"


def pasang_musik(video, d, cfg, work, log=print):
    """Background song under the finished video, the same way as the normal videos (pipeline.motion.add_music):
    looped, faded, ducked under the voice, loudness -14 LUFS. Returns the new path (or the old one on failure)."""
    from .motion import add_music

    if not cfg.get("musik", True):
        return Path(video)
    try:
        # Louder than the normal videos and ducked more gently: with 0.28 and ratio 6 the soft tracks all but
        # vanished under the narration, and 0.7 / ratio 2 was still "lirih sekali" (ojan, 14 Dec). full_motion.volume_musik / duck_musik override.
        fm = cfg_fm(cfg)
        # Full motion keeps its own balance: the normal videos' loudness matching (suara_lufs / musik_lufs) stays off
        # here unless full_motion.suara_lufs / musik_lufs are set.
        cfg_m = dict(cfg, volume_musik=fm.get("volume_musik", 1.0), musik_duck_ratio=fm.get("duck_musik", 1.6),
                     suara_lufs=fm.get("suara_lufs"), musik_lufs=fm.get("musik_lufs"))
        hasil = add_music(Path(video), suasana_musik(d), cfg_m, work)
        if cfg_m.get("_musik_kredit"):
            cfg["_musik_kredit"] = cfg_m["_musik_kredit"]
        Path(hasil).replace(video)
        log(f"backsong terpasang (suasana {suasana_musik(d)})")
    except Exception as e:  # noqa: BLE001
        log(f"backsong gagal dipasang: {e}")
    return Path(video)


def suara(d, cfg, work, offline=False, log=print):
    """Narration per scene: (audio path, word times per narasi word, voice seconds)."""
    from fullmotion.waktu import selaraskan

    from .generate import duration, make_voice

    eleven = pakai_eleven(cfg)
    if eleven and not os.environ.get("FM_SUARA"):
        from .suara import pilih_suara_slot

        pilih_suara_slot(cfg, d)  # Reyy pagi, Pratama sore (ojan 24 Des); the bumper is voiced after this
    log(f"suara: {'ElevenLabs ' + cfg.get('model_elevenlabs', '') + ' ' + cfg.get('suara_elevenlabs', '') if eleven else 'Ardi'}")
    out = []
    for i, a in enumerate(d["adegan"]):
        base = work / f"suara{i + 1}"
        if offline:
            from .generate import fake_voice

            path, words = fake_voice(a["narasi"], base)
        else:
            path, words = make_voice(a["narasi"], cfg, base, eleven=eleven)
        dur = duration(path)
        if words:
            wt = selaraskan(a["narasi"], words)
            dur = min(dur, float(words[-1][1]) + 0.15)
        else:
            from .generate import estimate_words

            ws = estimate_words(a["narasi"], path)
            wt = [w[0] for w in ws]
        out.append((str(path), wt, round(dur, 3)))
        log(f"suara adegan {i + 1}: {dur:.1f} detik")
    return out


def buat_rencana(d, suara_adegan, gambar):
    adegan = []
    for i, (a, (path, wt, dur)) in enumerate(zip(d["adegan"], suara_adegan)):
        sc = json.loads(json.dumps({k: v for k, v in a.items() if k not in ("prompt_gambar", "apa", "objek")}))
        sc.update({"wt": wt, "durasi": dur, "suara": path, "gambar": gambar.get(i + 1)})
        if sc["gambar"] and str(sc["gambar"]).lower().endswith(".mp4"):  # a moving background ojan sent
            sc["video"] = sc["gambar"]
            sc["gambar"] = str(Path(sc["video"]).with_suffix(".jpg"))
        for ak in sc.get("_aktor") or []:  # objects placed by hand point at pictures kept in the repo
            if ak.get("gambar") and not os.path.isabs(ak["gambar"]):
                ak["gambar"] = str(ROOT / ak["gambar"])
        aktor = []
        for k, o in enumerate(a.get("objek") or [], 1):
            g = gambar.get(f"{i + 1}.{k}")
            if g and sc["gambar"] and not sc.get("video"):  # an object only moves over its own still background
                aktor.append({"jenis": o["jenis"], "gambar": g, "kotak": o["posisi"], "ke": o.get("ke") or [0, 0],
                              "pose_lembar": 4, "titik_y": 0.5, "_k": k, "_nama": o.get("apa"), "_dari_objek": True})
        if aktor:
            sc["_aktor"] = (sc.get("_aktor") or []) + aktor
        if not sc["gambar"] and sc.get("latar") not in LATAR_KOLEKSI:
            # no picture of its own and no library background named: the closest library background
            sc["latar"] = tebak_latar(teks_adegan(a))
        adegan.append(sc)
    return {"judul": d["judul"], "sumber": d.get("sumber", ""), "ajakan": d.get("ajakan"),
            "musik_luar": True,  # a real background song is mixed in afterwards (pasang_musik)
            "ada_gambar_ai": True, "adegan": adegan}  # library backgrounds are Gemini pictures too


LIHAT = """This is one illustration of a short explainer video. Answer JSON only.
1. "objek": up to 12 things in the picture that could move a little in an animation: flying birds ("burung"),
   people ("orang"), ships or boats ("kapal"), animals ("hewan"). Leave out buildings, trees, furniture, flags and
   anything painted on a map. Each: {{"jenis": "burung|orang|kapal|hewan", "box_2d": [ymin, xmin, ymax, xmax]}}
   with coordinates 0-1000. One box per bird, person or ship; for a crowd, one box per clearly separate person.
2. "label": for each of these texts, in order, the point [y, x] (0-1000) of the thing in the picture it names, or
   null when the picture doesn't show it clearly: {labels}
3. "tempat": for each of these places, the point [y, x] (0-1000) where it is in the picture if the picture is a map
   that shows it, else null: {tempat}
4. "pusat": the point [y, x] of the picture's main subject (for example the single island), or null.
5. "tempat_objek": for each of these things that will be animated on top of the picture, in order, the box
   [ymin, xmin, ymax, xmax] (0-1000) where it fits naturally at a sensible size: its bottom edge on the ground, road
   or waterline it stands on (birds in open sky), not covering the picture's main subject and not in the top third.
   null when it fits nowhere: {objek}"""


def _yx(p):
    try:
        y, x = float(p[0]), float(p[1])
        return [round(x / 1000, 4), round(y / 1000, 4)] if 0 <= x <= 1000 and 0 <= y <= 1000 else None
    except Exception:  # noqa: BLE001
        return None


def lihat_gambar(rencana, log=print):
    """Gemini looks at each scene's own picture once: which birds, people and ships can move, where the things the
    labels name are, and (for a comparison on a map) where the two places are. Without a key nothing changes."""
    from .common import gemini_lihat

    for i, sc in enumerate(rencana["adegan"], 1):
        if not sc.get("gambar") or sc.get("_gerak") is not None:
            continue
        items = (sc.get("label") if sc.get("tipe") == "gambar" else sc.get("pesan")) or []
        labels = [str((x or {}).get("teks") if isinstance(x, dict) else x) for x in items[:3]]
        sisi = [sc.get("kiri") or {}, sc.get("kanan") or {}] if sc.get("tipe") == "banding" else []
        tempat = [str(x.get("kata") or x.get("label") or "") for x in sisi]
        aktor = sc.get("_aktor") or []
        # only objects from the script are placed by Gemini; objects placed by hand keep their box
        letak = [ak for ak in aktor if ak.get("_dari_objek")]
        nama = [f"{ak.get('_nama') or ak['jenis']} ({ak['jenis']})" for ak in letak]
        d = gemini_lihat(LIHAT.format(labels=json.dumps(labels, ensure_ascii=False),
                                      tempat=json.dumps(tempat, ensure_ascii=False),
                                      objek=json.dumps(nama, ensure_ascii=False)),
                         sc["gambar"], model="gemini-flash-latest", ukuran=1024, utuh=True)
        if not isinstance(d, dict):
            log(f"adegan {i}: gambar tidak bisa dilihat Gemini, objeknya diam")
            continue
        gerak = []
        for o in (d.get("objek") or [])[:12]:
            try:
                y0, x0, y1, x1 = [float(v) / 1000 for v in o["box_2d"]]
            except Exception:  # noqa: BLE001
                continue
            j = str(o.get("jenis") or "").lower()
            if j in ("burung", "orang", "kapal", "hewan") and 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1 \
                    and (x1 - x0) * (y1 - y0) < 0.3:
                gerak.append({"jenis": j, "kotak": [round(x0, 4), round(y0, 4), round(x1, 4), round(y1, 4)]})
        # with objects of its own the background stays still, so no cut-out boxes of birds or people show
        sc["_gerak"] = [] if aktor or sc.get("video") else gerak
        for ak, kt in zip(letak, d.get("tempat_objek") or []):
            try:
                y0, x0, y1, x1 = [float(v) / 1000 for v in kt]
            except Exception:  # noqa: BLE001
                continue
            if not (0 <= x0 < x1 <= 1 and 0.25 <= y1 <= 1 and y0 < y1 and 0.04 <= x1 - x0 <= 0.8):
                continue
            # a box far wider than the kind of thing allows makes a giant: shrink it round its bottom middle
            lebar = min(x1 - x0, LEBAR_MAKS.get(ak["jenis"], 0.3))
            tengah = (x0 + x1) / 2
            ak["kotak"] = [round(tengah - lebar / 2, 4), round(y0, 4), round(tengah + lebar / 2, 4), round(y1, 4)]
        if labels:
            sc["_titik_label"] = [_yx(p) if p else None for p in (d.get("label") or [])][:len(labels)]
        if sisi:
            tt = [_yx(p) if p else None for p in (d.get("tempat") or [])] + [None, None]
            sc["_titik"] = {"kiri": tt[0], "kanan": tt[1], "pusat": _yx(d.get("pusat")) if d.get("pusat") else None}
        log(f"adegan {i}: {len(gerak)} objek bergerak, titik label {sc.get('_titik_label')}, tempat {sc.get('_titik')}")
    return rencana


def pasang_selingan(d, rencana, work, log=print, catat=True):
    """Small reserve objects (birds, clouds, motorbikes...) moving on each scene picture, for scripts written since
    18 Des (d["selingan"]) or when FM_SELINGAN=1. Never stops the render."""
    if not (d.get("selingan") or os.environ.get("FM_SELINGAN") == "1"):
        return []
    from . import selingan

    try:
        ids = selingan.pasang(rencana, work, unduh_gambar, log)
        if catat:
            selingan.catat_terpakai(ids)
        return ids
    except Exception as e:  # noqa: BLE001
        log(f"selingan gagal dipasang: {e}")
        return []


def kirim_video(d, final, work, vid, cfg, total, gambar, offline=False):
    """meta.json (read by the Posting button through the video-<vid> artifact) and the Telegram message with the
    video, caption and the Posting / Tolak buttons. Returns None when offline (nothing sent)."""
    from .generate import cek_fakta

    script = {"judul": d["judul"], "tema": d.get("tema", ""), "adegan": d["adegan"]}
    tags = list(dict.fromkeys((d.get("hashtag") or []) + cfg["hashtag_tetap"]))[:10]
    kredit = ((f"\n📚 Sumber: {d['sumber']}" if d.get("sumber") else "") + "\n🎨 Ilustrasi: dibuat dengan AI (Gemini)"
              + (f"\n🎵 {cfg['_musik_kredit']}" if cfg.get("_musik_kredit") else ""))
    caption = f"{d.get('caption', d['judul'])}\n\n{' '.join(tags)}{kredit}"
    seo_out = None
    if not offline:
        from . import seo

        seo_out = seo.tulis(script, cfg, kredit.strip())
    meta = {"id": vid, "judul": d["judul"], "tema": d.get("tema", ""), "caption": caption, "gaya": "full_motion",
            **({"captions": seo_out["captions"], "judul_youtube": seo_out["judul_youtube"],
                "judul_alternatif": seo_out["judul_alternatif"]} if seo_out else {}),
            "catatan_fakta": d.get("catatan_fakta", ""), "naskah": [a["narasi"] for a in d["adegan"]],
            "durasi": round(total, 1)}
    save_json(work / "meta.json", meta)
    (OUT / "latest_id").write_text(vid)
    if offline:
        return None
    history = load_json(DATA / "history.json", [])
    history.append({"id": vid, "judul": d["judul"], "tema": d.get("tema", ""), "status": "menunggu", "gaya": "full_motion",
                    **({"pola_hook": d["pola_hook"]} if d.get("pola_hook") else {})})
    save_json(DATA / "history.json", history)
    fakta = cek_fakta(script)
    cek = ("\n🤖 Cek fakta otomatis: " + ("tidak ada yang mencurigakan." if not fakta else "PERLU DICEK:\n- " + "\n- ".join(fakta))
           if fakta is not None else "")
    text = (f"🎬 Video FULL MOTION siap dicek ({total:.0f} detik)\n\n📌 {d['judul']}\n"
            + (f"▶️ Judul YouTube: {seo_out['judul_youtube']}\n" if seo_out else "")
            + ("🖼️ Ilustrasi dari Gemini dipakai di video ini. Nyalakan label konten AI saat posting manual (TikTok).\n" if gambar else "")
            + f"\n🔎 Cek fakta: {meta['catatan_fakta']}{cek}\n\n"
            + (f"📝 Caption Instagram:\n{seo_out['captions']['instagram']}" if seo_out else f"📝 Caption:\n{caption}"))[:1024]
    tg("sendVideo", files={"video": ("video.mp4", final.read_bytes(), "video/mp4")}, chat_id=env("TELEGRAM_CHAT_ID"),
       caption=text, supports_streaming="true", width=1080, height=1920, duration=int(total),
       reply_markup={"inline_keyboard": [[{"text": "✅ Posting", "callback_data": f"ok:{vid}"},
                                          {"text": "❌ Tolak", "callback_data": f"no:{vid}"}]]})
    return vid


def tahap_kirim_uji(log=print):
    """Send the last test video (out/fm-uji, fetched from the fm-uji branch by the workflow) to Telegram like a
    normal full-motion video: caption plus Posting / Tolak. Asked by ojan on 14 Dec for the tsunami sample."""
    from .generate import duration, ffmpeg

    cfg = load_config()
    src = OUT / "fm-uji"
    d = load_json(src / "naskah.json", {})
    vid = "fm-" + dt.datetime.now(WIB).strftime("%Y%m%d-%H%M")
    work = OUT / vid
    work.mkdir(parents=True, exist_ok=True)
    final = work / "video.mp4"
    final.write_bytes((src / "video.mp4").read_bytes())
    try:
        track = f"{suasana_musik(d)}-"
        kredit = load_json(ROOT / "assets" / "music" / "kredit.json", {})
        k = [v for n, v in kredit.items() if n.startswith(track)]
        if len(k) == 1:
            cfg["_musik_kredit"] = k[0]
    except Exception:  # noqa: BLE001
        pass
    total = duration(final)
    ffmpeg("-ss", "1.2", "-i", str(final), "-frames:v", "1", "-q:v", "3", str(work / "thumb.jpg"))
    kirim_video(d, final, work, vid, cfg, total, True)  # the library pictures are Gemini illustrations too
    log(f"video uji dikirim ke Telegram sebagai {vid}")
    return vid


def tahap_render(offline=False, log=print):
    from fullmotion import render

    from .common import load_config as _lc
    from .generate import cek_fakta, duration, ffmpeg

    cfg = _lc()
    st = muat_state()
    d = st.get("naskah")
    if not d:
        tg_say("⚠️ Tidak ada naskah full motion yang menunggu. Ketik /fullmotion untuk mulai.")
        return None
    vid = "fm-" + dt.datetime.now(WIB).strftime("%Y%m%d-%H%M")
    work = OUT / vid
    work.mkdir(parents=True, exist_ok=True)
    gambar = {}
    for n, v in (st.get("gambar") or {}).items():
        # "3" is scene 3's background, "3.1" the first moving object of scene 3
        kunci = str(n) if "." in str(n) else int(n)
        try:
            p = work / f"gambar{str(n).replace('.', '-')}.jpg"
            if v.get("repo") and (ROOT / v["repo"]).exists():  # a picture kept in the repo, not on Telegram
                gambar[kunci] = str(ROOT / v["repo"])
                continue
            if v.get("jenis") == "video" and "." not in str(n):  # a moving background (video or GIF)
                out = work / f"latar{n}.mp4"
                gambar[kunci] = (siapkan_video_latar(v["path"], out) if offline and v.get("path")
                                 else unduh_video(v["file_id"], out))
                continue
            gambar[kunci] = str(v["path"]) if offline and v.get("path") else str(unduh_gambar(v["file_id"], p))
        except Exception as e:  # noqa: BLE001
            log(f"gambar {n} gagal diunduh: {e}")
    kosong = [n for n in st.get("butuh", []) if n not in gambar and str(n) not in gambar]
    latar_kosong = [str(n) for n in kosong if "." not in str(n)]
    objek_kosong = [str(n) for n in kosong if "." in str(n)]
    if not offline:
        tg_say(f"🎬 Render full motion \"{d['judul']}\" dimulai (±10-15 menit)."
               + (f" Adegan {', '.join(latar_kosong)} memakai gambar koleksi." if latar_kosong else "")
               + (f" Objek {', '.join(objek_kosong)} belum ada gambarnya, jadi tidak tampil." if objek_kosong else ""))
    if bumper_bicara():
        tanpa_ajakan(d)
    sa = suara(d, cfg, work, offline, log)
    rencana = buat_rencana(d, sa, gambar)
    if not offline:
        lihat_gambar(rencana, log)
        pasang_selingan(d, rencana, work, log)
    if bumper_bicara() and not offline:
        rencana["bumper_suara"] = suara_bumper(cfg, work, bumper_eleven(cfg), log)
    plan = work / "rencana.json"
    save_json(plan, rencana)
    final = work / "video.mp4"
    render.video(str(plan), str(final), log=log)
    pasang_musik(final, d, cfg, work, log)
    total = duration(final)
    ffmpeg("-ss", "1.2", "-i", str(final), "-frames:v", "1", "-q:v", "3", str(work / "thumb.jpg"))
    log(f"video full motion jadi: {total:.1f} detik")

    if kirim_video(d, final, work, vid, cfg, total, bool(gambar), offline) is None:
        return final
    st["status"] = "selesai"
    st["video"] = vid
    save_json(STATE, st)
    return final


def tahap_uji(topik, gambar_dir=None, log=print):
    """Test run without Telegram or state: script from Gemini, real voice, library pictures (or files in gambar_dir
    named adegan<N>.jpg/png), video in out/fm-uji/."""
    from fullmotion import render

    from .generate import duration

    cfg = load_config()
    contoh = ROOT / "fullmotion" / "contoh-naskah.json"
    if contoh.exists() and not os.environ.get("UJI_NASKAH_BARU"):
        d = load_json(contoh, {})  # the same sample script every test, so renders can be compared side by side
        log(f"uji memakai naskah contoh: {d.get('judul')}")
    else:
        d = tulis_naskah(topik, "", cfg)
    work = OUT / "fm-uji"
    work.mkdir(parents=True, exist_ok=True)
    gambar = {}
    if gambar_dir:
        for f in sorted(Path(gambar_dir).glob("adegan*.*")):
            m = re.match(r"adegan(\d+)", f.stem)
            if m and f.suffix.lower() in VIDEO_EXT:  # a moving background to test
                gambar[int(m.group(1))] = siapkan_video_latar(f, work / f"latar{m.group(1)}.mp4")
            elif m:
                gambar[int(m.group(1))] = str(f.resolve())
    if bumper_bicara():
        tanpa_ajakan(d)
    sa = suara(d, cfg, work, log=log)
    rencana = buat_rencana(d, sa, gambar)
    lihat_gambar(rencana, log)
    pasang_selingan(d, rencana, work, log, catat=False)
    if bumper_bicara():
        rencana["bumper_suara"] = suara_bumper(cfg, work, bumper_eleven(cfg), log)
    save_json(work / "rencana.json", rencana)
    save_json(work / "naskah.json", d)
    render.video(str(work / "rencana.json"), str(work / "video.mp4"), log=log)
    pasang_musik(work / "video.mp4", d, cfg, work, log)
    log(f"uji selesai: {duration(work / 'video.mp4'):.1f} detik, butuh gambar adegan "
        f"{[n for n, a in enumerate(d['adegan'], 1) if butuh_gambar(a)]}")


def gabung(punyaku):
    """Commit helper: write my state over the repo copy, keeping pictures the worker stored meanwhile."""
    mine = load_json(Path(punyaku), {})
    remote = muat_state()
    if (mine.get("naskah") and remote.get("naskah")
            and mine["naskah"].get("judul") == remote["naskah"].get("judul")):
        mine["gambar"] = {**(mine.get("gambar") or {}), **(remote.get("gambar") or {})}
        # a run that waited for pictures must not undo a render or cancel saved meanwhile; a revision asked after
        # the render (minta_gambar, newer "dibuat") does wait for pictures again
        if (remote.get("status") in ("render", "batal", "selesai") and mine.get("status") == "menunggu_gambar"
                and str(mine.get("dibuat") or "") <= str(remote.get("dibuat") or "")):
            mine["status"] = remote["status"]
    save_json(STATE, mine)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tahap", choices=["tawar", "naskah", "render", "uji", "kirim_uji", "minta_gambar", "gabung"])
    ap.add_argument("--adegan", default=os.environ.get("ADEGAN") or "", help="minta_gambar: scene numbers, e.g. 1,5,7,8")
    ap.add_argument("--topik", default=os.environ.get("TOPIK") or None)
    ap.add_argument("--gambar", default=None, help="uji: folder with adegan<N>.jpg pictures")
    ap.add_argument("--file", default=None, help="gabung: my copy of full-motion.json")
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args()
    if a.tahap == "tawar":
        if not tawarkan(paksa=True, topik=a.topik):
            tg_say("⚠️ Ide full motion gagal dibuat. Coba /fullmotion lagi nanti.")
    elif a.tahap == "naskah":
        tahap_naskah(a.topik)
    elif a.tahap == "render":
        tahap_render(a.offline)
    elif a.tahap == "kirim_uji":
        tahap_kirim_uji()
    elif a.tahap == "minta_gambar":
        tahap_minta_gambar([int(x) for x in re.findall(r"\d+", a.adegan)])
    elif a.tahap == "uji":
        tahap_uji(a.topik or "kenapa tsunami bisa datang setelah gempa", a.gambar)
    else:
        gabung(a.file)


if __name__ == "__main__":
    main()
