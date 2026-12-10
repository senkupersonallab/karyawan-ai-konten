import React, { useMemo } from "react";
import {
  AbsoluteFill, Audio, Img, interpolate, interpolateColors, spring, staticFile, useCurrentFrame, useVideoConfig,
} from "remotion";
import { geoGraticule, geoMercator, geoPath } from "d3-geo";
import { feature } from "topojson-client";
import land50 from "world-atlas/land-50m.json";
import { Word } from "./Video";

// "Kolase / scrapbook" style: textured paper board, archival B&W photos with white borders, cut-out objects
// with sticker outline, black tape headlines, typewriter labels, red handwritten notes and circles, small paper
// maps. The camera glides over one big board from one pasted group to the next.

const SERIF = "'DM Serif Display', Georgia, serif";
const TYPE = "'Special Elite', 'Courier New', monospace";
const HAND = "'Permanent Marker', 'Caveat', cursive";
const SANS = "Inter, 'DejaVu Sans', sans-serif";
const RED = "#D7263D";
const PAPERS = ["#EFE6D5", "#D9BC93", "#B9CCC0"]; // babak 1, 2, 3: cream, kraft, sage
const SPOT_DY = 1150;

type Pic = { src: string; w: number; h: number };
export type KolaseScene = {
  start: number;
  end: number;
  babak: number;
  judul?: string;
  foto?: Pic | null;
  objek?: Pic | null;
  label?: string;
  coretan?: string;
  lingkari?: "foto" | "objek" | "";
  gerak?: string;
  angka?: string;
  lokasi?: { nama: string; lat: number; lon: number } | null;
  aksen: string[];
};
export type KolaseProps = {
  title: string;
  handle: string;
  audio: string;
  music: string | null;
  musicVolume: number;
  amp: number[];
  scenes: KolaseScene[];
  words: Word[];
  duration: number;
};

const Fonts: React.FC = () => (
  <style>{`
    @font-face { font-family: 'DM Serif Display'; src: url(${staticFile("fonts/DMSerifDisplay.woff2")}); }
    @font-face { font-family: 'Special Elite'; src: url(${staticFile("fonts/SpecialElite.woff2")}); }
    @font-face { font-family: 'Permanent Marker'; src: url(${staticFile("fonts/PermanentMarker.woff2")}); }
    @font-face { font-family: Inter; font-weight: 800; src: url(${staticFile("fonts/Inter-800.ttf")}); }
    @font-face { font-family: Inter; font-weight: 700; src: url(${staticFile("fonts/Inter-700.ttf")}); }
  `}</style>
);

