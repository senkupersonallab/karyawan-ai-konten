// Flat-design sample scenes for the long Borobudur video (16:9), drawn in code like the Tambora sample:
// no outside photos, slim Diki as host. Four scenes for ojan to judge the look from stills.
import React from "react";
import { AbsoluteFill, Img, spring, staticFile, useCurrentFrame } from "remotion";
import { candiHindu } from "./candiHindu";
import "@fontsource/anton/latin-400.css";
import "@fontsource/bangers/latin-400.css";
import "@fontsource/share-tech-mono/latin-400.css";
import "@fontsource/plus-jakarta-sans/latin-500.css";
import "@fontsource/plus-jakarta-sans/latin-700.css";
import "@fontsource/plus-jakarta-sans/latin-800.css";

export const W = 1920, H = 1080;
export const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
export const lerp = (a, b, t) => a + (b - a) * t;
export const ss = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const sp = (f, d = 0, c = {}) => spring({ frame: f - d, fps: 30, config: { damping: 12, ...c } });
export const rng = (s) => { let a = (Math.imul(s + 1, 2654435761)) >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };

// warm palette for history (same as the Tambora sample)
export const PJ = "'Plus Jakarta Sans'", K = "#2B1B24", KR = "#FFF1D6", ORA = "#F9A03F", BATA = "#C9402E", EMAS = "#FFC94A";
export const BATU = "#9A8A78", BATU2 = "#7C6D5E", BATU3 = "#B5A692", GELAP = "#5E5146";
export const TS = { textShadow: "0 6px 16px rgba(90,40,20,.22)" }, BS = { boxShadow: "0 8px 18px rgba(90,30,10,.28)" };

export const Svg = ({ children, style }) => <svg viewBox={`0 0 ${W} ${H}`} width={W} height={H} style={{ position: "absolute", left: 0, top: 0, ...style }}>{children}</svg>;
export const T = ({ x, y, s = 60, w = 800, c = K, children, style }) => (
  <div style={{ position: "absolute", left: x, top: y, fontFamily: PJ, fontWeight: w, fontSize: s, color: c, lineHeight: 1, whiteSpace: "pre", ...style }}>{children}</div>
);
export const DS = ({ id, dx = 8, dy = 12, b = 8, o = 0.28, c = "#3A1A10" }) => (
  <filter id={id} x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx={dx} dy={dy} stdDeviation={b} floodColor={c} floodOpacity={o} /></filter>
);

/* ---------- shared pieces ---------- */
const RASIO = { sapa: 1200 / 640, tunjuk: 1200 / 672, kaget: 1200 / 704, pikir: 1200 / 575 };
export const Diki = ({ x, bawah, t, pose, balik, masuk = 0 }) => {
  const f = useCurrentFrame();
  const m = clamp(sp(f, masuk, { damping: 13 }));
  const b = Math.sin(f / 9) * 6;
  const w = t / RASIO[pose];
  return (
    <div style={{ position: "absolute", left: x - w / 2, top: bawah - t + b * 0.6 + (1 - m) * 80, width: w, height: t, opacity: clamp(m * 2) }}>
      <div style={{ position: "absolute", left: w * 0.14, right: w * 0.14, bottom: -14, height: 28, borderRadius: "50%", background: "#3A1A10", opacity: 0.22 }} />
      <Img src={staticFile(`diki-ramping/${pose}.webp`)} style={{ width: "100%", height: "100%", transform: balik ? "scaleX(-1)" : undefined, filter: "drop-shadow(10px 14px 10px rgba(58,26,16,.25))" }} />
    </div>
  );
};

const Bab = ({ no, nama, gelap }) => (
  <div style={{ position: "absolute", right: 40, top: 40, display: "flex", borderRadius: 40, overflow: "hidden", fontFamily: PJ, fontWeight: 800, fontSize: 30, lineHeight: 1, boxShadow: "0 4px 18px rgba(0,0,0,.25)" }}>
    <div style={{ background: gelap ? "#111" : "#fff", color: gelap ? "#fff" : "#111", padding: "13px 14px 15px 22px" }}>{no}</div>
    <div style={{ background: gelap ? "#fff" : "#111", color: gelap ? "#111" : "#fff", padding: "13px 24px 15px 16px", fontWeight: 700 }}>{nama}</div>
  </div>
);

