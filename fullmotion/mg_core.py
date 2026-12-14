"""Core drawing helpers for the Tau Dikit motion-graphic test video.

Everything is drawn procedurally with skia-python + numpy (no stock footage):
background, line art, liquid metaballs, glass panels and kinetic type.
"""
import math
import numpy as np
import skia

W, H = 1080, 1920
FPS = 30

# ---------------------------------------------------------------- math utils

def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def prog(t, start, dur):
    if dur <= 0:
        return 1.0 if t >= start else 0.0
    return clamp((t - start) / dur)


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out_cubic(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in_cubic(x):
    x = clamp(x)
    return x ** 3


def ease_in_out_cubic(x):
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_out_expo(x):
    x = clamp(x)
    return 1.0 if x >= 1 else 1 - 2 ** (-10 * x)


def ease_out_back(x, s=1.70158):
    x = clamp(x)
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


def ease_in_out_sine(x):
    x = clamp(x)
    return -(math.cos(math.pi * x) - 1) / 2


def window(t, a, b, fin=0.35, fout=0.35):
    """1 inside [a,b] with fades at both ends."""
    return min(prog(t, a, fin), 1 - prog(t, b - fout, fout))


# ---------------------------------------------------------------- colours

def rgba(hexstr, a=1.0):
    h = hexstr.lstrip('#')
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return skia.ColorSetARGB(int(clamp(a) * 255), r, g, b)


TEXT_SHADOW = 0.0   # >0 draws a soft dark shadow under text (used on bright backgrounds)
SHADOW_COLOR = '#0b2a5c'
ICE_LIGHT = '#e6fdff'
ICE = '#7fe3f5'
ICE_MID = '#38bde0'
ICE_DEEP = '#1a6fc4'
NAVY = '#061226'
CORAL = '#ff7a66'
AMBER = '#ffc861'
WHITE = '#ffffff'

# ---------------------------------------------------------------- fonts

_tf_cache = {}


def typeface(weight=700, family='Inter Display'):
    key = (family, weight)
    if key not in _tf_cache:
        _tf_cache[key] = skia.Typeface(
            family, skia.FontStyle(weight, 5, skia.FontStyle.kUpright_Slant))
    return _tf_cache[key]


def font(size, weight=700, family='Inter Display'):
    f = skia.Font(typeface(weight, family), size)
    f.setSubpixel(True)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    return f


def text_width(s, size, weight=700, family='Inter Display', tracking=0.0):
    f = font(size, weight, family)
    return f.measureText(s) + tracking * size * max(len(s) - 1, 0)


def ice_text_shader(x0, y0, x1, y1):
    return skia.GradientShader.MakeLinear(
        [skia.Point(x0, y0), skia.Point(x1, y1)],
        [rgba(ICE_LIGHT), rgba(ICE), rgba(ICE_MID)], [0.0, 0.55, 1.0])


def draw_text(c, s, x, y, size, weight=700, color=WHITE, alpha=1.0, align='center',
              family='Inter Display', tracking=0.0, blur=0.0, shader=None,
              stroke=0.0):
    """Draw a single line. y is the baseline."""
    if alpha <= 0.002:
        return
    f = font(size, weight, family)
    w = text_width(s, size, weight, family, tracking)
    if align == 'center':
        x0 = x - w / 2
    elif align == 'right':
        x0 = x - w
    else:
        x0 = x
    p = skia.Paint(AntiAlias=True, Color=rgba(color, alpha))
    if shader is not None:
        p.setShader(shader)
        p.setAlphaf(clamp(alpha))
    if stroke > 0:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
    if blur > 0.3:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if TEXT_SHADOW > 0 and stroke == 0:
        sp = skia.Paint(AntiAlias=True, Color=rgba(SHADOW_COLOR, TEXT_SHADOW * alpha))
        sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(2.0, size * 0.06)))
        if tracking == 0:
            c.drawString(s, x0, y + size * 0.05, f, sp)
        else:
            cx = x0
            for ch in s:
                c.drawString(ch, cx, y + size * 0.05, f, sp)
                cx += f.measureText(ch) + tracking * size
    if tracking == 0:
        c.drawString(s, x0, y, f, p)
    else:
        cx = x0
        for ch in s:
            c.drawString(ch, cx, y, f, p)
            cx += f.measureText(ch) + tracking * size


