// Cinematic flat look for the long videos (ojan 26 Des, from a reference he sent: "berlapis, cahaya, bayangan").
// Only the way of drawing is taken, no characters or assets: a light-top dark-bottom gradient, a glow behind the one
// object in focus, light shafts from above, 2-3 silhouette layers that fade with distance, floating motes, dark
// foreground silhouettes at the edges and a heavy vignette. Each scene keeps to one palette plus a red accent.
import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { Awan, Bel, Candi, gayaCandi, PJ, rng, sp, ss, clamp, SiluetHindu, Svg } from "./Borobudur";

export const MERAH = "#E23B3B";
// ojan 27 Des ("buat kaya di youtube Kok Bisa itu", "jgn sepi, tetap realistis bayangan"): the default look is now bright
// daylight, still layered with light, haze and soft shadows; the dark 26 Des look stays as suasana "gelap".
const PALET_GELAP = {
  // atas/tengah/bawah: sky to ground; sil: far, middle, near silhouettes; cahaya: glow and light shafts
  biru: { atas: "#A9DCE2", tengah: "#3F8494", bawah: "#0D2630", sil: ["#5A97A3", "#2D5F6B", "#0B1E25"], cahaya: "#EAFDFF", teks: "#EAFBFF" },
  senja: { atas: "#F7CFA4", tengah: "#B4706A", bawah: "#241425", sil: ["#C48E85", "#7B4659", "#1B0E1C"], cahaya: "#FFE9C9", teks: "#FFF4E6" },
  malam: { atas: "#4A6684", tengah: "#1D2C43", bawah: "#070B14", sil: ["#3E5671", "#1D2B40", "#05080F"], cahaya: "#DDEBFF", teks: "#EEF4FF" },
  hijau: { atas: "#D3EAC5", tengah: "#5B8C68", bawah: "#0F2117", sil: ["#7FA987", "#3A6449", "#0A170F"], cahaya: "#F4FFE8", teks: "#F2FFF0" },
  pasir: { atas: "#FBE6C2", tengah: "#C4976A", bawah: "#2E1E14", sil: ["#CFA77E", "#86603F", "#1E130B"], cahaya: "#FFF4DC", teks: "#FFF7EA" },
};
const PALET_TERANG = {
  biru: { atas: "#45ABE4", tengah: "#CDEEFB", bawah: "#6DAA66", sil: ["#9ED2C4", "#4E9A63", "#2A6640"], cahaya: "#FFFFFF", teks: "#14304D", awan: true },
  senja: { atas: "#F2A766", tengah: "#FDE0B0", bawah: "#B7864C", sil: ["#E8BF92", "#C27E4F", "#7C4C2D"], cahaya: "#FFF1D2", teks: "#3A1D10", awan: true },
  malam: { atas: "#3A6CA6", tengah: "#86AED8", bawah: "#2B4E78", sil: ["#6690BD", "#3B6595", "#203F66"], cahaya: "#EEF5FF", teks: "#FFFFFF", awan: true },
  hijau: { atas: "#8FD2E6", tengah: "#E6F6D6", bawah: "#5A9C4A", sil: ["#ACD39C", "#5F9F54", "#2E6A35"], cahaya: "#FFFFF0", teks: "#16391F", awan: true },
  pasir: { atas: "#F0C27F", tengah: "#FFF0D0", bawah: "#C79457", sil: ["#E8C89A", "#BA8650", "#7A5230"], cahaya: "#FFF8E6", teks: "#3A2312", awan: true },
};
// "lukis" (ojan 27 Des, from episode 3: "jgn gunakan flat design episode 1 dan 2, buat berbeda ya, dan selalu realistis dan
// detail" ... "flat designnya yg bagus dan realistis, mungkin dri segi efek"): still flat shapes, but painted like a film
// matte: golden-hour or misty light, five layers that each shade from a lit top edge to a dark foot, rim light on every
// ridge, a sun with bloom and god rays, fog drifting between layers, a smoking volcano, a blurred near layer, film grain
// and a slow camera push. sil: far to near; rim: the light caught on the ridges.
const PALET_LUKIS = {
  biru: { atas: "#7FB4CF", tengah: "#E7E2CF", bawah: "#2C4A4F", sil: ["#A9C2C6", "#7F9FA4", "#567C7E", "#33585A", "#13282B"], rim: "#FFF3D6", cahaya: "#FFF1D0", kabut: "#E9EEE6", teks: "#FFFFFF" },
  senja: { atas: "#3B3566", tengah: "#F4A35F", bawah: "#2A1626", sil: ["#C97E6E", "#9B5A62", "#6C3D55", "#45263F", "#1C0E1B"], rim: "#FFD08A", cahaya: "#FFC977", kabut: "#F6B98A", teks: "#FFFFFF" },
  hijau: { atas: "#9CC9C4", tengah: "#F3E7B9", bawah: "#1E3A22", sil: ["#A9C3A0", "#7BA175", "#527C4F", "#2F5733", "#0F2312"], rim: "#FFF0B8", cahaya: "#FFF3C4", kabut: "#E8F0D8", teks: "#FFFFFF" },
  malam: { atas: "#0E1630", tengah: "#3D5A86", bawah: "#060A14", sil: ["#4C6489", "#36507A", "#253B60", "#172744", "#070D1A"], rim: "#BFD8FF", cahaya: "#DCE9FF", kabut: "#7F9CC6", teks: "#FFFFFF" },
  pasir: { atas: "#C9805A", tengah: "#FBD9A0", bawah: "#3A2316", sil: ["#E2B086", "#BF8660", "#946045", "#653E2C", "#2A1810"], rim: "#FFE2A8", cahaya: "#FFE6B0", kabut: "#F3CFA0", teks: "#FFFFFF" },
};
// ojan 27 Des: "tiap episode beda ya tdk boleh sama". Each episode gets its own recipe: palettes shifted to its own hue
// (no two episodes share a shift), its own order of palettes, sun side, what stands far away and in focus, particles,
// hatch angle and grain. Episodes 1-2 use the bright drawn look and never reach this.
const RESEP_EP = {
  3: { hue: 0, putar: 1, matahari: 0.78, ikon: "gunung", jauh: "gunung", partikel: "abu", arsir: -24, butir: 0.9 },
  4: { hue: -22, putar: 0, matahari: 0.25, ikon: "kapal", jauh: "laut", partikel: "debu", arsir: 30, butir: 0.7 },
  5: { hue: 19, putar: 2, matahari: 0.7, ikon: "masjid", jauh: "masjid", partikel: "kunang", arsir: -40, butir: 1.1 },
  6: { hue: -41, putar: 3, matahari: 0.3, ikon: "menara", jauh: "masjid", partikel: "debu", arsir: 16, butir: 0.8 },
  7: { hue: 35, putar: 4, matahari: 0.82, ikon: "kapal", jauh: "laut", partikel: "hujan", arsir: -10, butir: 1.2 },
  8: { hue: -12, putar: 1, matahari: 0.2, ikon: "joglo", jauh: "sawah", partikel: "kelopak", arsir: 44, butir: 0.6 },
  9: { hue: 28, putar: 0, matahari: 0.65, ikon: "joglo", jauh: "gunung", partikel: "hujan", arsir: -32, butir: 1 },
  10: { hue: -32, putar: 2, matahari: 0.35, ikon: "kapal", jauh: "laut", partikel: "debu", arsir: 8, butir: 0.75 },
  11: { hue: 9, putar: 3, matahari: 0.75, ikon: "joglo", jauh: "kota", partikel: "abu", arsir: -48, butir: 1.15 },
  12: { hue: 41, putar: 4, matahari: 0.28, ikon: "gedung", jauh: "laut", partikel: "kelopak", arsir: 36, butir: 0.85 },
  13: { hue: -6, putar: 1, matahari: 0.6, ikon: "joglo", jauh: "kota", partikel: "kunang", arsir: -18, butir: 0.95 },
  14: { hue: 22, putar: 2, matahari: 0.4, ikon: "joglo", jauh: "sawah", partikel: "debu", arsir: 24, butir: 0.65 },
  15: { hue: -28, putar: 0, matahari: 0.8, ikon: "gunung", jauh: "gunung", partikel: "kelopak", arsir: -36, butir: 1.05 },
  16: { hue: 16, putar: 3, matahari: 0.22, ikon: "gedung", jauh: "kota", partikel: "debu", arsir: 50, butir: 0.8 },
  17: { hue: -38, putar: 4, matahari: 0.7, ikon: "gunung", jauh: "gunung", partikel: "hujan", arsir: -6, butir: 1.1 },
  18: { hue: 6, putar: 1, matahari: 0.33, ikon: "kereta", jauh: "kota", partikel: "abu", arsir: 20, butir: 0.9 },
  19: { hue: 32, putar: 2, matahari: 0.76, ikon: "gedung", jauh: "kota", partikel: "kelopak", arsir: -28, butir: 0.7 },
  20: { hue: -16, putar: 0, matahari: 0.3, ikon: "gedung", jauh: "kota", partikel: "kunang", arsir: 40, butir: 1.2 },
  21: { hue: 25, putar: 3, matahari: 0.68, ikon: "joglo", jauh: "kota", partikel: "debu", arsir: -44, butir: 0.85 },
  22: { hue: -35, putar: 4, matahari: 0.24, ikon: "gedung", jauh: "kota", partikel: "abu", arsir: 12, butir: 1.25 },
  23: { hue: 12, putar: 1, matahari: 0.8, ikon: "gunung", jauh: "gunung", partikel: "hujan", arsir: -14, butir: 1 },
};
let RESEP = RESEP_EP[3];
const URUT_LUKIS = ["biru", "senja", "hijau", "malam", "pasir"];
const hsl = (hex) => {
  const n = parseInt(hex.slice(1), 16), r = (n >> 16) / 255, g = ((n >> 8) & 255) / 255, b = (n & 255) / 255;
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, d = mx - mn;
  const s = d ? d / (1 - Math.abs(2 * l - 1)) : 0;
  const h = !d ? 0 : mx === r ? ((g - b) / d) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [(h * 60 + 360) % 360, s, l];
};
const hex = ([h, s, l]) => {
  const c = (1 - Math.abs(2 * l - 1)) * s, x = c * (1 - Math.abs(((h / 60) % 2) - 1)), m = l - c / 2;
  const [r, g, b] = h < 60 ? [c, x, 0] : h < 120 ? [x, c, 0] : h < 180 ? [0, c, x] : h < 240 ? [0, x, c] : h < 300 ? [x, 0, c] : [c, 0, x];
  return "#" + [r, g, b].map((v) => Math.round((v + m) * 255).toString(16).padStart(2, "0")).join("");
};
const geserWarna = (c, dh) => (typeof c === "string" && c[0] === "#" ? hex(((h, s, l) => [(h + dh + 360) % 360, s, l])(...hsl(c))) : c);
const geserPalet = (pl, dh) => Object.fromEntries(Object.entries(pl).map(([k, v]) => [k, Array.isArray(v) ? v.map((c) => geserWarna(c, dh)) : geserWarna(v, dh)]));
const paletEpisode = () => Object.fromEntries(URUT_LUKIS.map((nm, i) => [nm, geserPalet(PALET_LUKIS[URUT_LUKIS[(i + RESEP.putar) % 5]], RESEP.hue)]));
export const aturEpisode = (no) => {
  RESEP = RESEP_EP[no] || RESEP_EP[3 + (Math.abs(Number(no) || 0) % 21)];
  if (SUASANA === "lukis") Object.assign(PALET, paletEpisode());
};
export const resep = () => RESEP;
export const PALET = { ...PALET_TERANG };
let SUASANA = "terang";
export const aturSuasana = (s) => {
  SUASANA = ["gelap", "lukis"].includes(s) ? s : "terang";
  Object.assign(PALET, SUASANA === "lukis" ? paletEpisode() : SUASANA === "gelap" ? PALET_GELAP : PALET_TERANG);
};
export const suasana = () => SUASANA;
// a shadow that keeps text readable: dark text gets a white halo, light text a dark one
export const bayangTeks = (c, kuat = 1) => (/^#(0|1|2|3)/i.test(c || "") ? `0 3px 0 rgba(255,255,255,${0.5 * kuat}), 0 0 18px rgba(255,255,255,${0.35 * kuat})` : `0 6px 26px rgba(0,0,0,${0.45 * kuat})`);
export const PALET_URUT = ["biru", "senja", "hijau", "malam", "pasir"];

let uid = 0;
const useId = (p) => React.useMemo(() => `${p}${++uid}`, []);

// a stupa-and-palm skyline for the far layer, a fern-and-rock one for the middle
const bukit = (y, amp, seed, n = 9) => {
  const r = rng(seed);
  let d = `M-60 ${y}`;
  for (let i = 0; i <= n; i++) { const x = -60 + (i / n) * 2040; d += ` Q${x - 110} ${y - amp * (0.4 + r())} ${x} ${y - amp * r() * 0.6}`; }
  return `${d} V1100 H-60 Z`;
};
const Pakis = ({ x, y, s = 1, c, r = 0 }) => (
  <g transform={`translate(${x} ${y}) rotate(${r}) scale(${s})`} fill={c}>
    {Array.from({ length: 7 }).map((_, i) => { const a = -150 + i * 20; return <path key={i} d="M0 0C10 -60 40 -130 26 -210C10 -140 -8 -70 0 0Z" transform={`rotate(${a + 90})`} />; })}
  </g>
);
const Kelapa = ({ x, y, s = 1, c, r = 0 }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`} fill={c}>
    <path d="M-10 0C-4 -160 10 -300 34 -420L48 -416C26 -300 14 -160 12 0Z" />
    <g transform={`translate(40 -420) rotate(${r})`}>
      {[-170, -130, -95, -60, -20, 15, 50].map((a, i) => <path key={i} d="M0 0C70 -40 160 -30 240 30C160 0 80 0 0 12Z" transform={`rotate(${a})`} />)}
    </g>
  </g>
);
const Batu = ({ x, y, s = 1, c }) => <path transform={`translate(${x} ${y}) scale(${s})`} d="M-160 0C-170 -70 -120 -150 -40 -170C40 -190 130 -140 160 -60C176 -20 170 0 170 0Z" fill={c} />;

// a far stepped temple with bell stupas on top, as one flat shape
const SiluetCandi = ({ cx, base, w, c }) => {
  if (gayaCandi() === "prambanan") return <SiluetHindu cx={cx} base={base} w={w * 0.8} c={c} />;
  const st = [];
  let y = base, tw = w;
  for (let i = 0; i < 6; i++) { const th = w * 0.055; st.push(<rect key={i} x={cx - tw / 2} y={y - th} width={tw} height={th} fill={c} />); y -= th; tw *= 0.9; }
  for (let j = 0; j < 3; j++) { const th = w * 0.035; st.push(<rect key={`b${j}`} x={cx - tw / 2} y={y - th} width={tw} height={th} fill={c} />); y -= th; tw *= 0.78; }
  st.push(<path key="u" d={`M${cx - w * 0.07} ${y}C${cx - w * 0.07} ${y - w * 0.08} ${cx + w * 0.07} ${y - w * 0.08} ${cx + w * 0.07} ${y}Z`} fill={c} />);
  st.push(<rect key="m" x={cx - w * 0.008} y={y - w * 0.14} width={w * 0.016} height={w * 0.08} fill={c} />);
  return <g>{st}</g>;
};

/* soft round shadow under an object */
export const Bayang = ({ cx, cy, rx, ry, o = 0.45 }) => {
  const id = useId("by");
  return (
    <g>
      <defs><radialGradient id={id}><stop offset="0" stopColor="#000" stopOpacity={o} /><stop offset="1" stopColor="#000" stopOpacity="0" /></radialGradient></defs>
      <ellipse cx={cx} cy={cy} rx={rx} ry={ry || rx * 0.16} fill={`url(#${id})`} />
    </g>
  );
};

/* a glow that breathes behind the object in focus */
export const Cahaya = ({ x, y, r = 520, c = "#fff", o = 0.5 }) => {
  const f = useCurrentFrame();
  const id = useId("ch");
  const k = 1 + Math.sin(f / 22) * 0.04;
  return (
    <g>
      <defs><radialGradient id={id}><stop offset="0" stopColor={c} stopOpacity={o} /><stop offset=".45" stopColor={c} stopOpacity={o * 0.35} /><stop offset="1" stopColor={c} stopOpacity="0" /></radialGradient></defs>
      <circle cx={x} cy={y} r={r * k} fill={`url(#${id})`} />
    </g>
  );
};

/* a lamp cone from (x,y) towards angle a (degrees), fading out */
export const Sorot = ({ x, y, a = 0, len = 900, lebar = 26, c = "#FFF4C8", o = 0.5 }) => {
  const id = useId("so");
  const t = (lebar * Math.PI) / 180;
  return (
    <g transform={`translate(${x} ${y}) rotate(${a})`} style={{ mixBlendMode: "screen" }}>
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor={c} stopOpacity={o} /><stop offset="1" stopColor={c} stopOpacity="0" /></linearGradient>
        <filter id={`${id}b`} x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="14" /></filter>
      </defs>
      <path d={`M0 -10L${len} ${-len * Math.tan(t / 2)}L${len} ${len * Math.tan(t / 2)}L0 10Z`} fill={`url(#${id})`} filter={`url(#${id}b)`} />
    </g>
  );
};

/* the whole stage. fx,fy: where the glow sits. jauh: what stands on the far layer ("stupa" | "bukit" | "gunung").
   kosong: leave the middle of the ground clear for the object in focus. */
export const Ruang = (props) => (SUASANA === "lukis" ? <RuangLukis {...props} /> : <RuangDatar {...props} />);

// a band of fog with a wavy top and bottom, rolling sideways
const kabut = (y, h, x0, seed) => {
  const n = 8, step = 2400 / n;
  let top = "", bot = "";
  for (let i = 0; i <= n; i++) {
    const x = -240 + i * step + (((x0 % step) + step) % step);
    top += `${i ? "L" : "M"}${x - step} ${y + Math.sin(i * 1.9 + seed) * 18}`;
    bot = `L${x - step} ${y + h + Math.cos(i * 1.3 + seed) * 16}` + bot;
  }
  return `${top}${bot}Z`;
};

// a small flock crossing the sky, wings beating
const Burung = ({ f, seed, c }) => {
  const r = rng(seed * 7 + 3);
  const dir = seed % 2 ? 1 : -1;
  return (
    <g>
      {Array.from({ length: 6 }).map((_, i) => {
        const dx = r() * 160, dy = r() * 70, s = 0.6 + r() * 0.5;
        const x = dir > 0 ? ((f * 2.4 + dx + seed * 200) % 2400) - 240 : 2160 - ((f * 2.4 + dx + seed * 200) % 2400);
        const y = 220 + dy + Math.sin(f / 30 + i) * 12;
        const k = Math.sin(f / 3 + i * 1.7) * 12;
        return <path key={i} d={`M${x - 18 * s} ${y - k * s}Q${x - 8 * s} ${y - 4 * s} ${x} ${y}Q${x + 8 * s} ${y - 4 * s} ${x + 18 * s} ${y - k * s}`} stroke={c} strokeWidth="3" fill="none" strokeLinecap="round" />;
      })}
    </g>
  );
};

// a tropical tree as two tones: the shadow side and the side that catches the light
const Pohon = ({ x, y, s = 1, c, l, r = 0, seed = 1 }) => {
  const q = rng(seed * 13 + 7);
  const daun = Array.from({ length: 9 }).map(() => [(q() - 0.5) * 300, -260 - q() * 260, 70 + q() * 70]);
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      <path d="M-16 0C-10 -120 -18 -220 -4 -330L14 -330C10 -220 18 -120 22 0Z" fill={c} />
      <g transform={`rotate(${r} 0 -330)`}>
        {daun.map(([dx, dy, rr], i) => <circle key={i} cx={dx} cy={dy} r={rr} fill={c} />)}
        {daun.map(([dx, dy, rr], i) => <path key={`l${i}`} d={`M${dx - rr * 0.2} ${dy - rr}A${rr} ${rr} 0 0 1 ${dx + rr} ${dy + rr * 0.1}A${rr * 1.1} ${rr * 1.1} 0 0 0 ${dx - rr * 0.2} ${dy - rr}Z`} fill={l} opacity=".55" />)}
      </g>
    </g>
  );
};