const Subtitle = ({ teks }) => (
  <div style={{ position: "absolute", left: 0, right: 0, bottom: 46, display: "flex", justifyContent: "center" }}>
    <div style={{ background: "rgba(30,20,26,.88)", color: "#fff", fontFamily: PJ, fontWeight: 700, fontSize: 44, padding: "14px 30px 18px", borderRadius: 16, maxWidth: 1400, textAlign: "center", lineHeight: 1.25 }}>{teks}</div>
  </div>
);

export const Bel = ({ x, yb, s, c = BATU, c2 = BATU2, menara = true }) => (
  <g>
    <path d={`M${x - s} ${yb}C${x - s} ${yb - s * 1.15} ${x - s * 0.62} ${yb - s * 1.55} ${x} ${yb - s * 1.55}C${x + s * 0.62} ${yb - s * 1.55} ${x + s} ${yb - s * 1.15} ${x + s} ${yb}Z`} fill={c} />
    <path d={`M${x} ${yb - s * 1.55}C${x + s * 0.62} ${yb - s * 1.55} ${x + s} ${yb - s * 1.15} ${x + s} ${yb}H${x + s * 0.2}C${x + s * 0.35} ${yb - s * 0.8} ${x + s * 0.2} ${yb - s * 1.3} ${x} ${yb - s * 1.55}Z`} fill={c2} />
    <rect x={x - s * 1.08} y={yb - s * 0.12} width={s * 2.16} height={s * 0.18} fill={c2} />
    {menara && <><rect x={x - s * 0.28} y={yb - s * 1.85} width={s * 0.56} height={s * 0.34} fill={c} /><path d={`M${x - s * 0.13} ${yb - s * 1.85}L${x} ${yb - s * 2.6}L${x + s * 0.13} ${yb - s * 1.85}Z`} fill={c2} /></>}
  </g>
);

// which temple the drawn scenes show (ojan 27 Des: the Prambanan video showed Borobudur): set once per render from props
let GAYA_CANDI = "borobudur";
export const aturCandi = (g) => { GAYA_CANDI = g === "prambanan" ? "prambanan" : "borobudur"; };
export const gayaCandi = () => GAYA_CANDI;
const WARNA_CANDI = { a: BATU, b: BATU2, c: BATU3, g: GELAP };
const CandiHinduSvg = ({ cx, base, w, f, naik, warna }) => (
  <g>{candiHindu(cx, base, w).map((s, i) => {
    const muncul = ss(naik + s.d0, naik + s.d0 + 16, f);
    const c = warna || WARNA_CANDI[s.c];
    const tr = `translate(0 ${(1 - muncul) * 40})`;
    return s.t === "rect"
      ? <rect key={i} x={s.x} y={s.y} width={s.w} height={s.h} fill={c} opacity={muncul} transform={tr} />
      : <path key={i} d={s.d} fill={c} opacity={muncul} transform={tr} />;
  })}</g>
);
export const SiluetHindu = ({ cx, base, w, c }) => <CandiHinduSvg cx={cx} base={base} w={w} f={999} naik={0} warna={c} />;

