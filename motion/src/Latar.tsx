import React, { useMemo } from "react";
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame } from "remotion";
import { geoGraticule, geoOrthographic, geoPath, geoDistance } from "d3-geo";
import { feature } from "topojson-client";
import land110 from "world-atlas/land-110m.json";

// Background themes ("latar") for the Kolase video, picked per topic by pipeline/latar.py.
// Base pictures come from tools/buat_latar.py (motion/public/latar/<tema>.jpg); the moving parts are drawn here.
export const TEMA_LATAR = ["meja-krem", "meja-biru", "meja", "detektif", "senja", "malam", "sepia", "hijau", "jurnal", "bola", "dapur", "satwa", "tubuh", "laut", "stadion", "teknologi"] as const;
// themed desks (ojan 1 Jan): meja-<tema>-<pagi|sore> (light / navy), plain desk meja-krem / meja-biru; picture latar/<name>.jpg,
// picked by pipeline/latar.py
const MEJA_RE = /^meja(-[a-z]+)?-(krem|biru|pagi|sore)$/;
const mejaTerang = (t: string) => t.endsWith("-krem") || t.endsWith("-pagi");
export type Tema = (typeof TEMA_LATAR)[number] | `meja-${string}`;
export const isTema = (t?: string): t is Tema => !!t && ((TEMA_LATAR as readonly string[]).includes(t) || MEJA_RE.test(t));
// themes whose top area is light paper: header text is drawn dark
export const temaTerang = (t?: string) => t === "jurnal" || (!!t && MEJA_RE.test(t) && mejaTerang(t));

type Lok = { lat: number; lon: number } | null | undefined;

