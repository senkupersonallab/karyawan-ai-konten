// Long horizontal video in flat design (16:9, 8-10 min): code-drawn scenes timed to ojan's own voice.
// Repeating scene kinds are templates filled from the plan (big text, number, list, timeline, map, comic, a few real
// photos); key scenes of a video are hand-drawn and picked by name ("kustom"). Subtitles follow the words.
import React, { useMemo } from "react";
import { AbsoluteFill, Img, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { geoMercator, geoPath } from "d3-geo";
import { feature } from "topojson-client";
import dunia from "world-atlas/land-50m.json";
import { B1, B2, B3, B4, BATA, BS, Candi, clamp, Diki, DS, EMAS, H, K, KR, lerp, ORA, PJ, rng, sp, ss, Svg, T, TS, W } from "./Borobudur";
import { KAbu, KAndesit, KBukit, KKaki, KPemugaran, KPenemuan, KRelief } from "./BorobudurKustom";
import { ILUSTRASI, Panggung } from "./Ilustrasi";

export const KUSTOM = {
  telur: B1, candi: B2, kunci: B3, jaladwara: B4,
  bukit: KBukit, andesit: KAndesit, relief: KRelief, kaki: KKaki, abu: KAbu, penemuan: KPenemuan, pemugaran: KPemugaran,
};

// background pairs per template, warm for history
const LATAR = [["#FFD79A", K], ["#C9402E", KR], ["#0E5A66", "#EAFBF8"], ["#FFF1D6", K], ["#2B1B24", KR], ["#F9A03F", K]];

const ukuran = (teks, besar, kecil, batas) => (teks.length > batas ? kecil : besar);

/* ---------- templates ---------- */
const Teks = ({ s, k }) => {
  const f = useCurrentFrame();
  const Latar = s.latar && ILUSTRASI[s.latar];
  if (Latar) return <TeksLatar s={s} Latar={Latar} />;
  if (!s.polos_lama) {  // no drawing left for this scene: a full landscape with the temple big and Diki as host
    const pose = s.pose || ["sapa", "tunjuk", "pikir", "kaget"][k % 4];
    return <TeksLatar s={s} Latar={() => (<AbsoluteFill><Panggung tema={["pagi", "senja", "hijau", "malam"][k % 4]} candi={false} /><Svg><Candi cx={1040} base={930} w={760} /></Svg><Diki x={1620} bawah={1062} t={640} pose={pose} balik={pose === "tunjuk"} masuk={10} /></AbsoluteFill>)} />;
  }
  const [bg, fg] = LATAR[k % LATAR.length];
  const q = sp(f, 2, { damping: 13 });
  const kata = (s.judul || "").split(" ");
  const sorot = (s.sorot || "").toLowerCase();
  const kiri = k % 2 === 0;
  return (
    <AbsoluteFill style={{ background: bg, overflow: "hidden" }}>
      <Svg>
        {Array.from({ length: 16 }).map((_, i) => { const a = i / 16 * 6.283 + f * 0.003; const cx = kiri ? 1500 : 420; return <path key={i} d={`M${cx} 540L${cx + 1800 * Math.cos(a)} ${540 + 1800 * Math.sin(a)}L${cx + 1800 * Math.cos(a + 0.18)} ${540 + 1800 * Math.sin(a + 0.18)}Z`} fill="#000" opacity=".05" />; })}
      </Svg>
      {s.label && <T x={kiri ? 110 : 760} y={200 + (1 - q) * -120} s={40} w={700} c={bg === "#FFF1D6" || bg === "#FFD79A" ? "#fff" : K} style={{ ...BS, background: bg === "#FFF1D6" || bg === "#FFD79A" ? BATA : EMAS, padding: "14px 26px 17px", borderRadius: 14, opacity: clamp(q) }}>{s.label}</T>}
      <div style={{ position: "absolute", left: kiri ? 110 : 760, top: 300, width: 1060, fontFamily: "Anton", fontSize: ukuran(s.judul || "", 150, 112, 16), lineHeight: 1.05, color: fg, transform: `translateY(${(1 - q) * 200}px)`, opacity: clamp(q * 2), textTransform: "uppercase", letterSpacing: 2 }}>
        {kata.map((w, i) => <span key={i} style={{ color: sorot && w.toLowerCase().includes(sorot) ? (fg === K ? BATA : EMAS) : undefined, opacity: clamp(ss(4 + i * 4, 10 + i * 4, f) * 1.2) }}>{w} </span>)}
      </div>
      {s.pose && <Diki x={kiri ? 1560 : 380} bawah={1060} t={540} pose={s.pose} balik={!kiri && s.pose === "tunjuk"} masuk={8} />}
    </AbsoluteFill>
  );
};

// title in a card at the top left, over a full-frame illustration
const TeksLatar = ({ s, Latar }) => {
  const f = useCurrentFrame();
  const q = sp(f, 3, { damping: 14 });
  const kata = (s.judul || "").split(" ");
  const sorot = (s.sorot || "").toLowerCase();
  return (
    <AbsoluteFill>
      <Latar />
      <div style={{ position: "absolute", left: 90, top: 110, maxWidth: 820, background: KR, borderRadius: 26, padding: "30px 40px 36px", boxShadow: "0 14px 34px rgba(40,15,5,.3)", transform: `translateX(${(1 - q) * -900}px)` }}>
        {s.label && <div style={{ display: "inline-block", background: BATA, color: "#fff", fontFamily: PJ, fontWeight: 800, fontSize: 32, padding: "8px 18px 10px", borderRadius: 10, marginBottom: 16 }}>{s.label}</div>}
        <div style={{ fontFamily: "Anton", fontSize: ukuran(s.judul || "", 104, 80, 18), lineHeight: 1.06, color: K, textTransform: "uppercase", letterSpacing: 1.5 }}>
          {kata.map((w, i) => <span key={i} style={{ color: sorot && w.toLowerCase().includes(sorot) ? BATA : undefined, opacity: clamp(ss(6 + i * 4, 12 + i * 4, f) * 1.2) }}>{w} </span>)}
        </div>
      </div>
    </AbsoluteFill>
  );
};

const Angka = ({ s, k }) => {
  const f = useCurrentFrame();
  const m = /([\d.,]+)/.exec(s.angka || "");
  const nilai = m ? Number(m[1].replace(/\./g, "").replace(",", ".")) : NaN;
  const naik = ss(6, 50, f);
  const tampil = m && Number.isFinite(nilai) && nilai >= 10 ? (s.angka || "").replace(m[1], Math.round(nilai * naik).toLocaleString("id-ID")) : s.angka;
  const teal = k % 2 === 0;
  const bg = teal ? "#0E5A66" : "#FFF1D6", fg = teal ? "#EAFBF8" : K, ak = teal ? EMAS : BATA;
  return (
    <AbsoluteFill style={{ background: bg, overflow: "hidden" }}>
      <Panggung tema={teal ? "malam" : "senja"} candi={k % 3 !== 0} />
      <div style={{ position: "absolute", left: 180, top: 250, width: 1160, height: 560, borderRadius: 40, background: teal ? "rgba(10,40,48,.72)" : "rgba(255,241,214,.86)", boxShadow: "0 24px 60px rgba(20,8,4,.35)", transform: `scale(${0.92 + 0.08 * clamp(sp(f, 0, { damping: 15 }))})` }} />
      <Svg>
        <circle cx="760" cy="520" r={260 * sp(f, 0, { damping: 15 })} fill={ak} opacity=".12" />
        <circle cx="760" cy="520" r={190 * sp(f, 4, { damping: 15 })} fill={ak} opacity=".14" />
      </Svg>
      <div style={{ position: "absolute", left: 160, width: 1200, top: 330, textAlign: "center", fontFamily: "Anton", fontSize: ukuran(tampil || "", 230, 170, 8), color: ak, lineHeight: 1, fontVariantNumeric: "tabular-nums", transform: `scale(${0.7 + 0.3 * clamp(sp(f, 2))})` }}>{tampil}</div>
      <div style={{ position: "absolute", left: 160, width: 1200, top: 620, textAlign: "center", fontFamily: PJ, fontWeight: 800, fontSize: 56, color: fg, opacity: ss(14, 26, f) }}>{s.judul}</div>
      {s.label && <div style={{ position: "absolute", left: 160, width: 1200, top: 710, textAlign: "center", fontFamily: PJ, fontWeight: 600, fontSize: 38, color: fg, opacity: ss(20, 32, f) * 0.8 }}>{s.label}</div>}
      <Diki x={1600} bawah={1060} t={560} pose={s.pose || "tunjuk"} balik masuk={10} />
    </AbsoluteFill>
  );
};

const Daftar = ({ s, k, from }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isi = s.daftar || [];
  return (
    <AbsoluteFill style={{ background: k % 2 ? "#F9A03F" : "#FFD79A", overflow: "hidden" }}>
      <Panggung tema={k % 2 ? "senja" : "pagi"} />
      <Svg><defs><DS id={`dd${k}`} dx={14} dy={18} b={12} o={0.3} /></defs>
        <rect x="120" y="150" width="1100" height={200 + isi.length * 140} rx="30" fill={KR} filter={`url(#dd${k})`} />
      </Svg>
      <T x={180} y={200} s={68} c={K} style={{ letterSpacing: -2 }}>{s.judul || ""}</T>
      {isi.map((x, i) => {
        const mulai = Math.max(6, Math.round(x.at * fps) - from);
        const q = clamp(sp(f, mulai, { damping: 14 }));
        return (
          <div key={i} style={{ position: "absolute", left: 180, top: 330 + i * 140, display: "flex", alignItems: "center", gap: 28, opacity: q, transform: `translateX(${(1 - q) * -80}px)` }}>
            <div style={{ width: 84, height: 84, borderRadius: 42, background: BATA, color: "#fff", fontFamily: PJ, fontWeight: 800, fontSize: 46, display: "flex", alignItems: "center", justifyContent: "center" }}>{i + 1}</div>
            <div style={{ fontFamily: PJ, fontWeight: 800, fontSize: 56, color: K }}>{x.teks}</div>
          </div>
        );
      })}
      <Diki x={1580} bawah={1060} t={600} pose={s.pose || "tunjuk"} balik masuk={8} />
    </AbsoluteFill>
  );
};

const Waktu = ({ s, from }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isi = s.waktu || [];
  const x0 = 200, x1 = 1720, step = isi.length > 1 ? (x1 - x0) / (isi.length - 1) : 0;
  const akhir = Math.max(10, Math.round((isi[isi.length - 1]?.at ?? 0) * fps) - from);
  const garis = interpolate(f, [6, akhir + 10], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ background: "#2B1B24", overflow: "hidden" }}>
      <Panggung tema="malam" />
      <div style={{ position: "absolute", left: 100, right: 100, top: 110, height: 820, borderRadius: 40, background: "rgba(16,24,30,.66)", boxShadow: "0 24px 60px rgba(0,0,0,.35)" }} />
      <T x={200} y={150} s={80} c={KR} style={{ letterSpacing: -2 }}>{s.judul || ""}</T>
      <Svg>
        <rect x={x0} y="580" width={(x1 - x0) * (isi.length > 1 ? garis : 0)} height="14" rx="7" fill={EMAS} />
        {isi.map((x, i) => {
          const q = clamp(sp(f, Math.max(6, Math.round(x.at * fps) - from), { damping: 12 }));
          const cx = isi.length > 1 ? x0 + i * step : 960;
          return (
            <g key={i} opacity={q} transform={`translate(${cx} 587) scale(${0.6 + 0.4 * q})`}>
              <circle r="34" fill={BATA} stroke={KR} strokeWidth="8" />
              <text y={i % 2 ? 130 : -80} textAnchor="middle" fontFamily="Anton" fontSize="96" fill={KR}>{x.tahun}</text>
              <text y={i % 2 ? 190 : -190} textAnchor="middle" fontFamily={PJ} fontWeight="700" fontSize="36" fill={EMAS}>{x.teks}</text>
            </g>
          );
        })}
      </Svg>
    </AbsoluteFill>
  );
};

