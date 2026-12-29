// Long horizontal video in flat design (16:9, 8-10 min): code-drawn scenes timed to ojan's own voice.
// Repeating scene kinds are templates filled from the plan (big text, number, list, timeline, map, comic, a few real
// photos); key scenes of a video are hand-drawn and picked by name ("kustom"). Subtitles follow the words.
import React, { useMemo } from "react";
import { AbsoluteFill, Img, interpolate, OffthreadVideo, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { geoMercator, geoPath } from "d3-geo";
import { feature } from "topojson-client";
import dunia from "world-atlas/land-50m.json";
import { aturCandi, B1, B2, B3, B4, BATA, BS, Candi, clamp, Diki, DS, EMAS, H, K, KR, lerp, ORA, PJ, rng, sp, ss, Svg, T, TS, W } from "./Borobudur";
import { KAbu, KAndesit, KBukit, KKaki, KPemugaran, KPenemuan, KRelief } from "./BorobudurKustom";
import { ILUSTRASI, Panggung } from "./Ilustrasi";
import { InfoGambar } from "./InfoGambar";
import { aturEpisode, aturSuasana, Bayang, IkonLukis, LatarCtx, bayangTeks, Cahaya, JudulBelakang, JudulDepan, Label, MERAH, PALET, PALET_URUT, Ruang, Sorot, suasana } from "./Sinema";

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
  const Latar = suasana() !== "lukis" && s.latar && ILUSTRASI[s.latar];  // the full-frame drawings belong to episodes 1-2
  if (Latar) return <TeksLatar s={s} Latar={Latar} />;
  if (!s.polos_lama) {  // no drawing left: the temple in focus under a glow, its title huge behind it (cinematic look)
    const palet = PALET_URUT[k % PALET_URUT.length];
    const p = PALET[palet];
    const pose = s.pose || ["sapa", "tunjuk", "pikir", "kaget"][k % 4];
    return (
      <AbsoluteFill style={{ overflow: "hidden" }}>
        <Ruang palet={palet} fx={960} fy={560} jauh={JAUH[k % JAUH.length] === "candi" ? "bukit" : JAUH[k % JAUH.length]} seed={k} />
        <JudulBelakang teks={s.judul || ""} atas={s.label} y={110} c={p.teks} />
        <Svg><Bayang cx={960} cy={902} rx={480} o={0.55} />{suasana() === "lukis" ? <g transform={DISNEY ? remasNapas(f, 900, 900) : undefined}><IkonLukis cx={900} base={900} w={760} jenis={s.ikon} varian={s.varian} /></g> : <Candi cx={960} base={900} w={820} />}</Svg>
        <Diki x={1640} bawah={1062} t={560} pose={pose} balik={pose === "tunjuk"} masuk={10} />
      </AbsoluteFill>
    );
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
  return (
    <AbsoluteFill>
      <Latar />
      <div style={{ position: "absolute", left: 0, top: 0, width: 1300, height: 560, background: `radial-gradient(ellipse at 0% 0%, ${suasana() !== "terang" ? "rgba(0,0,0,.5)" : "rgba(255,255,255,.6)"}, transparent 70%)` }} />
      <div style={{ position: "absolute", left: 0, top: 0, transform: `translateX(${(1 - q) * -700}px)` }}>
        {s.label && <Label x={90} y={110} s={34}>{s.label}</Label>}
        <JudulDepan teks={s.judul || ""} sorot={s.sorot} x={90} y={s.label ? 180 : 120} w={1000} ukuran={100} c={suasana() !== "terang" ? "#fff" : "#14304D"} />
      </div>
    </AbsoluteFill>
  );
};

// ojan (26 Des): Diki's explanation scenes all looked alike. Each one now takes the next palette and the next far
// landscape, so neighbours never share both
const JAUH = ["stupa", "gunung", "candi", "bukit", "sawah"];
const DEPAN = ["kelapa", "reruntuhan", "hutan"];
const panggungDiki = (k) => ({ palet: PALET_URUT[(k * 3) % PALET_URUT.length], jauh: JAUH[(k * 2 + 1) % JAUH.length], depan: DEPAN[k % DEPAN.length] });

const Angka = ({ s, k }) => {
  const f = useCurrentFrame();
  const m = /([\d.,]+)/.exec(s.angka || "");
  const nilai = m ? Number(m[1].replace(/\./g, "").replace(",", ".")) : NaN;
  const naik = ss(4, 24, f);
  const tampil = m && Number.isFinite(nilai) && nilai >= 10 ? (s.angka || "").replace(m[1], Math.round(nilai * naik).toLocaleString("id-ID")) : s.angka;
  const { palet, jauh, depan } = panggungDiki(k);
  const p = PALET[palet];
  const q = clamp(sp(f, 2, { damping: 13 }));
  const kiri = k % 2 === 1;  // Diki on the left every other time
  const cx = 960;  // the number always sits in the middle (ojan 26 Des)
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <Ruang palet={palet} fx={cx} fy={500} jauh={jauh} jenisDepan={depan} seed={k + 2} />
      <Svg><Cahaya x={cx} y={500} r={420} c={p.cahaya} o={0.35} /></Svg>
      {(s.judul || s.label) && <Label x={cx} y={250} s={40} style={{ transform: "translateX(-50%)", opacity: ss(10, 22, f) }}>{s.judul || s.label}</Label>}
      <div style={{ position: "absolute", left: cx - 560, width: 1120, top: 340, textAlign: "center", fontFamily: PJ, fontWeight: 800, fontSize: ukuran(tampil || "", 250, 170, 7), color: p.teks, lineHeight: 1, letterSpacing: -6, fontVariantNumeric: "tabular-nums", textShadow: suasana() !== "terang" ? `0 0 60px ${p.cahaya}88, 0 10px 30px rgba(0,0,0,.4)` : bayangTeks(p.teks, 1.2), transform: DISNEY ? remasAngka(f) : `scale(${0.7 + 0.3 * q})` }}>{tampil}</div>
      {s.judul && s.label && <div style={{ position: "absolute", left: cx - 560, width: 1120, top: 640, textAlign: "center", fontFamily: PJ, fontWeight: 700, fontSize: 46, color: p.teks, opacity: ss(20, 32, f) * 0.85, textShadow: bayangTeks(p.teks, 0.8) }}>{s.label}</div>}
      <Svg><Bayang cx={kiri ? 250 : 1670} cy={1062} rx={150} o={0.5} /></Svg>
      <Diki x={kiri ? 250 : 1670} bawah={1060} t={470} pose={s.pose || "tunjuk"} balik={!kiri} masuk={10} />
    </AbsoluteFill>
  );
};

