// Cinematic flat look for the long videos (ojan 26 Des, from a reference he sent: "berlapis, cahaya, bayangan").
// Only the way of drawing is taken, no characters or assets: a light-top dark-bottom gradient, a glow behind the one
// object in focus, light shafts from above, 2-3 silhouette layers that fade with distance, floating motes, dark
// foreground silhouettes at the edges and a heavy vignette. Each scene keeps to one palette plus a red accent.
import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { Awan, Bel, gayaCandi, PJ, rng, sp, ss, clamp, SiluetHindu, Svg } from "./Borobudur";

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
export const PALET = { ...PALET_TERANG };
let SUASANA = "terang";
export const aturSuasana = (s) => { SUASANA = s === "gelap" ? "gelap" : "terang"; Object.assign(PALET, SUASANA === "gelap" ? PALET_GELAP : PALET_TERANG); };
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
export const Ruang = ({ palet = "biru", fx = 960, fy = 470, jauh = "stupa", sinar = true, seed = 3, depan = true, jenisDepan = "kelapa" }) => {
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
      <div style={{ fontFamily: PJ, fontWeight: 800, fontSize: teks.length > 16 ? ukuran * 0.62 : teks.length > 10 ? ukuran * 0.8 : ukuran, lineHeight: 0.95, color: c, opacity: SUASANA === "gelap" || !/^#(0|1|2|3)/i.test(c) ? 0.62 : 0.8, letterSpacing: -2, textTransform: "uppercase", textShadow: bayangTeks(c, 0.8) }}>{teks}</div>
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