// Borobudur seen from the side: six square terraces with niches, three round terraces with small stupas, the main stupa
// (or, in a Prambanan video, the Hindu temple group from candiHindu.js)
export const Candi = ({ cx, base, w, f = 999, naik = 0 }) => {
  if (GAYA_CANDI === "prambanan") return <CandiHinduSvg cx={cx} base={base} w={w * 0.9} f={f} naik={naik} />;
  const parts = [];
  let y = base;
  const tinggi = [0.07, 0.05, 0.048, 0.046, 0.044, 0.042];
  tinggi.forEach((h, i) => {
    const tw = w * (1 - i * 0.075), th = w * h;
    const muncul = ss(naik + i * 6, naik + i * 6 + 16, f);
    parts.push(
      <g key={`k${i}`} opacity={muncul} transform={`translate(0 ${(1 - muncul) * 40})`}>
        <rect x={cx - tw / 2} y={y - th} width={tw} height={th} fill={BATU} />
        <rect x={cx} y={y - th} width={tw / 2} height={th} fill={BATU2} />
        <rect x={cx - tw / 2 - 6} y={y - th} width={tw + 12} height={th * 0.16} fill={BATU3} />
        {i > 0 && Array.from({ length: Math.floor(tw / 70) }).map((_, k, arr) => {
          const nx = cx - tw / 2 + (k + 0.5) * (tw / arr.length);
          return <path key={k} d={`M${nx - 11} ${y - th * 0.2}V${y - th * 0.62}Q${nx} ${y - th * 0.95} ${nx + 11} ${y - th * 0.62}V${y - th * 0.2}Z`} fill={GELAP} opacity={0.55} />;
        })}
        {i === 0 && <rect x={cx - tw / 2} y={y - th * 0.55} width={tw} height={th * 0.1} fill={GELAP} opacity={0.25} />}
      </g>,
    );
    y -= th;
  });
  [9, 7, 5].forEach((n, j) => {
    const tw = w * (0.5 - j * 0.09), th = w * 0.03, s = w * 0.026;
    const muncul = ss(naik + 40 + j * 6, naik + 56 + j * 6, f);
    parts.push(
      <g key={`b${j}`} opacity={muncul} transform={`translate(0 ${(1 - muncul) * 40})`}>
        <rect x={cx - tw / 2} y={y - th} width={tw} height={th} fill={BATU} />
        <rect x={cx} y={y - th} width={tw / 2} height={th} fill={BATU2} />
        {Array.from({ length: n }).map((_, k) => <Bel key={k} x={cx - tw / 2 + s * 1.2 + k * ((tw - s * 2.4) / (n - 1))} yb={y - th} s={s} />)}
      </g>,
    );
    y -= th;
  });
  const muncul = ss(naik + 62, naik + 80, f);
  parts.push(<g key="u" opacity={muncul} transform={`translate(0 ${(1 - muncul) * 40})`}><Bel x={cx} yb={y} s={w * 0.075} /></g>);
  return <g>{parts}</g>;
};

export const Awan = ({ x, y, k = 1, c = "#fff", o = 1 }) => (
  <g transform={`translate(${x} ${y}) scale(${k})`} opacity={o}>
    <g fill="#B9784A" opacity=".22" transform="translate(10 12)"><rect x="-130" y="0" width="260" height="56" rx="28" /><rect x="-72" y="-46" width="150" height="84" rx="42" /></g>
    <g fill={c}><rect x="-130" y="0" width="260" height="56" rx="28" /><rect x="-72" y="-46" width="150" height="84" rx="42" /></g>
  </g>
);
export const Palem = ({ x, y, s = 1, r = 0 }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <path d="M-15 0C-6-120 10-230 60-330L82-322C44-226 30-110 24 0Z" fill="#6B3B2E" />
    <g transform={`translate(70 -330) rotate(${r})`}>{[-172, -140, -100, -62, -28, 8].map((a, i) => <path key={i} transform={`rotate(${a})`} d="M0 0C50-46 130-52 196 8C130-8 60 6 0 0Z" fill={i % 2 ? "#5E7A33" : "#46602A"} />)}</g>
  </g>
);