// an active volcano: the cone, gullies picked out by the light, and a plume that leans with the wind
const Gunung = ({ cx, base, w, c, l, f }) => {
  const h = w * 0.42;
  const pun = (k) => `${cx - w * 0.06 * k} ${base - h}`;
  return (
    <g>
      {Array.from({ length: 7 }).map((_, i) => {
        const t = ((f / 6 + i * 26) % 180) / 180;
        return <circle key={i} cx={cx + t * w * 0.35 + Math.sin(f / 40 + i) * 12} cy={base - h - 30 - t * h * 0.9} r={w * (0.035 + t * 0.09)} fill={l} opacity={(1 - t) * 0.5} />;
      })}
      <path d={`M${cx - w * 0.75} ${base}C${cx - w * 0.4} ${base - h * 0.35} ${cx - w * 0.14} ${base - h * 0.8} ${pun(1)}L${cx + w * 0.06} ${base - h}C${cx + w * 0.16} ${base - h * 0.78} ${cx + w * 0.42} ${base - h * 0.3} ${cx + w * 0.8} ${base}Z`} fill={c} />
      {[-0.03, 0.01, 0.05].map((d, i) => <path key={i} d={`M${cx + w * d} ${base - h * 0.96}C${cx + w * (d - 0.04 + i * 0.05)} ${base - h * 0.6} ${cx + w * (d - 0.1 + i * 0.12)} ${base - h * 0.3} ${cx + w * (d - 0.16 + i * 0.2)} ${base - h * 0.05}`} stroke={l} strokeWidth={w * 0.006} fill="none" opacity=".45" />)}
      <path d={`M${pun(1)}L${cx + w * 0.06} ${base - h}C${cx + w * 0.16} ${base - h * 0.78} ${cx + w * 0.42} ${base - h * 0.3} ${cx + w * 0.8} ${base}`} stroke={l} strokeWidth="4" fill="none" opacity=".7" />
    </g>
  );
};

// far skylines for the other episodes: the sea with a sail, a tiered Javanese mosque roof, an old town
const JauhLain = ({ jenis, c, l, f, sw }) => {
  if (jenis === "laut") return (
    <g>
      <rect x="-100" y="700" width="2120" height="420" fill={c} />
      {Array.from({ length: 14 }).map((_, i) => <path key={i} d={`M${((i * 173 + f * (0.6 + (i % 3) * 0.2)) % 2200) - 140} ${712 + (i % 7) * 14}h${60 + (i % 4) * 30}`} stroke={l} strokeWidth="2" opacity=".55" />)}
      <path d={`M${sw - 220} 700h440`} stroke={l} strokeWidth="5" opacity=".7" filter="blur(2px)" />
      <g transform={`translate(${1300 + Math.sin(f / 90) * 20} 700)`} fill={c}><path d="M-70 0L-60 -18H60L76 0Z" /><path d="M-30 -18V-120L18 -30Z" /><path d="M8 -18V-96L44 -26Z" /></g>
    </g>
  );
  if (jenis === "masjid") return (
    <g fill={c}>
      <rect x="560" y="640" width="520" height="80" />
      <path d="M520 650L820 560L1120 650Z" /><path d="M620 572L820 500L1020 572Z" /><path d="M700 508L820 452L940 508Z" /><rect x="814" y="420" width="12" height="36" />
      <rect x="1240" y="470" width="70" height="250" /><path d="M1226 480L1275 430L1324 480Z" />
      <path d="M-100 720C300 690 600 730 900 712S1600 690 2020 716V1100H-100Z" />
    </g>
  );
  if (jenis === "kota") return (
    <g fill={c}>
      {[[180, 150, 120], [340, 120, 170], [500, 180, 110], [1180, 140, 150], [1340, 200, 120], [1560, 150, 160]].map(([x, w, h], i) => (
        <g key={i}><rect x={x} y={720 - h} width={w} height={h} /><path d={`M${x - 8} ${720 - h}L${x + w / 2} ${720 - h - 46}L${x + w + 8} ${720 - h}Z`} /></g>
      ))}
      <rect x="780" y="560" width="300" height="160" /><path d="M820 560A110 110 0 0 1 1040 560Z" /><rect x="920" y="420" width="20" height="40" />
      <path d="M-100 720H2020V1100H-100Z" />
    </g>
  );
  return <path d={bukit(690, 160, 11, 5)} fill={c} />;
};

// the object in focus on a title scene, drawn flat with a lit side, a dark side and a rim of light
// light, bevel and grain over the flat object, so it reads as stone, wood or iron in the episode's sunlight
// ojan 28 Des ("adegan a24 dan a40 dan a53 jgn sama dong... flat design objeknya dibikin beda"): the same kind of object
// comes back in another form each time it is used in a video (varian counts its earlier uses, from pipeline/flat.py)
const VARIAN = {
  joglo: ["joglo", "gapura", "kampung"], kapal: ["kapal", "armada", "jukung"], lontar: ["lontar", "gulungan", "kitab"],
  gunung: ["gunung", "kembar", "lapisan"], prasasti: ["prasasti", "tembaga"], perang: ["perang", "keris"],
  candi: ["candi", "reruntuhan"], sungai: ["sungai", "bendungan"],
};

export const IkonLukis = (pr) => {
  const id = useId("rf");
  const az = RESEP.matahari > 0.5 ? 320 : 220;
  const dasar = pr.jenis || RESEP.ikon;
  const jenis = VARIAN[dasar] ? VARIAN[dasar][(pr.varian || 0) % VARIAN[dasar].length] : dasar;
  if (jenis === "candi") return <Candi cx={pr.cx} base={pr.base} w={pr.w} />;
  return (
    <g>
      <defs>
        <filter id={id} x="-10%" y="-10%" width="120%" height="120%">
          <feGaussianBlur in="SourceAlpha" stdDeviation="5" result="b" />
          <feSpecularLighting in="b" surfaceScale="5" specularConstant=".75" specularExponent="16" lightingColor="#FFE2B0" result="sp"><feDistantLight azimuth={az} elevation="38" /></feSpecularLighting>
          <feComposite in="sp" in2="SourceAlpha" operator="in" result="spi" />
          <feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="3" seed="4" result="n" />
          <feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .55 0" result="na" />
          <feComposite in="na" in2="SourceAlpha" operator="in" result="ni" />
          <feComposite in="SourceGraphic" in2="spi" operator="arithmetic" k2="1" k3=".55" result="lit" />
          <feMerge><feMergeNode in="lit" /><feMergeNode in="ni" /></feMerge>
        </filter>
        <radialGradient id={`${id}g`}><stop offset="0" stopColor="#FFB45A" stopOpacity=".8" /><stop offset="1" stopColor="#FFB45A" stopOpacity="0" /></radialGradient>
      </defs>
      <g filter={`url(#${id})`}><IkonDasar {...pr} jenis={jenis} /></g>
    </g>
  );
};