// deterministic pseudo random
const rnd = (n: number) => {
  const x = Math.sin(n * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
};
const SIDES = [0, -1, 1, 0, 1, -1, 0, -1, 1];
const spot = (k: number) => ({ x: 540 + SIDES[k % SIDES.length] * 150, y: 900 + k * SPOT_DY });
const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

/* ---------------- board decoration */
const Clippings: React.FC<{ n: number; dark: boolean }> = ({ n, dark }) => (
  <>
    {Array.from({ length: n * 3 }).map((_, i) => {
      const x = rnd(i + 1) * 900 - 100;
      const y = rnd(i + 50) * (n * SPOT_DY + 600) - 300;
      const w = 260 + rnd(i + 9) * 260;
      const h = 200 + rnd(i + 19) * 340;
      const lines = Math.floor(h / 26);
      return (
        <div key={i} style={{
          position: "absolute", left: x, top: y, width: w, height: h, transform: `rotate(${(rnd(i + 3) - 0.5) * 14}deg)`,
          background: dark ? "rgba(255,255,255,.05)" : "rgba(255,255,255,.45)", padding: 18, boxSizing: "border-box",
          boxShadow: "0 2px 6px rgba(0,0,0,.08)",
        }}>
          {Array.from({ length: lines }).map((__, l) => (
            <div key={l} style={{
              height: 7, margin: "0 0 12px", width: `${70 + rnd(i * 31 + l) * 30}%`,
              background: dark ? "rgba(255,255,255,.07)" : "rgba(60,50,40,.13)",
            }} />
          ))}
        </div>
      );
    })}
  </>
);

const TINTS = ["#F2B5A0", "#9FC7C9", "#F4D58D", "#B7A8D9", "#A8D5A2"];
const Decor: React.FC<{ n: number }> = ({ n }) => (
  <>
    {Array.from({ length: n * 2 }).map((_, i) => {
      const x = rnd(i + 700) * 1000 - 200;
      const y = rnd(i + 800) * (n * SPOT_DY + 400) - 200;
      const w = 380 + rnd(i + 900) * 380;
      const h = 160 + rnd(i + 950) * 220;
      return (
        <div key={`t${i}`} style={{
          position: "absolute", left: x, top: y, width: w, height: h, background: TINTS[i % TINTS.length], opacity: 0.55,
          transform: `rotate(${(rnd(i + 990) - 0.5) * 30}deg)`,
          clipPath: "polygon(0 6%, 8% 0, 22% 5%, 37% 1%, 55% 6%, 71% 0, 86% 4%, 100% 0, 98% 30%, 100% 62%, 97% 100%, 80% 95%, 62% 100%, 44% 95%, 27% 100%, 12% 96%, 0 100%, 3% 55%)",
        }} />
      );
    })}
    {Array.from({ length: n }).map((_, i) => (
      <svg key={`c${i}`} width={260} height={260} style={{ position: "absolute", left: rnd(i + 60) * 820, top: 400 + i * SPOT_DY + rnd(i + 61) * 500, opacity: 0.35 }}>
        <circle cx={130} cy={130} r={100} fill="none" stroke="#8A5A2B" strokeWidth={10} strokeDasharray="520 60" />
        <circle cx={130} cy={130} r={92} fill="none" stroke="#8A5A2B" strokeWidth={3} opacity={0.5} />
      </svg>
    ))}
    {Array.from({ length: n * 2 }).map((_, i) => (
      <div key={`d${i}`} style={{
        position: "absolute", left: rnd(i + 30) * 980, top: rnd(i + 31) * (n * SPOT_DY), fontFamily: HAND, fontSize: 70,
        color: "rgba(40,30,25,.22)", transform: `rotate(${(rnd(i + 32) - 0.5) * 40}deg)`,
      }}>{["✶", "?", "!", "→", "✕", "★", "~"][i % 7]}</div>
    ))}
  </>
);

// soft shadow of window blinds drifting over the desk
const Blinds: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{
      mixBlendMode: "multiply", opacity: 0.22,
      background: `repeating-linear-gradient(115deg, rgba(60,40,20,0) 0px, rgba(60,40,20,0) 70px, rgba(60,40,20,.9) 110px, rgba(60,40,20,0) 150px)`,
      backgroundPosition: `${f * 0.8}px 0px`, filter: "blur(18px)",
    }} />
  );
};

const Grain: React.FC = () => (
  <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, opacity: 0.35, mixBlendMode: "multiply" }}>
    <filter id="paper"><feTurbulence type="fractalNoise" baseFrequency="0.012" numOctaves={4} seed={7} />
      <feColorMatrix values="0 0 0 0 .5  0 0 0 0 .45  0 0 0 0 .4  0 0 0 .9 0" /></filter>
    <rect width="100%" height="100%" filter="url(#paper)" />
    <filter id="fine"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves={2} seed={2} /></filter>
    <rect width="100%" height="100%" filter="url(#fine)" opacity={0.5} />
  </svg>
);

/* ---------------- pasted items */
const useSlap = (delay: number) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: f - delay, fps, config: { damping: 13, stiffness: 140 } });
  return { s, on: f >= delay, scale: 1.25 - 0.25 * s, op: Math.min(1, s * 3) };
};

