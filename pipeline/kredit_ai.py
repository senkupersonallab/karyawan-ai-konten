"""The "made with AI Gemini" credit on the closing bumper.

ojan, 20 Des: "tambahkan di bumper ending yang mengatakan video dibuat oleh ai gemini ditambah tulisan gemini plus,
krn saya pakai gemini berbayar". Plain text only (no Google logo art): a dark card, bottom centre and clear of Diki,
with one line and a "Gemini Plus" pill. Drawn with Pillow so both the normal videos (ffmpeg overlay, pipeline.bumper)
and full motion (skia, fullmotion.adegan.penutup_bicara) use the very same picture.

Config "kredit_gemini": {"aktif": true, "teks": "...", "label": "Gemini Plus"} changes or turns it off.
"""
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from .common import ROOT

W, H = 1080, 1920
KIRI = 52
BAWAH = 1240  # old spot above the clip's Follow button (22 Des morning); no longer used for the card or the sources
# ojan 22 Des (second ask): the Gemini card goes back to the bottom, centred, "seperti awal", and must not spread past
# its outline: a narrow card with a thin border, both lines centred inside it with equal margins, clear of Diki.
# In full motion the sources box sits right above it, same width (ojan: sumber juga di atasnya gemini).
BAWAH_KARTU = 1812
TEKS = "Video ini dibuat dengan AI Gemini"
LABEL = "Gemini Plus"
FONT = ROOT / "assets" / "fonts" / "inter"
NAVY = (6, 18, 38)
GRADASI = [(66, 133, 244), (155, 114, 203), (217, 101, 112)]  # blue, purple, rose


def pengaturan(cfg=None):
    k = dict((cfg or {}).get("kredit_gemini") or {})
    return bool(k.get("aktif", True)), str(k.get("teks") or TEKS), str(k.get("label") or LABEL)


def _font(nama, size):
    return ImageFont.truetype(str(FONT / nama), size)


def _gradasi(w, h):
    """Horizontal blue -> purple -> rose strip."""
    im = Image.new("RGB", (w, h))
    px = im.load()
    for x in range(w):
        u = x / max(1, w - 1) * (len(GRADASI) - 1)
        i = min(int(u), len(GRADASI) - 2)
        f = u - i
        a, b = GRADASI[i], GRADASI[i + 1]
        warna = tuple(int(a[j] + (b[j] - a[j]) * f) for j in range(3))
        for y in range(h):
            px[x, y] = warna
    return im


@lru_cache(maxsize=4)
def kartu(teks=TEKS, label=LABEL):
    """Just the card (RGBA, its own size)."""
    s = 2  # draw at 2x, then shrink, for smooth edges
    f1 = _font("Inter-SemiBold.otf", 28 * s)  # 22 Des: narrower, so it stays left of Diki higher up
    f2 = _font("Inter-ExtraBold.otf", 30 * s)
    pad, gap = 24 * s, 14 * s
    l1 = f1.getbbox(teks)
    l2 = f2.getbbox(label)
    pill_w, pill_h = (l2[2] - l2[0]) + 2 * 28 * s, 56 * s
    w = max(l1[2] - l1[0], pill_w) + 2 * pad
    h = pad + (l1[3] - l1[1]) + gap + pill_h + pad
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=30 * s, fill=NAVY + (200,),
                        outline=(255, 255, 255, 110), width=2 * s)
    d.text(((w - (l1[2] - l1[0])) // 2 - l1[0], pad - l1[1]), teks, font=f1, fill=(255, 255, 255, 255))
    # the pill: gradient fill, white bold text
    py = pad + (l1[3] - l1[1]) + gap
    mask = Image.new("L", (pill_w, pill_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, pill_w - 1, pill_h - 1), radius=pill_h // 2, fill=255)
    px = (w - pill_w) // 2
    im.paste(_gradasi(pill_w, pill_h), (px, py), mask)
    tx = px + (pill_w - (l2[2] - l2[0])) // 2 - l2[0]
    ty = py + (pill_h - (l2[3] - l2[1])) // 2 - l2[1]
    d.text((tx, ty), label, font=f2, fill=(255, 255, 255, 255))
    return im.resize((w // s, h // s), Image.LANCZOS)


def posisi(k, bawah=BAWAH_KARTU):
    """Top-left corner of the card: centred across the frame, its bottom edge at `bawah`."""
    return (W - k.width) // 2, int(bawah) - k.height


def lapisan(teks=TEKS, label=LABEL, bawah=BAWAH_KARTU):
    """A full 1080x1920 transparent frame with the card at the bottom centre, its bottom edge at `bawah`."""
    k = kartu(teks, label)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    im.alpha_composite(k, posisi(k, bawah))
    return im