const r1 = (n: number) => {
  const x = Math.sin(n * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
};

// base picture that keeps moving on its own (ojan: "background agak bergerak"): a slow Ken Burns camera
// (pan + gentle zoom breathing + a hair of tilt), continuous over the whole video, plus a soft push-in at every
// scene change. Kept small so photos, title and subtitles on top stay steady and readable.
const useCam = (from: number) => {
  const f = useCurrentFrame();
  const sx = Math.sin(f / 130) * 30 + Math.sin(f / 61) * 5;
  const sy = Math.cos(f / 170) * 44 + Math.cos(f / 83) * 7;
  const breathe = 0.03 * Math.sin(f / 240);
  const t = (f - from) / 50;
  const push = from > 0 && t >= 0 && t <= 1 ? 0.03 * Math.sin(Math.PI * t) * (1 - t * 0.4) : 0;
  const rot = Math.sin(f / 320) * 0.5;
  return `scale(${1.13 + breathe + push}) translate(${sx}px, ${sy}px) rotate(${rot}deg)`;
};
const Base: React.FC<{ src: string; from: number }> = ({ src, from }) => (
  <AbsoluteFill style={{ overflow: "hidden" }}>
    {/* toned down 25% (ojan) so the photos stay the focus */}
    <Img src={staticFile(`latar/${src}.jpg`)} style={{ width: 1080, height: 1920, transform: useCam(from), filter: "brightness(.75) saturate(.75)" }} />
  </AbsoluteFill>
);

// a soft patch of light wandering slowly over the picture, so even a still theme never looks frozen
const LightDrift: React.FC<{ color?: string; strength?: number }> = ({ color = "255,240,210", strength = 0.22 }) => {
  const f = useCurrentFrame();
  const x = 50 + Math.sin(f / 200) * 32;
  const y = 45 + Math.cos(f / 260) * 25;
  return <AbsoluteFill style={{ pointerEvents: "none", mixBlendMode: "soft-light",
    background: `radial-gradient(circle at ${x}% ${y}%, rgba(${color},${strength}), rgba(${color},0) 45%)` }} />;
};

const Clouds: React.FC<{ color: string; n?: number; top?: number; spread?: number }> = ({ color, n = 4, top = 250, spread = 900 }) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {Array.from({ length: n }).map((_, k) => {
        const speed = 0.25 + r1(k + 3) * 0.35;
        const w = 300 + r1(k + 7) * 220;
        const x = ((r1(k) * 1400 + f * speed) % 1500) - 300;
        const y = top + r1(k + 11) * spread;
        return (
          <div key={k} style={{ position: "absolute", left: x, top: y, width: w, height: w * 0.32, filter: "blur(16px)", opacity: 0.75 }}>
            <div style={{ position: "absolute", left: 0, top: w * 0.1, width: w, height: w * 0.22, borderRadius: w, background: color }} />
            <div style={{ position: "absolute", left: w * 0.2, top: 0, width: w * 0.35, height: w * 0.3, borderRadius: w, background: color }} />
            <div style={{ position: "absolute", left: w * 0.45, top: w * 0.03, width: w * 0.3, height: w * 0.26, borderRadius: w, background: color }} />
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

const Twinkle: React.FC<{ n?: number; ymax?: number }> = ({ n = 40, ymax = 1300 }) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {Array.from({ length: n }).map((_, k) => {
        const s = 3 + r1(k + 5) * 5;
        const op = 0.25 + 0.75 * Math.abs(Math.sin(f / (14 + r1(k) * 30) + k));
        return <div key={k} style={{ position: "absolute", left: r1(k + 1) * 1080, top: r1(k + 2) * ymax, width: s, height: s, borderRadius: s,
          background: "#fff", opacity: op, boxShadow: `0 0 ${s * 2}px #fff` }} />;
      })}
    </AbsoluteFill>
  );
};

const ShootingStar: React.FC<{ every?: number }> = ({ every = 170 }) => {
  const f = useCurrentFrame();
  const k = Math.floor(f / every);
  const p = (f % every) / 28;
  if (p > 1) return null;
  const x0 = 200 + r1(k + 40) * 700;
  const y0 = 120 + r1(k + 41) * 500;
  return (
    <div style={{ position: "absolute", left: x0 - p * 420, top: y0 + p * 240, width: 220, height: 4, borderRadius: 4, opacity: Math.sin(p * Math.PI),
      background: "linear-gradient(90deg, #fff, rgba(255,255,255,0))", transform: "rotate(-30deg)", transformOrigin: "0 50%", boxShadow: "0 0 12px #fff" }} />
  );
};

const Motes: React.FC<{ color: string; n?: number; up?: boolean }> = ({ color, n = 26, up = true }) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {Array.from({ length: n }).map((_, k) => {
        const x = (r1(k + 400) * 1080 + Math.sin((f + k * 40) / 60) * 40) % 1080;
        const v = 0.4 + r1(k) * 0.9;
        const y = (((r1(k + 500) * 1920 + (up ? -1 : 1) * f * v) % 1920) + 1920) % 1920;
        const r = 3 + r1(k + 9) * 5;
        return <div key={k} style={{ position: "absolute", left: x, top: y, width: r, height: r, borderRadius: r, background: color,
          opacity: 0.4 + 0.5 * Math.abs(Math.sin(f / 20 + k)), boxShadow: `0 0 ${r * 2}px ${color}` }} />;
      })}
    </AbsoluteFill>
  );
};

const Birds: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {Array.from({ length: 3 }).map((_, k) => {
        const x = ((f * 1.6 + k * 60 + 200) % 1500) - 200;
        const y = 520 + k * 34 + Math.sin(f / 30 + k) * 10 + (k % 2) * 20;
        const flap = Math.sin(f / 4 + k) * 9;
        return (
          <svg key={k} width={46} height={30} viewBox="-23 -15 46 30" style={{ position: "absolute", left: x + (k % 2) * 40, top: y }}>
            <path d={`M-20 ${-flap * 0.6} Q-10 ${-6 - flap} 0 2 Q10 ${-6 - flap} 20 ${-flap * 0.6}`} fill="none" stroke="#4A2C4F" strokeWidth={4} strokeLinecap="round" />
          </svg>
        );
      })}
    </AbsoluteFill>
  );
};