const IkonDasar = ({ cx = 960, base = 900, w = 820, jenis = RESEP.ikon }) => {
  const f = useCurrentFrame();
  if (jenis === "menara") w *= 0.7;
  const g = "#3A2E2A", gl = "#6B5648", t = "#F6D9A8";
  const id = useId("ik");
  const sisi = (d, gelap = g, terang = gl) => <path d={d} fill={`url(#${id})`} stroke={t} strokeWidth="3" strokeOpacity=".55" />;
  const grad = <defs><linearGradient id={id} x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor={gl} /><stop offset=".55" stopColor={gl} /><stop offset=".56" stopColor={g} /><stop offset="1" stopColor={g} /></linearGradient></defs>;
  if (jenis === "candi") return <Candi cx={cx} base={base} w={w} />;
  if (jenis === "gunung") return (
    <g>{grad}
      {Array.from({ length: 9 }).map((_, i) => { const q = ((f / 5 + i * 20) % 180) / 180; return <circle key={i} cx={cx + w * 0.05 + q * w * 0.75} cy={base - w * 0.58 - q * w * 0.2} r={w * (0.05 + q * 0.1)} fill="#D9CFC6" opacity={(1 - q) * 0.75} />; })}
      {sisi(`M${cx - w * 0.62} ${base}C${cx - w * 0.3} ${base - w * 0.2} ${cx - w * 0.12} ${base - w * 0.46} ${cx - w * 0.05} ${base - w * 0.56}H${cx + w * 0.06}C${cx + w * 0.14} ${base - w * 0.44} ${cx + w * 0.34} ${base - w * 0.18} ${cx + w * 0.62} ${base}Z`)}
      {[-0.4, -0.25, 0.22, 0.38].map((d, i) => <path key={`r${i}`} d={`M${cx + w * d * 0.25} ${base - w * 0.5}Q${cx + w * d * 0.7} ${base - w * 0.25} ${cx + w * d * 1.3} ${base}`} stroke={i < 2 ? t : "#1E1714"} strokeWidth="5" fill="none" opacity=".35" />)}
      {Array.from({ length: 14 }).map((_, i) => <path key={`b${i}`} d={`M${cx - w * 0.5 + i * w * 0.075} ${base - 6}l${w * 0.03} ${-w * 0.02}l${w * 0.03} ${w * 0.02}Z`} fill="#1E1714" opacity=".5" />)}
      <ellipse cx={cx} cy={base - w * 0.56} rx={w * 0.12} ry={w * 0.05} fill="#FF7A2E" opacity={0.35 + 0.2 * Math.sin(f / 7)} filter="blur(6px)" />
      {[-0.03, 0.02].map((d, i) => <path key={i} d={`M${cx + w * d} ${base - w * 0.55}C${cx + w * (d - 0.05 + i * 0.12)} ${base - w * 0.3} ${cx + w * (d - 0.1 + i * 0.25)} ${base - w * 0.12} ${cx + w * (d - 0.14 + i * 0.32)} ${base}`} stroke="#E8743B" strokeWidth={w * 0.008} fill="none" opacity={0.5 + 0.3 * Math.sin(f / 9 + i)} />)}
    </g>
  );
  if (jenis === "kapal") return (
    <g transform={`translate(0 ${Math.sin(f / 22) * 8}) rotate(${Math.sin(f / 30) * 1.2} ${cx} ${base})`}>{grad}
      {sisi(`M${cx - w * 0.55} ${base - w * 0.16}L${cx + w * 0.55} ${base - w * 0.2}L${cx + w * 0.42} ${base - w * 0.02}H${cx - w * 0.4}Z`)}
      {[0.07, 0.11, 0.15].map((y, i) => <path key={`p${i}`} d={`M${cx - w * (0.52 - i * 0.04)} ${base - w * (0.15 - i * 0.03) + w * 0.0}L${cx + w * (0.5 - i * 0.03)} ${base - w * (0.19 - i * 0.04)}`} stroke={t} strokeWidth="2.5" opacity=".35" />)}
      {Array.from({ length: 7 }).map((_, i) => <circle key={`o${i}`} cx={cx - w * 0.3 + i * w * 0.1} cy={base - w * 0.1} r={w * 0.012} fill="#1E1714" />)}
      {[[-0.28, 0.42], [0.02, 0.56], [0.3, 0.38]].map(([dx, h], i) => <path key={`t${i}`} d={`M${cx + w * dx} ${base - w * (0.18 + h)}L${cx + w * (dx + 0.22)} ${base - w * 0.19}M${cx + w * dx} ${base - w * (0.18 + h)}L${cx + w * (dx - 0.22)} ${base - w * 0.17}`} stroke={g} strokeWidth="2" opacity=".7" />)}
      {[[-0.28, 0.42], [0.02, 0.56], [0.3, 0.38]].map(([dx, h], i) => (
        <g key={i}><rect x={cx + w * dx - 5} y={base - w * (0.18 + h)} width="10" height={w * h} fill={g} />
          <path d={`M${cx + w * (dx - 0.12)} ${base - w * (0.2 + h * 0.95)}H${cx + w * (dx + 0.12)}L${cx + w * (dx + 0.14)} ${base - w * 0.24}H${cx + w * (dx - 0.1)}Z`} fill="#B5543F" stroke={t} strokeOpacity=".5" strokeWidth="3" />
          {Array.from({ length: 5 }).map((_, j) => <path key={j} d={`M${cx + w * (dx - 0.12)} ${base - w * (0.2 + h * 0.95) + j * w * h * 0.16}H${cx + w * (dx + 0.13)}`} stroke="#5A2A20" strokeWidth="3" opacity=".6" />)}
        </g>
      ))}
    </g>
  );
  if (jenis === "masjid" || jenis === "joglo") {
    const tingkat = jenis === "masjid" ? 3 : 2;
    return (
      <g>{grad}
        <rect x={cx - w * 0.42} y={base - w * 0.16} width={w * 0.84} height={w * 0.16} fill={g} stroke={t} strokeOpacity=".4" strokeWidth="3" />
        {Array.from({ length: 7 }).map((_, i) => <rect key={i} x={cx - w * 0.38 + i * w * 0.125} y={base - w * 0.16} width={w * 0.02} height={w * 0.16} fill={gl} />)}
        {Array.from({ length: tingkat }).map((_, i) => { const lb = w * (0.6 - i * 0.17), y0 = base - w * (0.16 + i * 0.14); return (
          <g key={i}>{sisi(`M${cx - lb} ${y0}L${cx - lb * 0.45} ${y0 - w * 0.13}H${cx + lb * 0.45}L${cx + lb} ${y0}Z`)}
            {Array.from({ length: 4 }).map((_, j) => { const yy = y0 - w * 0.13 * (j + 1) / 5, k = 1 - (j + 1) / 5 * 0.55; return <path key={j} d={`M${cx - lb * k} ${yy}H${cx + lb * k}`} stroke="#1E1714" strokeWidth="2.5" opacity=".45" />; })}
            {Array.from({ length: 9 }).map((_, j) => <path key={`v${j}`} d={`M${cx - lb + j * lb / 4} ${y0}L${cx - lb * 0.45 + j * lb * 0.1125} ${y0 - w * 0.13}`} stroke="#1E1714" strokeWidth="1.5" opacity=".3" />)}
          </g>); })}
        {[0, 1, 2].map((i) => <rect key={`s${i}`} x={cx - w * (0.5 - i * 0.03)} y={base - w * 0.02 * (i + 1) + w * 0.02} width={w * (1 - i * 0.06)} height={w * 0.02} fill={i % 2 ? gl : g} />)}
        {jenis === "masjid" && <path d={`M${cx - w * 0.05} ${base - w * (0.16 + tingkat * 0.14) + 2}L${cx} ${base - w * (0.16 + tingkat * 0.14) - w * 0.08}L${cx + w * 0.05} ${base - w * (0.16 + tingkat * 0.14) + 2}Z`} fill={g} />}
      </g>
    );
  }
  if (jenis === "menara") return (
    <g>{grad}
      {[[0.2, 0.3], [0.17, 0.22], [0.15, 0.18], [0.11, 0.12]].reduce((acc, [lb, h], i) => { const y0 = acc.y; acc.el.push(<g key={i}>{sisi(`M${cx - w * lb} ${y0}L${cx - w * lb * 0.9} ${y0 - w * h}H${cx + w * lb * 0.9}L${cx + w * lb} ${y0}Z`)}{Array.from({ length: 4 }).map((_, j) => <rect key={j} x={cx - w * lb * 0.8} y={y0 - w * h * (0.25 + j * 0.18)} width={w * lb * 1.6} height="4" fill={t} opacity=".25" />)}</g>); acc.y = y0 - w * h; return acc; }, { y: base, el: [] }).el}
      {sisi(`M${cx - w * 0.16} ${base - w * 0.82}L${cx} ${base - w * 0.98}L${cx + w * 0.16} ${base - w * 0.82}Z`)}
    </g>
  );
  if (jenis === "gapura") {
    // a split brick gate (candi bentar): two mirrored stepped towers with steps between them
    const bata = "#8B4A32", bt = "#B86A48";
    const separuh = (s) => (
      <g transform={`translate(${cx} 0) scale(${s} 1)`}>
        <path d={`M${w * 0.05} ${base}V${base - w * 0.5}L${w * 0.09} ${base - w * 0.56}L${w * 0.1} ${base - w * 0.66}L${w * 0.13} ${base - w * 0.7}L${w * 0.14} ${base - w * 0.78}L${w * 0.17} ${base - w * 0.8}V${base - w * 0.66}L${w * 0.24} ${base - w * 0.6}V${base - w * 0.44}L${w * 0.3} ${base - w * 0.4}V${base}Z`} fill={s > 0 ? bt : bata} stroke={t} strokeOpacity=".5" strokeWidth="3" />
        {Array.from({ length: 16 }).map((_, i) => <path key={i} d={`M${w * 0.05} ${base - i * w * 0.03}H${w * (i < 13 ? 0.3 : 0.2)}`} stroke="#5A2A1E" strokeWidth="1.5" opacity=".45" />)}
        <rect x={w * 0.07} y={base - w * 0.36} width={w * 0.06} height={w * 0.08} rx={w * 0.03} fill="#5A2A1E" opacity=".6" />
      </g>
    );
    return (
      <g>{separuh(-1)}{separuh(1)}
        {[0, 1, 2].map((i) => <rect key={i} x={cx - w * (0.12 - i * 0.02)} y={base - w * 0.02 * (i + 1)} width={w * (0.24 - i * 0.04)} height={w * 0.02} fill={i % 2 ? bt : bata} />)}
        {[-1, 1].map((s) => <g key={s} transform={`translate(${cx + s * w * 0.4} ${base})`}><path d={`M${-w * 0.04} 0V${-w * 0.1}Q0 ${-w * 0.16} ${w * 0.04} ${-w * 0.1}V0Z`} fill="#6E6A62" stroke={t} strokeOpacity=".4" strokeWidth="2" /><circle cy={-w * 0.12} r={w * 0.02} fill="#6E6A62" /></g>)}
      </g>
    );
  }
  if (jenis === "kampung") {
    // a village of houses on stilts, a rice barn, a bamboo fence and smoke from the hearths
    const rumah = (x, s, k) => (
      <g key={k} transform={`translate(${x} ${base}) scale(${s})`}>
        {[-60, -20, 20, 60].map((px) => <rect key={px} x={px - 4} y={-60} width="8" height="60" fill={g} />)}
        <rect x="-80" y="-130" width="160" height="72" fill={gl} stroke={t} strokeOpacity=".4" strokeWidth="2" />
        {Array.from({ length: 7 }).map((_, i) => <rect key={i} x={-76 + i * 22} y="-126" width="4" height="64" fill={g} opacity=".35" />)}
        <path d="M-118 -128L0 -220L118 -128Z" fill="#8A6A3A" stroke={t} strokeOpacity=".5" strokeWidth="3" />
        {Array.from({ length: 5 }).map((_, i) => <path key={i} d={`M${-100 + i * 10} ${-140 - i * 16}H${100 - i * 10}`} stroke="#5A4020" strokeWidth="2" opacity=".5" />)}
        {Array.from({ length: 4 }).map((_, i) => { const q = ((f * 0.7 + i * 45 + k * 30) % 180) / 180; return <circle key={`a${i}`} cx={40 + q * 50} cy={-230 - q * 110} r={10 + q * 24} fill="#E8E2DA" opacity={(1 - q) * 0.5} />; })}
      </g>
    );
    return (
      <g>
        {rumah(cx - w * 0.36, w / 1100, 0)}{rumah(cx + w * 0.02, w / 900, 1)}
        <g transform={`translate(${cx + w * 0.38} ${base})`}>
          {[-30, 30].map((px) => <rect key={px} x={px - 4} y={-70} width="8" height="70" fill={g} />)}
          <rect x="-46" y="-130" width="92" height="62" fill={gl} />
          <path d="M-70 -128Q0 -230 70 -128Z" fill="#8A6A3A" stroke={t} strokeOpacity=".5" strokeWidth="3" />
        </g>
        {Array.from({ length: 30 }).map((_, i) => <rect key={i} x={cx - w * 0.6 + i * w * 0.04} y={base - w * 0.06} width={w * 0.012} height={w * 0.06} fill="#A08850" />)}
        <rect x={cx - w * 0.6} y={base - w * 0.045} width={w * 1.2} height={w * 0.008} fill="#7A6438" />
      </g>
    );
  }
  if (jenis === "armada") {
    // ojan 28 Des ("masa armada objeknya kapal kecil jelek"): a fleet of big junks, the lead ship in front and more behind it
    // into the distance, each rocking on its own beat
    const jauh = [[0.5, 0.18, 0.3, 0.45], [-0.55, 0.16, 0.32, 0.45], [0.15, 0.24, 0.24, 0.35], [-0.2, 0.26, 0.2, 0.3], [0.7, 0.28, 0.18, 0.3]];
    return (
      <g>
        {jauh.slice().reverse().map(([dx, naik, s, op], i) => (
          <g key={i} opacity={op + 0.35} transform={`translate(0 ${Math.sin(f / 20 + i * 1.7) * 5})`}>
            <IkonDasar cx={cx + w * dx} base={base - w * naik} w={w * s * 1.6} jenis="kapal" />
          </g>
        ))}
        <path d={`M${cx - w * 0.9} ${base - w * 0.12}H${cx + w * 0.9}`} stroke="#CFE6EE" strokeWidth="3" opacity=".25" />
        <IkonDasar cx={cx - w * 0.05} base={base} w={w * 0.95} jenis="kapal" />
        {Array.from({ length: 8 }).map((_, i) => <path key={`o${i}`} d={`M${cx - w * 0.8 + ((f * 2 + i * 110) % (w * 1.6))} ${base + (i % 2) * 12}q${w * 0.04} ${-w * 0.025} ${w * 0.08} 0`} stroke="#CFE6EE" strokeWidth="4" fill="none" opacity=".55" />)}
      </g>
    );
  }
  if (jenis === "jukung") {
    // an outrigger boat with a slanted tanja sail, riding the swell
    return (
      <g transform={`translate(0 ${Math.sin(f / 18) * 7}) rotate(${Math.sin(f / 25) * 1.5} ${cx} ${base})`}>
        {Array.from({ length: 6 }).map((_, i) => <path key={i} d={`M${cx - w * 0.7 + ((f * 2 + i * 90) % (w * 1.4))} ${base - w * 0.02 + (i % 2) * 10}q${w * 0.04} ${-w * 0.03} ${w * 0.08} 0`} stroke="#CFE6EE" strokeWidth="4" fill="none" opacity=".6" />)}
        {sisi(`M${cx - w * 0.5} ${base - w * 0.12}Q${cx - w * 0.42} ${base - w * 0.03} ${cx} ${base - w * 0.03}Q${cx + w * 0.42} ${base - w * 0.03} ${cx + w * 0.52} ${base - w * 0.14}L${cx + w * 0.4} ${base - w * 0.1}H${cx - w * 0.4}Z`)}
        {[-1, 1].map((s) => <g key={s}><path d={`M${cx - w * 0.22} ${base - w * 0.1}Q${cx - w * 0.2} ${base + s * w * 0.06} ${cx - w * 0.22} ${base + s * w * 0.12}M${cx + w * 0.22} ${base - w * 0.1}Q${cx + w * 0.24} ${base + s * w * 0.06} ${cx + w * 0.22} ${base + s * w * 0.12}`} stroke={g} strokeWidth="6" fill="none" /><rect x={cx - w * 0.34} y={base + s * w * 0.12 - w * 0.012} width={w * 0.68} height={w * 0.024} rx={w * 0.012} fill={gl} /></g>)}
        <rect x={cx - 5} y={base - w * 0.6} width="10" height={w * 0.5} fill={g} />
        <path d={`M${cx + 6} ${base - w * 0.58}L${cx + w * 0.36} ${base - w * 0.46}L${cx + w * 0.22} ${base - w * 0.14}L${cx + 6} ${base - w * 0.16}Z`} fill="#D9A441" stroke={t} strokeOpacity=".5" strokeWidth="3" />
        {Array.from({ length: 4 }).map((_, i) => <path key={i} d={`M${cx + 6} ${base - w * (0.5 - i * 0.09)}L${cx + w * (0.32 - i * 0.03)} ${base - w * (0.42 - i * 0.07)}`} stroke="#8A5A20" strokeWidth="2.5" opacity=".6" />)}
        <circle cx={cx - w * 0.12} cy={base - w * 0.15} r={w * 0.025} fill={g} /><rect x={cx - w * 0.135} y={base - w * 0.13} width={w * 0.03} height={w * 0.05} fill={g} />
      </g>
    );
  }
  if (jenis === "gulungan") {
    // an unrolled map scroll with a route drawn on it, an ink pot and a brush
    const gambar = clamp(ss(0, 60, f));
    return (
      <g>
        <rect x={cx - w * 0.42} y={base - w * 0.44} width={w * 0.84} height={w * 0.4} fill="#E6C98C" stroke="#8A6A3A" strokeWidth="3" />
        {[-0.44, 0.42].map((d, i) => <rect key={i} x={cx + w * d} y={base - w * 0.47} width={w * 0.04} height={w * 0.46} rx={w * 0.02} fill="#8A5A30" />)}
        <path d={`M${cx - w * 0.38} ${base - w * 0.2}C${cx - w * 0.3} ${base - w * 0.34} ${cx - w * 0.1} ${base - w * 0.32} ${cx} ${base - w * 0.25}S${cx + w * 0.28} ${base - w * 0.14} ${cx + w * 0.36} ${base - w * 0.3}`} stroke="#6A8AA0" strokeWidth="5" fill="none" opacity=".8" />
        <path d={`M${cx - w * 0.3} ${base - w * 0.12}L${cx - w * 0.05} ${base - w * 0.3}L${cx + w * 0.25} ${base - w * 0.2}`} stroke="#B5543F" strokeWidth="5" fill="none" strokeDasharray={`${gambar * w * 0.7} ${w}`} />
        {[[-0.3, -0.12], [-0.05, -0.3], [0.25, -0.2]].map(([x, y], i) => <circle key={i} cx={cx + w * x} cy={base + w * y} r={w * 0.014} fill="#B5543F" opacity={gambar > i / 3 ? 1 : 0} />)}
        {Array.from({ length: 5 }).map((_, i) => <path key={`b${i}`} d={`M${cx + w * 0.06} ${base - w * (0.4 - i * 0.025)}h${w * (0.12 + (i % 2) * 0.08)}`} stroke="#4A3420" strokeWidth="2" opacity=".6" />)}
        <path d={`M${cx + w * 0.5} ${base}V${base - w * 0.06}Q${cx + w * 0.55} ${base - w * 0.1} ${cx + w * 0.6} ${base - w * 0.06}V${base}Z`} fill="#2A2420" />
        <path d={`M${cx + w * 0.55} ${base - w * 0.08}L${cx + w * 0.62} ${base - w * 0.32}`} stroke="#8A5A30" strokeWidth="6" />
      </g>
    );
  }
  if (jenis === "kitab") {
    // a stack of old books beside a candle whose flame flickers, spectacles on top
    const nyala = 1 + Math.sin(f / 3) * 0.08 + Math.sin(f / 7) * 0.05;
    return (
      <g>
        {[["#7A3A2E", 0.5], ["#3E5A4A", 0.46], ["#6B4A2E", 0.52], ["#2E3E5A", 0.44]].map(([c, lb], i) => (
          <g key={i}><rect x={cx - w * lb / 2 - w * 0.1 + (i % 2) * 12} y={base - w * 0.07 * (i + 1)} width={w * lb} height={w * 0.065} rx="6" fill={c} stroke={t} strokeOpacity=".4" strokeWidth="2" /><rect x={cx - w * lb / 2 - w * 0.1 + (i % 2) * 12 + 6} y={base - w * 0.07 * (i + 1) + w * 0.01} width={w * lb - 12} height={w * 0.012} fill="#E6C98C" opacity=".7" /></g>
        ))}
        <g transform={`translate(${cx - w * 0.08} ${base - w * 0.3})`}><circle cx={-w * 0.06} r={w * 0.035} fill="none" stroke="#D9A441" strokeWidth="4" /><circle cx={w * 0.06} r={w * 0.035} fill="none" stroke="#D9A441" strokeWidth="4" /><path d={`M${-w * 0.025} 0h${w * 0.05}`} stroke="#D9A441" strokeWidth="4" /></g>
        <rect x={cx + w * 0.3} y={base - w * 0.28} width={w * 0.06} height={w * 0.28} fill="#F2E8D2" />
        <path d={`M${cx + w * 0.3} ${base - w * 0.24}q${w * 0.01} ${w * 0.04} 0 ${w * 0.08}`} stroke="#E6D8B8" strokeWidth="5" fill="none" />
        <circle cx={cx + w * 0.33} cy={base - w * 0.34} r={w * 0.12 * nyala} fill="#FFD27A" opacity=".25" filter="blur(10px)" />
        <path d={`M${cx + w * 0.33} ${base - w * (0.28 + 0.09 * nyala)}Q${cx + w * 0.355} ${base - w * 0.31} ${cx + w * 0.33} ${base - w * 0.285}Q${cx + w * 0.305} ${base - w * 0.31} ${cx + w * 0.33} ${base - w * (0.28 + 0.09 * nyala)}Z`} fill="#FFC24A" />
        <rect x={cx + w * 0.26} y={base - w * 0.02} width={w * 0.14} height={w * 0.02} fill="#8A715C" />
      </g>
    );
  }
  if (jenis === "kembar") {
    // two volcanoes side by side, the near one smoking
    const kerucut = (x, s, c) => <path d={`M${x - w * 0.45 * s} ${base}C${x - w * 0.2 * s} ${base - w * 0.15 * s} ${x - w * 0.08 * s} ${base - w * 0.4 * s} ${x - w * 0.04 * s} ${base - w * 0.48 * s}H${x + w * 0.05 * s}C${x + w * 0.1 * s} ${base - w * 0.38 * s} ${x + w * 0.24 * s} ${base - w * 0.14 * s} ${x + w * 0.48 * s} ${base}Z`} fill={c} stroke={t} strokeOpacity=".45" strokeWidth="3" />;
    return (
      <g>{grad}
        {kerucut(cx + w * 0.28, 0.85, gl)}{kerucut(cx - w * 0.15, 1.05, `url(#${id})`)}
        {Array.from({ length: 8 }).map((_, i) => { const q = ((f / 5 + i * 22) % 180) / 180; return <circle key={i} cx={cx - w * 0.15 + q * w * 0.6} cy={base - w * 0.52 - q * w * 0.18} r={w * (0.04 + q * 0.09)} fill="#D9CFC6" opacity={(1 - q) * 0.7} />; })}
        {[0.3, 0.55].map((d, i) => <path key={i} d={`M${cx + w * 0.28 - w * 0.03} ${base - w * 0.4}L${cx + w * 0.28 - w * d * 0.2} ${base - w * 0.32}L${cx + w * 0.28 + w * d * 0.15} ${base - w * 0.33}Z`} fill="#F4F1EA" opacity=".85" />)}
      </g>
    );
  }
  if (jenis === "lapisan") {
    // a cut through the ground: layers of ash and soil, a buried temple step, the magma chamber glowing below
    const lapis = ["#B89A70", "#8A7A6A", "#D8CFC0", "#7A5A40", "#A89880", "#5A4A3A"];
    return (
      <g>
        {lapis.map((c, i) => <path key={i} d={`M${cx - w * 0.6} ${base - w * 0.5 + i * w * 0.08}C${cx - w * 0.2} ${base - w * 0.52 + i * w * 0.08 + (i % 2) * 14} ${cx + w * 0.2} ${base - w * 0.48 + i * w * 0.08} ${cx + w * 0.6} ${base - w * 0.5 + i * w * 0.08}V${base - w * 0.42 + i * w * 0.08}H${cx - w * 0.6}Z`} fill={c} stroke={t} strokeOpacity=".25" strokeWidth="2" />)}
        <path d={`M${cx - w * 0.6} ${base - w * 0.02}H${cx + w * 0.6}V${base}H${cx - w * 0.6}Z`} fill="#3A2A20" />
        <ellipse cx={cx + w * 0.25} cy={base - w * 0.04} rx={w * 0.18} ry={w * 0.06} fill="#E8743B" opacity={0.6 + 0.25 * Math.sin(f / 8)} filter="blur(4px)" />
        <path d={`M${cx + w * 0.25} ${base - w * 0.06}C${cx + w * 0.22} ${base - w * 0.25} ${cx + w * 0.3} ${base - w * 0.38} ${cx + w * 0.26} ${base - w * 0.52}`} stroke="#E8743B" strokeWidth="7" fill="none" opacity=".8" />
        {[0, 1, 2].map((i) => <rect key={i} x={cx - w * (0.34 - i * 0.04)} y={base - w * (0.22 + i * 0.04)} width={w * (0.26 - i * 0.08)} height={w * 0.04} fill="#6E6A62" stroke={t} strokeOpacity=".4" strokeWidth="2" />)}
        {[[-0.5, -0.36], [0.45, -0.28], [-0.1, -0.44]].map(([x, y], i) => <path key={`p${i}`} d={`M${cx + w * x} ${base + w * y}l${w * 0.04} ${-w * 0.02}`} stroke="#fff" strokeWidth="3" opacity=".5" />)}
      </g>
    );
  }
  if (jenis === "tembaga") {
    // copper plates with inscriptions, fanned out and held by a ring
    return (
      <g>
        {[0, 1, 2].map((i) => (
          <g key={i} transform={`translate(${cx} ${base - w * 0.18}) rotate(${-14 + i * 12})`}>
            <rect x={-w * 0.34} y={-w * 0.1} width={w * 0.68} height={w * 0.18} rx={w * 0.02} fill={["#B5703A", "#C8844A", "#A8622F"][i]} stroke={t} strokeOpacity=".5" strokeWidth="3" />
            {Array.from({ length: 5 }).map((_, j) => <path key={j} d={`M${-w * 0.3} ${-w * 0.07 + j * w * 0.03}h${w * 0.6}`} stroke="#5A2A10" strokeWidth="2.2" strokeDasharray="8 4 3 5" opacity={0.5 + 0.4 * clamp(ss(j * 5, j * 5 + 12, f))} />)}
            <circle cx={-w * 0.28} r={w * 0.018} fill="#3A1A08" />
          </g>
        ))}
        <circle cx={cx - w * 0.27} cy={base - w * 0.18} r={w * 0.05} fill="none" stroke="#D9A441" strokeWidth="7" />
      </g>
    );
  }
  if (jenis === "keris") {
    // two crossed keris with wavy blades in front of two banners
    const kibar = (k) => Math.sin(f / 6 + k) * 10;
    const keris = (s) => (
      <g transform={`translate(${cx} ${base - w * 0.3}) rotate(${s * 35})`}>
        <path d={`M0 ${-w * 0.52}C${w * 0.03} ${-w * 0.46} ${-w * 0.03} ${-w * 0.4} ${w * 0.02} ${-w * 0.34}S${-w * 0.02} ${-w * 0.22} ${w * 0.025} ${-w * 0.14}S${-w * 0.01} ${-w * 0.06} ${w * 0.03} 0H${-w * 0.03}C${-w * 0.05} ${-w * 0.06} ${-w * 0.01} ${-w * 0.14} ${-w * 0.03} ${-w * 0.2}S${w * 0.02} ${-w * 0.34} ${-w * 0.02} ${-w * 0.4}S${-w * 0.01} ${-w * 0.48} 0 ${-w * 0.52}Z`} fill="#C9CED6" stroke={t} strokeOpacity=".6" strokeWidth="2" />
        <path d={`M${-w * 0.06} 0H${w * 0.06}L${w * 0.04} ${w * 0.03}H${-w * 0.04}Z`} fill="#D9A441" />
        <path d={`M${-w * 0.025} ${w * 0.03}Q${-w * 0.05} ${w * 0.12} 0 ${w * 0.16}Q${w * 0.04} ${w * 0.1} ${w * 0.025} ${w * 0.03}Z`} fill="#6B4A2E" />
      </g>
    );
    return (
      <g>
        {[-0.42, 0.42].map((d, i) => <g key={i}><rect x={cx + w * d} y={base - w * 0.7} width="8" height={w * 0.7} fill="#6B4A2E" /><path d={`M${cx + w * d + (d < 0 ? 0 : 8)} ${base - w * 0.68}l${(d < 0 ? -1 : 1) * w * 0.07} ${w * 0.1 + kibar(i)}l${(d < 0 ? 1 : -1) * w * 0.02} ${w * 0.32}l${(d < 0 ? 1 : -1) * w * 0.05} ${-w * 0.36}Z`} fill={i ? "#F4F1EA" : "#C0392B"} /></g>)}
        {keris(-1)}{keris(1)}
      </g>
    );
  }
  if (jenis === "reruntuhan") {
    // a temple half buried under ash, its top stones fallen around it
    return (
      <g>{grad}
        {sisi(`M${cx - w * 0.26} ${base - w * 0.1}V${base - w * 0.34}L${cx - w * 0.18} ${base - w * 0.4}L${cx - w * 0.1} ${base - w * 0.38}L${cx - w * 0.02} ${base - w * 0.46}L${cx + w * 0.08} ${base - w * 0.4}L${cx + w * 0.16} ${base - w * 0.42}L${cx + w * 0.26} ${base - w * 0.34}V${base - w * 0.1}Z`)}
        <rect x={cx - w * 0.06} y={base - w * 0.3} width={w * 0.12} height={w * 0.2} fill="#2A2420" />
        {Array.from({ length: 6 }).map((_, i) => <path key={i} d={`M${cx - w * 0.26} ${base - w * (0.14 + i * 0.04)}H${cx + w * 0.26}`} stroke="#1E1714" strokeWidth="2" opacity=".35" />)}
        <path d={`M${cx - w * 0.7} ${base}C${cx - w * 0.4} ${base - w * 0.18} ${cx + w * 0.4} ${base - w * 0.2} ${cx + w * 0.7} ${base}Z`} fill="#B8AFA2" stroke={t} strokeOpacity=".4" strokeWidth="3" />
        {[[-0.48, 0.05, 20], [0.4, 0.07, -15], [0.55, 0.04, 30], [-0.32, 0.12, -25]].map(([x, s, r], i) => <rect key={`b${i}`} x={cx + w * x} y={base - w * 0.12 - w * s} width={w * s * 1.4} height={w * s} fill={gl} stroke={t} strokeOpacity=".4" strokeWidth="2" transform={`rotate(${r} ${cx + w * x} ${base - w * 0.12})`} />)}
      </g>
    );
  }
  if (jenis === "bendungan") {
    // a stone weir across a river, water pouring over it, an irrigation channel to the fields
    return (
      <g>
        <path d={`M${cx - w * 0.7} ${base - w * 0.32}H${cx + w * 0.7}V${base - w * 0.22}H${cx - w * 0.7}Z`} fill="#3E6E82" />
        <rect x={cx - w * 0.6} y={base - w * 0.24} width={w * 1.2} height={w * 0.08} fill={gl} stroke={t} strokeOpacity=".5" strokeWidth="3" />
        {Array.from({ length: 12 }).map((_, i) => <rect key={i} x={cx - w * 0.6 + i * w * 0.1} y={base - w * 0.24} width={w * 0.09} height={w * 0.08} fill="none" stroke="#1E1714" strokeWidth="2" opacity=".35" />)}
        {Array.from({ length: 16 }).map((_, i) => { const q = ((f * 2 + i * 23) % 60) / 60; return <path key={`a${i}`} d={`M${cx - w * 0.55 + i * w * 0.07} ${base - w * 0.16}q${w * 0.01} ${w * 0.06 * q} 0 ${w * 0.12 * q}`} stroke="#CFE6EE" strokeWidth="4" fill="none" opacity={0.7 * (1 - q)} />; })}
        <path d={`M${cx - w * 0.7} ${base - w * 0.06}H${cx + w * 0.7}V${base}H${cx - w * 0.7}Z`} fill="#3E6E82" />
        {Array.from({ length: 8 }).map((_, i) => <path key={`b${i}`} d={`M${cx - w * 0.65 + ((f * 1.5 + i * 120) % (w * 1.3))} ${base - w * 0.03}h${w * 0.06}`} stroke="#CFE6EE" strokeWidth="3" opacity=".6" />)}
      </g>
    );
  }
  if (jenis === "prasasti") {
    // a standing inscription stone: rounded top, lines of carved script, moss, a stone base and offerings
    const r = rng(7);
    return (
      <g>{grad}
        <path d={`M${cx - w * 0.36} ${base}L${cx - w * 0.3} ${base - w * 0.06}H${cx + w * 0.3}L${cx + w * 0.36} ${base}Z`} fill={g} stroke={t} strokeOpacity=".4" strokeWidth="3" />
        {sisi(`M${cx - w * 0.2} ${base - w * 0.06}V${base - w * 0.5}Q${cx - w * 0.2} ${base - w * 0.68} ${cx} ${base - w * 0.7}Q${cx + w * 0.2} ${base - w * 0.68} ${cx + w * 0.2} ${base - w * 0.5}V${base - w * 0.06}Z`)}
        {Array.from({ length: 13 }).map((_, i) => (
          <g key={i}>{Array.from({ length: 9 }).map((_, j) => <rect key={j} x={cx - w * 0.16 + j * w * 0.035 + (i % 2) * 6} y={base - w * 0.6 + i * w * 0.038} width={w * (0.012 + r() * 0.018)} height={w * 0.009} rx="2" fill="#1E1714" opacity={0.55 + 0.4 * clamp(ss(i * 3, i * 3 + 10, f))} />)}</g>
        ))}
        <path d={`M${cx - w * 0.2} ${base - w * 0.5}Q${cx - w * 0.12} ${base - w * 0.46} ${cx - w * 0.2} ${base - w * 0.38}Z`} fill="#5C7A4A" opacity=".8" />
        <path d={`M${cx + w * 0.2} ${base - w * 0.2}Q${cx + w * 0.1} ${base - w * 0.14} ${cx + w * 0.2} ${base - w * 0.06}Z`} fill="#5C7A4A" opacity=".8" />
        {[-0.3, 0.32].map((d, i) => (
          <g key={`s${i}`} transform={`translate(${cx + w * d} ${base})`}>
            <path d={`M${-w * 0.04} 0L${-w * 0.03} ${-w * 0.03}H${w * 0.03}L${w * 0.04} 0Z`} fill="#8A715C" />
            {[-1, 0, 1].map((k) => <circle key={k} cx={k * w * 0.016} cy={-w * 0.04} r={w * 0.012} fill={["#F2C14E", "#E8743B", "#F7E3B0"][k + 1]} />)}
            <path d={`M0 ${-w * 0.05}q${Math.sin(f / 9 + i) * 6} ${-w * 0.05} 0 ${-w * 0.12}`} stroke="#D9CFC6" strokeWidth="3" fill="none" opacity=".5" />
          </g>
        ))}
      </g>
    );
  }
  if (jenis === "sungai") {
    // a river that flows towards the viewer, a wooden boat with a sail and a rower, reeds on the banks
    return (
      <g>{grad}
        <path d={`M${cx - w * 0.12} ${base - w * 0.42}C${cx - w * 0.3} ${base - w * 0.3} ${cx - w * 0.7} ${base - w * 0.12} ${cx - w * 0.75} ${base}H${cx + w * 0.75}C${cx + w * 0.6} ${base - w * 0.14} ${cx + w * 0.15} ${base - w * 0.3} ${cx + w * 0.1} ${base - w * 0.42}Z`} fill="#3E6E82" />
        {Array.from({ length: 12 }).map((_, i) => { const q = ((f * 0.8 + i * 15) % 180) / 180; const y = base - w * 0.4 + q * w * 0.4; const lb = w * (0.08 + q * 0.5); return <path key={i} d={`M${cx - lb * (0.3 + (i % 3) * 0.2)} ${y}h${lb * 0.3}`} stroke="#CFE6EE" strokeWidth={2 + q * 3} opacity={0.5 * (1 - Math.abs(q - 0.5))} />; })}
        <g transform={`translate(${cx + Math.sin(f / 50) * 20} ${base - w * 0.12 + Math.sin(f / 12) * 4}) rotate(${Math.sin(f / 15) * 2})`}>
          {sisi(`M${-w * 0.26} ${-w * 0.04}Q0 ${w * 0.06} ${w * 0.26} ${-w * 0.05}L${w * 0.22} 0Q0 ${w * 0.04} ${-w * 0.22} 0Z`)}
          <rect x={-4} y={-w * 0.36} width="8" height={w * 0.33} fill={g} />
          <path d={`M4 ${-w * 0.35}Q${w * 0.18} ${-w * 0.22} 4 ${-w * 0.07}Z`} fill="#C98A4B" stroke={t} strokeOpacity=".5" strokeWidth="3" />
          <circle cx={-w * 0.12} cy={-w * 0.1} r={w * 0.025} fill={g} />
          <path d={`M${-w * 0.12} ${-w * 0.08}V${-w * 0.03}`} stroke={g} strokeWidth={w * 0.03} />
          <path d={`M${-w * 0.15} ${-w * 0.06}L${-w * 0.28 - Math.sin(f / 10) * w * 0.05} ${w * 0.04}`} stroke="#8A715C" strokeWidth="5" />
        </g>
        {[[-0.7, 1], [-0.55, 0.8], [0.6, 1.1], [0.72, 0.9]].map(([d, k], i) => Array.from({ length: 5 }).map((_, j) => <path key={`${i}${j}`} d={`M${cx + w * d + j * 8} ${base}q${Math.sin(f / 14 + j + i) * 8} ${-w * 0.08 * k} ${Math.sin(f / 14 + j) * 14} ${-w * (0.12 + j * 0.015) * k}`} stroke="#4E6B3A" strokeWidth="4" fill="none" />))}
      </g>
    );
  }
  if (jenis === "perang") {
    // two crossed spears behind a round shield, a banner snapping in the wind
    const kibar = (k) => Math.sin(f / 6 + k) * 10;
    return (
      <g>{grad}
        {[-1, 1].map((s) => (
          <g key={s} transform={`translate(${cx} ${base - w * 0.32}) rotate(${s * 28})`}>
            <rect x={-5} y={-w * 0.5} width="10" height={w * 0.85} fill="#6B4A2E" />
            <path d={`M0 ${-w * 0.62}L${w * 0.035} ${-w * 0.5}H${-w * 0.035}Z`} fill="#C9CED6" stroke={t} strokeOpacity=".6" strokeWidth="2" />
            <circle cy={-w * 0.49} r={w * 0.015} fill="#B5543F" />
          </g>
        ))}
        <g transform={`translate(${cx} ${base - w * 0.26})`}>
          <circle r={w * 0.2} fill={`url(#${id})`} stroke="#D9A441" strokeWidth="6" />
          <circle r={w * 0.13} fill="none" stroke="#D9A441" strokeWidth="3" opacity=".7" />
          {Array.from({ length: 8 }).map((_, i) => <path key={i} d={`M0 ${-w * 0.05}L${w * 0.02} ${-w * 0.12}L0 ${-w * 0.19}L${-w * 0.02} ${-w * 0.12}Z`} fill="#D9A441" opacity=".8" transform={`rotate(${i * 45})`} />)}
          <circle r={w * 0.035} fill="#B5543F" />
        </g>
        <rect x={cx + w * 0.38} y={base - w * 0.62} width="8" height={w * 0.62} fill="#6B4A2E" />
        <path d={`M${cx + w * 0.38 + 8} ${base - w * 0.6}C${cx + w * 0.48} ${base - w * 0.62 + kibar(0)} ${cx + w * 0.56} ${base - w * 0.57 - kibar(1)} ${cx + w * 0.66} ${base - w * 0.6 + kibar(2)}L${cx + w * 0.62} ${base - w * 0.52 + kibar(2)}C${cx + w * 0.54} ${base - w * 0.5 - kibar(1)} ${cx + w * 0.46} ${base - w * 0.53 + kibar(0)} ${cx + w * 0.38 + 8} ${base - w * 0.5}Z`} fill="#C0392B" />
        <path d={`M${cx + w * 0.38 + 8} ${base - w * 0.55}C${cx + w * 0.48} ${base - w * 0.57 + kibar(0)} ${cx + w * 0.56} ${base - w * 0.52 - kibar(1)} ${cx + w * 0.64} ${base - w * 0.56 + kibar(2)}`} stroke="#F4F1EA" strokeWidth={w * 0.03} fill="none" />
      </g>
    );
  }
  if (jenis === "lontar") {
    // palm-leaf manuscripts fanned open on a low table, with a magnifying glass passing over the script
    const kaca = Math.sin(f / 40) * w * 0.25;
    return (
      <g>{grad}
        <rect x={cx - w * 0.5} y={base - w * 0.1} width={w} height={w * 0.04} fill={g} />
        {[-0.07, -0.18, -0.29, -0.4].map((y, i) => <rect key={`k${i}`} x={cx - w * 0.44 + (i % 2) * 6} y={base - w * 0.06} width={w * 0.04} height={w * 0.06} fill={gl} />)}
        {Array.from({ length: 6 }).map((_, i) => {
          const a = -10 + i * 4;
          return (
            <g key={i} transform={`translate(${cx} ${base - w * 0.12}) rotate(${a})`}>
              <rect x={-w * 0.45} y={-w * 0.06 - i * w * 0.012} width={w * 0.9} height={w * 0.07} rx={w * 0.02} fill={i % 2 ? "#D8B878" : "#E6C98C"} stroke="#8A6A3A" strokeWidth="2" />
              {Array.from({ length: 3 }).map((_, j) => <path key={j} d={`M${-w * 0.4} ${-w * 0.04 - i * w * 0.012 + j * w * 0.018}h${w * 0.8}`} stroke="#4A3420" strokeWidth="2.2" strokeDasharray="10 5 4 6" opacity=".75" />)}
              <circle cx={-w * 0.25} cy={-w * 0.025 - i * w * 0.012} r={w * 0.008} fill="#4A3420" />
              <circle cx={w * 0.25} cy={-w * 0.025 - i * w * 0.012} r={w * 0.008} fill="#4A3420" />
            </g>
          );
        })}
        <path d={`M${cx - w * 0.25} ${base - w * 0.2}C${cx - w * 0.3} ${base - w * 0.3} ${cx - w * 0.38} ${base - w * 0.28} ${cx - w * 0.42} ${base - w * 0.35}`} stroke="#B5543F" strokeWidth="4" fill="none" />
        <g transform={`translate(${cx + kaca} ${base - w * 0.3})`}>
          <circle r={w * 0.1} fill="#CFE6EE" opacity=".25" stroke="#D9A441" strokeWidth="8" />
          <path d={`M${-w * 0.05} ${-w * 0.05}A${w * 0.07} ${w * 0.07} 0 0 1 ${w * 0.03} ${-w * 0.07}`} stroke="#fff" strokeWidth="4" fill="none" opacity=".7" />
          <rect x={w * 0.065} y={w * 0.065} width={w * 0.03} height={w * 0.16} rx="6" fill="#6B4A2E" transform={`rotate(-45 ${w * 0.08} ${w * 0.08})`} />
        </g>
      </g>
    );
  }
  if (jenis === "kereta") {
    // ojan 27 Des: the old box train was "jelek bgt". An 1860s steam engine like those of the first Semarang line:
    // balloon funnel, long banded boiler, domes, cab with a lit window, cowcatcher, lamp, spoked wheels that turn with
    // their rods, and a tender with coal. It chugs, puffs and lets off steam at the cylinders.
    const X = (k) => cx + w * k, Y = (k) => base - w * k;
    const putar = f * 9;
    const bob = Math.abs(Math.sin(f / 4)) * 3;
    const roda = (k, rr, n) => (
      <g key={`w${k}`} transform={`translate(${X(k)} ${Y(rr)})`}>
        <circle r={w * rr} fill="#241C19" stroke={t} strokeOpacity=".5" strokeWidth="4" />
        <circle r={w * rr * 0.8} fill="none" stroke="#5A4638" strokeWidth={w * rr * 0.12} />
        <g transform={`rotate(${putar * (0.11 / rr)})`}>{Array.from({ length: n }).map((_, i) => <path key={i} d={`M0 0L0 ${-w * rr * 0.78}`} stroke="#7A6250" strokeWidth={w * 0.008} transform={`rotate(${(i * 360) / n})`} />)}</g>
        <circle r={w * rr * 0.18} fill="#8A715C" />
      </g>
    );
    const ang = (putar * (0.11 / 0.11) * Math.PI) / 180;
    const pin = (k) => [X(k) + Math.cos(ang) * w * 0.06, Y(0.11) + Math.sin(ang) * w * 0.06];
    const [p1x, p1y] = pin(-0.08), [p2x, p2y] = pin(0.16);
    return (
      <g>{grad}
        {/* rails and sleepers */}
        {Array.from({ length: 22 }).map((_, i) => <rect key={`s${i}`} x={cx - w * 0.75 + i * w * 0.07 - ((f * 3) % (w * 0.07))} y={base - 4} width={w * 0.035} height="14" fill="#3A2E2A" />)}
        <rect x={cx - w * 0.8} y={base - 8} width={w * 1.6} height="6" fill="#9A8E86" />
        <g transform={`translate(0 ${-bob})`}>
          {/* smoke from the funnel, drifting back */}
          {Array.from({ length: 10 }).map((_, i) => { const q = ((f * 1.4 + i * 18) % 180) / 180; return <circle key={`a${i}`} cx={X(-0.33) + q * w * 1.0} cy={Y(0.62) - q * w * 0.1 - Math.sin(q * 6 + i) * 8} r={w * (0.04 + q * 0.11)} fill={i % 2 ? "#E9E4DE" : "#CFC7BF"} opacity={(1 - q) * 0.85} />; })}
          {/* tender */}
          {sisi(`M${X(0.4)} ${Y(0.1)}V${Y(0.33)}H${X(0.7)}V${Y(0.1)}Z`)}
          <path d={`M${X(0.41)} ${Y(0.33)}Q${X(0.55)} ${Y(0.42)} ${X(0.69)} ${Y(0.33)}Z`} fill="#15100E" />
          {[0.45, 0.65].map((k) => roda(k, 0.055, 8))}
          {/* frame and cowcatcher */}
          <rect x={X(-0.48)} y={Y(0.13)} width={w * 0.84} height={w * 0.035} fill="#241C19" />
          <path d={`M${X(-0.48)} ${Y(0.13)}L${X(-0.6)} ${Y(0.01)}H${X(-0.46)}Z`} fill="#5A2A20" />
          {Array.from({ length: 5 }).map((_, i) => <path key={`c${i}`} d={`M${X(-0.48 - i * 0.022)} ${Y(0.13 - i * 0.024)}V${Y(0.01)}`} stroke="#2A1612" strokeWidth="3" />)}
          {/* boiler with brass bands */}
          {sisi(`M${X(-0.44)} ${Y(0.38)}H${X(0.14)}V${Y(0.16)}H${X(-0.44)}A${w * 0.03} ${w * 0.11} 0 0 1 ${X(-0.44)} ${Y(0.38)}Z`)}
          {[-0.36, -0.2, -0.04, 0.1].map((k, i) => <rect key={`b${i}`} x={X(k)} y={Y(0.38)} width={w * 0.012} height={w * 0.22} fill="#D9A441" opacity=".85" />)}
          <ellipse cx={X(-0.44)} cy={Y(0.27)} rx={w * 0.03} ry={w * 0.11} fill="#241C19" stroke="#D9A441" strokeWidth="3" />
          {/* balloon funnel, steam dome, sand dome */}
          <path d={`M${X(-0.35)} ${Y(0.38)}L${X(-0.345)} ${Y(0.5)}L${X(-0.4)} ${Y(0.6)}H${X(-0.27)}L${X(-0.315)} ${Y(0.5)}L${X(-0.31)} ${Y(0.38)}Z`} fill="#241C19" stroke={t} strokeOpacity=".5" strokeWidth="3" />
          <rect x={X(-0.405)} y={Y(0.615)} width={w * 0.14} height={w * 0.018} fill="#D9A441" />
          <path d={`M${X(-0.16)} ${Y(0.38)}Q${X(-0.16)} ${Y(0.46)} ${X(-0.12)} ${Y(0.465)}Q${X(-0.08)} ${Y(0.46)} ${X(-0.08)} ${Y(0.38)}Z`} fill="#D9A441" />
          <path d={`M${X(-0.0)} ${Y(0.38)}Q${X(0)} ${Y(0.44)} ${X(0.03)} ${Y(0.445)}Q${X(0.06)} ${Y(0.44)} ${X(0.06)} ${Y(0.38)}Z`} fill={g} />
          {/* lamp on the front with its glow */}
          <rect x={X(-0.47)} y={Y(0.44)} width={w * 0.05} height={w * 0.06} fill="#3A2E2A" />
          <circle cx={X(-0.445)} cy={Y(0.41)} r={w * 0.08} fill="#FFE7A0" opacity={0.25 + 0.1 * Math.sin(f / 5)} filter="blur(8px)" />
          <circle cx={X(-0.445)} cy={Y(0.41)} r={w * 0.016} fill="#FFF3C8" />
          {/* cab */}
          {sisi(`M${X(0.12)} ${Y(0.14)}V${Y(0.5)}H${X(0.38)}V${Y(0.14)}Z`)}
          <path d={`M${X(0.09)} ${Y(0.5)}H${X(0.41)}L${X(0.39)} ${Y(0.54)}H${X(0.11)}Z`} fill="#241C19" />
          <rect x={X(0.17)} y={Y(0.45)} width={w * 0.07} height={w * 0.09} rx="6" fill="#FFD27A" opacity={0.75 + 0.15 * Math.sin(f / 7)} />
          <rect x={X(0.27)} y={Y(0.45)} width={w * 0.07} height={w * 0.09} rx="6" fill="#FFD27A" opacity={0.6 + 0.15 * Math.sin(f / 9)} />
          {/* cylinder and its steam */}
          <rect x={X(-0.36)} y={Y(0.2)} width={w * 0.14} height={w * 0.07} rx="8" fill="#3A2E2A" stroke="#D9A441" strokeWidth="3" />
          {Array.from({ length: 5 }).map((_, i) => { const q = ((f * 2 + i * 36) % 180) / 180; return <circle key={`u${i}`} cx={X(-0.36) - q * w * 0.12} cy={Y(0.1) + q * w * 0.04} r={w * (0.02 + q * 0.05)} fill="#F2EEE8" opacity={(1 - q) * 0.6} />; })}
          {/* leading wheels, driving wheels and their rod */}
          {[-0.38, -0.27].map((k) => roda(k, 0.06, 8))}
          {[-0.08, 0.16].map((k) => roda(k, 0.11, 12))}
          <path d={`M${p1x} ${p1y}L${p2x} ${p2y}`} stroke="#B8B0A8" strokeWidth={w * 0.014} strokeLinecap="round" />
          <path d={`M${X(-0.22)} ${Y(0.165)}L${p1x} ${p1y}`} stroke="#9A9088" strokeWidth={w * 0.011} strokeLinecap="round" />
        </g>
      </g>
    );
  }
  return ( // gedung: an old colonial building with columns and a dome
    <g>{grad}
      {sisi(`M${cx - w * 0.5} ${base}V${base - w * 0.32}H${cx + w * 0.5}V${base}Z`)}
      {Array.from({ length: 8 }).map((_, i) => <rect key={i} x={cx - w * 0.44 + i * w * 0.125} y={base - w * 0.3} width={w * 0.04} height={w * 0.3} fill={t} opacity=".35" />)}
      {Array.from({ length: 7 }).map((_, i) => <path key={`w${i}`} d={`M${cx - w * 0.38 + i * w * 0.125} ${base - w * 0.04}V${base - w * 0.2}A${w * 0.032} ${w * 0.032} 0 0 1 ${cx - w * 0.316 + i * w * 0.125} ${base - w * 0.2}V${base - w * 0.04}Z`} fill={i === 3 ? "#FFD27A" : "#1E1714"} opacity={i === 3 ? 0.75 : 0.6} />)}
      <rect x={cx - w * 0.52} y={base - w * 0.33} width={w * 1.04} height={w * 0.018} fill={t} opacity=".4" />
      {sisi(`M${cx - w * 0.54} ${base - w * 0.32}L${cx} ${base - w * 0.46}L${cx + w * 0.54} ${base - w * 0.32}Z`)}
      {sisi(`M${cx - w * 0.14} ${base - w * 0.44}A${w * 0.14} ${w * 0.16} 0 0 1 ${cx + w * 0.14} ${base - w * 0.44}Z`)}
    </g>
  );
};