const Paste: React.FC<{
  x: number; y: number; w: number; rot: number; delay: number; children: React.ReactNode; z?: number; idle?: number;
  hits?: number[]; from?: "left" | "right" | "drop";
}> = ({ x, y, w, rot, delay, children, z = 1, idle = 1, hits = [], from = "drop" }) => {
  const f = useCurrentFrame();
  const { on, s: sp, scale, op } = useSlap(delay);
  if (!on) return null;
  const seed = (x * 7 + y * 3) % 100;
  const sw = Math.sin((f + seed) / 34) * 1.8 * idle; // paper breathing on the board
  const bob = Math.sin((f + seed) / 26) * 7 * idle;
  const slide = from === "drop" ? 0 : (1 - sp) * (from === "left" ? -700 : 700);
  // a quick "thump" every time an important word is spoken
  const bump = hits.reduce((m, h) => (f >= h && f < h + 14 ? Math.max(m, Math.sin(((f - h) / 14) * Math.PI)) : m), 0);
  return (
    <div style={{
      position: "absolute", left: x - w / 2, top: y, width: w, zIndex: z, opacity: from === "drop" ? op : 1,
      transform: `translate(${slide}px, calc(-50% + ${bob}px)) rotate(${rot + sw + (from === "drop" ? 0 : (1 - sp) * 25)}deg) scale(${(from === "drop" ? scale : 1) * (1 + bump * 0.09)})`,
    }}>
      {children}
    </div>
  );
};

const PhotoTape: React.FC<{ left: boolean }> = ({ left }) => (
  <div style={{
    position: "absolute", top: -22, [left ? "left" : "right"]: -26, width: 130, height: 44, zIndex: 2,
    background: "rgba(240,228,200,.78)", transform: `rotate(${left ? -38 : 38}deg)`, boxShadow: "0 2px 4px rgba(0,0,0,.15)",
  }} />
);

// colour photo with a slow Ken Burns zoom/pan inside the white frame
const Photo: React.FC<{ pic: Pic; w: number; delay: number }> = ({ pic, w, delay }) => {
  const f = useCurrentFrame();
  const t = Math.max(0, f - delay);
  const h = Math.min((w - 28) * (pic.h / pic.w), 900);
  const z = 1.04 + Math.min(t, 240) / 240 * 0.14;
  const dx = Math.sin(delay) * 18 * Math.min(t, 240) / 240;
  return (
    <div style={{ position: "relative", background: "#F7F4EE", padding: 14, paddingBottom: 30, boxShadow: "0 18px 30px rgba(0,0,0,.35), 0 2px 4px rgba(0,0,0,.3)" }}>
      <div style={{ width: w - 28, height: h, overflow: "hidden" }}>
        <Img src={staticFile(pic.src)} style={{
          width: "100%", height: "100%", objectFit: "cover", display: "block",
          transform: `scale(${z}) translateX(${dx}px)`, filter: "sepia(.12) saturate(1.15) contrast(1.05)",
        }} />
      </div>
      <PhotoTape left />
      <PhotoTape left={false} />
      {t > 30 && <Lens t={t - 30} w={w} h={h} />}
    </div>
  );
};

// a magnifying glass slowly sliding over the photo
const Lens: React.FC<{ t: number; w: number; h: number }> = ({ t, w, h }) => {
  const x = 40 + ((Math.sin(t / 45) + 1) / 2) * (w - 260);
  const y = 40 + ((Math.cos(t / 60) + 1) / 2) * Math.max(h - 260, 0);
  const o = Math.min(1, t / 12);
  return (
    <div style={{ position: "absolute", left: x, top: y, width: 170, height: 170, opacity: o, zIndex: 3 }}>
      <div style={{ width: 150, height: 150, borderRadius: "50%", border: "12px solid #2B2522", boxShadow: "0 10px 18px rgba(0,0,0,.45), inset 0 0 30px rgba(255,255,255,.55)", background: "radial-gradient(circle at 35% 30%, rgba(255,255,255,.45), rgba(255,255,255,.05) 60%)", backdropFilter: "contrast(1.2) saturate(1.3)" }} />
      <div style={{ position: "absolute", left: 128, top: 128, width: 90, height: 26, borderRadius: 10, background: "#3A2C25", transform: "rotate(45deg)", transformOrigin: "0 50%" }} />
    </div>
  );
};