/* ---------- 1. KINETIC: "putih telur?" crossed out (hook) ---------- */
export const B1 = ({ polos }) => {
  const f = useCurrentFrame();
  const q = sp(f, 4, { damping: 13 }), telur = sp(f, 14, { damping: 10 }), coret = ss(48, 70, f), b = sp(f, 74, { damping: 15 });
  const retak = ss(60, 80, f);
  return (
    <AbsoluteFill style={{ background: "#3A1418", overflow: "hidden" }}>
      <AbsoluteFill style={{ background: "radial-gradient(circle at 76% 37%, #E2574A 0%, #9E2B2A 30%, #4A1519 65%, #1E0A0D 100%)" }} />
      <Svg>
        {Array.from({ length: 18 }).map((_, i) => { const a = i / 18 * 6.283 + f * 0.004; return <path key={i} d={`M1460 380L${1460 + 1600 * Math.cos(a)} ${380 + 1600 * Math.sin(a)}L${1460 + 1600 * Math.cos(a + 0.16)} ${380 + 1600 * Math.sin(a + 0.16)}Z`} fill="#FFD9B0" opacity=".06" />; })}
        <g opacity=".22"><Candi cx={1460} base={1080} w={900} /></g>
        <g transform={`translate(1460 400) scale(${0.4 + 0.6 * telur}) rotate(${-8 + Math.sin(f / 10) * 3})`}>
          <ellipse cx="12" cy="24" rx="190" ry="240" fill="#7E2418" opacity=".45" />
          {/* the egg splits open along a jagged line: an empty shell, nothing inside to glue stones */}
          <g transform={`translate(0 ${retak * 60}) rotate(${retak * 6})`}>
            <path d="M-190 0C-190 150 -100 240 0 240C100 240 190 150 190 0L130 40L80 -10L30 45L-20 -5L-70 40L-120 -8Z" fill="#FFF8EC" />
            <path d="M-150 30L-120 -8L-70 40L-20 -5L30 45L80 -10L130 40L160 18C120 60 -110 70 -150 30Z" fill="#E9DCC6" />
          </g>
          <g transform={`translate(${retak * -40} ${retak * -90}) rotate(${retak * -22})`}>
            <path d="M-190 0C-190 -150 -100 -240 0 -240C100 -240 190 -150 190 0L130 40L80 -10L30 45L-20 -5L-70 40L-120 -8Z" fill="#FFF8EC" />
            <ellipse cx="-70" cy="-120" rx="36" ry="62" fill="#fff" />
          </g>
        </g>
        <g fontFamily="Anton" fontSize="300" transform={`translate(0 ${(1 - q) * 360})`}>
          <text x="112" y="496" fill="#7E2418" opacity=".55">PUTIH</text><text x="100" y="480" fill={KR}>PUTIH</text>
          <text x="112" y="776" fill="#7E2418" opacity=".55">TELUR?</text><text x="100" y="760" fill={KR}>TELUR<tspan fill={EMAS}>?</tspan></text>
          <path d={`M60 720L${60 + coret * 960} ${720 - coret * 560}`} stroke={K} strokeWidth="34" strokeLinecap="round" />
        </g>
        <defs><DS id="dsb1" dx={0} dy={18} b={14} o={0.45} c="#1A0A08" /></defs>
        <g transform={`translate(${(1 - b) * -2300} 0) rotate(-2.5 960 860)`} filter="url(#dsb1)">
          <rect x="-60" y="790" width="1440" height="130" fill={K} />
          <text x="100" y="890" fontFamily="Anton" fontSize="90" fill={KR} letterSpacing="4">TANPA <tspan fill={EMAS}>PEREKAT</tspan> SAMA SEKALI</text>
        </g>
      </Svg>
      <Diki x={1660} bawah={1060} t={560} pose="kaget" masuk={66} />
      {!polos && <Subtitle teks="Kenyataannya, tidak ada perekat sama sekali." />}
    </AbsoluteFill>
  );
};

