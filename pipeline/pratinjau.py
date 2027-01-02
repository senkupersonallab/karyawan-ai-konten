"""Scene picture preview (kolase): stage 1 finds the photos/stickers, sends a contact sheet with buttons to Telegram and
stops (no voice, no render). Stage 2 (button "Lanjut", generate.yml input lanjut=<run id>) reuses those pictures, drops the
scenes ojan marked 🗑, applies images ojan sent meanwhile ("adegan N"), then voices and renders."""
import json
import os
import shutil
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .common import env, teks_prompt, tg, tg_say

BAHAN = Path("out/bahan")  # uploaded as artifact "bahan" by generate.yml


def _font(size):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def lembar(script, items, dest, out):
    """Contact sheet: one tile per scene with its photo (left) and sticker (right) and the start of the narration."""
    tw, th, cols = 540, 470, 2
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (tw * cols, th * rows), (31, 42, 92))
    d = ImageDraw.Draw(sheet)
    big, small = _font(34), _font(20)
    for i, (sc, it) in enumerate(zip(script["adegan"], items)):
        x, y = (i % cols) * tw, (i // cols) * th
        d.rectangle([x + 6, y + 6, x + tw - 6, y + th - 6], outline=(255, 201, 60), width=2)
        d.text((x + 18, y + 14), str(i + 1), font=big, fill=(255, 201, 60))
        baris = textwrap.wrap(sc.get("narasi", ""), 38)
        for k, t in enumerate(baris[:2]):
            d.text((x + 70, y + 16 + k * 26), t + ("…" if k == 1 and len(baris) > 2 else ""), font=small, fill="white")
        slots = [("foto", (x + 14, y + 80, 330, 370)), ("objek", (x + 350, y + 80, 176, 370))]
        if it.get("kartu") and not it.get("foto"):
            d.text((x + 24, y + 200), f"Kartu nama:\n{it['kartu']['nama']}", font=small, fill="white")
        for key, (px, py, bw, bh) in slots:
            if not it.get(key):
                continue
            im = Image.open(dest / Path(it[key]["src"]).name).convert("RGBA")
            im.thumbnail((bw, bh))
            bg = Image.new("RGBA", im.size, (200, 200, 200, 255) if key == "objek" else (0, 0, 0, 255))
            bg.alpha_composite(im)
            sheet.paste(bg.convert("RGB"), (px + (bw - im.width) // 2, py + (bh - im.height) // 2))
            if it[key].get("klip"):
                d.text((px + 8, py + 8), "▶ klip video", font=small, fill=(255, 201, 60))
        if not it.get("foto") and not it.get("objek") and not it.get("kartu"):
            d.text((x + 24, y + 200), "(kosong)", font=big, fill=(255, 107, 107))
    sheet.save(out, quality=85)
    return out


GAYA_GEMINI = ("Style: realistic documentary illustration with natural colours, like a vivid historical photograph or a "
               "clear explainer picture; one clear subject. Portrait 4:5, documentary photo style, natural light. No text, no letters, "
               "no numbers, no logos, no watermark.")


def kirim_prompt_gemini(script, nomor, log=print):
    """One Telegram message per scene that should get a picture made by ojan in Gemini (ojan 18 Des: 5 per video).
    He replies to the message with the picture; the worker saves it as "adegan N" for this regular video."""
    for k, n in enumerate(nomor, 1):
        sc = script["adegan"][n - 1]
        alasan = {"kosong": "⚠️ Foto asli tidak ditemukan untuk adegan ini.\n",
                  "ditolak": "⚠️ Foto asli pertama ditolak cek Gemini; ada foto pengganti, kirim gambar ini kalau penggantinya kurang pas.\n"
                  }.get(sc.get("_pengganti"), "")
        kepala = (f"📸 Gambar {k}/{len(nomor)} VIDEO BIASA ADEGAN {n}: {sc.get('narasi', '')[:160]}\n{alasan}\n"
                  f"Ketuk prompt di bawah untuk menyalin, tempel di Gemini, lalu BALAS (reply) pesan ini dengan gambarnya. "
                  f"Bisa juga kirim gambar dengan caption \"biasa {n}\". Setelah semua masuk, tekan ✅ Lanjut render.")
        tg("sendMessage", chat_id=env("TELEGRAM_CHAT_ID"), **teks_prompt(kepala, f"{sc['prompt_gambar'].strip()}\n{GAYA_GEMINI}"))
    if nomor:
        log(f"prompt Gemini terkirim untuk adegan {', '.join(map(str, nomor))}")


def objek_menunggu(items):
    """[(scene number, k, word, prompt)] of narration objects waiting for ojan's Gemini picture."""
    return [(o["gemini"].get("n", i + 1), o["gemini"]["k"], o["kata"], o["gemini"]["prompt"]) for i, it in enumerate(items)
            for o in it.get("objekKata") or [] if isinstance(o, dict) and o.get("gemini") and o["gemini"].get("kirim", True)]


def kirim_prompt_objek(items, log=print):
    """One message per narration object that needs a picture from ojan's Gemini (ojan 1 Jan: people like "nelayan").
    He replies with the picture; the worker saves it as "objek n.k" in data/foto-adegan.json."""
    daftar = objek_menunggu(items)
    for n, k, kata, prompt in daftar:
        kepala = (f"🔎 OBJEK {k} ADEGAN {n} ({kata}): muncul di baris bawah foto saat kata \"{kata}\" diucapkan.\n\n"
                  f"Salin prompt di bawah ke Gemini, lalu BALAS (reply) pesan ini dengan gambarnya (latar putih). "
                  f"Gambarnya juga disimpan sebagai stiker \"{kata}\", jadi video berikutnya memakainya lagi tanpa prompt. "
                  f"Tidak dikirim = pakai emoji.")
        tg("sendMessage", chat_id=env("TELEGRAM_CHAT_ID"), **teks_prompt(kepala, prompt))
    if daftar:
        log(f"prompt objek Gemini terkirim: {len(daftar)}")


def tahap_satu(script, items, kredit, dest, log=print, gemini=()):
    """Save the pictures for stage 2 and send the preview with buttons (and the Gemini prompts, if any)."""
    BAHAN.mkdir(parents=True, exist_ok=True)
    if dest.resolve() != BAHAN.resolve():
        for f in dest.iterdir():
            if f.is_file():
                shutil.copy(f, BAHAN / f.name)
    bersih = {k: v for k, v in script.items() if not k.startswith("_")}
    (BAHAN / "naskah.json").write_text(json.dumps(bersih, ensure_ascii=False))
    (BAHAN / "aset.json").write_text(json.dumps({"items": items, "kredit": kredit, "cek": script.get("_cek_foto") or []},
                                                ensure_ascii=False))
    sheet = lembar(script, items, dest, BAHAN / "_lembar.jpg")
    # ojan 24 Des: also the layout of every scene (where photo, cut-out, tape, label, map and subtitles land), so a
    # label covering the picture shows up before the render. Sent first; if it fails the check goes on without it.
    from .common import load_config
    from .tata_letak import buat as buat_tata_letak

    tl = buat_tata_letak(script, items, dest, load_config(), BAHAN / "_tata_letak.jpg", gemini=gemini, log=log)
    if tl:
        try:
            with open(tl, "rb") as f:
                tg("sendPhoto", chat_id=env("TELEGRAM_CHAT_ID"),
                   caption=(f"📐 Tata letak tiap adegan \"{script['judul']}\" (tanpa latar). Nomor = adegan."
                            + (" Kotak abu-abu = menunggu gambar Gemini." if gemini else "")
                            + " Ada yang saling menutupi? Ganti gambarnya atau tekan 🗑 di pesan berikut."),
                   files={"photo": ("tata-letak.jpg", f, "image/jpeg")})
        except Exception as e:  # noqa: BLE001
            log(f"pratinjau tata letak tidak terkirim: {e}")
    run = env("GITHUB_RUN_ID")
    n = len(items)
    kb = [[{"text": f"✓ {k}", "callback_data": f"bb:{k}"} for k in range(r, min(r + 4, n + 1))] for r in range(1, n + 1, 4)]
    kb.append([{"text": "✅ Lanjut render", "callback_data": f"ln:{run}"}, {"text": "❌ Batal", "callback_data": f"bt:{run}"}])
    teks = (f"🖼️ Cek gambar \"{script['judul']}\" sebelum dirender.\n"
            "• Gambar salah? Tekan nomor adegannya sampai jadi 🗑 (gambarnya dibuang).\n"
            "• Mau ganti? Kirim gambar Gemini dengan caption \"adegan N\".\n"
            + (f"• Stiker milikmu dipakai: {', '.join(f'adegan {n} ({nm})' for n, nm in sorted(script['_stiker_milik'].items()))}.\n"
               if script.get("_stiker_milik") else "")
            + (f"• Adegan {', '.join(map(str, gemini))} menunggu gambar Gemini: prompt-nya dikirim sesudah pesan ini.\n"
               if gemini else "")
            + (f"• {len(objek_menunggu(items))} objek menunggu gambar Gemini (kotak abu-abu di tata letak): "
               f"{', '.join(kata for _, _, kata, _ in objek_menunggu(items))}. Prompt-nya dikirim sesudah pesan ini.\n"
               if objek_menunggu(items) else "")
            + (("⚠️ Cek gambar otomatis (Gemini):\n" + "\n".join(f"  - {x[:110]}" for x in script["_cek_foto"][:6])
                + "\n  Kalau fotonya kurang pas, kirim gambar Gemini dengan caption \"adegan N\".\n")
               if script.get("_cek_foto") else "")
            + "Setelah itu tekan ✅ Lanjut render.")
    lebih = ""
    if len(teks) > 1024:  # Telegram photo captions stop at 1024 characters (2 Jan: the ⚠️ list made it too long)
        lebih, teks = teks, teks[:980].rsplit("\n", 1)[0] + "\n(lanjutan di pesan berikut)"
    with open(sheet, "rb") as f:
        tg("sendPhoto", chat_id=env("TELEGRAM_CHAT_ID"), caption=teks, reply_markup={"inline_keyboard": kb},
           files={"photo": ("pratinjau.jpg", f, "image/jpeg")})
    if lebih:
        try:
            tg_say(lebih)
        except Exception as e:  # noqa: BLE001
            log(f"pesan cek gambar lengkap tidak terkirim: {e}")
    log("pratinjau gambar terkirim ke Telegram")
    kirim_prompt_gemini(script, list(gemini), log)
    kirim_prompt_objek(items, log)


def pakai_stiker_milik(script, items, dest, buang=(), log=print):
    """ojan's saved stickers ("stiker jam pasir") also on a render from preview pictures picked before the sticker was
    saved (22 Des papyrus video: the Pixabay hourglass stayed). A sticker already chosen from the saved ones stays,
    so the render shows what the preview showed; scenes dropped with 🗑 get nothing."""
    from . import kolase, stiker_milik

    try:
        simpanan = stiker_milik.muat()
        objek = {i: (sc.get("objek") or "").strip() for i, sc in enumerate(script["adegan"])
                 if i < len(items) and (sc.get("objek") or "").strip() and (i + 1) not in buang
                 and not str((items[i].get("objek") or {}).get("src", "")).startswith(("work/milik-", "work/kiriman"))}
        pas = stiker_milik.pasangkan(objek, simpanan, log) if simpanan and objek else {}
    except Exception as e:  # noqa: BLE001
        log(f"  stiker milikmu tidak terbaca: {e}")
        return
    for i, k in pas.items():
        got = stiker_milik.ambil(k, simpanan[k], dest, kolase.cutout_sticker, log)
        if got:
            items[i]["objek"] = {"src": f"work/{got[0].name}", "w": got[1], "h": got[2]}
            log(f"  adegan {i + 1}: stiker milikmu '{simpanan[k]['nama']}' dipakai")


def _stiker_jelek(item, log=print):
    """ojan dropped or replaced an automatic (Pixabay/stock) sticker: remember it as bad for later videos."""
    from . import stiker_riwayat

    kunci = (item.get("objek") or {}).get("kunci") or []
    if kunci:
        stiker_riwayat.catat(kunci, "ditolak")
        log(f"  stiker otomatis {', '.join(kunci)} tidak dipakai lagi")


def tahap_dua(dest, buang, log=print, buang_stiker=()):
    """Load stage-1 pictures into dest. Returns (script, items, kredit).
    buang: scenes whose pictures are all dropped (🗑 buttons); buang_stiker: scenes that only lose the cut-out sticker
    (the photo stays; a saved sticker of ojan's for that object takes its place, if there is one)."""
    from . import foto_kiriman, kolase

    dest.mkdir(parents=True, exist_ok=True)
    for f in BAHAN.iterdir():
        # the Noto animated emoji of "objek kata" are .json (Lottie) files too: only the two data files stay behind
        # (1 Jan: stage 2 lost 1f922.json and Remotion crashed on the 404)
        if f.is_file() and not f.name.startswith("_") and f.name not in ("naskah.json", "aset.json"):
            shutil.copy(f, dest / f.name)
    script = json.loads((BAHAN / "naskah.json").read_text())
    a = json.loads((BAHAN / "aset.json").read_text())
    items, kredit = a["items"], a["kredit"]
    cek_foto = a.get("cek") or []
    for n in buang:
        if 1 <= n <= len(items):
            it = items[n - 1]
            it["foto"] = None
            it["objek"] = None
            log(f"  adegan {n}: gambar dibuang (dari tombol 🗑)")
    for n in buang_stiker:
        if 1 <= n <= len(items) and n not in buang:
            _stiker_jelek(items[n - 1], log)
            items[n - 1]["objek"] = None
            log(f"  adegan {n}: stiker dibuang, foto tetap")
    pakai_stiker_milik(script, items, dest, set(buang), log)
    ids = foto_kiriman.muat()
    milik = foto_kiriman.unduh(ids, dest) if ids else {}
    for i, own in milik.items():
        if i >= len(items):
            continue
        sc = script["adegan"][i]
        if isinstance(sc.get("tokoh"), dict) and (sc["tokoh"].get("nama") or "").strip():
            script.setdefault("_milik_ditolak", []).append(i + 1)
            continue
        k = foto_kiriman.klip(own)
        if k:  # a clip ojan sent: moving picture in the photo frame
            items[i]["foto"] = {"src": f"work/{own.name}", "w": kolase._size(own)[0], "h": kolase._size(own)[1],
                                "klip": f"work/{k.name}"}
            items[i]["ilustrasi"] = False
            log(f"  adegan {i + 1}: video kiriman dipakai")
            continue
        wh = kolase.cutout_sticker(own, dest / f"kiriman{i}.png", log) if foto_kiriman.latar_putih(own) else None
        if wh:
            _stiker_jelek(items[i], log)  # ojan replaced the automatic sticker: don't pick that picture again
            items[i]["objek"] = {"src": f"work/kiriman{i}.png", "w": wh[0], "h": wh[1]}
        else:
            items[i]["foto"] = {"src": f"work/{own.name}", "w": kolase._size(own)[0], "h": kolase._size(own)[1]}
            items[i]["ilustrasi"] = False
        log(f"  adegan {i + 1}: gambar kiriman dipakai")
    if milik:
        script["_milik"] = milik
    if cek_foto:
        script["_cek_foto"] = cek_foto
    try:
        from .objek_kata import pasang_gemini

        pasang_gemini(items, dest, log)
    except Exception as e:  # noqa: BLE001
        log(f"  gambar objek Gemini dilewati: {e}")
        for it in items:
            it["objekKata"] = [o for o in it.get("objekKata") or [] if not o.get("gemini")]
    return script, items, kredit