def kinetic_chars(c, s, x, y, size, t, start, weight=900, stagger=0.045, dur=0.55,
                  color=WHITE, shader=None, align='center', tracking=0.0,
                  family='Inter Display', out_t=None, out_dur=0.35, rise=1.0):
    """Per-letter pop-in (scale + rise + blur), optional exit."""
    f = font(size, weight, family)
    w = text_width(s, size, weight, family, tracking)
    x0 = x - w / 2 if align == 'center' else x
    cx = x0
    n = len(s)
    for i, ch in enumerate(s):
        adv = f.measureText(ch) + tracking * size
        p = ease_out_back(prog(t, start + i * stagger, dur), 2.2)
        a = prog(t, start + i * stagger, dur * 0.6)
        if out_t is not None:
            po = ease_in_cubic(prog(t, out_t + (n - 1 - i) * stagger * 0.5, out_dur))
            a *= 1 - po
            dy_out = -90 * po
        else:
            dy_out = 0
        if a > 0.002 and ch != ' ':
            c.save()
            ccx = cx + adv / 2
            c.translate(ccx, y - size * 0.35 + (1 - p) * size * 0.55 * rise + dy_out)
            sc = 0.35 + 0.65 * p
            c.scale(sc, sc)
            c.rotate((1 - p) * -14)
            pa = skia.Paint(AntiAlias=True, Color=rgba(color, a))
            if shader is not None:
                # local vertical ice gradient over the glyph height
                pa.setShader(ice_text_shader(0, -size * 0.4, 0, size * 0.4))
                pa.setAlphaf(clamp(a))
            bl = (1 - a) * 10
            if bl > 0.3:
                pa.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, bl))
            if TEXT_SHADOW > 0:
                sp = skia.Paint(AntiAlias=True, Color=rgba(SHADOW_COLOR, TEXT_SHADOW * a))
                sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(2.0, size * 0.06)))
                c.drawString(ch, -f.measureText(ch) / 2, size * 0.40, f, sp)
            c.drawString(ch, -f.measureText(ch) / 2, size * 0.35, f, pa)
            c.restore()
        cx += adv


def kinetic_words(c, s, x, y, size, t, start, weight=700, stagger=0.08, dur=0.5,
                  color=WHITE, align='center', family='Inter Display',
                  out_t=None, out_dur=0.3, highlight=None, hl_color=ICE,
                  hl_shader=None):
    """Words slide up through a mask with motion blur."""
    f = font(size, weight, family)
    words = s.split(' ')
    space = f.measureText(' ')
    widths = [f.measureText(wd) for wd in words]
    total = sum(widths) + space * (len(words) - 1)
    x0 = x - total / 2 if align == 'center' else (x - total if align == 'right' else x)
    cx = x0
    for i, wd in enumerate(words):
        p = ease_out_expo(prog(t, start + i * stagger, dur))
        a = prog(t, start + i * stagger, dur * 0.5)
        dy = (1 - p) * size * 0.9
        if out_t is not None:
            po = ease_in_cubic(prog(t, out_t + i * stagger * 0.4, out_dur))
            a *= 1 - po
            dy -= po * size * 0.6
        if a > 0.002:
            col = color
            shader = None
            if highlight and wd.strip('.,?!…') in highlight:
                col = hl_color
                shader = hl_shader
            pa = skia.Paint(AntiAlias=True, Color=rgba(col, a))
            if shader is not None:
                pa.setShader(shader)
                pa.setAlphaf(clamp(a))
            bl = (1 - p) * 8
            if bl > 0.3:
                pa.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, bl))
            c.save()
            c.clipRect(skia.Rect.MakeLTRB(cx - 20, y - size * 1.05, cx + widths[i] + 20, y + size * 0.32))
            if TEXT_SHADOW > 0:
                sp = skia.Paint(AntiAlias=True, Color=rgba(SHADOW_COLOR, TEXT_SHADOW * a))
                sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(2.0, size * 0.06)))
                c.drawString(wd, cx, y + dy + size * 0.05, f, sp)
            c.drawString(wd, cx, y + dy, f, pa)
            c.restore()
        cx += widths[i] + space


# ---------------------------------------------------------------- line art

def stroke_paint(color=WHITE, alpha=1.0, width=3.0, glow=0.0, cap=True):
    p = skia.Paint(AntiAlias=True, Color=rgba(color, alpha))
    p.setStyle(skia.Paint.kStroke_Style)
    p.setStrokeWidth(width)
    if cap:
        p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    if glow > 0:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, glow))
    return p