/* ---------- 2. FLAT: Borobudur on its hill, mountains and morning mist, Diki says hello ---------- */
export const B2 = ({ polos }) => {
  const f = useCurrentFrame();
  const t1 = sp(f, 70, { damping: 14 }), ukur = ss(95, 125, f);
  return (
    <AbsoluteFill style={{ background: "#FFD79A", overflow: "hidden" }}>
      <Svg>
        {[560, 430, 310].map((r, i) => <circle key={i} cx="1480" cy="360" r={r * sp(f, 0, { damping: 16 })} fill={["#FFE0AE", "#FFE9C4", "#FFF1D6"][i]} />)}
        <circle cx="1480" cy="360" r="150" fill={ORA} />
        <Awan x={330 + f * 0.4} y={210} k={0.75} c="#FFF6E6" /><Awan x={1820 - f * 0.3} y={150} k={0.6} c="#FFF1D6" />
        {/* Merbabu (left) and Merapi (right) with a little smoke */}
        <path d="M-40 760L330 360L470 430L760 760Z" fill="#B98D6B" /><path d="M330 360L470 430L760 760H420L360 560Z" fill="#9E7558" />
        <path d="M1180 760L1560 300L1610 316L1660 296L2000 760Z" fill="#A86D55" /><path d="M1610 316L1660 296L2000 760H1700L1640 520Z" fill="#8A5644" />
        {[[1612, 270, 34], [1640, 220, 44], [1600, 168, 38], [1660, 120, 50]].map(([a, b, r], i) => <circle key={i} cx={a + Math.sin(f / 16 + i) * 6} cy={b - f * 0.12} r={r * sp(f, 10 + i * 3)} fill="#FFF6E6" opacity=".9" />)}
        <path d="M-20 790C300 700 620 760 960 700S1600 730 1940 790V1100H-20Z" fill="#7FA45A" />
        <path d="M560 830C700 690 1220 690 1360 830Z" fill="#6A8F48" />
        <Candi cx={960} base={830} w={760} f={f} naik={6} />
        {[0, 1, 2].map((i) => <rect key={i} x={-400 + ((f * (0.8 + i * 0.3) + i * 700) % 2700)} y={700 + i * 60} width={900} height={46} rx={23} fill="#fff" opacity={0.42 - i * 0.08} />)}
        <path d="M-20 900C400 850 800 910 1200 880S1700 870 1940 900V1100H-20Z" fill="#92A64A" />
        {[930, 975, 1025].map((y, i) => <path key={i} d={`M-20 ${y}C400 ${y - 46} 800 ${y + 12} 1200 ${y - 16}S1700 ${y - 26} 1940 ${y}`} stroke="#7A8C36" strokeWidth="7" fill="none" />)}
        <Palem x={1640} y={1000} s={1.1} r={Math.sin(f / 20) * 3} /><Palem x={1790} y={1050} s={0.9} r={12 + Math.sin(f / 18) * 3} />
        <g opacity={ukur}>
          <path d={`M${960 - 380} 856V884M${960 + 380} 856V884M${960 - 380} 870H${960 - 380 + ukur * 760}`} stroke={K} strokeWidth="6" />
          <rect x="840" y="886" width="240" height="58" rx="14" fill="#fff" stroke={K} strokeWidth="5" />
          <text x="960" y="928" textAnchor="middle" fontFamily={PJ} fontWeight="800" fontSize="36" fill={BATA}>± 123 m</text>
        </g>
      </Svg>
      <Diki x={250} bawah={1060} t={560} pose="sapa" masuk={20} />
      <T x={96} y={92 + (1 - t1) * -200} s={40} w={700} c="#fff" style={{ ...BS, background: BATA, padding: "14px 26px 17px", borderRadius: 14, opacity: clamp(t1) }}>Magelang, Jawa Tengah</T>
      <T x={96} y={196} s={104} c={K} style={{ ...TS, letterSpacing: -3, opacity: ss(78, 96, f) }}>{"Ini Borobudur"}</T>
      {!polos && <Bab no="02" nama="Gunung batu di atas bukit" />}
      {!polos && <Subtitle teks="Sisi dasarnya sekitar seratus dua puluh tiga meter." />}
    </AbsoluteFill>
  );
};