export type Gerak = "melayang" | "putar" | "goyang" | "denyut" | "geser" | "lompat";
// colour cut-out that keeps moving (float / spin / wobble / pulse / slide / hop)
const Cutout: React.FC<{ pic: Pic; w: number; delay: number; gerak?: string }> = ({ pic, w, delay, gerak }) => {
  const f = useCurrentFrame();
  const t = Math.max(0, f - delay);
  const h = Math.min(w * (pic.h / pic.w), 820);
  let tr = `translateY(${Math.sin(t / 18) * 14}px) rotate(${Math.sin(t / 26) * 4}deg)`; // melayang
  if (gerak === "putar") tr = `rotate(${Math.sin(t / 22) * 14}deg) scale(${1 + Math.sin(t / 15) * 0.03})`;
  if (gerak === "goyang") tr = `rotate(${Math.sin(t / 6) * 6 * Math.max(0.3, Math.abs(Math.sin(t / 40)))}deg)`;
  if (gerak === "denyut") tr = `scale(${1 + Math.max(0, Math.sin(t / 9)) * 0.08})`;
  if (gerak === "geser") tr = `translateX(${Math.sin(t / 34) * 46}px) rotate(${Math.sin(t / 34) * 5}deg)`;
  if (gerak === "lompat") tr = `translateY(${-Math.abs(Math.sin(t / 11)) * 40}px) rotate(${Math.sin(t / 11) * 3}deg)`;
  const lift = Math.sin(t / 18) * 6;
  return (
    <Img src={staticFile(pic.src)} style={{
      width: w, height: h, objectFit: "contain", display: "block", transform: tr, transformOrigin: "50% 80%",
      filter: `saturate(1.1) drop-shadow(0 ${16 + lift}px ${16 + lift}px rgba(0,0,0,.4))`,
    }} />
  );
};