const proyeksi = geoMercator().center([110.4, -7.4]).scale(9000).translate([1000, 560]);
const jalur = geoPath(proyeksi);
let DARAT = null;
const darat = () => (DARAT ??= jalur(feature(dunia, dunia.objects.land)));
const Peta = ({ s }) => {
  const f = useCurrentFrame();
  const z = lerp(1.25, 1, ss(0, 60, f));
  const titik = (s.titik || []).map((t) => ({ ...t, p: proyeksi([t.lon, t.lat]) }));
  const panah = s.panah && titik.length > 1 ? ss(30, 80, f) : 0;
  return (
    <AbsoluteFill style={{ background: "#7DC4D8", overflow: "hidden" }}>
      <Svg>
        <defs><DS id="dsp" dx={6} dy={10} b={8} o={0.3} /></defs>
        <g transform={`translate(1000 560) scale(${z}) translate(-1000 -560)`}>
          <path d={darat()} fill="#F4CE95" stroke="#F4CE95" strokeWidth="22" strokeLinejoin="round" />
          <path d={darat()} fill="#C96A3A" stroke="#8E3B34" strokeWidth="2" />
          {panah > 0 && <path d={`M${titik[0].p[0]} ${titik[0].p[1]}Q${(titik[0].p[0] + titik[1].p[0]) / 2} ${Math.min(titik[0].p[1], titik[1].p[1]) - 160} ${titik[1].p[0]} ${titik[1].p[1]}`} fill="none" stroke={EMAS} strokeWidth="14" strokeLinecap="round" pathLength="1" strokeDasharray="1" strokeDashoffset={1 - panah} />}
        </g>
        {titik.map((t, i) => {
          const q = clamp(sp(f, 10 + i * 18));
          const [x, y] = [1000 + (t.p[0] - 1000) * z, 560 + (t.p[1] - 560) * z];
          const w = Math.max(t.nama.length * 24, 160) + 50;
          return (
            <g key={i} opacity={q} filter="url(#dsp)">
              <path d={`M${x} ${y}L${x + 30} ${y - 90}`} stroke={K} strokeWidth="5" />
              <circle cx={x} cy={y} r="16" fill="#fff" stroke={K} strokeWidth="7" />
              <rect x={x + 10} y={y - 160} width={w} height="72" rx="16" fill="#fff" stroke={K} strokeWidth="5" />
              <text x={x + 34} y={y - 112} fontFamily={PJ} fontWeight="800" fontSize="38" fill={K}>{t.nama}</text>
            </g>
          );
        })}
      </Svg>
      {s.label && <T x={90} y={80} s={40} w={700} c="#fff" style={{ ...BS, background: BATA, padding: "14px 26px 17px", borderRadius: 14 }}>{s.label}</T>}
      {s.judul && <T x={90} y={180} s={80} c={K} style={{ background: "rgba(255,241,214,.92)", padding: "10px 22px 14px", borderRadius: 18, letterSpacing: -2 }}>{s.judul}</T>}
    </AbsoluteFill>
  );
};