/* ---------- 3. BLUEPRINT: two stones lock with a dovetail joint ---------- */
export const B3 = ({ polos }) => {
  const f = useCurrentFrame();
  const S = "#EAFBF8", s2 = "#8FD6D0", G = "#0E5A66";
  const masuk = ss(20, 75, f), gambar = ss(0, 30, f);
  const geser = (1 - masuk) * -260;
  // top view: block A has a dovetail tenon on its right side, block B the matching slot
  const A = `M0 0H360V70L430 40V240L360 210V280H0Z`;
  const B = `M0 0H360V280H0V210L70 240V40L0 70Z`;
  const jenis = [["Ekor burung", "batu dinding"], ["Takikan", "relung dan gapura"], ["Alur dan lidah", "pagar langkan"], ["Purus dan lubang", "hiasan puncak"]];
  return (
    <AbsoluteFill style={{ background: G, overflow: "hidden" }}>
      <Svg>
        <defs>
          <pattern id="g1" width="30" height="30" patternUnits="userSpaceOnUse"><path d="M30 0H0V30" fill="none" stroke="#fff" strokeOpacity=".08" strokeWidth="1.5" /></pattern>
          <pattern id="g2" width="150" height="150" patternUnits="userSpaceOnUse"><path d="M150 0H0V150" fill="none" stroke="#fff" strokeOpacity=".16" strokeWidth="2.5" /></pattern>
          <pattern id="hA" width="16" height="16" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0V16" stroke={s2} strokeWidth="3.5" /></pattern>
          <pattern id="hB" width="18" height="18" patternUnits="userSpaceOnUse"><circle cx="4" cy="4" r="2" fill={s2} /><circle cx="13" cy="13" r="2" fill={s2} /></pattern>
          <DS id="dsb3" dx={10} dy={14} b={12} o={0.45} c="#021E24" />
        </defs>
        <rect width={W} height={H} fill="url(#g1)" /><rect width={W} height={H} fill="url(#g2)" />
        <rect x="30" y="30" width={W - 60} height={H - 60} fill="none" stroke={S} strokeWidth="5" />
        <g transform="translate(150 330)" opacity={gambar}>
          <g transform={`translate(${geser} 0)`}>
            <path d={A} fill="url(#hA)" stroke={S} strokeWidth="7" strokeLinejoin="round" />
            <text x="170" y="150" textAnchor="middle" fontFamily="Share Tech Mono" fontSize="44" fill={S}>BATU A</text>
          </g>
          <g transform="translate(360 0)">
            <path d={B} fill="url(#hB)" stroke={S} strokeWidth="7" strokeLinejoin="round" />
            <text x="200" y="150" textAnchor="middle" fontFamily="Share Tech Mono" fontSize="44" fill={S}>BATU B</text>
          </g>
          {masuk > 0.98 && <g opacity={ss(78, 92, f)}><circle cx="395" cy="140" r={70 + Math.sin(f / 6) * 4} fill="none" stroke={EMAS} strokeWidth="7" /><text x="395" y="-36" textAnchor="middle" fontFamily={PJ} fontWeight="800" fontSize="46" fill={EMAS}>TERKUNCI</text></g>}
          <g stroke={s2} strokeWidth="4" opacity={ss(40, 60, f)}><path d={`M${geser} 330H${geser + 360}M${geser} 312V348M${geser + 360} 312V348`} /></g>
          <text x={geser + 180} y="392" textAnchor="middle" fontFamily="Share Tech Mono" fontSize="40" fill={S} opacity={ss(40, 60, f)}>40–50 cm</text>
        </g>
        <text x="150" y="860" fontFamily="Share Tech Mono" fontSize="30" fill={s2}>TAMPAK ATAS, TANPA SKALA</text>
        <text x="1180" y="182" fontFamily={PJ} fontWeight="800" fontSize="76" fill={S} letterSpacing="-2">Rahasia</text>
        <text x="1180" y="266" fontFamily={PJ} fontWeight="800" fontSize="76" fill={S} letterSpacing="-2">batu mengunci</text>
        <path d="M1182 306H1790" stroke={S} strokeWidth="4" />
        {jenis.map(([a, b], i) => (
          <g key={a} transform={`translate(1180 ${400 + i * 128})`} opacity={clamp(sp(f, 30 + i * 12))}>
            <circle cx="34" cy="0" r="34" fill={i === 0 ? EMAS : "none"} stroke={EMAS} strokeWidth="5" />
            <text x="34" y="14" textAnchor="middle" fontFamily={PJ} fontWeight="800" fontSize="40" fill={i === 0 ? G : EMAS}>{i + 1}</text>
            <text x="96" y="-3" fontFamily={PJ} fontWeight="700" fontSize="44" fill={S}>{a}</text>
            <text x="96" y="40" fontFamily={PJ} fontWeight="500" fontSize="32" fill={s2}>{b}</text>
          </g>
        ))}
      </Svg>
      {!polos && <Bab no="03" nama="Rahasia batu mengunci" gelap />}
      {!polos && <Subtitle teks="Yang paling banyak disebut ekor burung, dipakai hampir di semua batu dinding." />}
    </AbsoluteFill>
  );
};