// hand-drawn red arrow that draws itself toward the item
const Arrow: React.FC<{ delay: number; flip?: boolean }> = ({ delay, flip }) => {
  const f = useCurrentFrame();
  const p = interpolate(f - delay, [0, 12], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  if (p <= 0) return null;
  return (
    <svg width={170} height={120} style={{ overflow: "visible", transform: flip ? "scaleX(-1)" : undefined }}>
      <path d="M10 100 C 50 30, 110 20, 150 40" fill="none" stroke={RED} strokeWidth={6} strokeLinecap="round"
        strokeDasharray={200} strokeDashoffset={200 * (1 - p)} />
      {p > 0.9 && <path d="M128 22 L152 40 L126 56" fill="none" stroke={RED} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" />}
    </svg>
  );
};

const Tape: React.FC<{ text: string; size?: number }> = ({ text, size = 70 }) => (
  <div style={{
    display: "inline-block", background: "#151313", color: "#F5F0E6", fontFamily: SERIF, fontSize: size, lineHeight: 1.05,
    padding: "10px 26px 14px", boxShadow: "0 8px 14px rgba(0,0,0,.35)", whiteSpace: "nowrap",
  }}>{text}</div>
);

const Label: React.FC<{ text: string }> = ({ text }) => (
  <div style={{
    display: "inline-block", background: "#FBF8F1", color: "#1d1b19", fontFamily: TYPE, fontSize: 40, padding: "8px 18px",
    boxShadow: "0 6px 10px rgba(0,0,0,.25)", whiteSpace: "nowrap", letterSpacing: 1,
  }}>{text}</div>
);

const Scribble: React.FC<{ text: string; delay: number; size?: number }> = ({ text, delay, size = 64 }) => {
  const f = useCurrentFrame();
  const p = interpolate(f - delay, [0, 14], [0, 100], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{
      fontFamily: HAND, color: RED, fontSize: size, whiteSpace: "nowrap", clipPath: `inset(-20% ${100 - p}% -20% 0)`,
      textShadow: "0 1px 0 rgba(0,0,0,.15)",
    }}>{text}</div>
  );
};

const Circle: React.FC<{ w: number; h: number; delay: number }> = ({ w, h, delay }) => {
  const f = useCurrentFrame();
  const p = interpolate(f - delay, [0, 16], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  if (p <= 0) return null;
  const L = Math.PI * (w + h) * 1.1;
  return (
    <svg width={w + 80} height={h + 80} style={{ position: "absolute", left: -40, top: -40, overflow: "visible", zIndex: 5 }}>
      <ellipse cx={(w + 80) / 2} cy={(h + 80) / 2} rx={w / 2 + 22 + Math.sin(f / 7) * 5} ry={h / 2 + 22 + Math.cos(f / 8) * 5} fill="none" stroke={RED} strokeWidth={7}
        strokeLinecap="round" strokeDasharray={L} strokeDashoffset={L * (1 - p)} transform={`rotate(-8 ${(w + 80) / 2} ${(h + 80) / 2})`} />
    </svg>
  );
};

const land = feature(land50 as never, (land50 as never as { objects: { land: never } }).objects.land) as never;

const PaperMap: React.FC<{ lok: NonNullable<KolaseScene["lokasi"]>; delay: number }> = ({ lok, delay }) => {
  const W = 400, H = 300;
  const path = useMemo(() => {
    const proj = geoMercator().center([lok.lon, lok.lat]).scale(1400).translate([W / 2, H / 2]);
    return { d: geoPath(proj)(land) ?? "", g: geoPath(proj)(geoGraticule().step([5, 5])()) ?? "", pin: proj([lok.lon, lok.lat]) ?? [W / 2, H / 2] };
  }, [lok.lat, lok.lon]);
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const drop = spring({ frame: f - delay - 10, fps, config: { damping: 9 } });
  return (
    <div style={{ position: "relative", width: W, filter: "drop-shadow(0 12px 14px rgba(0,0,0,.35))" }}>
      <svg width={W} height={H} style={{ display: "block", clipPath: "polygon(2% 4%, 30% 0, 62% 3%, 98% 1%, 100% 40%, 97% 96%, 60% 100%, 25% 97%, 0 100%, 3% 55%)" }}>
        <rect width={W} height={H} fill="#B9CBC9" />
        <path d={path.g} fill="none" stroke="rgba(70,90,90,.35)" strokeWidth={1} />
        <path d={path.d} fill="#E3D2AE" stroke="#7A6A4C" strokeWidth={1.4} />
        <rect width={W} height={H} fill="rgba(120,90,40,.12)" />
        <g transform={`translate(${path.pin[0]} ${path.pin[1]}) scale(${drop})`}>
          <circle r={16 + ((f % 36) / 36) * 34} fill="none" stroke={RED} strokeWidth={4} opacity={1 - (f % 36) / 36} />
          <circle r={16} fill="none" stroke={RED} strokeWidth={4} />
          <circle r={7} fill={RED} />
        </g>
      </svg>
      <div style={{ position: "absolute", left: 10, bottom: -54, transform: "rotate(-4deg)" }}>
        <Scribble text={lok.nama} delay={delay + 14} size={40} />
      </div>
    </div>
  );
};

const NumberCard: React.FC<{ text: string }> = ({ text }) => (
  <div style={{
    display: "inline-block", background: "#FBF8F1", padding: "18px 30px 22px", fontFamily: SERIF, fontSize: 92, color: "#1d1b19",
    boxShadow: "0 12px 20px rgba(0,0,0,.3)", whiteSpace: "nowrap",
  }}>{text}</div>
);

const Group: React.FC<{ s: KolaseScene; k: number; from: number; dur: number; hits: number[]; numAt: number | null }> = ({ s, k, from, dur, hits, numAt }) => {
  const c = spot(k);
  // elements arrive one after another while the narration runs, not all at once
  const at = (q: number) => from + Math.round(dur * q);
  const rot = (rnd(k + 5) - 0.5) * 8;
  const both = !!(s.foto && s.objek);
  const fw = both ? 600 : 700;
  const fh = s.foto ? Math.min((fw - 28) * (s.foto.h / s.foto.w), 900) + 44 : 0;
  const fx = both ? c.x - 70 : c.x;
  const fy = both ? c.y - 90 : c.y;
  const ow = both ? 430 : s.foto ? 0 : 640;
  const oh = s.objek ? Math.min(ow * (s.objek.h / s.objek.w), 820) : 0;
  const ox = both ? c.x + 190 : c.x;
  const oy = both ? c.y + fh / 2 - 40 : c.y;
  const topY = s.foto ? fy - fh / 2 : s.objek ? oy - oh / 2 : c.y - 120;
  // free slots around the main item so extras never pile up on each other
  const bottom = c.y + Math.min(Math.max(fh, oh) / 2, 430);
  const BL = { x: c.x - 250, y: Math.min(bottom - 60, c.y + 300) };
  const BR = { x: c.x + 230, y: Math.min(bottom - 20, c.y + 360) };
  const TOP = { x: c.x + 170, y: topY - (s.judul ? 120 : 70) };
  const free = [both ? null : BR, s.lokasi ? null : BL].filter(Boolean) as { x: number; y: number }[];
  const angkaAt = s.angka ? (free.shift() ?? { x: c.x + 250, y: c.y - 30 }) : null;
  const scrAt = free.shift() ?? TOP;
  const circleOn = s.lingkari === "objek" && s.objek ? "objek" : s.lingkari ? (s.foto ? "foto" : s.objek ? "objek" : "") : "";
  return (
    <>
      {s.foto && (
        <Paste x={fx} y={fy} w={fw} rot={rot} delay={from} hits={both ? [] : hits}>
          <div style={{ position: "relative" }}>
            <Photo pic={s.foto} w={fw} delay={from} />
            {circleOn === "foto" && <Circle w={fw} h={fh} delay={at(0.62)} />}
          </div>
        </Paste>
      )}
      {s.objek && ow > 0 && (
        <Paste x={ox} y={oy} w={ow} rot={-rot * 0.8} delay={s.foto ? at(0.22) : from} z={3} idle={0} hits={hits} from="right">
          <div style={{ position: "relative" }}>
            <Cutout pic={s.objek} w={ow} delay={from} gerak={s.gerak} />
            {circleOn === "objek" && <Circle w={ow} h={oh} delay={at(0.62)} />}
          </div>
        </Paste>
      )}
      {!s.foto && !s.objek && s.angka && (
        <Paste x={c.x} y={c.y} w={700} rot={-2} delay={from}>
          <div style={{ textAlign: "center" }}><NumberCard text={s.angka} /></div>
        </Paste>
      )}
      {s.judul && (
        <Paste x={fx - 20} y={topY - 10} w={900} rot={-3} delay={from + 5} z={4}>
          <div style={{ textAlign: "center" }}><Tape text={s.judul} size={s.judul.length > 16 ? 58 : 72} /></div>
        </Paste>
      )}
      {s.label && (
        <Paste x={(s.foto ? fx + fw / 2 : c.x + 200) - 40} y={topY + (s.judul ? 110 : 20)} w={420} rot={4} delay={at(0.12)} z={4}>
          <div style={{ textAlign: "right" }}><Label text={s.label} /></div>
        </Paste>
      )}
      {s.angka && (s.foto || s.objek) && angkaAt && (
        <Paste x={angkaAt.x} y={angkaAt.y} w={600} rot={-4} delay={numAt ?? at(0.45)} z={4} hits={[(numAt ?? at(0.45)) + 12]}>
          <div style={{ textAlign: "center" }}><NumberCard text={s.angka} /></div>
        </Paste>
      )}
      {s.lokasi && (
        <Paste x={BL.x} y={BL.y} w={400} rot={-5} delay={at(0.32)} z={4} from="left">
          <PaperMap lok={s.lokasi} delay={at(0.32)} />
        </Paste>
      )}
      {s.coretan && (
        <div style={{ position: "absolute", left: scrAt.x - 160, top: scrAt.y - 40, width: 380, textAlign: "center", transform: "rotate(-7deg)", zIndex: 6 }}>
          <Scribble text={s.coretan} delay={at(0.55)} />
          <div style={{ marginLeft: scrAt.x > c.x ? 0 : 200, marginTop: -6 }}>
            <Arrow delay={at(0.55) + 12} flip={scrAt.x > c.x} />
          </div>
        </div>
      )}
    </>
  );
};

const Dust: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {Array.from({ length: 26 }).map((_, k) => {
        const x = (rnd(k + 400) * 1080 + Math.sin((f + k * 40) / 60) * 40) % 1080;
        const y = ((rnd(k + 500) * 1920 - f * (0.6 + rnd(k) * 1.2)) % 1920 + 1920) % 1920;
        const r = 2 + rnd(k + 9) * 4;
        return <div key={k} style={{ position: "absolute", left: x, top: y, width: r, height: r, borderRadius: r, background: "rgba(255,248,230,.55)", filter: "blur(.6px)" }} />;
      })}
    </AbsoluteFill>
  );
};