const Partikel = ({ jenis, f, c, motes, id }) => {
  if (jenis === "hujan") return <g opacity=".45">{motes.map(([x, y, rr, a, v], i) => { const yy = ((y + f * (18 + v * 10)) % 1200) - 60; return <path key={i} d={`M${x + yy * 0.15} ${yy}l${-8} ${-38 - rr * 6}`} stroke="#E6F0FF" strokeWidth={1 + rr * 0.3} />; })}</g>;
  if (jenis === "abu") return <g filter={`url(#${id}s)`}>{motes.map(([x, y, rr, a, v], i) => <rect key={i} x={x + Math.sin(f / 30 + a) * 40} y={((y + f * v * 1.3) % 1150) - 40} width={rr * 1.6} height={rr} fill="#D8D2CC" opacity={0.35 + 0.3 * Math.sin(f / 15 + a)} transform={`rotate(${f * 2 + a * 60} ${x} ${y})`} />)}</g>;
  if (jenis === "kunang") return <g style={{ mixBlendMode: "screen" }}>{motes.slice(0, 40).map(([x, y, rr, a], i) => <circle key={i} cx={x + Math.sin(f / 40 + a) * 60} cy={600 + (y % 480) + Math.cos(f / 35 + a) * 40} r={rr * 1.4} fill="#FFF3A0" opacity={Math.max(0, Math.sin(f / 12 + a * 3))} filter={`url(#${id}s)`} />)}</g>;
  if (jenis === "kelopak") return <g>{motes.slice(0, 36).map(([x, y, rr, a, v], i) => <ellipse key={i} cx={((x + f * (1 + v)) % 2050) - 60} cy={((y + f * v * 0.8 + Math.sin(f / 25 + a) * 30) % 1150) - 40} rx={rr * 2.2} ry={rr} fill="#F7C6CF" opacity=".7" transform={`rotate(${f * 3 + a * 50})`} style={{ transformBox: "fill-box", transformOrigin: "center" }} />)}</g>;
  return <g filter={`url(#${id}s)`} style={{ mixBlendMode: "screen" }}>{motes.map(([x, y, rr, a, v, z], i) => <circle key={i} cx={x + Math.sin(f / 50 + a) * 30} cy={((y - f * v) % 1150 + 1150) % 1150 - 40} r={rr * (z > 0.85 ? 3 : 1)} fill={c} opacity={(0.2 + 0.35 * Math.sin(f / 18 + a)) * (z > 0.85 ? 0.35 : 1)} />)}</g>;
};