// jungle: butterflies, swaying leaves in front, floating pollen
const LEAF = "M0 0 C -60 -90 -55 -230 0 -320 C 55 -230 60 -90 0 0 Z";
const Jungle: React.FC = () => {
  const f = useCurrentFrame();
  const leaves = [
    { x: -30, y: 1960, rot: 35, s: 1.25, c: "#2E8B47" }, { x: 1110, y: 1980, rot: -40, s: 1.3, c: "#1F7A4D" },
    { x: -40, y: 560, rot: 70, s: 1.0, c: "#3FA34D" }, { x: 1120, y: 520, rot: -75, s: 1.05, c: "#2A9058" },
  ];
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <Motes color="#FFF3A6" n={10} />
      {[0].map((k) => {
        const T = 420 + k * 90;
        const p = ((f + k * 150) % T) / T;
        const x = -120 + p * 1320;
        const y = 380 + k * 420 + Math.sin(p * Math.PI * 4 + k) * 120;
        const flap = 0.25 + 0.75 * Math.abs(Math.sin(f / 3 + k));
        return (
          <div key={k} style={{ position: "absolute", left: x, top: y, width: 110, height: 110, transform: `rotate(${Math.sin(p * 12) * 15}deg) scaleX(${flap})` }}>
            <Img src={staticFile("stiker/kupu.svg")} style={{ width: 110, height: 110 }} />
          </div>
        );
      })}
      {leaves.map((l, k) => (
        <svg key={k} width={400} height={400} viewBox="-200 -380 400 400"
          style={{ position: "absolute", left: l.x - 200, top: l.y - 380, transform: `rotate(${l.rot + Math.sin(f / 28 + k) * 4}deg) scale(${l.s})`, transformOrigin: "50% 95%",
            filter: "drop-shadow(10px 14px 10px rgba(0,40,10,.35))" }}>
          <path d={LEAF} fill={l.c} />
          <path d="M0 0 L0 -310" stroke="rgba(255,255,255,.35)" strokeWidth={5} />
          {[-260, -210, -160, -110, -60].map((yy) => (
            <g key={yy}>
              <path d={`M0 ${yy} L-38 ${yy - 30}`} stroke="rgba(255,255,255,.22)" strokeWidth={3} />
              <path d={`M0 ${yy} L38 ${yy - 30}`} stroke="rgba(255,255,255,.22)" strokeWidth={3} />
            </g>
          ))}
        </svg>
      ))}
    </AbsoluteFill>
  );
};

// sea: bubbles rising from the floor along the edges, wobbling as they go
const Bubbles: React.FC<{ n?: number }> = ({ n = 14 }) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {Array.from({ length: n }).map((_, k) => {
        const side = k % 2 ? 40 + r1(k + 600) * 260 : 780 + r1(k + 600) * 260;
        const v = 1.2 + r1(k + 610) * 2.2;
        const y = (((r1(k + 620) * 1900 - f * v) % 1900) + 1900) % 1900;
        const x = side + Math.sin((f + k * 30) / 25) * 14;
        const s = 10 + r1(k + 630) * 26;
        return <div key={k} style={{ position: "absolute", left: x, top: y + 20, width: s, height: s, borderRadius: s,
          border: "3px solid rgba(220,250,255,.75)", boxShadow: "inset 4px -4px 0 rgba(255,255,255,.35)", opacity: Math.min(1, y / 300) }} />;
      })}
    </AbsoluteFill>
  );
};

// kitchen: soft steam rising from the bowls on the counter
const Steam: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {[800, 850].map((x0, k) => {
        const T = 110 + k * 17;
        const p = ((f + k * 40) % T) / T;
        return <div key={k} style={{ position: "absolute", left: x0 - 60 + Math.sin(p * 6 + k) * 30, top: 1520 - p * 380, width: 120, height: 160, borderRadius: 120,
          background: "rgba(255,255,255,.55)", filter: "blur(22px)", opacity: Math.sin(p * Math.PI) * 0.8, transform: `scale(${0.6 + p * 0.9})` }} />;
      })}
    </AbsoluteFill>
  );
};

// stadium: camera flashes in the stands and a slow floodlight pulse
const Flashes: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 18%, rgba(255,250,220,.35), rgba(0,0,0,0) 60%)", opacity: 0.6 + 0.2 * Math.sin(f / 40) }} />
      {Array.from({ length: 6 }).map((_, k) => {
        const T = 50 + Math.floor(r1(k + 700) * 70);
        const p = ((f + k * 23) % T) / T;
        if (p > 0.12) return null;
        const x = r1(k + Math.floor((f + k * 23) / T) * 13) * 1060;
        const y = 1240 + r1(k + 720 + Math.floor((f + k * 23) / T)) * 210;
        return <div key={k} style={{ position: "absolute", left: x, top: y, width: 18, height: 18, borderRadius: 18, background: "#fff", boxShadow: "0 0 30px 12px rgba(255,255,255,.8)", opacity: 1 - p / 0.12 }} />;
      })}
    </AbsoluteFill>
  );
};