const ledak = (cx, cy, r1, r2, n, seed) => { const r = rng(seed), p = []; for (let i = 0; i < n * 2; i++) { const a = i / (n * 2) * 6.2832 - 1.57, q = (i % 2 ? r2 : r1) * (0.84 + r() * 0.32); p.push(`${(cx + q * Math.cos(a) * 1.2).toFixed(1)},${(cy + q * Math.sin(a) * 0.8).toFixed(1)}`); } return p.join(" "); };
const Komik = ({ s, k }) => {
  const f = useCurrentFrame();
  const q = sp(f, 4, { damping: 8 });
  return (
    <AbsoluteFill style={{ background: "#FFDD00", overflow: "hidden" }}>
      <Svg>
        {Array.from({ length: 24 }).map((_, i) => { const a = i / 24 * 6.2832 + f * 0.006; return <path key={i} d={`M900 520L${900 + 1300 * Math.cos(a)} ${520 + 1300 * Math.sin(a)}L${900 + 1300 * Math.cos(a + 0.131)} ${520 + 1300 * Math.sin(a + 0.131)}Z`} fill="#FF8A00" />; })}
        <g transform={`translate(900 500) scale(${q}) rotate(-5) translate(-900 -500)`}>
          <polygon points={ledak(915, 516, 440, 300, 16, k + 3)} fill="#111" />
          <polygon points={ledak(900, 500, 440, 300, 16, k + 3)} fill="#E4002B" stroke="#111" strokeWidth="11" />
          <polygon points={ledak(900, 500, 360, 250, 16, k + 3)} fill="#fff" />
          <text x="900" y={(s.seru || "").length > 9 ? 560 : 590} textAnchor="middle" fontFamily="Bangers" fontSize={(s.seru || "").length > 9 ? 150 : 230} fill="#FFDD00" stroke="#111" strokeWidth="16" paintOrder="stroke">{(s.seru || "WOW!").toUpperCase()}</text>
        </g>
      </Svg>
      {s.judul && <div style={{ position: "absolute", left: 90, top: 70, background: "#fff", border: "8px solid #111", padding: "10px 26px", fontFamily: "Bangers", fontSize: 54, letterSpacing: 2, color: "#111" }}>{s.judul.toUpperCase()}</div>}
      <Diki x={1630} bawah={1080} t={620} pose="kaget" masuk={10} />
    </AbsoluteFill>
  );
};

