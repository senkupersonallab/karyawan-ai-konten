import React, { useMemo } from "react";
import { AbsoluteFill, Audio, Img, interpolate, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { PetaAsli } from "./PetaAsli";
import { Word } from "./Video";

// Long horizontal video (16:9, 8-10 min) in the collage style: real photos in white frames with tape, a real paper
// map, ojan's Gemini pictures, typewriter labels, red handwriting, a chapter card when a new block starts, subtitles
// and a chapter progress bar. Every colour and font is in TEMA, so the look can be swapped without touching the layout.

export const TEMA = {
  kertas: "#EFE6D2",
  kertasGelap: "#E2D5B9",
  tinta: "#2B2A33",
  navy: "#1F2A5C",
  kuning: "#FFC93C",
  merah: "#D7263D",
  aksen: ["#2EC4B6", "#FF6B6B", "#3A6BFF", "#FF9F45", "#8E3FD6"],
  serif: "'DM Serif Display', Georgia, serif",
  ketik: "'Special Elite', 'Courier New', monospace",
  tangan: "'Permanent Marker', 'Caveat', cursive",
  tebal: "'Poppins', 'Inter', sans-serif",
};
const T = TEMA;
const W = 1920, H = 1080;
const SUB_Y = 905; // top of the subtitle band; pictures stay above it

type Pic = { src: string; w: number; h: number; kredit?: string };
export type PanjangScene = {
  start: number;
  end: number;
  blok: number;
  jenis: "foto" | "dua" | "peta" | "gemini" | "daftar" | "waktu" | "kosong";
  foto?: Pic | null;
  foto2?: Pic | null;
  gemini?: Pic | null;
  /** number of the Gemini picture this scene waits for (shown as an empty frame in the layout preview) */
  geminiNo?: number;
  geminiIde?: string;
  judul?: string;
  label?: string;
  coretan?: string;
  angka?: string;
  lokasi?: { nama: string; lat: number; lon: number } | null;
  daftar?: { teks: string; at: number }[];
  waktu?: { tahun: string; teks: string; at: number }[];
  aksen?: string[];
};
export type Bab = { no: number; nama: string; start: number; end: number };
export type PanjangProps = {
  title: string;
  handle: string;
  audio: string | null;
  music: string | null;
  musicVolume: number;
  words: Word[];
  scenes: PanjangScene[];
  bab: Bab[];
  duration: number;
  varian?: number;
};

const Fonts: React.FC = () => (
  <style>{`
    @font-face { font-family: 'DM Serif Display'; src: url(${staticFile("fonts/DMSerifDisplay.woff2")}); }
    @font-face { font-family: 'Special Elite'; src: url(${staticFile("fonts/SpecialElite.woff2")}); }
    @font-face { font-family: 'Permanent Marker'; src: url(${staticFile("fonts/PermanentMarker.woff2")}); }
    @font-face { font-family: Poppins; font-weight: 800; src: url(${staticFile("fonts/Poppins-800.ttf")}); }
    @font-face { font-family: Poppins; font-weight: 700; src: url(${staticFile("fonts/Poppins-700.ttf")}); }
    @font-face { font-family: Poppins; font-weight: 500; src: url(${staticFile("fonts/Poppins-500.ttf")}); }
  `}</style>
);

let SEED = 0;
const rnd = (n: number) => {
  const x = Math.sin((n + SEED * 7.31) * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
};
const warnaBab = (no: number) => T.aksen[(no - 1 + SEED) % T.aksen.length];

/* ---------------- board */
const Papan: React.FC = () => {
  const f = useCurrentFrame();
  const sobek = useMemo(() => Array.from({ length: 14 }).map((_, i) => ({
    x: rnd(i + 1) * W, y: rnd(i + 20) * H, w: 220 + rnd(i + 40) * 300, h: 120 + rnd(i + 60) * 200, r: (rnd(i + 80) - 0.5) * 30,
  })), []);
  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 40%, ${T.kertas} 55%, ${T.kertasGelap} 100%)` }}>
      {sobek.map((s, i) => (
        <div key={i} style={{
          position: "absolute", left: s.x - s.w / 2, top: s.y - s.h / 2, width: s.w, height: s.h, transform: `rotate(${s.r}deg)`,
          background: i % 3 ? "rgba(255,255,255,.35)" : "rgba(160,130,90,.10)", padding: 16, boxSizing: "border-box",
        }}>
          {Array.from({ length: Math.floor(s.h / 24) }).map((__, l) => (
            <div key={l} style={{ height: 6, marginBottom: 12, width: `${60 + rnd(i * 13 + l) * 38}%`, background: "rgba(60,50,40,.09)" }} />
          ))}
        </div>
      ))}
      <svg width={W} height={H} style={{ position: "absolute", inset: 0, opacity: 0.3, mixBlendMode: "multiply" }}>
        <filter id="kertas"><feTurbulence type="fractalNoise" baseFrequency="0.011" numOctaves={4} seed={7} />
          <feColorMatrix values="0 0 0 0 .5  0 0 0 0 .45  0 0 0 0 .4  0 0 0 .9 0" /></filter>
        <rect width="100%" height="100%" filter="url(#kertas)" />
      </svg>
      <AbsoluteFill style={{
        mixBlendMode: "multiply", opacity: 0.16, filter: "blur(22px)",
        background: "repeating-linear-gradient(115deg, rgba(60,40,20,0) 0px, rgba(60,40,20,0) 90px, rgba(60,40,20,.9) 140px, rgba(60,40,20,0) 190px)",
        backgroundPosition: `${f * 0.5}px 0px`,
      }} />
    </AbsoluteFill>
  );
};

/* ---------------- pasted pieces */
const useMasuk = (delay: number) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: f - delay, fps, config: { damping: 14, stiffness: 120 } });
};

const Tempel: React.FC<{ x: number; y: number; rot: number; delay: number; children: React.ReactNode; z?: number; dari?: "atas" | "kiri" | "kanan" }> =
  ({ x, y, rot, delay, children, z = 1, dari = "atas" }) => {
    const f = useCurrentFrame();
    const s = useMasuk(delay);
    if (f < delay) return null;
    const napas = Math.sin((f + x) / 40) * 0.8;
    const geser = dari === "kiri" ? (1 - s) * -900 : dari === "kanan" ? (1 - s) * 900 : 0;
    const skala = dari === "atas" ? 1.18 - 0.18 * s : 1;
    return (
      <div style={{
        position: "absolute", left: x, top: y, zIndex: z, opacity: Math.min(1, s * 2.5),
        transform: `translate(-50%, -50%) translateX(${geser}px) rotate(${rot + napas + (1 - s) * (dari === "atas" ? 0 : 12)}deg) scale(${skala})`,
      }}>{children}</div>
    );
  };

const Selotip: React.FC<{ sisi: "kiri" | "kanan"; warna?: string }> = ({ sisi, warna }) => (
  <div style={{
    position: "absolute", top: -20, [sisi === "kiri" ? "left" : "right"]: -30, width: 150, height: 46, zIndex: 3,
    background: warna ?? (sisi === "kiri" ? "rgba(255,201,60,.85)" : "rgba(255,107,107,.8)"),
    transform: `rotate(${sisi === "kiri" ? -36 : 36}deg)`, boxShadow: "0 2px 4px rgba(0,0,0,.15)",
  }} />
);

// photo in a white frame with a slow zoom and pan inside (Ken Burns); credit line under it for CC BY photos
const Foto: React.FC<{ pic: Pic; lebar: number; maks: number; delay: number; dur: number; tag?: string; arah?: number }> =
  ({ pic, lebar, maks, delay, dur, tag, arah = 1 }) => {
    const f = useCurrentFrame();
    const p = Math.min(1, Math.max(0, (f - delay) / Math.max(dur, 1)));
    let w = lebar, h = lebar * (pic.h / pic.w);
    if (h > maks) { h = maks; w = maks * (pic.w / pic.h); }
    const z = 1.04 + p * 0.1;
    return (
      <div style={{ position: "relative", background: "#fff", padding: 14, borderRadius: 12, boxShadow: `18px 18px 0 ${T.kuning}, 0 22px 40px rgba(0,0,0,.28)` }}>
        <div style={{ width: w, height: h, overflow: "hidden", borderRadius: 6 }}>
          <Img src={staticFile(pic.src)} style={{
            width: "100%", height: "100%", objectFit: "cover", display: "block", filter: "saturate(1.12) contrast(1.05)",
            transform: `scale(${z}) translateX(${arah * (p - 0.5) * 24}px)`,
          }} />
        </div>
        <Selotip sisi="kiri" />
        <Selotip sisi="kanan" />
        {tag && <div style={{ position: "absolute", right: 28, top: 28, background: "rgba(31,42,92,.9)", color: "#fff", fontFamily: T.tebal, fontWeight: 700, fontSize: 24, letterSpacing: 3, padding: "6px 14px", borderRadius: 8 }}>{tag}</div>}
        {pic.kredit && <div style={{ position: "absolute", right: 22, bottom: 22, maxWidth: w - 40, overflow: "hidden", textOverflow: "ellipsis", fontFamily: T.tebal, fontWeight: 500, fontSize: 16, color: "#fff", background: "rgba(0,0,0,.45)", padding: "3px 10px", borderRadius: 6, whiteSpace: "nowrap" }}>{pic.kredit}</div>}
      </div>
    );
  };

// empty frame where ojan's Gemini picture will go (layout preview only; the real render uses a photo instead when missing)
const BingkaiKosong: React.FC<{ no?: number; ide?: string; lebar: number }> = ({ no, ide, lebar }) => (
  <div style={{ background: "#fff", padding: 14, borderRadius: 12, boxShadow: `18px 18px 0 ${T.kuning}, 0 22px 40px rgba(0,0,0,.28)` }}>
    <div style={{
      width: lebar, height: lebar * 9 / 16, border: `5px dashed ${T.navy}`, borderRadius: 6, boxSizing: "border-box", display: "flex",
      flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 18, background: "#F6F1E6", padding: 60, textAlign: "center",
    }}>
      <div style={{ fontFamily: T.tebal, fontWeight: 800, fontSize: 54, color: T.navy }}>GAMBAR GEMINI {no ?? ""}</div>
      <div style={{ fontFamily: T.ketik, fontSize: 30, color: T.tinta, lineHeight: 1.35 }}>{ide}</div>
    </div>
  </div>
);

const Label: React.FC<{ teks: string; size?: number }> = ({ teks, size = 34 }) => (
  <div style={{ background: "#FBF7EE", padding: "12px 22px", fontFamily: T.ketik, fontSize: size, color: T.tinta, boxShadow: "0 6px 12px rgba(0,0,0,.18)", whiteSpace: "nowrap", border: "2px solid rgba(43,42,51,.15)" }}>{teks}</div>
);

const PitaJudul: React.FC<{ teks: string; size?: number }> = ({ teks, size = 64 }) => (
  <div style={{ background: T.tinta, color: "#fff", fontFamily: T.tebal, fontWeight: 800, fontSize: size, padding: "10px 34px 14px", letterSpacing: 1, whiteSpace: "nowrap",
    clipPath: "polygon(0 8%, 3% 0, 97% 4%, 100% 0, 99% 92%, 96% 100%, 2% 96%, 0 100%)", textTransform: "uppercase" }}>{teks}</div>
);

const Angka: React.FC<{ teks: string; size?: number }> = ({ teks, size = 96 }) => (
  <div style={{ background: T.kuning, color: T.navy, fontFamily: T.tebal, fontWeight: 800, fontSize: size, padding: "12px 38px 16px", borderRadius: 22, boxShadow: `9px 9px 0 ${T.navy}`, whiteSpace: "nowrap" }}>{teks}</div>
);

const Coretan: React.FC<{ teks: string; delay: number; size?: number }> = ({ teks, delay, size = 64 }) => {
  const f = useCurrentFrame();
  const n = Math.round(interpolate(f - delay, [0, 18], [0, teks.length], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
  return <div style={{ fontFamily: T.tangan, color: T.merah, fontSize: size, whiteSpace: "nowrap", textShadow: "0 2px 0 rgba(255,255,255,.6)" }}>{teks.slice(0, n)}</div>;
};

const PetaKertas: React.FC<{ lok: NonNullable<PanjangScene["lokasi"]>; delay: number; Wp: number; Hp: number }> = ({ lok, delay, Wp, Hp }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const drop = spring({ frame: f - delay - 10, fps, config: { damping: 9 } });
  return (
    <div style={{ position: "relative", width: Wp, filter: "drop-shadow(0 14px 16px rgba(0,0,0,.33))" }}>
      <div style={{ clipPath: "polygon(1% 3%, 30% 0, 62% 2%, 99% 1%, 100% 40%, 98% 97%, 60% 100%, 25% 98%, 0 100%, 2% 55%)" }}>
        <PetaAsli lok={lok} W={Wp} H={Hp} f={f} drop={drop} />
      </div>
      <div style={{ position: "absolute", left: 20, bottom: -64, transform: "rotate(-3deg)" }}><Coretan teks={lok.nama} delay={delay + 14} size={48} /></div>
    </div>
  );
};

const Daftar: React.FC<{ judul?: string; isi: { teks: string; at: number }[]; fps: number; dari: number; geser: number }> = ({ judul, isi, fps, dari, geser }) => {
  const f = useCurrentFrame();
  return (
    <div style={{ background: "#FBF7EE", padding: "38px 50px 44px", width: 760, boxShadow: `16px 16px 0 ${T.navy}, 0 20px 36px rgba(0,0,0,.25)`, borderRadius: 10,
      backgroundImage: "repeating-linear-gradient(transparent 0 58px, rgba(58,107,255,.18) 58px 60px)" }}>
      {judul && <div style={{ fontFamily: T.tebal, fontWeight: 800, fontSize: 46, color: T.navy, marginBottom: 18 }}>{judul}</div>}
      {isi.map((x, i) => {
        const mulai = Math.max(dari, Math.round(x.at * fps) - geser);
        const s = Math.min(1, Math.max(0, (f - mulai) / 10));
        return (
          <div key={i} style={{ display: "flex", alignItems: "center", gap: 20, margin: "12px 0", opacity: s, transform: `translateX(${(1 - s) * -40}px)` }}>
            <div style={{ width: 54, height: 54, borderRadius: 27, background: T.merah, color: "#fff", fontFamily: T.tebal, fontWeight: 800, fontSize: 30, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>{i + 1}</div>
            <div style={{ fontFamily: T.tebal, fontWeight: 700, fontSize: 40, color: T.tinta, lineHeight: 1.15 }}>{x.teks}</div>
          </div>
        );
      })}
    </div>
  );
};

const GarisWaktu: React.FC<{ isi: { tahun: string; teks: string; at: number }[]; fps: number; dari: number; geser: number }> = ({ isi, fps, dari, geser }) => {
  const f = useCurrentFrame();
  const lebar = 1560;
  const step = lebar / Math.max(isi.length - 1, 1);
  const akhir = Math.max(dari, Math.round((isi[isi.length - 1]?.at ?? 0) * fps) - geser);
  const garis = interpolate(f, [dari, akhir + 10], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "relative", width: lebar, height: 360, margin: "0 150px" }}>
      <div style={{ position: "absolute", left: 0, top: 170, height: 10, width: lebar * (isi.length > 1 ? garis : 1), background: T.navy, borderRadius: 5 }} />
      {isi.map((x, i) => {
        const s = Math.min(1, Math.max(0, (f - Math.max(dari, Math.round(x.at * fps) - geser)) / 10));
        const atas = i % 2 === 0;
        return (
          <div key={i} style={{ position: "absolute", left: (isi.length > 1 ? i * step : lebar / 2) - 140, width: 280, top: 0, height: 360, opacity: s, textAlign: "center" }}>
            <div style={{ position: "absolute", left: 122, top: 157, width: 36, height: 36, borderRadius: 18, background: T.merah, border: "6px solid #fff", boxSizing: "border-box" }} />
            <div style={{ position: "absolute", left: 0, right: 0, top: atas ? 40 : 220, fontFamily: T.tebal, fontWeight: 800, fontSize: 52, color: T.navy }}>{x.tahun}</div>
            <div style={{ position: "absolute", left: 0, right: 0, top: atas ? 104 : 286, fontFamily: T.ketik, fontSize: 26, color: T.tinta }}>{x.teks}</div>
          </div>
        );
      })}
    </div>
  );
};

/* ---------------- one scene: pieces arrive one after another while the narration runs */
const Adegan: React.FC<{ s: PanjangScene; k: number; from: number; dur: number; semua?: boolean }> = ({ s, k, from, dur, semua }) => {
  const { fps } = useVideoConfig();
  const at = (q: number) => (semua ? 0 : Math.round(Math.min(dur * q, q * 90)));
  const rot = (rnd(k + 5) - 0.5) * 5;
  const arah = rnd(k + 9) > 0.5 ? 1 : -1;
  const kiri = rnd(k + 3) > 0.5; // which side the main picture sits on (mirror for variety)
  const X = (x: number) => (kiri ? x : W - x);
  const ada = [s.label, s.angka, s.coretan].filter(Boolean).length;
  const gambar = s.jenis === "gemini" ? s.gemini ?? null : s.foto ?? null;
  const pieces: React.ReactNode[] = [];
  const pasangSamping = (x: number, y0: number) => {
    let y = y0;
    if (s.judul) { pieces.push(<Tempel key="j" x={x} y={y} rot={-2} delay={at(0.05)} z={6}><PitaJudul teks={s.judul} size={s.judul.length > 14 ? 50 : 62} /></Tempel>); y += 130; }
    if (s.label) { pieces.push(<Tempel key="l" x={x} y={y} rot={2} delay={at(0.18)} z={6}><Label teks={s.label} /></Tempel>); y += 120; }
    if (s.angka) { pieces.push(<Tempel key="a" x={x} y={y + 30} rot={-3} delay={at(0.35)} z={6}><Angka teks={s.angka} size={s.angka.length > 9 ? 70 : 92} /></Tempel>); y += 190; }
    if (s.coretan) pieces.push(<Tempel key="c" x={x} y={y + 20} rot={-5} delay={at(0.55)} z={7}><Coretan teks={s.coretan} delay={at(0.55)} /></Tempel>);
  };
  const samping = ada > 0 || !!s.judul;
  if (s.jenis === "peta" && s.lokasi) {
    pieces.push(<Tempel key="p" x={X(560)} y={440} rot={rot} delay={at(0)} dari={kiri ? "kiri" : "kanan"}><PetaKertas lok={s.lokasi} delay={at(0)} Wp={860} Hp={620} /></Tempel>);
    if (s.foto) pieces.push(<Tempel key="f" x={X(1400)} y={360} rot={-rot * 1.5} delay={at(0.3)} z={2}><Foto pic={s.foto} lebar={620} maks={420} delay={0} dur={dur} arah={arah} /></Tempel>);
    pasangSamping(X(1400), s.foto ? 690 : 260);
  } else if (s.jenis === "dua" && s.foto && s.foto2) {
    pieces.push(<Tempel key="f1" x={X(560)} y={430} rot={-3} delay={at(0)} dari={kiri ? "kiri" : "kanan"}><Foto pic={s.foto} lebar={760} maks={600} delay={0} dur={dur} arah={arah} /></Tempel>);
    pieces.push(<Tempel key="f2" x={X(1360)} y={470} rot={3} delay={at(0.3)} z={2}><Foto pic={s.foto2} lebar={760} maks={600} delay={0} dur={dur} arah={-arah} /></Tempel>);
    if (s.judul) pieces.push(<Tempel key="j" x={W / 2} y={110} rot={-1.5} delay={at(0.05)} z={6}><PitaJudul teks={s.judul} size={56} /></Tempel>);
    if (s.label) pieces.push(<Tempel key="l" x={X(1360)} y={800} rot={2} delay={at(0.2)} z={6}><Label teks={s.label} /></Tempel>);
    if (s.coretan) pieces.push(<Tempel key="c" x={X(520)} y={820} rot={-4} delay={at(0.5)} z={7}><Coretan teks={s.coretan} delay={at(0.5)} /></Tempel>);
  } else if (s.jenis === "daftar" && s.daftar?.length) {
    pieces.push(<Tempel key="d" x={X(560)} y={450} rot={-1.5} delay={at(0)} z={3}><Daftar judul={s.judul} isi={s.daftar} fps={fps} dari={8} geser={from} /></Tempel>);
    const g2 = s.gemini ?? s.foto;
    if (g2) pieces.push(<Tempel key="f" x={X(1380)} y={430} rot={2.5} delay={at(0.1)} z={2}><Foto pic={g2} lebar={760} maks={620} delay={0} dur={dur} arah={arah} tag={s.gemini ? "ILUSTRASI AI" : undefined} /></Tempel>);
  } else if (s.jenis === "waktu" && s.waktu?.length) {
    if (s.judul) pieces.push(<Tempel key="j" x={W / 2} y={150} rot={-1.5} delay={at(0)} z={6}><PitaJudul teks={s.judul} size={60} /></Tempel>);
    pieces.push(<Tempel key="w" x={W / 2} y={520} rot={0} delay={at(0.02)}><GarisWaktu isi={s.waktu} fps={fps} dari={8} geser={from} /></Tempel>);
  } else if (s.jenis === "gemini") {
    const lebar = samping ? 1120 : 1400;
    pieces.push(<Tempel key="g" x={samping ? X(700) : W / 2} y={445} rot={rot * 0.5} delay={at(0)}>
      {s.gemini ? <Foto pic={{ ...s.gemini, kredit: "Ilustrasi: Gemini" }} lebar={lebar} maks={samping ? 630 : 760} delay={0} dur={dur} arah={arah} tag="ILUSTRASI AI" />
        : <BingkaiKosong no={s.geminiNo} ide={s.geminiIde} lebar={samping ? 1060 : 1300} />}
    </Tempel>);
    if (samping) pasangSamping(X(1560), 260);
  } else if (gambar) {
    const lebar = samping ? 1080 : 1320;
    pieces.push(<Tempel key="f" x={samping ? X(720) : W / 2} y={445} rot={rot} delay={at(0)} dari={samping ? (kiri ? "kiri" : "kanan") : "atas"}>
      <Foto pic={gambar} lebar={lebar} maks={samping ? 680 : 740} delay={0} dur={dur} arah={arah} />
    </Tempel>);
    if (samping) pasangSamping(X(1555), 250);
  } else {
    // no picture found: the words carry the scene
    pasangSamping(W / 2, 300);
  }
  return <>{pieces}</>;
};

/* ---------------- chapter card when a new block starts (not on block 1: the hook goes first) */
const KartuBab: React.FC<{ b: Bab; urut: number; total: number }> = ({ b, urut, total }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const masuk = spring({ frame: f, fps, config: { damping: 15, stiffness: 120 } });
  const keluar = interpolate(f, [fps * 2.3, fps * 2.8], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const warna = warnaBab(b.no);
  return (
    <AbsoluteFill style={{ zIndex: 20, background: `rgba(31,42,92,${0.55 * masuk * (1 - keluar)})`, alignItems: "center", justifyContent: "center" }}>
      <div style={{ transform: `translateY(${(1 - masuk) * 600 - keluar * 900}px) rotate(${-2 + (1 - masuk) * 6}deg)`, textAlign: "center" }}>
        <div style={{ display: "inline-block", fontFamily: T.tangan, fontSize: 60, color: "#fff", background: warna, padding: "4px 30px", transform: "rotate(-3deg)", marginBottom: 18 }}>
          bagian {urut} dari {total}
        </div>
        <div style={{ background: "#FBF7EE", padding: "34px 70px 42px", boxShadow: `18px 18px 0 ${warna}, 0 24px 40px rgba(0,0,0,.35)`, maxWidth: 1500 }}>
          <div style={{ fontFamily: T.tebal, fontWeight: 800, fontSize: 104, color: T.navy, lineHeight: 1.05 }}>{b.nama}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- top bar: current chapter, handle */
const Atas: React.FC<{ bab: Bab | undefined; urut: number; handle: string }> = ({ bab, urut, handle }) => (
  <>
    {bab && (
      <div style={{ position: "absolute", left: 40, top: 30, zIndex: 15, display: "flex", alignItems: "center", gap: 14 }}>
        <div style={{ background: warnaBab(bab.no), color: "#fff", fontFamily: T.tebal, fontWeight: 800, fontSize: 26, padding: "6px 16px", borderRadius: 8 }}>{String(urut).padStart(2, "0")}</div>
        <div style={{ fontFamily: T.ketik, fontSize: 28, color: T.tinta, background: "rgba(251,247,238,.85)", padding: "6px 16px" }}>{bab.nama}</div>
      </div>
    )}
    <div style={{ position: "absolute", right: 40, top: 34, zIndex: 15, fontFamily: T.tebal, fontWeight: 700, fontSize: 26, color: "rgba(31,42,92,.75)" }}>{handle}</div>
  </>
);

/* ---------------- subtitles: one or two lines at the bottom, numbers and key words in yellow */
const norm = (w: string) => w.toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
const Subtitle: React.FC<{ words: Word[]; aksen: string[] }> = ({ words, aksen }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const groups = useMemo(() => {
    // per sentence (or pause), cut into even pieces of at most 8 words, so no single word is left alone on screen
    const kal: Word[][] = [];
    let cur: Word[] = [];
    words.forEach((w, i) => {
      cur.push(w);
      const gap = i + 1 < words.length ? words[i + 1].start - w.end : 1;
      if (/[.!?]$/.test(w.text) || gap > 0.6) { kal.push(cur); cur = []; }
    });
    if (cur.length) kal.push(cur);
    const g: Word[][] = [];
    for (const k of kal) {
      const n = Math.ceil(k.length / 8);
      const per = Math.ceil(k.length / n);
      for (let a = 0; a < k.length; a += per) g.push(k.slice(a, a + per));
    }
    return g;
  }, [words]);
  const grp = groups.find((g, i) => t >= g[0].start - 0.05 && t < Math.min(groups[i + 1]?.[0].start ?? Infinity, g[g.length - 1].end + 0.7));
  if (!grp) return null;
  const keys = new Set(aksen.flatMap((a) => a.split(/\s+/)).map(norm).filter(Boolean));
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: SUB_Y, height: 140, zIndex: 18, display: "flex", alignItems: "center", justifyContent: "center" }}>
      <div style={{ background: "rgba(31,42,92,.94)", borderRadius: 14, padding: "10px 30px 14px", maxWidth: 1500, textAlign: "center", fontFamily: T.tebal, fontWeight: 700,
        fontSize: 46, lineHeight: 1.25, color: "#F7F2E8", boxShadow: "0 8px 18px rgba(0,0,0,.3)" }}>
        {grp.map((w, i) => (
          <span key={i} style={{ color: t >= w.start ? (keys.has(norm(w.text)) || /\d/.test(w.text) ? T.kuning : "#fff") : "rgba(247,242,232,.62)" }}>
            {w.text}{i < grp.length - 1 ? " " : ""}
          </span>
        ))}
      </div>
    </div>
  );
};

/* ---------------- chapter progress bar along the bottom edge */
const Kemajuan: React.FC<{ bab: Bab[]; durasi: number }> = ({ bab, durasi }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  return (
    <div style={{ position: "absolute", left: 40, right: 40, bottom: 22, height: 10, zIndex: 19, display: "flex", gap: 6 }}>
      {bab.map((b, i) => {
        const a = i === 0 ? 0 : b.start;
        const z = i + 1 < bab.length ? bab[i + 1].start : durasi;
        const isi = Math.min(1, Math.max(0, (t - a) / Math.max(z - a, 0.1)));
        return (
          <div key={b.no} style={{ flex: z - a, background: "rgba(31,42,92,.18)", borderRadius: 5, overflow: "hidden" }}>
            <div style={{ width: `${isi * 100}%`, height: "100%", background: warnaBab(b.no) }} />
          </div>
        );
      })}
    </div>
  );
};

export const KolaseMendatar: React.FC<PanjangProps & { pratinjau?: number }> = (p) => {
  SEED = p.varian ?? 0;
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const babKini = [...p.bab].reverse().find((b, i) => t >= (p.bab.length - 1 - i === 0 ? 0 : b.start));
  const urut = babKini ? p.bab.indexOf(babKini) + 1 : 1;
  const sc = p.scenes.find((s) => t >= s.start && t < s.end) ?? p.scenes[p.scenes.length - 1];
  // the whole board drifts slowly, like a camera over a desk
  const gx = Math.sin(t / 9) * 10, gy = Math.cos(t / 11) * 6;
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <Fonts />
      <Papan />
      <AbsoluteFill style={{ transform: `translate(${gx}px, ${gy}px)` }}>
        {p.scenes.map((s, k) => {
          const from = Math.round(s.start * fps);
          const dur = Math.max(1, Math.round(s.end * fps) - from);
          return (
            <Sequence key={k} from={from} durationInFrames={dur + 8} layout="none">
              <Keluar dur={dur}><Adegan s={s} k={k} from={from} dur={dur} semua={p.pratinjau !== undefined} /></Keluar>
            </Sequence>
          );
        })}
      </AbsoluteFill>
      <Atas bab={babKini} urut={urut} handle={p.handle} />
      {p.bab.map((b, i) => i > 0 && (
        <Sequence key={b.no} from={Math.round(b.start * fps)} durationInFrames={Math.round(fps * 2.9)} layout="none">
          <KartuBab b={b} urut={i + 1} total={p.bab.length} />
        </Sequence>
      ))}
      <Subtitle words={p.words} aksen={sc?.aksen ?? []} />
      <Kemajuan bab={p.bab} durasi={p.duration} />
      {p.audio && <Audio src={staticFile(p.audio)} />}
      {p.music && <Audio src={staticFile(p.music)} volume={p.musicVolume} loop />}
    </AbsoluteFill>
  );
};

// a scene fades out over its last frames while the next one is pasted on top
const Keluar: React.FC<{ dur: number; children: React.ReactNode }> = ({ dur, children }) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [dur - 2, dur + 8], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return <AbsoluteFill style={{ opacity: o }}>{children}</AbsoluteFill>;
};