// a warm desk-lamp flicker for the detective board
const Lamp: React.FC = () => {
  const f = useCurrentFrame();
  const op = 0.3 + 0.06 * Math.sin(f / 7) + 0.04 * Math.sin(f / 3.1);
  return <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 35%, rgba(255,220,150,.55), rgba(0,0,0,0) 55%, rgba(20,8,0,.55) 100%)", opacity: op * 2, mixBlendMode: "soft-light" }} />;
};

// notebook: the right page turns over at every scene change
const PageFlip: React.FC<{ from: number }> = ({ from }) => {
  const f = useCurrentFrame();
  const p = interpolate(f - from, [0, 20], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const cam = useCam(from);
  if (f < from || p >= 1) return null;
  const ang = -180 * (p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2);
  return (
    <AbsoluteFill style={{ pointerEvents: "none", overflow: "hidden" }}>
    <AbsoluteFill style={{ perspective: 2400, transform: cam, filter: "brightness(.75) saturate(.75)" }}>
      <div style={{
        position: "absolute", left: 540, top: 34, width: 520, height: 1840, transformOrigin: "0 50%", transform: `rotateY(${ang}deg)`,
        backgroundImage: `url(${staticFile("latar/jurnal.jpg")})`, backgroundPosition: "-540px -34px", backgroundSize: "1080px 1920px",
        boxShadow: `${ang < -90 ? -1 : 1}px 0 40px rgba(0,0,0,${0.35 * Math.sin(p * Math.PI)})`, filter: `brightness(${1 - 0.25 * Math.sin(p * Math.PI)})`,
        borderRadius: 8,
      }} />
    </AbsoluteFill>
    </AbsoluteFill>
  );
};

// live globe: turns towards the place of the current scene, with a pin
const land = feature(land110 as any, (land110 as any).objects.land) as any;
const grat = geoGraticule().step([20, 20])();
const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const Globe: React.FC<{ lok: Lok; prev: Lok; from: number }> = ({ lok, prev, from }) => {
  const f = useCurrentFrame();
  const cx = 540, cy = 1380, R = 720;
  const a = prev ?? { lat: -2, lon: 118 };
  const b = lok ?? a;
  const m = ease(interpolate(f - from, [0, 40], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
  let dl = b.lon - a.lon;
  if (dl > 180) dl -= 360;
  if (dl < -180) dl += 360;
  const lon = a.lon + dl * m + Math.sin(f / 90) * 6;
  const lat = a.lat + (b.lat - a.lat) * m;
  const proj = useMemo(() => geoOrthographic().translate([cx, cy]).scale(R).clipAngle(90), []);
  // place of interest sits up-right of the globe centre: below the photo, above the subtitles
  const clat = Math.max(-70, Math.min(70, lat - 12));
  proj.rotate([-(lon - 20), -clat, 0]);
  const path = geoPath(proj);
  const pin = lok ? proj([lok.lon, lok.lat]) : null;
  const vis = lok ? geoDistance([lok.lon, lok.lat], [lon - 20, clat]) < Math.PI / 2 - 0.05 : false;
  const pulse = (f % 40) / 40;
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <div style={{ position: "absolute", left: cx - R - 90, top: cy - R - 90, width: 2 * R + 180, height: 2 * R + 180, borderRadius: "50%",
        background: "radial-gradient(circle, rgba(90,180,255,.55) 60%, rgba(90,180,255,0) 70%)", filter: "blur(10px)" }} />
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        <defs>
          <radialGradient id="laut" cx="40%" cy="30%" r="75%">
            <stop offset="0%" stopColor="#4FB3FF" /><stop offset="70%" stopColor="#1F6FD1" /><stop offset="100%" stopColor="#0D3B8C" />
          </radialGradient>
          <radialGradient id="sinar" cx="35%" cy="25%" r="80%">
            <stop offset="0%" stopColor="rgba(255,255,255,.28)" /><stop offset="55%" stopColor="rgba(255,255,255,0)" /><stop offset="100%" stopColor="rgba(0,10,40,.45)" />
          </radialGradient>
        </defs>
        <circle cx={cx} cy={cy} r={R} fill="url(#laut)" />
        <path d={path(grat) ?? ""} fill="none" stroke="rgba(255,255,255,.18)" strokeWidth={2} />
        <path d={path(land) ?? ""} fill="#5CC46A" stroke="#2F8A45" strokeWidth={3} />
        <circle cx={cx} cy={cy} r={R} fill="url(#sinar)" />
        <circle cx={cx} cy={cy} r={R} fill="none" stroke="rgba(160,220,255,.8)" strokeWidth={6} />
        {pin && vis && (
          <g transform={`translate(${pin[0]}, ${pin[1]})`} opacity={m}>
            <ellipse rx={30 + pulse * 70} ry={(30 + pulse * 70) * 0.5} fill="none" stroke="#FF4D5E" strokeWidth={6} opacity={1 - pulse} />
            <path d="M0 0 C -10 -30 -34 -46 -34 -74 A 34 34 0 1 1 34 -74 C 34 -46 10 -30 0 0 Z" fill="#E8344A" stroke="#fff" strokeWidth={5} />
            <circle cy={-74} r={13} fill="#fff" />
          </g>
        )}
      </svg>
    </AbsoluteFill>
  );
};

// ojan 1 Jan: one big detective desk (his two Gemini squares: cream for pagi, navy for sore) with small 3D decorations
// at the edges. The camera sits on a different part of the desk in every scene and glides there at the scene change
// ("kaya detektif"): 1 top-right (planet) -> 2 down the right side (temple, pyramid, magnifier) -> 3 bottom-left ->
// 4 top-left (map, DNA), then round again. Blurred a hair, dimmed around the photo, so the photo stays the focus.
const MEJA_S = 1.35;
const MEJA_W = Math.round(2048 * MEJA_S); // desk size in screen px
const MEJA_M = 80; // kept free for the small tilt
const MEJA_MX = MEJA_W - 1080 - MEJA_M, MEJA_MY = MEJA_W - 1920 - MEJA_M;
const MEJA_CAM: [number, number, number][] = [[MEJA_MX, MEJA_M, 2], [MEJA_MX, MEJA_MY, -1.5], [MEJA_M, MEJA_MY, 1.5], [MEJA_M, MEJA_M, -2]];
const camMeja = (i: number) => MEJA_CAM[((i % 4) + 4) % 4];
const Meja: React.FC<{ warna: "krem" | "biru"; src: string; i: number; from: number }> = ({ warna, src, i, from }) => {
  const f = useCurrentFrame();
  const a = camMeja(i - 1), b = camMeja(i);
  const t = i > 0 ? interpolate(f - from, [0, 20], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 1;
  const m = ease(t);
  const speed = i > 0 && t > 0 && t < 1 ? Math.sin(Math.PI * t) : 0;
  const x = a[0] + (b[0] - a[0]) * m + Math.sin(f / 90) * 14;
  const y = a[1] + (b[1] - a[1]) * m + Math.cos(f / 110) * 12;
  const rot = a[2] + (b[2] - a[2]) * m;
  const zoom = 1 + 0.012 * Math.sin(f / 150) + 0.03 * speed;
  const krem = warna === "krem";
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: krem ? "#EFE8DA" : "#1B2748" }}>
      <AbsoluteFill style={{ transform: `rotate(${rot}deg) scale(${zoom})`, transformOrigin: "540px 960px" }}>
        <Img src={staticFile(`latar/${src}.jpg`)} style={{ position: "absolute", left: -x, top: -y, width: MEJA_W, height: MEJA_W,
          filter: `blur(${1.6 + speed * 5}px) saturate(${krem ? 0.95 : 0.85}) brightness(${krem ? 1 : 0.95})` }} />
      </AbsoluteFill>
      {/* soft dim around the photo area so the eye goes to the photo */}
      <AbsoluteFill style={{ pointerEvents: "none", background: krem
        ? "radial-gradient(ellipse 58% 36% at 50% 48%, rgba(60,45,30,.12), rgba(60,45,30,.06) 70%, rgba(60,45,30,0) 100%)"
        : "radial-gradient(ellipse 58% 36% at 50% 48%, rgba(0,0,0,.3), rgba(0,0,0,.14) 70%, rgba(0,0,0,0) 100%)" }} />
      <Motes color="#FFE2A0" n={14} up={false} />
    </AbsoluteFill>
  );
};