const Foto = ({ s, k }) => {
  const f = useCurrentFrame();
  const p = s.foto;
  const z = 1.03 + ss(0, 300, f) * 0.08;
  let w = 1100, h = (w * p.h) / p.w;
  if (h > 700) { h = 700; w = (h * p.w) / p.h; }
  return (
    <AbsoluteFill style={{ background: LATAR[(k + 3) % LATAR.length][0], overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 760 - w / 2, top: 500 - h / 2, width: w, height: h, borderRadius: 24, overflow: "hidden", border: "12px solid #fff", boxShadow: `22px 22px 0 ${K}`, transform: `rotate(${k % 2 ? 1.5 : -1.5}deg) scale(${0.9 + 0.1 * clamp(sp(f, 0))})` }}>
        <Img src={staticFile(p.src)} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${z})` }} />
        {p.kredit && <div style={{ position: "absolute", right: 14, bottom: 12, fontFamily: PJ, fontWeight: 600, fontSize: 18, color: "#fff", background: "rgba(0,0,0,.45)", padding: "3px 10px", borderRadius: 6 }}>{p.kredit}</div>}
      </div>
      {s.label && <T x={110} y={70} s={40} w={700} c="#fff" style={{ ...BS, background: BATA, padding: "14px 26px 17px", borderRadius: 14 }}>{s.label}</T>}
      <Diki x={1620} bawah={1060} t={560} pose={s.pose || "tunjuk"} balik masuk={8} />
    </AbsoluteFill>
  );
};

/* ---------- illustration scene: a Gemini picture with a moving camera, light, particles and an optional title card ---------- */
const GERAK = {  // [scale start, scale end, x start, x end, y start, y end] in % of the frame
  masuk: [1.04, 1.16, 0, 0, 0, -1.5], keluar: [1.18, 1.05, 0, 0, -1, 0], kiri: [1.14, 1.14, 3, -3, 0, 0],
  kanan: [1.14, 1.14, -3, 3, 0, 0], naik: [1.14, 1.14, 0, 0, 3, -3], turun: [1.14, 1.14, 0, 0, -3, 3],
};
const Partikel = ({ jenis, f, dur }) => {
  if (!jenis) return null;
  const r = rng(jenis.length * 7 + 3);
  if (jenis === "hujan") {
    const t = Array.from({ length: 160 }).map(() => [r() * 2200, r() * 1100, 40 + r() * 50, 0.25 + r() * 0.35]);
    return <Svg>{t.map(([x, y, l, o], i) => { const yy = (y + f * 34) % 1200 - 80; return <line key={i} x1={x - yy * 0.22} y1={yy} x2={x - yy * 0.22 - 10} y2={yy + l} stroke="#E4F1FF" strokeWidth="3" opacity={o} />; })}</Svg>;
  }
  if (jenis === "abu") {
    const t = Array.from({ length: 90 }).map(() => [r() * 1920, r() * 1100, 2 + r() * 5, 0.5 + r()]);
    return <Svg>{t.map(([x, y, rr, v], i) => <circle key={i} cx={(x + Math.sin(f / 25 + i) * 30) % 1920} cy={(y + f * v * 1.6) % 1100} r={rr} fill="#8C8580" opacity=".55" />)}</Svg>;
  }
  if (jenis === "asap") {
    return <Svg>{Array.from({ length: 7 }).map((_, i) => { const t = ((f / 160 + i / 7) % 1); return <circle key={i} cx={300 + i * 230 + Math.sin(i * 3 + f / 60) * 60} cy={1120 - t * 700} r={120 + t * 200} fill="#E8E2DA" opacity={Math.sin(t * 3.14) * 0.22} />; })}</Svg>;
  }
  if (jenis === "kabut") {
    return <Svg>{[0, 1, 2].map((i) => { const x = ((f * (0.6 + i * 0.3) + i * 700) % 2800) - 900; return <ellipse key={i} cx={x} cy={760 + i * 90} rx={900} ry={120} fill="#FFF6E6" opacity={0.18 + i * 0.05} />; })}</Svg>;
  }
  // debu: warm dust motes floating in the light
  const t = Array.from({ length: 50 }).map(() => [r() * 1920, r() * 1080, 2 + r() * 4, r() * 6.28]);
  return <Svg>{t.map(([x, y, rr, a], i) => <circle key={i} cx={x + Math.sin(f / 40 + a) * 40} cy={(y - f * 0.6 + 1200) % 1100} r={rr} fill="#FFE7B0" opacity={0.35 + 0.3 * Math.sin(f / 15 + a)} />)}</Svg>;
};
const Gambar = ({ s, dur }) => {
  const f = useCurrentFrame();
  const g = GERAK[s.gerak] || GERAK.masuk;
  const t = ss(0, Math.max(dur, 30), f);
  const sc = lerp(g[0], g[1], t), x = lerp(g[2], g[3], t), y = lerp(g[4], g[5], t);
  const q = sp(f, 6, { damping: 14 });
  const kata = (s.judul || "").split(" ");
  const sorot = (s.sorot || "").toLowerCase();
  const sapu = ((f % 240) / 240) * 3000 - 900;
  return (
    <AbsoluteFill style={{ background: "#1E1418", overflow: "hidden" }}>
      <Img src={staticFile(s.gambar)} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover", transform: `scale(${sc}) translate(${x}%, ${y}%)` }} />
      {s.efek !== "hujan" && <div style={{ position: "absolute", inset: 0, background: `linear-gradient(105deg, transparent ${(sapu / 30).toFixed(1)}%, rgba(255,230,170,.16) ${(sapu / 30 + 8).toFixed(1)}%, transparent ${(sapu / 30 + 18).toFixed(1)}%)`, mixBlendMode: "screen" }} />}
      <Partikel jenis={s.efek} f={f} dur={dur} />
      {s.judul && (
        <div style={{ position: "absolute", left: 80, top: 96, maxWidth: 760, background: "rgba(255,241,214,.94)", borderRadius: 22, padding: "24px 34px 30px", boxShadow: "0 16px 36px rgba(20,8,4,.35)", transform: `translateX(${(1 - q) * -900}px)` }}>
          {s.label && <div style={{ display: "inline-block", background: BATA, color: "#fff", fontFamily: PJ, fontWeight: 800, fontSize: 28, padding: "7px 16px 9px", borderRadius: 9, marginBottom: 12 }}>{s.label}</div>}
          <div style={{ fontFamily: "Anton", fontSize: ukuran(s.judul, 84, 66, 18), lineHeight: 1.06, color: K, textTransform: "uppercase", letterSpacing: 1.2 }}>
            {kata.map((w, i) => <span key={i} style={{ color: sorot && w.toLowerCase().includes(sorot) ? BATA : undefined, opacity: clamp(ss(8 + i * 4, 14 + i * 4, f) * 1.2) }}>{w} </span>)}
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
};

const TEMPLAT = { teks: Teks, angka: Angka, daftar: Daftar, waktu: Waktu, peta: Peta, komik: Komik, foto: Foto, gambar: Gambar };

/* paper grain and a soft vignette over every scene, so the flat drawings get some depth */
const Tekstur = () => {
  const f = useCurrentFrame();
  const o = Math.floor(f / 2) % 4;
  return (
    <AbsoluteFill style={{ zIndex: 24, pointerEvents: "none" }}>
      <div style={{ position: "absolute", inset: 0, background: "radial-gradient(ellipse at 50% 45%, transparent 55%, rgba(40,15,5,.32) 100%)" }} />
      <div style={{ position: "absolute", inset: -40, backgroundImage: `url(${staticFile("tekstur/grain.png")})`, backgroundSize: "512px 512px", backgroundPosition: `${o * 97}px ${o * 53}px`, opacity: 0.16, mixBlendMode: "multiply" }} />
    </AbsoluteFill>
  );
};

/* ---------- frame pieces ---------- */
const WARNA_BAB = [BATA, "#0E5A66", ORA, "#5B3FA0", "#2BB3A3", "#C9402E"];
const KartuBab = ({ b, urut }) => {
  const f = useCurrentFrame();
  const q = sp(f, 0, { damping: 14 });
  const keluar = ss(62, 80, f);
  const warna = WARNA_BAB[urut % WARNA_BAB.length];
  return (
    <AbsoluteFill style={{ zIndex: 30, overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 0, right: 0, top: 300, height: 480, background: warna, transform: `translateX(${(1 - q) * -2200 + keluar * 2200}px) skewY(-3deg)` }} />
      <div style={{ position: "absolute", left: 140, top: 340, transform: `translateX(${(1 - q) * -2400 + keluar * 2400}px)` }}>
        <div style={{ fontFamily: "Anton", fontSize: 220, color: "rgba(255,255,255,.28)", lineHeight: 1 }}>{String(urut).padStart(2, "0")}</div>
        <div style={{ fontFamily: PJ, fontWeight: 800, fontSize: 110, color: "#fff", marginTop: -90, letterSpacing: -3, ...TS }}>{b.nama}</div>
      </div>
    </AbsoluteFill>
  );
};

const Pill = ({ urut, nama }) => (
  <div style={{ position: "absolute", right: 40, top: 40, zIndex: 25, display: "flex", borderRadius: 40, overflow: "hidden", fontFamily: PJ, fontWeight: 800, fontSize: 28, lineHeight: 1, boxShadow: "0 4px 18px rgba(0,0,0,.25)" }}>
    <div style={{ background: "#111", color: "#fff", padding: "12px 13px 14px 20px" }}>{String(urut).padStart(2, "0")}</div>
    <div style={{ background: "#fff", color: "#111", padding: "12px 22px 14px 14px", fontWeight: 700 }}>{nama}</div>
  </div>
);

const Subtitle = ({ words }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const groups = useMemo(() => {
    const kal = []; let cur = [];
    words.forEach((w, i) => { cur.push(w); const gap = i + 1 < words.length ? words[i + 1].start - w.end : 1; if (/[.!?]$/.test(w.text) || gap > 0.6) { kal.push(cur); cur = []; } });
    if (cur.length) kal.push(cur);
    const g = [];
    for (const k of kal) { const n = Math.ceil(k.length / 8), per = Math.ceil(k.length / n); for (let a = 0; a < k.length; a += per) g.push(k.slice(a, a + per)); }
    return g;
  }, [words]);
  const grp = groups.find((g, i) => t >= g[0].start - 0.05 && t < Math.min(groups[i + 1]?.[0].start ?? Infinity, g[g.length - 1].end + 0.7));
  if (!grp) return null;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, bottom: 46, zIndex: 26, display: "flex", justifyContent: "center" }}>
      <div style={{ background: "rgba(30,20,26,.88)", fontFamily: PJ, fontWeight: 700, fontSize: 44, padding: "12px 30px 16px", borderRadius: 16, maxWidth: 1500, textAlign: "center", lineHeight: 1.25 }}>
        {grp.map((w, i) => <span key={i} style={{ color: t >= w.start ? (/\d/.test(w.text) ? EMAS : "#fff") : "rgba(255,255,255,.6)" }}>{w.text}{i < grp.length - 1 ? " " : ""}</span>)}
      </div>
    </div>
  );
};

const Kemajuan = ({ bab, durasi }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: 8, zIndex: 27, display: "flex", gap: 4 }}>
      {bab.map((b, i) => {
        const a = i === 0 ? 0 : b.start, z = i + 1 < bab.length ? bab[i + 1].start : durasi;
        return <div key={b.no} style={{ flex: z - a, background: "rgba(0,0,0,.25)" }}><div style={{ width: `${clamp((t - a) / Math.max(z - a, 0.1)) * 100}%`, height: "100%", background: EMAS }} /></div>;
      })}
    </div>
  );
};

const Debu = () => { const f = useCurrentFrame(); return <AbsoluteFill style={{ pointerEvents: "none" }}><Partikel jenis="debu" f={f} /></AbsoluteFill>; };

const Silang = ({ dur, children }) => {
  const f = useCurrentFrame();
  return <AbsoluteFill style={{ opacity: interpolate(f, [0, 8, dur, dur + 8], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) }}>{children}</AbsoluteFill>;
};

export const FlatPanjang = (p) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const urut = Math.max(1, p.bab.filter((b, i) => i === 0 || t >= b.start).length);
  const babKini = p.bab[urut - 1];
  return (
    <AbsoluteFill style={{ background: "#FFF1D6", overflow: "hidden" }}>
      {p.scenes.map((s, k) => {
        const from = Math.round(s.start * fps);
        const dur = Math.max(1, Math.round(s.end * fps) - from);
        const C = s.jenis === "kustom" ? KUSTOM[s.kustom] : TEMPLAT[s.jenis];
        if (!C) return null;
        return (
          <Sequence key={k} from={from} durationInFrames={dur + 8} layout="none">
            <Silang dur={dur}><C s={s} k={k} from={from} dur={dur} polos />{s.jenis !== "gambar" && s.jenis !== "peta" && <Debu />}</Silang>
          </Sequence>
        );
      })}
      <Tekstur />
      {babKini && <Pill urut={urut} nama={babKini.nama} />}
      {p.bab.map((b, i) => i > 0 && (
        <Sequence key={b.no} from={Math.round(b.start * fps)} durationInFrames={84} layout="none"><KartuBab b={b} urut={i + 1} /></Sequence>
      ))}
      <Subtitle words={p.words} />
      <Kemajuan bab={p.bab} durasi={p.duration} />
    </AbsoluteFill>
  );
};