// ojan 28 Des ("latarnya jga diganti2 dong jgn sama semua cma beda warna"): each code scene can bring its own scenery
// (sawah, hutan, desa, sungai, laut, candi, gunung, kota, padang) and time of day (pagi, siang, senja, malam), picked from
// its narration by pipeline/flat.py; the scene passes them down through this context
export const LatarCtx = React.createContext(null);
const PALET_WAKTU = { pagi: "biru", siang: "hijau", senja: "senja", malam: "malam", kemarau: "pasir" };

// a small house on stilts with a steep roof, smoke from the hearth
const Rumah = ({ x, y, s = 1, c, l, f, asap = true }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    {asap && Array.from({ length: 4 }).map((_, i) => { const q = ((f * 0.7 + i * 45) % 180) / 180; return <circle key={i} cx={30 + q * 60} cy={-150 - q * 120} r={10 + q * 26} fill={l} opacity={(1 - q) * 0.45} />; })}
    <rect x="-60" y="-20" width="8" height="20" fill={c} /><rect x="52" y="-20" width="8" height="20" fill={c} />
    <rect x="-66" y="-80" width="132" height="62" fill={c} />
    <rect x="-16" y="-62" width="22" height="44" fill={l} opacity=".35" />
    <path d="M-96 -78L0 -150L96 -78Z" fill={c} /><path d="M-96 -78L0 -150" stroke={l} strokeWidth="4" opacity=".6" />
  </g>
);