/* ---------------- subtitles */
const norm = (w: string) => w.toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
const Subs: React.FC<{ words: Word[]; aksen: string[] }> = ({ words, aksen }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const groups = useMemo(() => {
    const g: Word[][] = [];
    let cur: Word[] = [];
    words.forEach((w, i) => {
      cur.push(w);
      const gap = i + 1 < words.length ? words[i + 1].start - w.end : 1;
      if (cur.length >= 4 || /[.,!?;:]$/.test(w.text) || gap > 0.35) { g.push(cur); cur = []; }
    });
    if (cur.length) g.push(cur);
    return g;
  }, [words]);
  const grp = groups.find((g, i) => t >= g[0].start - 0.05 && (t < (groups[i + 1]?.[0].start ?? g[g.length - 1].end + 0.6)));
  if (!grp) return null;
  const pop = spring({ frame: f - Math.round(grp[0].start * fps), fps, config: { damping: 12, stiffness: 200 } });
  const keys = new Set(aksen.flatMap((a) => a.split(/\s+/)).map(norm).filter(Boolean));
  return (
    <AbsoluteFill style={{ top: 1500, height: 140, alignItems: "center", justifyContent: "flex-start" }}>
      <div style={{
        background: "#121010", padding: "12px 26px 16px", maxWidth: 940, textAlign: "center", fontFamily: SANS, fontWeight: 800,
        fontSize: 46, lineHeight: 1.2, color: "#F7F2E8", boxShadow: "0 8px 18px rgba(0,0,0,.35)",
        transform: `scale(${0.85 + 0.15 * pop}) rotate(${(1 - pop) * -2}deg)`,
      }}>
        {grp.map((w, i) => (
          <span key={i} style={{ color: keys.has(norm(w.text)) || /\d/.test(w.text) ? "#FF4B5C" : undefined }}>
            {w.text}{i < grp.length - 1 ? " " : ""}
          </span>
        ))}
      </div>
    </AbsoluteFill>
  );
};