/* ---------- 4. FLAT: rain runs off a terrace through a makara spout (jaladwara) ---------- */
export const Makara = ({ x, y, s = 1 }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <path d="M0 -70H120C190 -70 236 -40 250 4C258 30 246 52 222 56L120 62C80 64 40 60 0 56Z" fill={BATU} />
    <path d="M0 10H130C170 10 210 22 222 56L120 62C80 64 40 60 0 56Z" fill={BATU2} />
    <path d="M160 -70C196 -110 250 -112 270 -80C284 -56 266 -30 240 -36C254 -52 246 -76 222 -72C200 -68 186 -58 176 -44Z" fill={BATU3} />
    <circle cx="150" cy="-30" r="14" fill={GELAP} /><circle cx="154" cy="-34" r="5" fill={BATU3} />
    <path d="M190 18C214 18 238 26 246 40" stroke={GELAP} strokeWidth="8" fill="none" strokeLinecap="round" />
    {[0, 1, 2, 3].map((i) => <path key={i} d={`M${20 + i * 26} -60L${32 + i * 26} -44L${44 + i * 26} -60`} fill="none" stroke={GELAP} strokeWidth="5" opacity=".6" />)}
  </g>
);
export const B4 = ({ polos }) => {
  const f = useCurrentFrame();
  const n = Math.round(lerp(0, 100, ss(30, 100, f)));
  const kartu = sp(f, 24, { damping: 14 });
  const r = rng(5);
  const hujan = Array.from({ length: 120 }, () => [r() * W, r() * H, 26 + r() * 30, 10 + r() * 8]);
  return (
    <AbsoluteFill style={{ background: "linear-gradient(#22304A, #3E5878)", overflow: "hidden" }}>
      <Svg>
        <Awan x={300} y={110} k={1.1} c="#5A6E8C" /><Awan x={900} y={70} k={0.9} c="#4E6282" /><Awan x={1500} y={130} k={1.2} c="#5A6E8C" />
        {hujan.map(([x, y, l, v], i) => { const yy = (y + f * v) % (H + 60) - 40; return <path key={i} d={`M${x + yy * 0.18} ${yy}l${l * 0.18} ${l}`} stroke="#BFD6F0" strokeWidth="3" opacity=".55" strokeLinecap="round" />; })}
        {/* corner of a terrace with its balustrade, water running along the floor to the spout */}
        <path d="M-20 520H760V1100H-20Z" fill={BATU} /><path d="M380 520H760V1100H380Z" fill={BATU2} />
        <rect x="-20" y="500" width="800" height="36" fill={BATU3} />
        {Array.from({ length: 6 }).map((_, k) => <path key={k} d={`M${30 + k * 120} 700V630Q${80 + k * 120} 580 ${130 + k * 120} 630V700Z`} fill={GELAP} opacity=".5" />)}
        <path d="M-20 480H760" stroke="#7DB7E6" strokeWidth="14" strokeLinecap="round" strokeDasharray="40 30" strokeDashoffset={-f * 6} opacity=".9" />
        <Makara x={720} y={560} s={1.25} />
        {/* water arc out of the mouth */}
        {Array.from({ length: 26 }).map((_, i) => {
          const t = ((f * 0.03 + i / 26) % 1);
          const x = 1015 + t * 260, y = 625 + t * t * 430;
          return <circle key={i} cx={x} cy={y} r={14 - t * 6} fill="#9FD0F5" opacity={0.95 - t * 0.4} />;
        })}
        <path d="M1015 625C1110 640 1230 760 1275 1060" stroke="#9FD0F5" strokeWidth="22" fill="none" strokeLinecap="round" opacity=".55" />
        {[0, 1, 2].map((i) => { const t = (f / 18 + i / 3) % 1; return <ellipse key={i} cx="1285" cy="1060" rx={30 + t * 120} ry={8 + t * 26} fill="none" stroke="#BFE2FA" strokeWidth="5" opacity={1 - t} />; })}
        <defs><DS id="dsb4" dx={8} dy={12} b={10} o={0.35} c="#0B1530" /></defs>
        <g filter="url(#dsb4)" opacity={clamp(kartu)} transform={`translate(${(1 - kartu) * 300} 0)`}>
          <rect x="1330" y="150" width="500" height="330" rx="26" fill={KR} />
          <text x="1580" y="330" textAnchor="middle" fontFamily="Anton" fontSize="170" fill={BATA}>{n}</text>
          <text x="1580" y="400" textAnchor="middle" fontFamily={PJ} fontWeight="800" fontSize="44" fill={K}>pancuran batu</text>
          <text x="1580" y="448" textAnchor="middle" fontFamily={PJ} fontWeight="600" fontSize="32" fill="#6B4A3A">disebut jaladwara</text>
        </g>
      </Svg>
      <Diki x={1640} bawah={1060} t={500} pose="tunjuk" balik masuk={40} />
      <T x={96} y={92} s={40} w={700} c={K} style={{ ...BS, background: EMAS, padding: "14px 26px 17px", borderRadius: 14 }}>Talang air ± 1.200 tahun</T>
      {!polos && <Bab no="05" nama="Melawan hujan" gelap />}
      {!polos && <Subtitle teks="Air dari lantai atas dialirkan turun lewat pancuran ini." />}
    </AbsoluteFill>
  );
};
