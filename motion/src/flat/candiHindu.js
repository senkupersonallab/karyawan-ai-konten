// Prambanan-style Hindu temple seen from the side (ojan 27 Des: the drawn temple looked like Borobudur in the Prambanan
// video): a tall central Siwa tower with a stepped pointed roof full of small ratna, two lower towers beside it and a row
// of small perwara shrines. Pure geometry: a list of shapes {t: "rect" | "path", d | x y w h, c: colour key, d0: delay}
// that Borobudur.jsx (Candi) draws with React and tools/ can draw as plain SVG. Colour keys: a lit, b shade, c light, g dark.

// a small pointed ratna knob standing on (x, y), s = half width
const ratna = (x, y, s) =>
  `M${x - s} ${y}C${x - s} ${y - s * 1.1} ${x - s * 0.35} ${y - s * 1.5} ${x} ${y - s * 2.6}C${x + s * 0.35} ${y - s * 1.5} ${x + s} ${y - s * 1.1} ${x + s} ${y}Z`;

// one tower: base platform with stairs, balustrade, body with door, five roof tiers, the crowning ratna
export const menara = (cx, base, tw, h, d0 = 0, utama = true) => {
  const o = [];
  const rect = (x, y, w, hh, c, d) => o.push({ t: "rect", x, y, w, h: hh, c, d0: d0 + d });
  const path = (d, c, dd) => o.push({ t: "path", d, c, d0: d0 + dd });
  let y = base;
  // platform: lit left half, shaded right half, a ledge on top, stairs in the middle
  const kw = tw * 1.7, kh = h * 0.1;
  rect(cx - kw / 2, y - kh, kw, kh, "a", 0); rect(cx, y - kh, kw / 2, kh, "b", 0);
  rect(cx - kw / 2 - tw * 0.03, y - kh, kw + tw * 0.06, kh * 0.18, "c", 0);
  if (utama) {
    const sw = tw * 0.24;
    path(`M${cx - sw * 0.8} ${y}L${cx - sw / 2} ${y - kh}H${cx + sw / 2}L${cx + sw * 0.8} ${y}Z`, "g", 0);
    for (let k = 1; k < 5; k++) rect(cx - sw * (0.8 - k * 0.06), y - kh * k / 5, sw * (1.6 - k * 0.12), kh * 0.04, "c", 0);
  }
  y -= kh;
  // balustrade with small ratna along it
  const lw = tw * 1.5, lh = h * 0.035;
  rect(cx - lw / 2, y - lh, lw, lh, "a", 4); rect(cx, y - lh, lw / 2, lh, "b", 4);
  const nL = utama ? 9 : 5;
  for (let k = 0; k < nL; k++) { const x = cx - lw / 2 + (k + 0.5) * (lw / nL); if (!utama || Math.abs(x - cx) > tw * 0.14) path(ratna(x, y - lh, tw * 0.028), x < cx ? "a" : "b", 4); }
  y -= lh;
  // body: pilasters, a door with a dark opening, a band on top
  const bh = h * 0.3;
  rect(cx - tw / 2, y - bh, tw, bh, "a", 8); rect(cx, y - bh, tw / 2, bh, "b", 8);
  for (const px of [-0.5, -0.3, 0.3, 0.5]) rect(cx + px * tw - (px < 0 ? 0 : tw * 0.04), y - bh, tw * 0.04, bh, px < 0 ? "c" : "g", 8);
  const dw = tw * 0.2, dh = bh * 0.62;
  path(`M${cx - dw / 2} ${y}V${y - dh * 0.75}Q${cx} ${y - dh * 1.08} ${cx + dw / 2} ${y - dh * 0.75}V${y}Z`, "g", 8);
  rect(cx - dw * 0.75, y - dh - bh * 0.12, dw * 1.5, bh * 0.1, "c", 8);  // kala head over the door
  rect(cx - tw * 0.56, y - bh, tw * 1.12, bh * 0.06, "c", 8);
  y -= bh;
  // five roof tiers, each narrower, ratna on its corners and along it
  for (let i = 0; i < 5; i++) {
    const rw = tw * (0.98 - i * 0.16), rh = h * 0.08 * (1 - i * 0.06), s = tw * 0.05 * (1 - i * 0.1);
    rect(cx - rw / 2, y - rh, rw, rh, "a", 12 + i * 5); rect(cx, y - rh, rw / 2, rh, "b", 12 + i * 5);
    rect(cx - rw / 2 - tw * 0.02, y - rh * 0.16, rw + tw * 0.04, rh * 0.16, "c", 12 + i * 5);
    const n = Math.max(2, 5 - i);
    for (let k = 0; k < n; k++) { const x = cx - rw / 2 + s + k * ((rw - 2 * s) / (n - 1)); path(ratna(x, y - rh, s), x < cx ? "a" : "b", 12 + i * 5); }
    y -= rh;
  }
  // the crown: a big ratna with a thin spike
  const s = tw * 0.1;
  path(ratna(cx, y, s), "a", 40);
  path(`M${cx} ${y - s * 2.6}C${cx + s * 0.35} ${y - s * 1.5} ${cx + s} ${y - s * 1.1} ${cx + s} ${y}H${cx}Z`, "b", 40);
  rect(cx - tw * 0.012, y - s * 3.4, tw * 0.024, s * 0.9, "c", 40);
  return o;
};

// the whole group as Prambanan looks from afar: perwara row, the two lower towers, then the Siwa tower in front
export const candiHindu = (cx, base, w) => [
  ...[-0.47, -0.4, 0.4, 0.47].flatMap((k, i) => menara(cx + k * w, base, w * 0.055, w * 0.16, 2 + i, false)),
  ...[-0.29, 0.29].flatMap((k) => menara(cx + k * w, base, w * 0.17, w * 0.5, 4, false)),
  ...menara(cx, base, w * 0.27, w * 0.8, 0, true),
];