const RuangLukis = ({ palet = "senja", fx = 960, fy = 470, jauh = "gunung", seed = 3, depan = true, jenisDepan = "hutan" }) => {
  const f = useCurrentFrame();
  const ctx = React.useContext(LatarCtx) || {};
  const waktu = ctx.waktu || "";
  const malam = waktu === "malam";
  const p = PALET[PALET_WAKTU[waktu] || palet] || PALET.senja;
  const pem = ctx.pemandangan || "";
  if (jauh === "stupa" && gayaCandi() === "prambanan") jauh = "candi";
  const id = useId("rl");
  const r = rng(seed * 31 + palet.length);
  const motes = Array.from({ length: 70 }).map(() => [r() * 1920, r() * 1100, 1.5 + r() * 4.5, r() * 6.28, 0.2 + r() * 0.6, r()]);
  // ojan 27 Des ("latar flat bergerak2... biar tdk garing"): wind that comes in gusts, a camera that pans so the layers
  // slide past each other, birds, cloud shadows crossing the hills, fog that rolls, leaves that fall, grass in the wind
  const angin = 1 + 0.8 * Math.max(0, Math.sin(f / 70 + seed));
  const goyang = (a, k = 1) => (Math.sin(f / 22 + a) * 2.6 + Math.sin(f / 9 + a * 2) * 0.9) * k * angin;
  const arah = seed % 2 ? 1 : -1;
  const geser = (k) => Math.sin(f / 160) * 22 * k + f * 0.16 * k * arah;
  const dorong = 1.04 + f * 0.00018;  // slow camera push
  const sx = 1920 * RESEP.matahari, sy = 300 + (fy - 470) * 0.3;  // each episode keeps its sun on its own side
  const lapis = (i, y, amp, n) => bukit(y, amp, seed + i * 3, n);
  const L = (i, y, amp, n, k, isi) => (
    <g transform={`translate(${geser(k)} 0)`}>
      <path d={lapis(i, y, amp, n)} fill={`url(#${id}g${i})`} />
      <path d={lapis(i, y, amp, n).replace(/ V1100 H-60 Z$/, "")} stroke={p.rim} strokeWidth={2.5 + i * 0.6} fill="none" opacity={0.75 - i * 0.1} />
      {isi}
      <path d={lapis(i, y, amp, n)} fill={`url(#${id}t)`} opacity={0.18 + i * 0.04} />
    </g>
  );
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: p.bawah }}>
      <Svg>
        <defs>
          <linearGradient id={`${id}l`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={p.atas} /><stop offset=".62" stopColor={p.tengah} /><stop offset="1" stopColor={p.sil[0]} /></linearGradient>
          {p.sil.map((c, i) => (
            <linearGradient key={i} id={`${id}g${i}`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={c} /><stop offset="1" stopColor={p.sil[Math.min(i + 1, 4)]} /></linearGradient>
          ))}
          <radialGradient id={`${id}m`}><stop offset="0" stopColor="#fff" stopOpacity="1" /><stop offset=".12" stopColor={p.cahaya} stopOpacity=".95" /><stop offset=".35" stopColor={p.cahaya} stopOpacity=".35" /><stop offset="1" stopColor={p.cahaya} stopOpacity="0" /></radialGradient>
          <linearGradient id={`${id}k`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={p.kabut} stopOpacity="0" /><stop offset=".5" stopColor={p.kabut} stopOpacity=".55" /><stop offset="1" stopColor={p.kabut} stopOpacity="0" /></linearGradient>
          <filter id={`${id}b`} x="-30%" y="-10%" width="160%" height="120%"><feGaussianBlur stdDeviation="26" /></filter>
          <filter id={`${id}d`}><feGaussianBlur stdDeviation="7" /></filter>
          <filter id={`${id}s`}><feGaussianBlur stdDeviation="1.8" /></filter>
          {/* painted texture: fine noise laid over each layer */}
          <filter id={`${id}n`} x="0" y="0" width="100%" height="100%">
            <feTurbulence type="fractalNoise" baseFrequency={RESEP.butir} numOctaves="2" seed={seed} result="n" />
            <feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .9 0" />
          </filter>
          <pattern id={`${id}t`} width="12" height="12" patternUnits="userSpaceOnUse" patternTransform={`rotate(${RESEP.arsir})`}><path d="M0 6H12" stroke="#000" strokeWidth="1.2" opacity=".35" /></pattern>
          <radialGradient id={`${id}v`} cx="50%" cy="46%" r="75%"><stop offset=".45" stopColor="#000" stopOpacity="0" /><stop offset="1" stopColor="#000" stopOpacity=".6" /></radialGradient>
        </defs>
        <g transform={`translate(960 600) scale(${dorong}) translate(-960 -600)`}>
          <rect x="-100" y="-100" width="2120" height="1300" fill={`url(#${id}l)`} />
          {malam && Array.from({ length: 90 }).map((_, i) => { const q = rng(seed * 3 + i); const x = q() * 1920, y = q() * 560; return <circle key={`b${i}`} cx={x} cy={y} r={0.8 + q() * 2.2} fill="#fff" opacity={0.3 + 0.6 * Math.abs(Math.sin(f / (12 + (i % 7)) + i))} />; })}
          <circle cx={sx} cy={sy} r={malam ? 300 : 520} fill={`url(#${id}m)`} opacity={malam ? 0.55 : 1} />
          {malam && <><circle cx={sx} cy={sy} r={58} fill="#F4F1E6" /><circle cx={sx - 16} cy={sy - 10} r={10} fill="#D9D4C4" /><circle cx={sx + 18} cy={sy + 14} r={7} fill="#D9D4C4" /></>}
          {/* god rays from the sun */}
          {!malam && Array.from({ length: 9 }).map((_, i) => {
            const a = -70 + i * 17 + Math.sin(f / 80 + i) * 2;
            const o = 0.2 + 0.2 * Math.sin(f / 26 + i * 1.3);
            return <path key={i} d="M0 0L1500 -70L1500 70Z" transform={`translate(${sx} ${sy}) rotate(${a + 90})`} fill={p.cahaya} opacity={o} filter={`url(#${id}b)`} style={{ mixBlendMode: "screen" }} />;
          })}
          {[[300, 170, 1.2], [1100, 110, 0.9], [1700, 230, 1.4]].map(([x, y, k], i) => (
            <g key={i} opacity=".55"><Awan x={((x + f * (0.7 + i * 0.25)) % 2300) - 190} y={y} k={k} o={0.7} /></g>
          ))}
          {/* farthest: volcano or temple, almost the colour of the sky */}
          <g transform={`translate(${geser(0.15)} 0)`} opacity=".85">
            {(() => {
              const j = pem ? ({ sawah: "bukit", hutan: "bukit", desa: "bukit", sungai: "bukit", padang: "bukit" }[pem] || pem)
                : ["bukit", "sawah"].includes(jauh) && seed % 2 ? "bukit" : jauh === "candi" ? "candi" : RESEP.jauh;
              if (j === "candi") return <g>{[[460, 0.55], [1460, 0.6], [960, 0.9]].map(([x, k], i) => <SiluetCandi key={i} cx={x} base={700} w={720 * k} c={p.sil[0]} />)}</g>;
              if (j === "gunung") return <Gunung cx={720} base={720} w={980} c={p.sil[0]} l={p.rim} f={f} />;
              return <JauhLain jenis={j} c={p.sil[0]} l={p.rim} f={f} sw={sx} />;
            })()}
          </g>
          <Burung f={f} seed={seed} c={p.sil[3]} />
          <path d={kabut(600, 90, f * 0.9, seed)} fill={`url(#${id}k)`} />
          {pem === "laut" ? (
            <g>{/* open sea up to the horizon, sparkling, a sail far out */}
              <defs><linearGradient id={`${id}lt`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={p.atas} /><stop offset="1" stopColor={p.sil[3]} /></linearGradient></defs><rect x="-100" y="690" width="2120" height="420" fill={`url(#${id}lt)`} />
              <rect x="-100" y="690" width="2120" height="60" fill={p.cahaya} opacity=".18" />
              {Array.from({ length: 26 }).map((_, i) => <path key={i} d={`M${((i * 137 + f * (0.8 + (i % 4) * 0.3)) % 2300) - 160} ${705 + (i % 9) * 26}h${50 + (i % 5) * 34}`} stroke={p.rim} strokeWidth="2.5" opacity={0.25 + 0.35 * Math.abs(Math.sin(f / 20 + i))} />)}
              <g transform={`translate(${1500 + Math.sin(f / 80) * 30} 712)`} fill={p.sil[3]}><path d="M-40 0L-34 -10H34L44 0Z" /><path d="M-14 -10V-70L14 -18Z" /></g>
            </g>
          ) : L(1, 760, 130, 8, 0.35, null)}
          <path d={kabut(720, 80, -f * 1.3, seed + 1)} fill={`url(#${id}k)`} opacity=".8" />
          {L(2, pem === "laut" ? 930 : 850, pem === "laut" ? 60 : 110, 7, 0.6, (() => {
            if (pem === "hutan") return Array.from({ length: 11 }).map((_, i) => <Pohon key={i} x={60 + i * 180} y={870 + (i % 3) * 16} s={0.5 + (i % 4) * 0.08} c={p.sil[2]} l={p.rim} r={goyang(i, 0.6)} seed={seed + i} />);
            if (pem === "desa") return <>{[[330, 0.8], [700, 0.95], [1180, 0.85], [1560, 0.75]].map(([x, s], i) => <Rumah key={i} x={x} y={880 + (i % 2) * 14} s={s} c={p.sil[3]} l={p.rim} f={f + i * 30} asap={i % 2 === 0} />)}{[520, 960, 1380].map((x, i) => <Kelapa key={`k${i}`} x={x} y={880} s={0.5} c={p.sil[2]} r={goyang(i, 0.6)} />)}</>;
            if (pem === "sawah") return <>{Array.from({ length: 9 }).map((_, i) => { const y = 790 + i * 34; return <g key={i}><path d={`M-60 ${y}C400 ${y - 26 + (i % 2) * 18} 1300 ${y + 22} 1980 ${y - 10}`} stroke={p.rim} strokeWidth="3" fill="none" opacity=".55" /><path d={`M-60 ${y + 6}C400 ${y - 20 + (i % 2) * 18} 1300 ${y + 28} 1980 ${y - 4}`} stroke={p.tengah} strokeWidth="9" fill="none" opacity={0.25 + 0.1 * Math.sin(f / 30 + i)} /></g>; })}<Rumah x={1420} y={860} s={0.55} c={p.sil[3]} l={p.rim} f={f} />{[300, 1700].map((x, i) => <Kelapa key={i} x={x} y={880} s={0.55} c={p.sil[2]} r={goyang(i, 0.6)} />)}</>;
            if (pem === "sungai") return <>{(() => { const d = `M900 760C820 820 1100 860 980 920S640 1010 560 1120H1400C1340 1020 1220 960 1180 900S1040 800 1000 760Z`; return <><path d={d} fill={p.tengah} opacity=".75" />{Array.from({ length: 10 }).map((_, i) => { const q = ((f * 0.9 + i * 18) % 180) / 180; const y = 770 + q * 340; return <path key={i} d={`M${940 - q * 260 + (i % 3) * 40} ${y}h${30 + q * 120}`} stroke="#fff" strokeWidth={1.5 + q * 3} opacity={0.45 * (1 - Math.abs(q - 0.5) * 1.4)} />; })}</>; })()}{[250, 1650].map((x, i) => <Pohon key={i} x={x} y={880} s={0.55} c={p.sil[2]} l={p.rim} r={goyang(i, 0.6)} seed={seed + i} />)}</>;
            if (pem === "padang") return [420, 1500].map((x, i) => <Pohon key={i} x={x} y={870} s={0.45 + i * 0.1} c={p.sil[2]} l={p.rim} r={goyang(i, 0.6)} seed={seed + i} />);
            return [260, 640, 1320, 1690].map((x, i) => <Pohon key={i} x={x} y={860 + (i % 2) * 18} s={0.42 + (i % 3) * 0.07} c={p.sil[2]} l={p.rim} r={goyang(i, 0.6)} seed={seed + i} />);
          })())}
          <path d={kabut(840, 70, f * 1.8, seed + 2)} fill={`url(#${id}k)`} opacity=".55" />
          {/* shadows of passing clouds sliding over the land */}
          {[0, 1].map((i) => <ellipse key={`bk${i}`} cx={((f * (2.2 + i) + i * 1100 + seed * 90) % 2900) - 500} cy={820 + i * 90} rx={520} ry={90} fill="#000" opacity=".16" filter={`url(#${id}b)`} />)}
          {L(3, 950, 90, 6, 0.9, <>
            {[[140, 960, 0.75], [1820, 965, 0.85]].map(([x, y, s], i) => <Pohon key={i} x={x} y={y} s={s} c={p.sil[3]} l={p.rim} r={goyang(i + 2)} seed={seed + 9 + i} />)}
            {Array.from({ length: 70 }).map((_, i) => { const x = i * 29 - 40, y = 900 + Math.sin(i * 1.7 + seed) * 22 + 60, h = 26 + (i * 37 % 30); const b = Math.sin(f / 14 - i * 0.35) * 9 * angin; return <path key={`r${i}`} d={`M${x} ${y}Q${x + b * 0.4} ${y - h * 0.6} ${x + b} ${y - h}`} stroke={p.sil[3]} strokeWidth="3" fill="none" />; })}
          </>)}
          {/* leaves torn off by the wind */}
          {Array.from({ length: 12 }).map((_, i) => { const q = ((f * (0.9 + (i % 4) * 0.25) + i * 97) % 520) / 520; const x = ((i * 233 + f * (2 + (i % 3)) * arah) % 2100 + 2100) % 2100 - 90; return <ellipse key={`dn${i}`} cx={x + Math.sin(f / 15 + i) * 40} cy={-30 + q * 1150} rx="9" ry="4" fill={p.sil[3]} transform={`rotate(${f * (4 + i % 3) + i * 40} ${x} ${-30 + q * 1150})`} opacity=".8" />; })}
          <Partikel jenis={malam ? "kunang" : RESEP.partikel} f={f} c={p.cahaya} motes={motes} id={id} />
        </g>
        {/* nearest layer, out of focus like a lens */}
        {depan && (
          <g transform={`translate(${geser(1.6)} 0)`} filter={`url(#${id}d)`}>
            <path d="M-80 1100L-80 950C100 920 260 980 380 1060L420 1100Z" fill={p.sil[4]} />
            <path d="M2000 1100L2000 930C1840 910 1690 980 1580 1060L1540 1100Z" fill={p.sil[4]} />
            {jenisDepan === "kelapa" ? <Kelapa x={30} y={1130} s={1.6} c={p.sil[4]} r={goyang(0.4, 1.2)} /> : <Pohon x={-10} y={1140} s={1.5} c={p.sil[4]} l={p.sil[3]} r={goyang(0.4, 1.2)} seed={seed + 20} />}
            <Pakis x={1700} y={1120} s={1.5} c={p.sil[4]} r={goyang(2.2, 1.2)} />
          </g>
        )}
        <rect width="1920" height="1080" filter={`url(#${id}n)`} opacity=".14" />
        <rect width="1920" height="1080" fill={`url(#${id}v)`} />
      </Svg>
    </AbsoluteFill>
  );
};

const RuangDatar = ({ palet = "biru", fx = 960, fy = 470, jauh = "stupa", sinar = true, seed = 3, depan = true, jenisDepan = "kelapa" }) => {
  const f = useCurrentFrame();
  const p = PALET[palet] || PALET.biru;
  if (jauh === "stupa" && gayaCandi() === "prambanan") jauh = "candi";  // no Borobudur bell stupas in a Prambanan video
  const id = useId("ru");
  const r = rng(seed * 31 + palet.length);
  const motes = Array.from({ length: 46 }).map(() => [r() * 1920, r() * 1100, 2 + r() * 5, r() * 6.28, 0.3 + r() * 0.7]);
  const goyang = (a, k = 1) => Math.sin(f / 34 + a) * 1.4 * k;
  const geser = (k) => Math.sin(f / 200) * 10 * k;  // slow parallax drift, nearer layers move more
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <Svg>
        <defs>
          <linearGradient id={`${id}l`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor={p.atas} /><stop offset=".55" stopColor={p.tengah} /><stop offset="1" stopColor={p.bawah} />
          </linearGradient>
          <linearGradient id={`${id}s`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={p.cahaya} stopOpacity=".55" /><stop offset="1" stopColor={p.cahaya} stopOpacity="0" /></linearGradient>
          <linearGradient id={`${id}h`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={p.tengah} stopOpacity="0" /><stop offset="1" stopColor={p.tengah} stopOpacity={SUASANA === "gelap" ? 0.6 : 0.22} /></linearGradient>
          <filter id={`${id}b`} x="-30%" y="-10%" width="160%" height="120%"><feGaussianBlur stdDeviation="22" /></filter>
          <filter id={`${id}m`}><feGaussianBlur stdDeviation="1.6" /></filter>
          <radialGradient id={`${id}v`} cx="50%" cy="46%" r="75%"><stop offset=".5" stopColor="#000" stopOpacity="0" /><stop offset="1" stopColor="#000" stopOpacity={SUASANA === "gelap" ? 0.62 : 0.22} /></radialGradient>
        </defs>
        <rect width="1920" height="1080" fill={`url(#${id}l)`} />
        <Cahaya x={fx} y={fy} r={760} c={p.cahaya} o={SUASANA === "gelap" ? 0.42 : 0.3} />
        {sinar && [[-260, 160], [140, 120], [560, 190], [1060, 140], [1480, 170], [1840, 130]].map(([x, w], i) => {
          const o = (0.35 + 0.25 * Math.sin(f / 45 + i * 1.7)) * (SUASANA === "gelap" ? 1 : 0.5);
          const x2 = x + 260 + Math.sin(f / 90 + i) * 30;
          return <path key={i} d={`M${x} -40L${x + w} -40L${x2 + w * 2.2} 1100L${x2} 1100Z`} fill={`url(#${id}s)`} opacity={o} filter={`url(#${id}b)`} />;
        })}
        {p.awan && [[260, 150, 1.1], [980, 90, 0.8], [1640, 190, 1.3], [620, 280, 0.6]].map(([x, y, k], i) => (
          <Awan key={i} x={((x + f * (0.25 + i * 0.08)) % 2300) - 190} y={y} k={k} o={0.85} />
        ))}
        {/* far layer, faded into the sky */}
        <g transform={`translate(${geser(0.3)} 0)`} opacity=".72">
          {jauh === "gunung" && <path d="M-60 760L420 420L560 450L760 330L980 470L1260 380L1520 520L1980 470V1100H-60Z" fill={p.sil[0]} />}
          <path d={bukit(780, 120, seed)} fill={p.sil[0]} />
          {jauh === "candi" && <SiluetCandi cx={1180} base={780} w={820} c={p.sil[0]} />}
          {jauh === "sawah" && Array.from({ length: 7 }).map((_, i) => <path key={i} d={`M-60 ${700 + i * 26}C400 ${680 + i * 30} 1200 ${715 + i * 22} 1980 ${690 + i * 28}`} stroke={p.cahaya} strokeWidth="3" fill="none" opacity={0.35 - i * 0.03} />)}
          {jauh === "stupa" && [260, 1640].map((x, i) => <g key={i} opacity=".9"><Bel x={x} yb={700 + i * 14} s={46 - i * 6} c={p.sil[0]} c2={p.sil[0]} /></g>)}
          {jauh !== "gunung" && [180, 520, 1420, 1760].map((x, i) => <Kelapa key={i} x={x} y={760 + (i % 2) * 20} s={0.55 + (i % 3) * 0.1} c={p.sil[0]} r={goyang(i, 0.6)} />)}
        </g>
        <rect y="560" width="1920" height="520" fill={`url(#${id}h)`} />
        {/* middle layer */}
        <g transform={`translate(${geser(0.7)} 0)`}>
          <path d={bukit(900, 110, seed + 5, 7)} fill={p.sil[1]} />
          <Pakis x={120} y={900} s={0.9} c={p.sil[1]} r={goyang(1)} />
          <Pakis x={1800} y={905} s={1.05} c={p.sil[1]} r={goyang(2)} />
          <Batu x={1560} y={910} s={0.7} c={p.sil[1]} />
        </g>
        {/* floating motes, lit by the glow */}
        <g filter={`url(#${id}m)`}>
          {motes.map(([x, y, rr, a, v], i) => (
            <circle key={i} cx={x + Math.sin(f / 50 + a) * 30} cy={((y - f * v * 0.9) % 1150 + 1150) % 1150 - 40} r={rr} fill={p.cahaya} opacity={0.25 + 0.3 * Math.sin(f / 18 + a)} />
          ))}
        </g>
        {/* near silhouettes at the edges, darkest */}
        {depan && jenisDepan === "reruntuhan" && (
          <g transform={`translate(${geser(1.4)} 0)`}>
            <path d="M-60 1100L-60 980L420 1000L520 1100Z" fill={p.sil[2]} />
            {[[40, 990, 160, 70], [150, 930, 120, 64], [230, 990, 140, 70], [1660, 980, 170, 80], [1780, 910, 140, 74], [1560, 1040, 180, 60]].map(([x, y, w, h], i) => <rect key={i} x={x} y={y} width={w} height={h} rx="6" fill={p.sil[2]} transform={`rotate(${(i % 3 - 1) * 4} ${x} ${y})`} />)}
            <g transform="translate(1820 910)"><path d="M-90 0C-90 -80 -50 -130 0 -136C50 -130 90 -80 90 0Z" fill={p.sil[2]} /><rect x="-12" y="-190" width="24" height="60" fill={p.sil[2]} /></g>
            <path d="M1500 1100L1520 1030L1980 1000L1980 1100Z" fill={p.sil[2]} />
          </g>
        )}
        {depan && jenisDepan === "hutan" && (
          <g transform={`translate(${geser(1.4)} 0)`}>
            {[[-40, 1110, 1.6, 30], [120, 1120, 1.2, 60], [1840, 1110, 1.5, -40], [1700, 1130, 1.1, -70]].map(([x, y, sc, r0], i) => (
              <g key={i} transform={`translate(${x} ${y}) rotate(${r0 + goyang(i, 1.4)}) scale(${sc})`} fill={p.sil[2]}>
                <path d="M0 0C-40 -120 -30 -260 20 -380C50 -260 60 -120 0 0Z" /><path d="M0 0C60 -100 160 -160 280 -170C190 -110 100 -50 0 0Z" /><path d="M0 0C-70 -80 -190 -110 -300 -100C-200 -60 -100 -20 0 0Z" />
              </g>
            ))}
            <path d="M-60 1100L-60 1010C120 990 300 1030 420 1100Z" fill={p.sil[2]} />
            <path d="M1980 1100L1980 1000C1800 990 1640 1040 1540 1100Z" fill={p.sil[2]} />
          </g>
        )}
        {depan && jenisDepan === "kelapa" && (
          <g transform={`translate(${geser(1.4)} 0)`}>
            <path d="M-60 1100L-60 960C80 930 220 980 330 1040L380 1100Z" fill={p.sil[2]} />
            <path d="M1980 1100L1980 940C1840 920 1700 980 1600 1050L1560 1100Z" fill={p.sil[2]} />
            <Kelapa x={40} y={1120} s={1.5} c={p.sil[2]} r={goyang(0.4, 1.2)} />
            <Pakis x={330} y={1100} s={1.25} c={p.sil[2]} r={goyang(1.2, 1.2)} />
            <Pakis x={1640} y={1110} s={1.4} c={p.sil[2]} r={goyang(2.2, 1.2)} />
            <Batu x={1830} y={1090} s={0.9} c={p.sil[2]} />
          </g>
        )}
        <rect width="1920" height="1080" fill={`url(#${id}v)`} />
      </Svg>
    </AbsoluteFill>
  );
};

/* a small red label with white text */
export const Label = ({ children, x, y, s = 34, o = 1, style }) => (
  <div style={{ position: "absolute", left: x, top: y, background: MERAH, color: "#fff", fontFamily: PJ, fontWeight: 800, fontSize: s, padding: `${s * 0.22}px ${s * 0.5}px ${s * 0.28}px`, whiteSpace: "nowrap", borderRadius: 6, boxShadow: "0 8px 20px rgba(0,0,0,.28)", opacity: o, ...style }}>{children}</div>
);

/* a huge title that sits behind the object, light and see-through */
export const JudulBelakang = ({ teks, y = 120, c = "#fff", ukuran = 190, atas }) => {
  const f = useCurrentFrame();
  const q = clamp(sp(f, 2, { damping: 16 }));
  return (
    <div style={{ position: "absolute", left: 60, right: 60, top: y, textAlign: "center", transform: `translateY(${(1 - q) * 60}px)`, opacity: q }}>
      {atas && <div style={{ fontFamily: PJ, fontWeight: 800, fontSize: 52, color: c, opacity: 0.9, letterSpacing: 1, textTransform: "uppercase", textShadow: bayangTeks(c, 0.8) }}>{atas}</div>}
      <div style={{ fontFamily: PJ, fontWeight: 800, fontSize: teks.length > 16 ? ukuran * 0.62 : teks.length > 10 ? ukuran * 0.8 : ukuran, lineHeight: 0.95, color: c, opacity: SUASANA === "lukis" ? 0.92 : SUASANA !== "terang" || !/^#(0|1|2|3)/i.test(c) ? 0.62 : 0.8, letterSpacing: -2, textTransform: "uppercase", textShadow: bayangTeks(c, 0.8) }}>{teks}</div>
    </div>
  );
};

/* a front title: white, bold, with a soft shadow, words light up one by one */
export const JudulDepan = ({ teks, sorot, x = 90, y = 200, w = 1000, ukuran = 96, c = "#fff" }) => {
  const f = useCurrentFrame();
  const kata = (teks || "").split(" ");
  const so = (sorot || "").toLowerCase();
  const u = teks.length > 26 ? ukuran * 0.72 : teks.length > 16 ? ukuran * 0.86 : ukuran;
  return (
    <div style={{ position: "absolute", left: x, top: y, width: w, fontFamily: PJ, fontWeight: 800, fontSize: u, lineHeight: 1.02, color: c, letterSpacing: -2, textTransform: "uppercase", textShadow: bayangTeks(c) }}>
      {kata.map((k, i) => <span key={i} style={{ color: so && k.toLowerCase().includes(so) ? (/^#(0|1|2|3)/i.test(c) ? MERAH : "#FFD35A") : undefined, opacity: clamp(ss(6 + i * 4, 12 + i * 4, f) * 1.2) }}>{k} </span>)}
    </div>
  );
};