const Daftar = ({ s, k, from }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isi = s.daftar || [];
  const { palet, jauh, depan } = panggungDiki(k + 2);
  const p = PALET[palet];
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <Ruang palet={palet} fx={620} fy={460} jauh={jauh} jenisDepan={depan} seed={k + 4} />
      <JudulDepan teks={s.judul || s.label || ""} x={130} y={150} w={1200} ukuran={78} c={p.teks} />
      {(() => {
        // ojan (26 Des): items come in one by one with real motion. Each item flies in from the left with a springy
        // overshoot, its number box pops and spins, a light sweep runs over it, and it stays bright while it is the
        // newest; earlier items step back a little. At least 0.7 s between items even when the narration lists fast.
        let sebelum = -99;
        const mulaiItem = isi.map((x) => {
          const m = Math.max(8, Math.round(x.at * fps) - from, sebelum + 21);
          sebelum = m;
          return m;
        });
        return isi.map((x, i) => {
          const mulai = mulaiItem[i];
          const q = sp(f, mulai, { damping: 10, stiffness: 140 });  // may overshoot past 1
          const o = clamp(q * 1.6);
          const kotak = sp(f, mulai + 4, { damping: 8, stiffness: 180 });
          const baru = i === isi.length - 1 || f < (mulaiItem[i + 1] ?? 1e9);
          const mundur = baru ? 0 : ss(mulaiItem[i + 1], mulaiItem[i + 1] + 10, f);
          const kilau = ss(mulai + 6, mulai + 22, f);
          return (
            <div key={i} style={{ position: "absolute", left: 130, top: 300 + i * 130, display: "flex", alignItems: "center", gap: 26, padding: "16px 40px 16px 18px", borderRadius: 18, overflow: "hidden",
              background: suasana() !== "terang" ? `rgba(6,10,14,${0.42 + 0.12 * (1 - mundur)})` : `rgba(255,255,255,${0.82 + 0.1 * (1 - mundur)})`, boxShadow: `0 14px 30px rgba(0,0,0,.25)${baru && o > 0.5 ? `, 0 0 0 3px ${MERAH}cc` : ""}`,
              backdropFilter: suasana() === "lukis" ? "blur(8px)" : undefined, opacity: o * (1 - 0.35 * mundur), transform: `translateX(${(1 - q) * -520}px) scale(${0.92 + 0.08 * clamp(q) - 0.04 * mundur})`, transformOrigin: "left center" }}>
              <div style={{ width: 76, height: 76, borderRadius: 10, background: MERAH, color: "#fff", fontFamily: PJ, fontWeight: 800, fontSize: 44, display: "flex", alignItems: "center", justifyContent: "center",
                transform: `scale(${clamp(kotak, 0, 1.3)}) rotate(${(1 - clamp(kotak)) * -180}deg)` }}>{i + 1}</div>
              <div style={{ fontFamily: PJ, fontWeight: 800, fontSize: 54, color: suasana() !== "terang" ? p.teks : "#1E2433" }}>{x.teks}</div>
              <div style={{ position: "absolute", top: 0, bottom: 0, width: 140, left: `${-20 + kilau * 120}%`, background: "linear-gradient(100deg, transparent, rgba(255,255,255,.35), transparent)", opacity: kilau < 1 ? 1 : 0 }} />
            </div>
          );
        });
      })()}
      <Svg><Bayang cx={1600} cy={1062} rx={170} o={0.5} /></Svg>
      <Diki x={1600} bawah={1060} t={580} pose={s.pose || "tunjuk"} balik masuk={8} />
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
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <Ruang palet="malam" fx={960} fy={600} jauh="bukit" seed={7} />
      <JudulDepan teks={s.judul || ""} x={200} y={150} w={1500} ukuran={78} c={PALET.malam.teks} />
      <Svg>
        <defs><filter id="wglow" x="-10%" y="-200%" width="120%" height="500%"><feGaussianBlur stdDeviation="10" /></filter></defs>
        <rect x={x0} y="580" width={(x1 - x0) * (isi.length > 1 ? garis : 0)} height="14" rx="7" fill="#FFE7A8" filter="url(#wglow)" opacity=".8" />
        <rect x={x0} y="580" width={(x1 - x0) * (isi.length > 1 ? garis : 0)} height="14" rx="7" fill="#FFE7A8" />
        {isi.map((x, i) => {
          const q = clamp(sp(f, Math.max(6, Math.round(x.at * fps) - from), { damping: 12 }));
          const cx = isi.length > 1 ? x0 + i * step : 960;
          return (
            <g key={i} opacity={q} transform={`translate(${cx} 587) scale(${0.6 + 0.4 * q})`}>
              <circle r="44" fill={MERAH} opacity=".35" />
              <circle r="30" fill={MERAH} stroke="#fff" strokeWidth="7" />
              <text y={i % 2 ? 130 : -80} textAnchor="middle" fontFamily={PJ} fontWeight="800" fontSize="92" letterSpacing="-3" fill="#fff">{x.tahun}</text>
              <text y={i % 2 ? 190 : -190} textAnchor="middle" fontFamily={PJ} fontWeight="700" fontSize="36" fill="#FFE7A8">{x.teks}</text>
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
// ojan (27 Des): as the last place is named, the camera flies in to it (fast start, soft landing, a little motion
// blur) and a pulsing ring marks it; the sound (rising whoosh, soft thump, pop) is in pipeline/flat.py jadwal_efek
const ZOOM_F = 45, ZOOM_KALI = 3;
const terbang = (f, zf) => { if (zf == null || f <= zf) return 0; const u = clamp((f - zf) / ZOOM_F); return 1 - Math.pow(1 - (0.35 * ss(0, 1, u) + 0.65 * u), 3); };
const Peta = ({ s }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const titik = (s.titik || []).map((t) => ({ ...t, p: proyeksi([t.lon, t.lat]) }));
  const ke = titik[Math.min(s.zoom_ke ?? titik.length - 1, titik.length - 1)];
  const zf = s.zoom_at != null && ke ? Math.round((s.zoom_at - s.start) * fps) : null;
  const e = terbang(f, zf);
  const laju = Math.abs(terbang(f + 1, zf) - e);  // how fast the camera moves now, for the blur
  const kabur = Math.min(5, laju * 160);
  const z = lerp(1.25, 1, ss(0, 60, f)) * lerp(1, ZOOM_KALI, e);
  const cx = ke ? lerp(1000, ke.p[0], e) : 1000, cy = ke ? lerp(560, ke.p[1], e) : 560;  // map point at the centre
  const ox = lerp(1000, 960, e), oy = lerp(560, 600, e);  // where on screen that point sits
  const layar = (p) => [ox + (p[0] - cx) * z, oy + (p[1] - cy) * z];
  const panah = s.panah && titik.length > 1 ? ss(30, 80, f) : 0;
  const zoom = `translate(${ox} ${oy}) scale(${z}) translate(${-cx} ${-cy})`;
  const mendarat = zf == null ? 0 : ss(zf + ZOOM_F - 8, zf + ZOOM_F + 6, f);
  return (
    <AbsoluteFill style={{ background: "#0B2A3C", overflow: "hidden" }}>
      {s.peta_img ? (
        // real satellite relief (NASA Blue Marble, public domain), cut to the same Mercator frame as the pins
        <Img src={staticFile(s.peta_img)} style={{ position: "absolute", left: 0, top: 0, width: 1920, height: 1080, transform: `translate(${ox}px,${oy}px) scale(${z}) translate(${-cx}px,${-cy}px)`, transformOrigin: "0 0", filter: `saturate(1.15) contrast(1.05) blur(${kabur}px)` }} />
      ) : null}
      <Svg>
        <defs>
          <DS id="dsp" dx={0} dy={8} b={10} o={0.45} c="#000" />
          <filter id="pglow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="8" /></filter>
          <radialGradient id="pvig" cx="50%" cy="50%" r="72%"><stop offset=".55" stopColor="#000" stopOpacity="0" /><stop offset="1" stopColor="#000" stopOpacity=".6" /></radialGradient>
        </defs>
        <g transform={zoom} style={{ filter: kabur > 0.3 ? `blur(${kabur}px)` : undefined }}>
          {!s.peta_img && <><path d={darat()} fill="#F4CE95" stroke="#F4CE95" strokeWidth="22" strokeLinejoin="round" /><path d={darat()} fill="#C96A3A" stroke="#8E3B34" strokeWidth="2" /></>}
          {s.peta_img && <path d={darat()} fill="none" stroke="#FFF4DC" strokeWidth="2" opacity=".35" />}
          {panah > 0 && <path d={`M${titik[0].p[0]} ${titik[0].p[1]}Q${(titik[0].p[0] + titik[1].p[0]) / 2} ${Math.min(titik[0].p[1], titik[1].p[1]) - 160} ${titik[1].p[0]} ${titik[1].p[1]}`} fill="none" stroke="#FFD35A" strokeWidth="10" strokeLinecap="round" pathLength="1" strokeDasharray="1" strokeDashoffset={1 - panah} />}
        </g>
        <rect width="1920" height="1080" fill="url(#pvig)" />
        {ke && mendarat > 0 && (() => {  // after landing: the rest of the map dims and a ring pulses around the place
          const [x, y] = layar(ke.p);
          const d = ((f - zf - ZOOM_F) / 30) % 1;
          return (
            <g>
              <defs><radialGradient id="psorot" cx={x / 1920} cy={y / 1080} r=".55"><stop offset=".12" stopColor="#000" stopOpacity="0" /><stop offset="1" stopColor="#000" stopOpacity=".5" /></radialGradient></defs>
              <rect width="1920" height="1080" fill="url(#psorot)" opacity={mendarat} />
              <circle cx={x} cy={y} r={70 + Math.max(0, d) * 90} fill="none" stroke="#FFD35A" strokeWidth="6" opacity={mendarat * (1 - Math.max(0, d))} />
              <circle cx={x} cy={y} r={58} fill="none" stroke="#fff" strokeWidth="4" opacity={mendarat * 0.9} />
            </g>
          );
        })()}
        {titik.map((t, i) => {
          const q = clamp(sp(f, 10 + i * 18));
          const [x, y] = layar(t.p);
          const w = Math.max(t.nama.length * 23, 140) + 48;
          const denyut = (f / 40 + i * 0.3) % 1;
          return (
            <g key={i} opacity={q}>
              <circle cx={x} cy={y} r={14 + denyut * 60} fill="none" stroke="#fff" strokeWidth="3" opacity={(1 - denyut) * 0.8} />
              <circle cx={x} cy={y} r="22" fill={MERAH} filter="url(#pglow)" opacity=".8" />
              <circle cx={x} cy={y} r="12" fill="#fff" stroke={MERAH} strokeWidth="6" />
              <path d={`M${x} ${y - 16}L${x} ${y - 78}`} stroke="#fff" strokeWidth="4" />
              <g filter="url(#dsp)">
                <rect x={x - w / 2} y={y - 148} width={w} height="70" rx="8" fill={MERAH} />
                <text x={x} y={y - 101} textAnchor="middle" fontFamily={PJ} fontWeight="800" fontSize="38" fill="#fff">{t.nama}</text>
              </g>
            </g>
          );
        })}
      </Svg>
      {s.label && <Label x={90} y={84} s={34}>{s.label}</Label>}
      {s.judul && <JudulDepan teks={s.judul} x={90} y={s.label ? 150 : 90} w={1100} ukuran={84} />}
    </AbsoluteFill>
  );
};

const ledak = (cx, cy, r1, r2, n, seed) => { const r = rng(seed), p = []; for (let i = 0; i < n * 2; i++) { const a = i / (n * 2) * 6.2832 - 1.57, q = (i % 2 ? r2 : r1) * (0.84 + r() * 0.32); p.push(`${(cx + q * Math.cos(a) * 1.2).toFixed(1)},${(cy + q * Math.sin(a) * 0.8).toFixed(1)}`); } return p.join(" "); };
const Komik = ({ s, k }) => {
  const f = useCurrentFrame();
  const q = sp(f, 4, { damping: 8 });
  return (
    <AbsoluteFill style={{ background: "radial-gradient(circle at 47% 48%, #3E5F86 0%, #1B2B44 45%, #080D18 100%)", overflow: "hidden" }}>
      <Svg>
        {Array.from({ length: 24 }).map((_, i) => { const a = i / 24 * 6.2832 + f * 0.006; return <path key={i} d={`M900 520L${900 + 1300 * Math.cos(a)} ${520 + 1300 * Math.sin(a)}L${900 + 1300 * Math.cos(a + 0.131)} ${520 + 1300 * Math.sin(a + 0.131)}Z`} fill="#DDEBFF" opacity=".07" />; })}
        <g transform={`translate(900 500) scale(${q}) rotate(-5) translate(-900 -500)`}>
          <polygon points={ledak(915, 530, 440, 300, 16, k + 3)} fill="#000" opacity=".35" />
          <polygon points={ledak(900, 500, 440, 300, 16, k + 3)} fill={MERAH} />
          <polygon points={ledak(900, 500, 360, 250, 16, k + 3)} fill="#fff" />
          <text x="900" y={(s.seru || "").length > 9 ? 560 : 590} textAnchor="middle" fontFamily="Bangers" fontSize={(s.seru || "").length > 9 ? 150 : 230} fill="#FFDD00" stroke="#111" strokeWidth="16" paintOrder="stroke">{(s.seru || "WOW!").toUpperCase()}</text>
        </g>
      </Svg>
      {s.judul && <Label x={90} y={90} s={40}>{s.judul}</Label>}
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
    return <Svg><defs><radialGradient id="pudarAsap"><stop offset="0" stopColor="#E8E2DA" stopOpacity="1" /><stop offset=".55" stopColor="#E8E2DA" stopOpacity=".55" /><stop offset="1" stopColor="#E8E2DA" stopOpacity="0" /></radialGradient></defs>{Array.from({ length: 7 }).map((_, i) => { const t = ((f / 160 + i / 7) % 1); return <circle key={i} cx={300 + i * 230 + Math.sin(i * 3 + f / 60) * 60} cy={1120 - t * 700} r={(120 + t * 200) * 1.4} fill="url(#pudarAsap)" opacity={Math.sin(t * 3.14) * 0.3} />; })}</Svg>;
  }
  if (jenis === "kabut") {
    // ojan 28 Des: the mist fades to nothing at its edge, so it never shows as an oval
    return <Svg><defs><radialGradient id="pudarKabut"><stop offset="0" stopColor="#FFF6E6" stopOpacity="1" /><stop offset=".5" stopColor="#FFF6E6" stopOpacity=".6" /><stop offset="1" stopColor="#FFF6E6" stopOpacity="0" /></radialGradient></defs>{[0, 1, 2].map((i) => { const x = ((f * (0.6 + i * 0.3) + i * 700) % 2800) - 900; return <ellipse key={i} cx={x} cy={760 + i * 90} rx={1100} ry={190} fill="url(#pudarKabut)" opacity={0.3 + i * 0.07} />; })}</Svg>;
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
      {s.klip
        /* ojan 29 Des: a Google Flow clip plays muted (the narration stays on top) with only a slow push-in, since the clip
           brings its own camera move; it is already fitted to the scene (slowed a little or holding its last frame) */
        ? <OffthreadVideo src={staticFile(s.klip)} muted style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover", transform: `scale(${lerp(1, 1.04, t)})` }} />
        : <Img src={staticFile(s.gambar)} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover", transform: `scale(${sc}) translate(${x}%, ${y}%)` }} />}
      {!s.klip && s.efek !== "hujan" && <div style={{ position: "absolute", inset: 0, background: `linear-gradient(105deg, transparent ${(sapu / 30).toFixed(1)}%, rgba(255,230,170,.16) ${(sapu / 30 + 8).toFixed(1)}%, transparent ${(sapu / 30 + 18).toFixed(1)}%)`, mixBlendMode: "screen" }} />}
      {!s.klip && <Partikel jenis={s.efek} f={f} dur={dur} />}
      <InfoGambar s={s} dur={dur} />
      {s.tokoh && <div style={{ position: "absolute", right: 44, bottom: 132, fontFamily: PJ, fontWeight: 700, fontSize: 28, color: "rgba(255,255,255,.95)", background: "rgba(0,0,0,.5)", padding: "6px 16px 8px", borderRadius: 6, letterSpacing: 1 }}>Ilustrasi</div>}
      {s.judul && (
        <>
          <div style={{ position: "absolute", left: 0, top: 0, width: 1300, height: 520, background: "radial-gradient(ellipse at 0% 0%, rgba(0,0,0,.55), transparent 70%)", opacity: clamp(q) }} />
          <div style={{ position: "absolute", left: 0, top: 0, transform: `translateX(${(1 - q) * -700}px)` }}>
            {s.label && <Label x={80} y={100} s={30}>{s.label}</Label>}
            <JudulDepan teks={s.judul} sorot={s.sorot} x={80} y={s.label ? 164 : 110} w={900} ukuran={84} />
          </div>
        </>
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
const WARNA_BAB = ["#E23B3B", "#2BB3A3", "#F2A541", "#7B6CF6", "#E86A92", "#4DA3FF"];
/* chapter card (ojan 26 Des: "perbagus lagi, terlalu simple"): the scene behind blurs and darkens, light sweeps across,
   a huge outlined chapter number, the name rises word by word, a gold line draws out and dots show where we are */
const KartuBab = ({ b, urut, total }) => {
  const f = useCurrentFrame();
  const masuk = ss(0, 14, f), keluar = ss(66, 84, f);
  const tampil = masuk * (1 - keluar);
  const warna = WARNA_BAB[urut % WARNA_BAB.length];
  const kata = (b.nama || "").split(" ");
  const garis = ss(16, 44, f);
  const sapu = interpolate(f, [6, 60], [-40, 140], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const r = rng(urut * 7 + 1);
  const motes = Array.from({ length: 36 }).map(() => [r() * 1920, r() * 1080, 2 + r() * 4, r() * 6.28]);
  return (
    <AbsoluteFill style={{ zIndex: 30, overflow: "hidden", opacity: tampil }}>
      <div style={{ position: "absolute", inset: 0, background: `radial-gradient(ellipse at 28% 52%, ${warna}66 0%, transparent 50%), radial-gradient(ellipse at 80% 20%, #FFD35A22 0%, transparent 45%), linear-gradient(120deg, #070B14 0%, #0E1626 55%, #05070C 100%)` }} />
      <Svg>{[0, 1, 2, 3, 4].map((i) => { const x = 200 + i * 380 + Math.sin(f / 40 + i) * 20; return <path key={i} d={`M${x} -40L${x + 120} -40L${x + 420} 1120L${x + 260} 1120Z`} fill="#FFF1D6" opacity={0.035 + 0.02 * Math.sin(f / 25 + i)} />; })}</Svg>
      <div style={{ position: "absolute", inset: 0, background: `linear-gradient(105deg, transparent ${sapu - 12}%, rgba(255,240,210,.22) ${sapu}%, transparent ${sapu + 10}%)`, mixBlendMode: "screen" }} />
      <Svg>{motes.map(([x, y, rr, a], i) => <circle key={i} cx={x + Math.sin(f / 30 + a) * 30} cy={(y - f * 1.2 + 1200) % 1100} r={rr} fill="#FFE9C6" opacity={0.25 + 0.3 * Math.sin(f / 12 + a)} />)}</Svg>
      <div style={{ position: "absolute", left: 120, top: 170, fontFamily: PJ, fontWeight: 800, fontSize: 560, lineHeight: 1, letterSpacing: -30, color: "transparent", WebkitTextStroke: `4px ${warna}`, opacity: 0.55, transform: `translateX(${(1 - masuk) * -200}px) scale(${1.08 - 0.08 * ss(0, 80, f)})`, transformOrigin: "left center" }}>{String(urut).padStart(2, "0")}</div>
      <div style={{ position: "absolute", left: 160, top: 360 }}>
        <div style={{ display: "inline-flex", alignItems: "center", gap: 16, opacity: ss(6, 16, f), transform: `translateY(${(1 - ss(6, 16, f)) * 20}px)` }}>
          <div style={{ background: warna, color: "#fff", fontFamily: PJ, fontWeight: 800, fontSize: 34, padding: "8px 18px 10px", borderRadius: 6, whiteSpace: "nowrap" }}>BAB {String(urut).padStart(2, "0")}</div>
          <div style={{ fontFamily: PJ, fontWeight: 700, fontSize: 30, color: "rgba(255,255,255,.75)", letterSpacing: 4 }}>DARI {String(total).padStart(2, "0")}</div>
        </div>
        <div style={{ marginTop: 18, fontFamily: PJ, fontWeight: 800, fontSize: (b.nama || "").length > 22 ? 104 : 132, lineHeight: 1.02, color: "#fff", letterSpacing: -4, maxWidth: 1500, textShadow: "0 10px 40px rgba(0,0,0,.5)" }}>
          {kata.map((w, i) => { const q = clamp(sp(f, 10 + i * 4, { damping: 14 })); return <span key={i} style={{ display: "inline-block", marginRight: 26, opacity: q, transform: `translateY(${(1 - q) * 60}px)` }}>{w}</span>; })}
        </div>
        <div style={{ marginTop: 26, height: 6, width: 620 * garis, borderRadius: 3, background: `linear-gradient(90deg, #FFD35A, ${warna})`, boxShadow: "0 0 20px #FFD35A88" }} />
        <div style={{ marginTop: 26, display: "flex", gap: 12, opacity: ss(24, 36, f) }}>
          {Array.from({ length: total }).map((_, i) => <div key={i} style={{ width: i + 1 === urut ? 44 : 14, height: 14, borderRadius: 7, background: i + 1 < urut ? "rgba(255,255,255,.75)" : i + 1 === urut ? "#FFD35A" : "rgba(255,255,255,.25)" }} />)}
        </div>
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

const Grade = () => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    <div style={{ position: "absolute", inset: 0, background: "linear-gradient(180deg, rgba(255,246,228,.18) 0%, transparent 40%, rgba(20,10,20,.28) 100%)" }} />
    <div style={{ position: "absolute", inset: 0, background: "radial-gradient(ellipse at 50% 42%, transparent 50%, rgba(10,5,12,.5) 100%)" }} />
  </AbsoluteFill>
);

const Debu = () => { const f = useCurrentFrame(); return <AbsoluteFill style={{ pointerEvents: "none" }}><Partikel jenis="debu" f={f} /></AbsoluteFill>; };

const Silang = ({ dur, children }) => {
  const f = useCurrentFrame();
  return <AbsoluteFill style={{ opacity: interpolate(f, [0, 8, dur, dur + 8], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) }}>{children}</AbsoluteFill>;
};

/* ---------- ojan 28 Des: Disney principles (from make-disney-animation, MIT), from episode 4 on ---------- */
let DISNEY = false;
// the object squashes down, springs up taller than itself and settles (anticipation, squash & stretch, follow-through),
// then keeps breathing; width follows height so its volume stays the same. Pivot at its base.
const remasNapas = (f, cx, base) => {
  const turun = ss(0, 7, f) * (1 - ss(7, 12, f));                                // crouch
  const pegas = f < 7 ? 0 : Math.exp(-(f - 7) / 9) * Math.sin((f - 7) / 3.2);    // spring up and settle
  const napas = 0.012 * Math.sin(f / 24) * ss(20, 40, f);                       // slow breathing once settled
  const sy = 1 - 0.1 * turun + 0.12 * pegas + napas;
  const sx = 1 / Math.sqrt(sy);
  const naik = f < 12 ? (1 - ss(0, 12, f)) * 60 : 0;                             // rises into place
  return `translate(${cx} ${base + naik}) scale(${sx} ${sy}) translate(${-cx} ${-base})`;
};
// a number pulls in a little, then pops out wider and settles
const remasAngka = (f) => {
  const tarik = ss(0, 6, f) * (1 - ss(6, 9, f));
  const pegas = f < 6 ? 0 : Math.exp(-(f - 6) / 8) * Math.sin((f - 6) / 2.8);
  const s = (f < 6 ? 0.75 + 0.2 * ss(0, 6, f) : 1) - 0.06 * tarik + 0.1 * pegas;
  return `scale(${s * (1 + 0.06 * pegas)}, ${s * (1 - 0.05 * pegas)})`;
};
// a big moment: the camera eases back a touch while the sound goes quiet, then punches in about 5%, shakes and settles,
// with a short warm flash
const Kamera = ({ z, children }) => {
  const f = useCurrentFrame();
  if (!DISNEY || z == null) return children;
  const d = f - z;
  const mundur = d < 0 ? ss(-10, 0, d) * 0.015 : 0;
  const pukul = d >= 0 ? 0.05 * Math.exp(-d / 14) * (1 + 0.25 * Math.sin(d / 2.5)) : 0;
  const goyang = d >= 0 ? Math.exp(-d / 6) : 0;
  const gx = goyang * 12 * Math.sin(d * 2.1), gy = goyang * 8 * Math.cos(d * 2.7);
  const lebih = 0.03 * ss(-26, -14, d) * (1 - ss(40, 70, d));  // a little overscan so pulling back or shaking never shows an edge
  const kilat = interpolate(d, [-1, 0, 1, 6], [0, 0.32, 0.14, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ transform: `translate(${gx}px, ${gy}px) scale(${1 + lebih - mundur + pukul})` }}>{children}</AbsoluteFill>
      {kilat > 0 && <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 45%, #FFF6E0, #FFD9A0)", opacity: kilat, pointerEvents: "none" }} />}
    </AbsoluteFill>
  );
};

export const FlatPanjang = (p) => {
  DISNEY = (p.episode || 0) >= 4;
  aturCandi(p.candi);  // which temple the drawings show (Borobudur or Prambanan)
  aturSuasana(p.suasana);  // bright Kok Bisa daylight (ep 1-2), the dark 26 Des look, or the painted "lukis" look
  aturEpisode(p.episode);  // ojan 27 Des: every episode its own colours, sun, focus object and particles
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
            <Silang dur={dur}><Kamera z={s.puncak != null ? Math.round((s.puncak - s.start) * fps) : null}><LatarCtx.Provider value={{ pemandangan: s.pemandangan, waktu: s.jam }}><C s={s} k={k} from={from} dur={dur} polos /></LatarCtx.Provider></Kamera>{s.jenis === "kustom" && <Grade />}{s.jenis !== "gambar" && s.jenis !== "peta" && <Debu />}</Silang>
          </Sequence>
        );
      })}
      <Tekstur />
      {babKini && <Pill urut={urut} nama={babKini.nama} />}
      {p.bab.map((b, i) => i > 0 && (
        <Sequence key={b.no} from={Math.round(b.start * fps)} durationInFrames={84} layout="none"><KartuBab b={b} urut={i + 1} total={p.bab.length} /></Sequence>
      ))}
      <Subtitle words={p.words} />
      <Kemajuan bab={p.bab} durasi={p.duration} />
    </AbsoluteFill>
  );
};