const Cta: React.FC<{ handle: string; from: number }> = ({ handle, from }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: f - from, fps, config: { damping: 12 } });
  if (f < from) return null;
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", top: -160, background: `rgba(0,0,0,${0.35 * s})` }}>
      <div style={{ transform: `rotate(-3deg) scale(${1.3 - 0.3 * s})`, opacity: Math.min(1, s * 3), textAlign: "center" }}>
        <div style={{ background: "#FBF8F1", padding: "34px 54px 40px", boxShadow: "0 20px 30px rgba(0,0,0,.45)" }}>
          <div style={{ fontFamily: HAND, color: RED, fontSize: 60 }}>jangan lupa</div>
          <div style={{ fontFamily: SERIF, fontSize: 110, color: "#151313", lineHeight: 1 }}>Follow</div>
          <div style={{ fontFamily: TYPE, fontSize: 44, color: "#151313", marginTop: 12 }}>{handle}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const Kolase: React.FC<KolaseProps> = (p) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const n = p.scenes.length;
  const last = n - 1;
  let i = 0;
  for (let k = last; k >= 0; k--) if (t >= p.scenes[k].start) { i = k; break; }
  const s = p.scenes[i];
  const sFrom = Math.round(s.start * fps);
  // camera glides from the previous group to this one, then slowly pushes in
  const move = ease(interpolate(f - sFrom, [0, 20], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
  const a = spot(Math.max(0, i - 1));
  const b = spot(i);
  // mid-scene the camera pushes in on a detail, so the framing keeps changing
  const sEndF = Math.round(s.end * fps);
  const punch = ease(interpolate(f, [sFrom + (sEndF - sFrom) * 0.45, sFrom + (sEndF - sFrom) * 0.45 + 24], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
  const both = !!(s.foto && s.objek);
  const px = (both ? 150 : 40 * (i % 2 ? 1 : -1)) * punch;
  const py = (both ? 170 : -90) * punch;
  const camX = (i === 0 ? b.x : a.x + (b.x - a.x) * move) + px;
  const camY = (i === 0 ? b.y : a.y + (b.y - a.y) * move) + py;
  const hitsFor = (sc: KolaseScene) => {
    const keys = new Set((sc.aksen ?? []).flatMap((x) => x.split(/\s+/)).map(norm).filter(Boolean));
    return p.words.filter((w) => w.start >= sc.start && w.start < sc.end && keys.has(norm(w.text))).map((w) => Math.round(w.start * fps));
  };
  const numFor = (sc: KolaseScene) => {
    const w = p.words.find((x) => x.start >= sc.start && x.start < sc.end && /\d|ribu|juta|ratus|puluh/i.test(x.text));
    return w ? Math.round(w.start * fps) : null;
  };
  const sEnd = Math.round(s.end * fps);
  const zoom = 1 + 0.045 * interpolate(f, [sFrom, sEnd], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) + 0.16 * punch;
  const sway = Math.sin(f / 50) * 6;
  const speed = i === 0 ? 0 : Math.abs(Math.sin(Math.PI * interpolate(f - sFrom, [0, 20], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })));
  const tilt = speed * (i % 2 ? 2.5 : -2.5);
  const zoomBump = 1 - speed * 0.08;
  // paper colour follows the act (babak)
  const prevB = p.scenes[Math.max(0, i - 1)].babak ?? 1;
  const curB = s.babak ?? 1;
  const bg = interpolateColors(move, [0, 1], [PAPERS[(prevB - 1) % 3], PAPERS[(curB - 1) % 3]]);
  const dark = false;
  const ctaWord = p.words.findIndex((w) => /^follow/i.test(w.text) && w.start >= p.scenes[last].start);
  const ctaFrom = Math.round((ctaWord >= 0 ? p.words[ctaWord].start : p.duration - 3) * fps);
  return (
    <AbsoluteFill style={{ background: bg, overflow: "hidden" }}>
      <Fonts />
      <div style={{
        position: "absolute", left: 0, top: 0, width: 1080, height: n * SPOT_DY + 1400,
        transform: `translate(540px, 860px) rotate(${tilt}deg) scale(${zoom * zoomBump}) translate(${-camX + sway}px, ${-camY}px)`, transformOrigin: "0 0",
        filter: speed > 0.05 ? `blur(${speed * 5}px)` : undefined,
      }}>
        <Decor n={n} />
        <Clippings n={n} dark={dark} />
        {p.scenes.map((sc, k) => (Math.abs(k - i) <= 1 ? (
          <Group key={k} s={sc} k={k} from={Math.round(sc.start * fps) + (k === 0 ? 0 : 6)}
            dur={Math.round((sc.end - sc.start) * fps)} hits={hitsFor(sc)} numAt={numFor(sc)} />
        ) : null))}
      </div>
      <Blinds />
      <Grain />
      <Dust />
      <AbsoluteFill style={{
        mixBlendMode: "screen", opacity: 0.35,
        background: `radial-gradient(700px 900px at ${200 + Math.sin(f / 70) * 260}px ${300 + Math.cos(f / 90) * 200}px, rgba(255,170,90,.55), rgba(255,170,90,0) 70%)`,
      }} />
      <AbsoluteFill style={{ background: "radial-gradient(1000px 1400px at 540px 900px, rgba(0,0,0,0) 55%, rgba(0,0,0,.45) 100%)" }} />
      <Subs words={p.words} aksen={s.aksen ?? []} />
      <Cta handle={p.handle} from={ctaFrom} />
      <div style={{ position: "absolute", right: 34, bottom: 60, fontFamily: TYPE, fontSize: 28, color: dark ? "rgba(255,255,255,.55)" : "rgba(0,0,0,.45)" }}>
        {p.handle}
      </div>
      <Audio src={staticFile(p.audio)} />
      {p.music && <Audio src={staticFile(p.music)} volume={p.musicVolume} loop />}
    </AbsoluteFill>
  );
};
