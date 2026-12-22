"""Build motion/public/diki-hidup/*.webp from ojan's Gemini drawings of Diki (project files branding/diki-gemini/<n>.jpeg).
All drawings are edits of one base (21.jpeg: standing, arms down, mouth closed) so they line up pixel-exact. Mouth
shapes (20 open, 36 half, 37 "O") and closed eyes (19) are pasted onto every pose where the face is unchanged.
Usage: python -I tools/diki_hidup.py <out_dir>   (writes <base>-<tutup|setengah|buka|o|kedip>.webp, 720 px high)"""
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

SRC = os.environ.get("DIKI_SRC", "/mnt/project-files/karyawan-ai-konten/branding/diki-gemini") + "/{}.jpeg"
OUT = sys.argv[1]


def load(i):
    return np.asarray(Image.open(SRC.format(i)).convert("RGB")).astype(np.int16)


base = load(21)


def diff(a, b):
    return np.abs(a - b).max(axis=2)


def region_mask(src, box, thr=28, grow=9):
    x0, y0, x1, y1 = box
    m = np.zeros(base.shape[:2], bool)
    d = diff(src, base) > thr
    m[y0:y1, x0:x1] = d[y0:y1, x0:x1]
    m = ndi.binary_closing(m, iterations=6)
    m = ndi.binary_fill_holes(m)
    return ndi.binary_dilation(m, iterations=grow)


MOUTH = (680, 1080, 1060, 1340)
EYES = (540, 860, 1190, 1160)
MULUT = {"buka": 20, "setengah": 36, "o": 37}
mouth = {k: (load(i), region_mask(load(i), MOUTH)) for k, i in MULUT.items()}
# every mouth patch covers the union, so the closed mouth underneath never peeks out
union = np.zeros(base.shape[:2], bool)
for _, m in mouth.values():
    union |= m
eyes_src = load(19)
eyes_m = region_mask(eyes_src, EYES)


def patch(pose, src, m, occlude=True):
    occl = (ndi.binary_dilation(diff(pose, base) > 45, iterations=6) & m) if occlude else np.zeros_like(m)
    mm = cv2.GaussianBlur((m & ~occl).astype(np.float32), (0, 0), 3)[..., None]
    return (pose * (1 - mm) + src * mm).astype(np.int16)


def cutout(img):
    rgb = img.astype(np.uint8)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    bgish = (hsv[..., 2] > 170) & (hsv[..., 1] < 60)
    lab, _ = ndi.label(bgish)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    alpha = ndi.binary_opening(~np.isin(lab, list(border)), iterations=2).astype(np.float32)
    alpha = cv2.GaussianBlur(alpha, (0, 0), 1.2)
    return np.dstack([rgb, (alpha * 255).astype(np.uint8)])


# name: (image, mouth mode, blink source)  mouth mode: "patch" | "full" (paste without occlusion) | None
POSES = {
    "diam": (21, "patch", "patch"), "menyapa": (18, "patch", "patch"), "sapa_tinggi": (38, "patch", "patch"),
    "angkat_kiri": (40, "patch", "patch"), "angkat_kanan": (41, "patch", "patch"),
    "menjelaskan": (26, "patch", "patch"), "ide": (33, "patch", "patch"), "jempol": (23, "patch", "patch"),
    "berpikir": (25, None, None), "terkejut": (24, "full", None), "kaget": (42, None, None),
    "mencari": (22, "full", 43),
}
os.makedirs(OUT, exist_ok=True)
CROP = (141, 352, 1559, 1940)
for name, (i, mm, blink) in POSES.items():
    p = load(i)
    out = {"tutup": p}
    if mm:
        for k, (src, _) in mouth.items():
            # paste the whole union area so every mouth shape fully replaces the drawn one
            out[k] = patch(p, src, union, occlude=(mm == "patch"))
    if blink == "patch":
        out["kedip"] = patch(p, eyes_src, eyes_m)
    elif isinstance(blink, int):
        out["kedip"] = load(blink)
    x0, y0, x1, y1 = CROP
    for k, im in out.items():
        I = Image.fromarray(cutout(im)[y0:y1, x0:x1], "RGBA")
        I = I.resize((I.width * 720 // I.height, 720), Image.LANCZOS)
        I.save(f"{OUT}/{name}-{k}.webp", quality=92, method=6)
    print(name, sorted(out))
