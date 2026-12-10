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
const PAPERS = ["#E8E1D4", "#4B4643", "#5B1F25"]; // babak 1, 2, 3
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
  x: number; y: number; w: number; rot: number; delay: number; children: React.ReactNode; z?: number;
}> = ({ x, y, w, rot, delay, children, z = 1 }) => {
  const { on, scale, op } = useSlap(delay);
  if (!on) return null;
  return (
    <div style={{
      position: "absolute", left: x - w / 2, top: y, width: w, zIndex: z, opacity: op,
      transform: `translateY(-50%) rotate(${rot}deg) scale(${scale})`,
    }}>
      {children}
    </div>
  );
};

const Photo: React.FC<{ pic: Pic; w: number }> = ({ pic, w }) => (
  <div style={{ background: "#F7F4EE", padding: 14, paddingBottom: 30, boxShadow: "0 18px 30px rgba(0,0,0,.35), 0 2px 4px rgba(0,0,0,.3)" }}>
    <Img src={staticFile(pic.src)} style={{
      width: w - 28, height: Math.min((w - 28) * (pic.h / pic.w), 900), objectFit: "cover", display: "block",
      filter: "grayscale(1) sepia(.18) contrast(1.12) brightness(1.02)",
    }} />
  </div>
);

const Cutout: React.FC<{ pic: Pic; w: number }> = ({ pic, w }) => (
  <Img src={staticFile(pic.src)} style={{
    width: w, height: Math.min(w * (pic.h / pic.w), 820), objectFit: "contain", display: "block",
    filter: "grayscale(1) contrast(1.2) drop-shadow(0 14px 16px rgba(0,0,0,.4))",
  }} />
);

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
      <ellipse cx={(w + 80) / 2} cy={(h + 80) / 2} rx={w / 2 + 22} ry={h / 2 + 22} fill="none" stroke={RED} strokeWidth={7}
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

const Group: React.FC<{ s: KolaseScene; k: number; from: number }> = ({ s, k, from }) => {
  const c = spot(k);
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
  const angkaAt = s.angka ? (free.shift() ?? { x: c.x - 200, y: topY - 90 }) : null;
  const scrAt = free.shift() ?? TOP;
  const circleOn = s.lingkari === "objek" && s.objek ? "objek" : s.lingkari ? (s.foto ? "foto" : s.objek ? "objek" : "") : "";
  return (
    <>
      {s.foto && (
        <Paste x={fx} y={fy} w={fw} rot={rot} delay={from}>
          <div style={{ position: "relative" }}>
            <Photo pic={s.foto} w={fw} />
            {circleOn === "foto" && <Circle w={fw} h={fh} delay={from + 22} />}
          </div>
        </Paste>
      )}
      {s.objek && ow > 0 && (
        <Paste x={ox} y={oy} w={ow} rot={-rot * 0.8} delay={from + (s.foto ? 9 : 0)} z={3}>
          <div style={{ position: "relative" }}>
            <Cutout pic={s.objek} w={ow} />
            {circleOn === "objek" && <Circle w={ow} h={oh} delay={from + 24} />}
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
        <Paste x={(s.foto ? fx + fw / 2 : c.x + 200) - 40} y={topY + (s.judul ? 110 : 20)} w={420} rot={4} delay={from + 12} z={4}>
          <div style={{ textAlign: "right" }}><Label text={s.label} /></div>
        </Paste>
      )}
      {s.angka && (s.foto || s.objek) && angkaAt && (
        <Paste x={angkaAt.x} y={angkaAt.y} w={600} rot={-4} delay={from + 16} z={4}>
          <div style={{ textAlign: "center" }}><NumberCard text={s.angka} /></div>
        </Paste>
      )}
      {s.lokasi && (
        <Paste x={BL.x} y={BL.y} w={400} rot={-5} delay={from + 14} z={4}>
          <PaperMap lok={s.lokasi} delay={from + 14} />
        </Paste>
      )}
      {s.coretan && (
        <div style={{ position: "absolute", left: scrAt.x - 160, top: scrAt.y - 40, width: 380, textAlign: "center", transform: "rotate(-7deg)", zIndex: 6 }}>
          <Scribble text={s.coretan} delay={from + 26} />
        </div>
      )}
    </>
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
  const keys = new Set(aksen.flatMap((a) => a.split(/\s+/)).map(norm).filter(Boolean));
  return (
    <AbsoluteFill style={{ top: 1500, height: 140, alignItems: "center", justifyContent: "flex-start" }}>
      <div style={{
        background: "#121010", padding: "12px 26px 16px", maxWidth: 940, textAlign: "center", fontFamily: SANS, fontWeight: 800,
        fontSize: 46, lineHeight: 1.2, color: "#F7F2E8", boxShadow: "0 8px 18px rgba(0,0,0,.35)",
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
  const camX = i === 0 ? b.x : a.x + (b.x - a.x) * move;
  const camY = i === 0 ? b.y : a.y + (b.y - a.y) * move;
  const sEnd = Math.round(s.end * fps);
  const zoom = 1 + 0.045 * interpolate(f, [sFrom, sEnd], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const sway = Math.sin(f / 50) * 6;
  // paper colour follows the act (babak)
  const prevB = p.scenes[Math.max(0, i - 1)].babak ?? 1;
  const curB = s.babak ?? 1;
  const bg = interpolateColors(move, [0, 1], [PAPERS[(prevB - 1) % 3], PAPERS[(curB - 1) % 3]]);
  const dark = curB > 1;
  const ctaWord = p.words.findIndex((w) => /^follow/i.test(w.text) && w.start >= p.scenes[last].start);
  const ctaFrom = Math.round((ctaWord >= 0 ? p.words[ctaWord].start : p.duration - 3) * fps);
  return (
    <AbsoluteFill style={{ background: bg, overflow: "hidden" }}>
      <Fonts />
      <div style={{
        position: "absolute", left: 0, top: 0, width: 1080, height: n * SPOT_DY + 1400,
        transform: `translate(540px, 860px) scale(${zoom}) translate(${-camX + sway}px, ${-camY}px)`, transformOrigin: "0 0",
      }}>
        <Clippings n={n} dark={dark} />
        {p.scenes.map((sc, k) => (Math.abs(k - i) <= 1 ? (
          <Group key={k} s={sc} k={k} from={Math.round(sc.start * fps) + (k === 0 ? 0 : 6)} />
        ) : null))}
      </div>
      <Grain />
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
