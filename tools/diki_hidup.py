"""Build motion/public/diki-hidup/*.webp from ojan's Gemini drawings of Diki (project files branding/diki-gemini/<n>.jpeg).
All drawings are edits of one base (21.jpeg) so they line up: the open mouth (20) and closed eyes (19) are pasted onto
every pose. Usage: python tools/diki_hidup.py <out_dir>; then convert to 720px webp (see motion/src/DikiHidup.tsx)."""
import sys, numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
SRC = "/mnt/project-files/karyawan-ai-konten/branding/diki-gemini/{}.jpeg"
OUT = sys.argv[1]
def load(i): return np.asarray(Image.open(SRC.format(i)).convert("RGB")).astype(np.int16)
base, mopen, eclosed = load(21), load(20), load(19)
def diff(a, b): return np.abs(a - b).max(axis=2)
def region_mask(src, box, thr=28, grow=9):
    x0, y0, x1, y1 = box
    m = np.zeros(base.shape[:2], bool)
    d = diff(src, base) > thr
    m[y0:y1, x0:x1] = d[y0:y1, x0:x1]
    m = ndi.binary_closing(m, iterations=6)
    m = ndi.binary_fill_holes(m)
    m = ndi.binary_dilation(m, iterations=grow)
    return m
MOUTH = (680, 1080, 1060, 1340)
EYES = (540, 860, 1190, 1160)
m_mouth = region_mask(mopen, MOUTH)
m_eyes = region_mask(eclosed, EYES)
def patch(pose, src, m, occlude=True):
    occl = (ndi.binary_dilation(diff(pose, base) > 45, iterations=6) & m) if occlude else np.zeros_like(m)
    mm = (m & ~occl).astype(np.float32)
    mm = cv2.GaussianBlur(mm, (0, 0), 3)[..., None]
    return (pose * (1 - mm) + src * mm).astype(np.int16), occl.sum() / max(1, m.sum())
def cutout(img):
    rgb = img.astype(np.uint8)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    bgish = (hsv[..., 2] > 170) & (hsv[..., 1] < 60)
    lab, _ = ndi.label(bgish)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(border))
    # floor shadow below the boots: light, low-saturation blob under y>1850
    alpha = (~bg).astype(np.float32)
    alpha = ndi.binary_opening(alpha > 0.5, iterations=2).astype(np.float32)
    alpha = cv2.GaussianBlur(alpha, (0, 0), 1.2)
    return np.dstack([rgb, (alpha * 255).astype(np.uint8)])
POSES = {"diam": 21, "menyapa": 18, "menjelaskan": 26, "ide": 33, "berpikir": 25, "terkejut": 24, "jempol": 23, "mencari": 22}
outs = {}
for name, i in POSES.items():
    p = load(i)
    if name == "menyapa":
        op = load(17)
    elif name == "berpikir":
        op = p  # hand on the chin: mouth stays
    else:
        op, oc = patch(p, mopen, m_mouth, occlude=name not in ("terkejut", "mencari")); print(name, "mouth occluded %.2f" % oc)
    if name in ("berpikir", "terkejut", "mencari"):
        bl = p  # face drawn differently: no blink frame
    else:
        bl, oc = patch(p, eclosed, m_eyes); print(name, "eyes occluded %.2f" % oc)
    outs[name] = {"tutup": p, "buka": op, "kedip": bl}
# common crop box over all images
boxes = []
for v in outs.values():
    for im in v.values():
        a = cutout(im)[..., 3] > 20
        ys, xs = np.nonzero(a); boxes.append((xs.min(), ys.min(), xs.max(), ys.max()))
x0 = min(b[0] for b in boxes) - 10; y0 = min(b[1] for b in boxes) - 10; x1 = max(b[2] for b in boxes) + 10; y1 = max(b[3] for b in boxes) + 10
print("crop", x0, y0, x1, y1)
import os; os.makedirs(OUT, exist_ok=True)
for name, v in outs.items():
    for k, im in v.items():
        a = cutout(im)[y0:y1, x0:x1]
        I = Image.fromarray(a, "RGBA")
        I = I.resize((I.width * 900 // I.height, 900), Image.LANCZOS)
        I.save(f"{OUT}/{name}-{k}.png", optimize=True)