def draw_line_art(c, path, t_frac, color=WHITE, alpha=1.0, width=3.0, glow=True,
                  dash=None, start_frac=0.0):
    """Draw a path progressively from start_frac to t_frac (0..1) with a soft glow."""
    if t_frac <= 0.001 or alpha <= 0.002:
        return
    eff = None
    if t_frac < 0.999 or start_frac > 0:
        eff = skia.TrimPathEffect.Make(start_frac, clamp(t_frac))
    if glow:
        g = stroke_paint(color, alpha * 0.55, width * 3.2, glow=width * 2.2)
        if eff:
            g.setPathEffect(eff)
        c.drawPath(path, g)
    p = stroke_paint(color, alpha, width)
    if dash:
        de = skia.DashPathEffect.Make(dash, 0)
        p.setPathEffect(skia.PathEffect.MakeCompose(de, eff) if eff else de)
    elif eff:
        p.setPathEffect(eff)
    c.drawPath(path, p)


def smooth_path(pts, closed=False):
    """Catmull-Rom through points -> cubic path."""
    path = skia.Path()
    n = len(pts)
    if n < 2:
        return path
    path.moveTo(*pts[0])
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if (closed or i > 0) else pts[i]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (closed or i + 2 < n) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        path.cubicTo(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    if closed:
        path.close()
    return path


def poly_path(pts, closed=False):
    path = skia.Path()
    path.moveTo(*pts[0])
    for p in pts[1:]:
        path.lineTo(*p)
    if closed:
        path.close()
    return path


# ---------------------------------------------------------------- background

_rng = np.random.default_rng(7)
SNOW = _rng.random((70, 4))  # x, y, size, speed


def draw_background(c, t, warm=0.0):
    # base gradient
    p = skia.Paint()
    top = '#050c1d'
    mid = '#0a2140' if warm < 0.5 else '#1d1a3a'
    p.setShader(skia.GradientShader.MakeLinear(
        [skia.Point(0, 0), skia.Point(0, H)],
        [rgba(top), rgba(mid), rgba('#0c3a5e')], [0, 0.55, 1]))
    c.drawRect(skia.Rect.MakeWH(W, H), p)

    # aurora blobs
    blobs = [
        (540 + 300 * math.sin(t * 0.21), 520 + 160 * math.cos(t * 0.17), 720, '#19d3c5', 0.20),
        (260 + 200 * math.cos(t * 0.13), 1300 + 200 * math.sin(t * 0.19), 760, '#3a64ff', 0.18),
        (880 + 120 * math.sin(t * 0.25 + 1), 1050 + 260 * math.sin(t * 0.11), 620, '#8a5cff', 0.13),
    ]
    if warm > 0:
        blobs.append((800, 520, 700, CORAL, 0.20 * warm))
    for (x, y, r, col, a) in blobs:
        q = skia.Paint(AntiAlias=True)
        q.setShader(skia.GradientShader.MakeRadial(
            skia.Point(x, y), r, [rgba(col, a), rgba(col, 0)]))
        c.drawCircle(x, y, r, q)

    # topographic contour line art
    cx, cy = 540 + 60 * math.sin(t * 0.1), 1560
    lp = stroke_paint(WHITE, 0.055, 1.6, cap=False)
    for k in range(14):
        r0 = 140 + k * 95
        pts = []
        for i in range(96):
            a = i / 96 * math.tau
            rr = r0 * (1 + 0.07 * math.sin(3 * a + k * 0.7 + t * 0.15)
                       + 0.04 * math.sin(5 * a - k * 0.4 - t * 0.1))
            pts.append((cx + rr * math.cos(a) * 1.15, cy + rr * math.sin(a) * 0.75))
        c.drawPath(poly_path(pts, True), lp)

    # thin grid dots
    gp = skia.Paint(AntiAlias=True, Color=rgba(WHITE, 0.05))
    for gx in range(60, W, 120):
        for gy in range(80, H, 120):
            c.drawCircle(gx, gy, 1.6, gp)

    # drifting snow particles (line-art style)
    sp = skia.Paint(AntiAlias=True)
    for (x, y, s, v) in SNOW:
        yy = (y * H + t * (20 + 50 * v)) % (H + 40) - 20
        xx = (x * W + 30 * math.sin(t * 0.6 + y * 10)) % W
        sp.setColor(rgba(WHITE, 0.10 + 0.25 * s))
        c.drawCircle(xx, yy, 1.2 + 2.2 * s, sp)


# ---------------------------------------------------------------- liquid

LIQ_SCALE = 2  # render the field at 1/2 resolution
_LW, _LH = W // LIQ_SCALE, H // LIQ_SCALE
_gy, _gx = np.mgrid[0:_LH, 0:_LW].astype(np.float32)
_gx = _gx * LIQ_SCALE + LIQ_SCALE / 2
_gy = _gy * LIQ_SCALE + LIQ_SCALE / 2


def _sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def _colorize(f, alpha_scale=1.0, warm=0.0, extra_spec=None):
    a = _sstep(0.88, 1.06, f)
    depth = np.clip(1.0 - 1.0 / np.maximum(f, 1e-3), 0, 1) * 0.35
    yv = _gy / H
    light = np.array([0.80, 0.98, 1.00], np.float32)
    mid = np.array([0.30, 0.80, 0.93], np.float32)
    deep = np.array([0.09, 0.40, 0.78], np.float32)
    if warm > 0:
        mid = mid * (1 - warm) + np.array([1.0, 0.55, 0.42], np.float32) * warm
        deep = deep * (1 - warm) + np.array([0.80, 0.25, 0.35], np.float32) * warm
    k = np.clip(yv * 0.6 + depth * 0.7, 0, 1)[..., None]
    col = np.where(k < 0.5, light + (mid - light) * (k * 2), mid + (deep - mid) * ((k - 0.5) * 2))
    rim = _sstep(0.88, 1.0, f) * (1 - _sstep(1.0, 1.25, f))
    col = col + rim[..., None] * 0.55
    if extra_spec is not None:
        col = col + extra_spec[..., None] * 0.8
    col = np.clip(col, 0, 1)
    out = np.empty((_LH, _LW, 4), np.uint8)
    out[..., :3] = (col * 255).astype(np.uint8)
    out[..., 3] = (np.clip(a * alpha_scale, 0, 1) * 255).astype(np.uint8)
    return out


def metaball_image(balls, alpha=1.0, warm=0.0, extra_field=None):
    """balls: list of (x, y, r) in full-res px. Returns skia.Image at half res."""
    f = np.zeros((_LH, _LW), np.float32)
    spec = np.zeros((_LH, _LW), np.float32)
    rmax = max([b[2] for b in balls] + [1])
    for (x, y, r) in balls:
        if r <= 0.5:
            continue
        d2 = (_gx - x) ** 2 + (_gy - y) ** 2
        f += 1.36 * (r * r) / (d2 + 0.36 * r * r + 1.0)
        if r >= 0.7 * rmax:  # soft gloss only on the main body
            hx, hy = x - r * 0.30, y - r * 0.42
            hd2 = ((_gx - hx) ** 2 + (_gy - hy) ** 2) / ((0.38 * r) ** 2 + 1)
            spec = np.maximum(spec, np.exp(-hd2) * 0.32)
    if extra_field is not None:
        f += extra_field
    spec *= _sstep(1.1, 1.6, f)
    arr = _colorize(f, alpha, warm, spec)
    return skia.Image.fromarray(arr, colorType=skia.kRGBA_8888_ColorType,
                                alphaType=skia.kUnpremul_AlphaType)


def draw_liquid(c, balls, alpha=1.0, warm=0.0, glow=0.35, extra_field=None):
    if alpha <= 0.002 or not balls and extra_field is None:
        return
    img = metaball_image(balls, alpha, warm, extra_field)
    dst = skia.Rect.MakeWH(W, H)
    samp = skia.SamplingOptions(skia.FilterMode.kLinear)
    if glow > 0:
        gp = skia.Paint()
        gp.setImageFilter(skia.ImageFilters.Blur(18, 18))
        gp.setAlphaf(glow)
        c.drawImageRect(img, dst, samp, gp)
    c.drawImageRect(img, dst, samp, skia.Paint(AntiAlias=True))


def wipe_image(t_local, phase, seed=0.0):
    """Liquid wipe. phase 0..1 rises to full cover at 0.5, then drains upward."""
    if phase < 0.5:
        e = ease_in_out_cubic(phase / 0.5)
        edge = lerp(H + 220, -260, e)
        below = True
    else:
        e = ease_in_out_cubic((phase - 0.5) / 0.5)
        edge = lerp(H + 260, -220, e)
        below = False
    wob = (48 * np.sin(_gx / 95 + t_local * 7 + seed)
           + 28 * np.sin(_gx / 41 - t_local * 5 + seed * 2)
           + 60 * np.sin(_gx / 230 + seed * 3))
    d = (_gy - (edge + wob))
    if not below:
        d = -d
    f = np.clip(1.0 + d / 30.0, 0, 6).astype(np.float32)
    # droplets near the edge
    arr = _colorize(f, 1.0)
    return skia.Image.fromarray(arr, colorType=skia.kRGBA_8888_ColorType,
                                alphaType=skia.kUnpremul_AlphaType)


def draw_wipe(c, t, phase, seed=0.0):
    img = wipe_image(t, phase, seed)
    dst = skia.Rect.MakeWH(W, H)
    samp = skia.SamplingOptions(skia.FilterMode.kLinear)
    gp = skia.Paint()
    gp.setImageFilter(skia.ImageFilters.Blur(22, 22))
    gp.setAlphaf(0.5)
    c.drawImageRect(img, dst, samp, gp)
    c.drawImageRect(img, dst, samp, skia.Paint(AntiAlias=True))


def wavy_fill(c, rect, level, t, colors=None, amp=14, warm=False, alpha=1.0):
    """Liquid with a moving wavy surface inside rect; level 0..1 of rect height."""
    if level <= 0.0005 or alpha <= 0.002:
        return
    l, tp, r, b = rect.left(), rect.top(), rect.right(), rect.bottom()
    surf = b - (b - tp) * level
    pts = [(l - 10, b + 10)]
    steps = 40
    for i in range(steps + 1):
        x = l + (r - l) * i / steps
        y = surf + amp * math.sin(x / 38 + t * 4.2) * 0.6 + amp * 0.5 * math.sin(x / 17 - t * 6.1) * 0.5
        pts.append((x, y))
    pts.append((r + 10, b + 10))
    path = poly_path(pts, True)
    if colors is None:
        colors = [CORAL, '#d9405a'] if warm else [ICE_LIGHT, ICE_MID, ICE_DEEP]
    p = skia.Paint(AntiAlias=True)
    pos = None if len(colors) != 3 else [0, 0.35, 1]
    p.setShader(skia.GradientShader.MakeLinear(
        [skia.Point(0, surf - amp), skia.Point(0, b)], [rgba(cc, alpha) for cc in colors], pos))
    c.drawPath(path, p)
    # surface highlight line
    hl = smooth_path(pts[1:-1])
    c.drawPath(hl, stroke_paint(WHITE, 0.65 * alpha, 3))


# ---------------------------------------------------------------- glass

def glass(c, surface, rect, radius=36, alpha=1.0, blur=26, tint=0.10, border=0.55,
          shadow=True, scale=1.0):
    """Frosted glass panel: blurred backdrop, tint, sheen, gradient border."""
    if alpha <= 0.002:
        return
    if scale != 1.0:
        cxr, cyr = rect.centerX(), rect.centerY()
        w2, h2 = rect.width() * scale / 2, rect.height() * scale / 2
        rect = skia.Rect.MakeLTRB(cxr - w2, cyr - h2, cxr + w2, cyr + h2)
    rr = skia.RRect.MakeRectXY(rect, radius, radius)
    if shadow:
        sp = skia.Paint(AntiAlias=True, Color=rgba('#000814', 0.45 * alpha))
        sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 30))
        c.save()
        c.translate(0, 24)
        c.drawRRect(rr, sp)
        c.restore()
    pad = int(blur * 3)
    l = int(max(0, rect.left() - pad)); tp = int(max(0, rect.top() - pad))
    r = int(min(W, rect.right() + pad)); b = int(min(H, rect.bottom() + pad))
    if r - l > 4 and b - tp > 4:
        snap = surface.makeImageSnapshot(skia.IRect.MakeLTRB(l, tp, r, b))
        c.save()
        c.clipRRect(rr, True)
        bp = skia.Paint()
        bp.setImageFilter(skia.ImageFilters.Blur(blur, blur, skia.TileMode.kClamp))
        bp.setAlphaf(alpha)
        c.drawImage(snap, l, tp, skia.SamplingOptions(skia.FilterMode.kLinear), bp)
        # tint + sheen
        tp_ = skia.Paint(AntiAlias=True)
        tp_.setShader(skia.GradientShader.MakeLinear(
            [skia.Point(rect.left(), rect.top()), skia.Point(rect.right(), rect.bottom())],
            [rgba(WHITE, (tint + 0.10) * alpha), rgba(WHITE, tint * 0.5 * alpha),
             rgba('#9fe9ff', (tint * 0.7) * alpha)], [0, 0.55, 1]))
        c.drawRect(rect, tp_)
        c.restore()
    bpaint = skia.Paint(AntiAlias=True)
    bpaint.setStyle(skia.Paint.kStroke_Style)
    bpaint.setStrokeWidth(2.2)
    bpaint.setShader(skia.GradientShader.MakeLinear(
        [skia.Point(rect.left(), rect.top()), skia.Point(rect.right(), rect.bottom())],
        [rgba(WHITE, border * alpha), rgba(WHITE, 0.08 * alpha), rgba(ICE, border * 0.6 * alpha)],
        [0, 0.5, 1]))
    c.drawRRect(rr, bpaint)


def fmt_id(x, decimals=0):
    """Indonesian number format: 4.884 / 19,3."""
    s = f"{x:,.{decimals}f}"
    return s.replace(',', '#').replace('.', ',').replace('#', '.')