// colour of the wandering light per theme
const LIGHT: Record<string, string> = {
  meja: "255,230,180", detektif: "255,220,150", senja: "255,210,170", malam: "200,190,255", sepia: "255,240,210", hijau: "240,255,200",
  jurnal: "255,250,235", dapur: "255,225,170", satwa: "255,215,150", tubuh: "160,230,255", laut: "190,245,255", stadion: "255,250,225", teknologi: "140,220,255",
};

// keeps the title readable whatever the theme draws behind it
const TitleScrim: React.FC<{ light?: boolean; soft?: boolean }> = ({ light, soft }) => {
  const k = soft ? 0.6 : 1; // the desk keeps its top decorations visible behind the title
  return (
    <AbsoluteFill style={{ pointerEvents: "none", background: light
      ? `linear-gradient(to bottom, rgba(250,244,228,${0.85 * k}) 0px, rgba(250,244,228,${0.6 * k}) 260px, rgba(250,244,228,0) 400px)`
      : `linear-gradient(to bottom, rgba(10,8,30,${0.45 * k}) 0px, rgba(10,8,30,${0.3 * k}) 260px, rgba(10,8,30,0) 400px)` }} />
  );
};

export const Latar: React.FC<{ tema: Tema; i: number; from: number; lok?: Lok; prevLok?: Lok }> = ({ tema, i, from, lok, prevLok }) => {
  if (MEJA_RE.test(tema)) {
    const krem = mejaTerang(tema);
    return (
      <AbsoluteFill>
        <Meja warna={krem ? "krem" : "biru"} src={tema} i={i} from={from} />
        <TitleScrim light={krem} soft />
      </AbsoluteFill>
    );
  }
  if (tema === "bola") {
    return (
      <AbsoluteFill>
        <Base src="angkasa" from={from} />
        <Twinkle n={18} ymax={900} />
        <AbsoluteFill style={{ filter: "brightness(.75) saturate(.75)" }}><Globe lok={lok} prev={prevLok} from={from} /></AbsoluteFill>
        <TitleScrim />
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill>
      <Base src={tema} from={from} />
      <LightDrift color={LIGHT[tema]} />
      {tema === "senja" && <><Clouds color="#FFC2B0" n={2} top={260} spread={500} /><Birds /></>}
      {tema === "malam" && <><Twinkle n={20} /><ShootingStar /><Clouds color="rgba(150,120,220,.8)" n={2} top={900} spread={400} /></>}
      {tema === "sepia" && <><Clouds color="#F6E2C0" n={2} top={240} spread={500} /><Motes color="#FFF4DC" n={10} up={false} /></>}
      {tema === "hijau" && <Jungle />}
      {tema === "meja" && <><Motes color="#FFE9C2" n={8} up={false} /><LightDrift color="255,235,190" strength={0.3} /></>}
      {tema === "detektif" && <><Lamp /><Motes color="#FFE9C2" n={8} up={false} /></>}
      {tema === "jurnal" && <Motes color="#FFF6E0" n={6} up={false} />}
      {tema === "jurnal" && i > 0 && <PageFlip from={from} />}
      {tema === "dapur" && <><Steam /><Motes color="#FFE9C2" n={6} up={false} /></>}
      {tema === "satwa" && <><Birds /><Motes color="#FFE2A6" n={8} up={false} /></>}
      {tema === "tubuh" && <><Motes color="#FF8FA3" n={6} /><Motes color="#8FE3FF" n={6} up={false} /></>}
      {tema === "laut" && <><Bubbles /><Motes color="#CFF6FF" n={6} /></>}
      {tema === "stadion" && <Flashes />}
      {tema === "teknologi" && <><Motes color="#7FE3FF" n={8} /><Twinkle n={8} ymax={1800} /></>}
      <TitleScrim light={tema === "jurnal"} />
    </AbsoluteFill>
  );
};
