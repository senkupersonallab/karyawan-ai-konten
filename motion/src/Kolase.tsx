import React, { useMemo } from "react";
import {
  AbsoluteFill, Audio, Img, interpolate, interpolateColors, OffthreadVideo, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig,
} from "remotion";
import { PetaAsli } from "./PetaAsli";
import { Word } from "./Video";
import { Diki } from "./Diki";
import { Latar, isTema, temaTerang } from "./Latar";
import { StikerVektor } from "./Stiker";
import { AKSI, Aksi, DikiEvent, DikiHidup } from "./DikiHidup";
import { Emoji, EmojiAsset } from "./Emoji";

// "Kolase / scrapbook" style: textured paper board, archival B&W photos with white borders, cut-out objects
// with sticker outline, black tape headlines, typewriter labels, red handwritten notes and circles, small paper
// maps. The camera glides over one big board from one pasted group to the next.

const SERIF = "'DM Serif Display', Georgia, serif";
const TYPE = "'Special Elite', 'Courier New', monospace";
const HAND = "'Permanent Marker', 'Caveat', cursive";
const SANS = "Inter, 'DejaVu Sans', sans-serif";
const RED = "#D7263D";
// modern palette (brand): gradient per act
// colour themes: every video gets a "varian" so no two uploads look identical (brand colours stay recognisable)
const PALETTES: { grads: [string, string][]; shapes: string[]; blobs: [string, string] }[] = [
  { grads: [["#2EC4B6", "#3A6BFF"], ["#FF6B6B", "#FF9F45"], ["#5B3FD6", "#1F2A5C"]], shapes: ["#FFC93C", "#FF6B6B", "#ffffff", "#2EC4B6", "#1F2A5C"], blobs: ["#FFC93C", "#FF6B6B"] },
  { grads: [["#FF9F45", "#FF5E7E"], ["#FFC93C", "#FF7A3C"], ["#8E3FD6", "#2B1F5C"]], shapes: ["#ffffff", "#1F2A5C", "#2EC4B6", "#FFC93C", "#8E3FD6"], blobs: ["#FFE08A", "#FF5E7E"] },
  { grads: [["#16A085", "#2EC4B6"], ["#3A6BFF", "#5B3FD6"], ["#1F2A5C", "#0E1435"]], shapes: ["#FFC93C", "#ffffff", "#FF6B6B", "#9BF6E8", "#3A6BFF"], blobs: ["#9BF6E8", "#FFC93C"] },
  { grads: [["#FF6B9E", "#B23FD6"], ["#3A6BFF", "#2EC4B6"], ["#FF6B6B", "#1F2A5C"]], shapes: ["#FFC93C", "#ffffff", "#2EC4B6", "#1F2A5C", "#FF9EC4"], blobs: ["#FFC93C", "#9BF6E8"] },
];
let SEED = 0; // set from props.varian at the start of each render
const pal = () => PALETTES[SEED % PALETTES.length];
const POP = "'Poppins', 'Inter', sans-serif";
const YEL = "#FFC93C";
const NAVY = "#1F2A5C";
// 29 Des: groups further apart (was 1150), so the bottom of the bigger previous picture stays out of the header
const SPOT_DY = 1300;
// ojan 22 Des: the subtitles moved up out of the apps' caption area (SUB_BAWAH), so the collage sits higher (its centre
// was at y 930) and tall photos are a little shorter (was 900), keeping the number and scribble tags clear of them.
const CAM_Y = 870;
const FOTO_MAKS = 860;
// ojan 29 Des (his wife's note): the photo was too small, with a lot of empty space above and beside it, so viewers
// didn't look at it. Photos and cut-outs now fill the screen width (980 px alone, 800 beside a cut-out) and the
// height from just under the header (screen y ~440) to the subtitles (~1400). A tall photo may lose up to 15% of
// its height (cropped) so it can be wider. Title tape and place label stay in rows above the picture.
// A wide photo on its own gets a frame no flatter than 10:7 (its sides are cropped a little, the slow zoom pans over
// it), and when tape and label fit side by side they share one row, so the picture keeps that height.
// The picture's lower edge may run behind the subtitle box (screen y ~1470, the box is opaque and drawn on top),
// as in most Shorts, so a tall picture gets the whole height between the header and the subtitles.
// The band starts right under the video title (screen y ~360; ~440 in scene 1, under the hook line).
// ojan 1 Jan: "Jgn terlalu kecil objek utamanya, perbesar sampe mepet kanan kirinya, ksh jarak sedikit": a photo on its
// own is always 990 px wide (about 22 px free left and right after the slow zoom, yellow back card still on screen),
// also in scenes with the object row, where it used to shrink to ~600 px: it is cropped top/bottom instead (cover).
// It tilts only a little and gets no mid-scene push-in, so it never runs off the screen sides.
const BESAR = { lebar: 990, lebarSisi: 800, atas: 510, atasPertama: 430, bawah: 600, bawahSisi: 400, potong: 0.8, objek: 860, rasioMin: 0.7 };

type Pic = { src: string; w: number; h: number; klip?: string };
// ojan 1 Jan: objects for what the narration names ("nelayan", "ikan", "tanpa izin"), each popping up the moment its
// word is spoken. They stand in their own row (the "rak") between the main photo and the subtitles, so they never
// cover the photo: in these scenes the photo ends above the row and the mid-scene push-in is off.
// gambar = a cut-out (white sticker edge already in the PNG), emoji = Noto emoji (animated Lottie or PNG) as fallback.
export type ObjekKata = { kata: string; gambar?: Pic | null; emoji?: EmojiAsset | null };
// screen y of the row: under the photo, above the subtitle box (top ~1400). RAK_FOTO: how far under the group centre
// the photo may reach so that, with the slow zoom (max 1.045), it still ends above the row.
// ojan 1 Jan: stickers 1.5x bigger (row 357 px tall, was 238)
const RAK = { atas: 1031, bawah: 1388 };
const RAK_FOTO = Math.floor((RAK.atas - 18 - 870) / 1.05);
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
  // real person without a verified photo: honest name card instead of someone else's picture
  kartu?: { nama: string; ket: string } | null;
  // AI drawing of a person (never a photo): shown with an "ILUSTRASI" tag
  ilustrasi?: boolean;
  pose?: string;
  // vector stickers (motion/public/stiker/<nama>.svg), picked per scene by pipeline/latar.py
  stiker?: string[];
  objekKata?: ObjekKata[];
};
export type KolaseProps = {
  tanpaCta?: boolean;
  title: string;
  // short teaser from the weekly plan (e.g. "22 Mobil"): only on scene 1 (under the title) and on the cover
  pancing?: string;
  handle: string;
  audio: string;
  music: string | null;
  musicVolume: number;
  amp: number[];
  scenes: KolaseScene[];
  words: Word[];
  duration: number;
  varian?: number;
  fakta?: string;
  /** animated Diki (frame-swapped Gemini drawings) as on-screen host (bottom-left) instead of the static PNG poses */
  dikiHidup?: boolean;
  // background theme (see Latar.tsx); "" / "warna" = the colourful gradient board
  latar?: string;
  /** layout preview (TataLetak): plain background, every item already in place, no push-in, no sound */
  tataLetak?: boolean;
};

const Fonts: React.FC = () => (
  <style>{`
    @font-face { font-family: 'DM Serif Display'; src: url(${staticFile("fonts/DMSerifDisplay.woff2")}); }
    @font-face { font-family: 'Special Elite'; src: url(${staticFile("fonts/SpecialElite.woff2")}); }
    @font-face { font-family: 'Permanent Marker'; src: url(${staticFile("fonts/PermanentMarker.woff2")}); }
    @font-face { font-family: Poppins; font-weight: 800; src: url(${staticFile("fonts/Poppins-800.ttf")}); }
    @font-face { font-family: Poppins; font-weight: 700; src: url(${staticFile("fonts/Poppins-700.ttf")}); }
    @font-face { font-family: Inter; font-weight: 800; src: url(${staticFile("fonts/Inter-800.ttf")}); }
    @font-face { font-family: Inter; font-weight: 700; src: url(${staticFile("fonts/Inter-700.ttf")}); }
  `}</style>
);

// deterministic pseudo random
const rnd = (n: number) => {
  const x = Math.sin((n + SEED * 7.31) * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
};
const SIDES = [0, -1, 1, 0, 1, -1, 0, -1, 1];
const spot = (k: number) => ({ x: 540 + SIDES[(k + SEED) % SIDES.length] * 150, y: 900 + k * SPOT_DY });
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
    background: left ? "rgba(255,201,60,.85)" : "rgba(255,107,107,.8)", transform: `rotate(${left ? -38 : 38}deg)`, boxShadow: "0 2px 4px rgba(0,0,0,.15)",
  }} />
);

// colour photo with a slow Ken Burns zoom/pan inside the white frame
const Photo: React.FC<{ pic: Pic; w: number; maxH?: number; delay: number; tag?: string; hias?: Hias; rasio?: number }> = ({ pic, w, maxH = FOTO_MAKS, delay, tag, hias = "lup", rasio }) => {
  const f = useCurrentFrame();
  const t = Math.max(0, f - delay);
  const h = Math.min((w - 28) * (rasio ?? pic.h / pic.w), maxH);
  const z = 1.04 + Math.min(t, 240) / 240 * 0.14;
  const dx = Math.sin(delay) * 18 * Math.min(t, 240) / 240;
  return (
    <div style={{ position: "relative", background: "#fff", padding: 14, borderRadius: 14, boxShadow: `22px 22px 0 ${YEL}, 0 24px 40px rgba(0,0,0,.3)` }}>
      <div style={{ width: w - 28, height: h - 16, overflow: "hidden", borderRadius: 8 }}>
        <div style={{ position: "relative", width: "100%", height: "100%", transform: `scale(${z}) translateX(${dx}px)` }}>
          <Img src={staticFile(pic.src)} style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", display: "block", filter: "saturate(1.2) contrast(1.06)" }} />
          {pic.klip && (
            <Sequence from={delay} layout="none">
              <OffthreadVideo src={staticFile(pic.klip)} muted style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", filter: "saturate(1.15) contrast(1.05)" }} />
            </Sequence>
          )}
        </div>
      </div>
      <PhotoTape left />
      <PhotoTape left={false} />
      {t > 30 && !tag && !pic.klip && <HiasFoto jenis={hias} t={t - 30} w={w} h={h} />}
      {tag && (
        <div style={{ position: "absolute", right: 26, bottom: 26, zIndex: 4, background: "rgba(31,42,92,.88)", color: "#fff",
          fontFamily: "Poppins", fontWeight: 700, fontSize: 30, letterSpacing: 3, padding: "6px 16px", borderRadius: 8 }}>{tag}</div>
      )}
    </div>
  );
};

// ID-card style name card with a neutral silhouette, used when no verified photo of the person exists
const NameCard: React.FC<{ nama: string; ket: string }> = ({ nama, ket }) => (
  <div style={{ position: "relative", background: "#FFF8E7", padding: "34px 36px", borderRadius: 18, display: "flex", gap: 30, alignItems: "center",
    boxShadow: `22px 22px 0 ${YEL}, 0 24px 40px rgba(0,0,0,.3)`, border: "4px solid #1F2A5C" }}>
    <svg width="190" height="230" viewBox="0 0 190 230" style={{ flexShrink: 0, background: "#DCE3F0", borderRadius: 12 }}>
      <circle cx="95" cy="88" r="46" fill="#1F2A5C" opacity=".85" />
      <path d="M15 230 C 20 160, 60 140, 95 140 C 130 140, 170 160, 175 230 Z" fill="#1F2A5C" opacity=".85" />
      <text x="95" y="100" textAnchor="middle" fontSize="54" fontFamily="Poppins" fontWeight="700" fill="#FFC93C">?</text>
    </svg>
    <div style={{ flex: 1, minWidth: 0 }}>
      <div style={{ fontFamily: TYPE, fontSize: 28, color: "#FF6B6B", letterSpacing: 2 }}>TOKOH</div>
      <div style={{ fontFamily: SERIF, fontSize: nama.length > 22 ? 50 : 62, lineHeight: 1.05, color: "#1F2A5C", margin: "6px 0 12px" }}>{nama}</div>
      {ket && <div style={{ fontFamily: TYPE, fontSize: 30, color: "#2B2522", lineHeight: 1.25 }}>{ket}</div>}
    </div>
    <PhotoTape left />
  </div>
);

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

// ojan 22 Des: the magnifying glass was on every photo, so each photo scene now gets one of several small
// decorations that take turns (order shuffled per video by varian): magnifier, shine + sparkles, camera viewfinder,
// spotlight, pointing glove, yellow marker circle. All stay inside the photo frame, so never over subtitles or Diki.
export type Hias = "lup" | "kilau" | "bidik" | "sorot" | "tunjuk" | "spidol";
const HIAS: Hias[] = ["lup", "kilau", "bidik", "sorot", "tunjuk", "spidol"];
export const pilihHias = (k: number, seed: number, tanpa: Hias[] = []): Hias => {
  // deterministic shuffle per video, then walk it scene by scene, so neighbouring photo scenes never repeat
  const urut = HIAS.map((h, j) => ({ h, r: Math.sin((seed + 3) * 12.9898 + j * 78.233) * 43758.5453 % 1 })).sort((a, b) => a.r - b.r).map((o) => o.h);
  for (let d = 0; d < urut.length; d++) {
    const h = urut[(k + d) % urut.length];
    if (!tanpa.includes(h)) return h;
  }
  return "lup";
};

// eased 0..1 inside [a, b]
const ez = (t: number, a: number, b: number) => {
  const u = Math.min(1, Math.max(0, (t - a) / Math.max(1, b - a)));
  return u * u * (3 - 2 * u);
};
// a few calm points inside the photo (fractions of the inner area), different per photo
const titik = (w: number, h: number, n: number) => {
  const r = (j: number) => Math.abs(Math.sin((w * 7 + h * 3 + j) * 12.9898) * 43758.5453) % 1;
  return [0, 1, 2, 3].map((j) => ({ x: 0.25 + r(j + n) * 0.5, y: 0.28 + r(j + n + 9) * 0.44 }));
};

const Dalam: React.FC<{ w: number; h: number; children: React.ReactNode }> = ({ w, h, children }) => (
  <div style={{ position: "absolute", left: 14, top: 14, width: w - 28, height: h - 16, overflow: "hidden", borderRadius: 8, zIndex: 3, pointerEvents: "none" }}>
    {children}
  </div>
);

const Bintang: React.FC<{ x: number; y: number; s: number; c?: string }> = ({ x, y, s, c = "#fff" }) => (
  <svg width={s * 2} height={s * 2} viewBox="-1 -1 2 2" style={{ position: "absolute", left: x - s, top: y - s, overflow: "visible", filter: `drop-shadow(0 0 ${s * 0.35}px ${YEL})` }}>
    <path d="M0 -1 Q0.12 -0.12 1 0 Q0.12 0.12 0 1 Q-0.12 0.12 -1 0 Q-0.12 -0.12 0 -1Z" fill={c} />
  </svg>
);

// a band of light sweeps across the photo every ~3 s, with sparkles twinkling at the corners
const Kilau: React.FC<{ t: number; w: number; h: number }> = ({ t, w, h }) => {
  const iw = w - 28, ih = h - 16;
  const u = (t % 96) / 96;
  const x = -0.55 * iw + ez(u, 0, 0.42) * 1.9 * iw;
  const o = Math.min(1, t / 10);
  const spots = [[0.1, 0.13, 0], [0.88, 0.22, 17], [0.78, 0.84, 34], [0.16, 0.78, 51], [0.52, 0.1, 68]];
  return (
    <Dalam w={w} h={h}>
      <div style={{ position: "absolute", left: x, top: -ih * 0.5, width: iw * 0.3, height: ih * 2, transform: "rotate(22deg)", opacity: o,
        background: "linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,.55) 45%, rgba(255,250,220,.8) 50%, rgba(255,255,255,.55) 55%, rgba(255,255,255,0))" }} />
      {spots.map(([sx, sy, ph], j) => {
        const k = Math.max(0, Math.sin((t + ph) / 11));
        return k > 0.02 ? <Bintang key={j} x={sx * iw} y={sy * ih} s={10 + 26 * k} c={j % 2 ? "#FFF3B0" : "#fff"} /> : null;
      })}
    </Dalam>
  );
};

// camera viewfinder: corner brackets lock onto a spot, hold, then open up and find the next one; REC blinks
const Bidik: React.FC<{ t: number; w: number; h: number }> = ({ t, w, h }) => {
  const iw = w - 28, ih = h - 16;
  const SEG = 105;
  const seg = Math.floor(t / SEG), l = t % SEG;
  const p = titik(w, h, 3)[seg % 4];
  const lock = ez(l, 0, 18) * (1 - ez(l, SEG - 14, SEG));
  const bw = iw - 40 - lock * (iw - 40 - Math.min(iw, ih) * 0.42), bh = ih - 40 - lock * (ih - 40 - Math.min(iw, ih) * 0.42);
  const cx = iw / 2 + (p.x * iw - iw / 2) * lock, cy = ih / 2 + (p.y * ih - ih / 2) * lock;
  const x0 = Math.min(Math.max(cx - bw / 2, 12), iw - 12 - bw), y0 = Math.min(Math.max(cy - bh / 2, 12), ih - 12 - bh);
  const snap = l > 16 && l < 26;
  const col = snap ? YEL : "#fff";
  const L = 54;
  const corner = (x: number, y: number, sx: number, sy: number) => `M${x} ${y + sy * L} L${x} ${y} L${x + sx * L} ${y}`;
  const o = Math.min(1, t / 8);
  return (
    <Dalam w={w} h={h}>
      <div style={{ position: "absolute", inset: 0, boxShadow: "inset 0 0 90px rgba(0,0,0,.45)", opacity: o }} />
      <svg width={iw} height={ih} style={{ position: "absolute", left: 0, top: 0, opacity: o, filter: "drop-shadow(0 2px 3px rgba(0,0,0,.6))" }}>
        <g fill="none" stroke={col} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round">
          <path d={corner(x0, y0, 1, 1)} /><path d={corner(x0 + bw, y0, -1, 1)} />
          <path d={corner(x0, y0 + bh, 1, -1)} /><path d={corner(x0 + bw, y0 + bh, -1, -1)} />
          <path d={`M${x0 + bw / 2 - 16} ${y0 + bh / 2} h32 M${x0 + bw / 2} ${y0 + bh / 2 - 16} v32`} strokeWidth={4} opacity={0.85} />
        </g>
      </svg>
      <div style={{ position: "absolute", left: 22, top: 18, display: "flex", alignItems: "center", gap: 10, opacity: o,
        fontFamily: POP, fontWeight: 800, fontSize: 28, color: "#fff", textShadow: "0 2px 4px rgba(0,0,0,.6)", letterSpacing: 2 }}>
        <div style={{ width: 20, height: 20, borderRadius: "50%", background: "#FF3B3B", opacity: Math.floor(t / 15) % 2 ? 0.25 : 1, boxShadow: "0 0 10px #FF3B3B" }} />REC
      </div>
    </Dalam>
  );
};

// spotlight: the photo dims except a soft round light that drifts slowly around
const Sorot: React.FC<{ t: number; w: number; h: number }> = ({ t, w, h }) => {
  const iw = w - 28, ih = h - 16;
  const x = iw * (0.5 + 0.28 * Math.sin(t / 50)), y = ih * (0.5 + 0.22 * Math.sin(t / 37 + 1));
  const r = Math.min(iw, ih) * 0.36;
  const o = Math.min(1, t / 14);
  return (
    <Dalam w={w} h={h}>
      <div style={{ position: "absolute", inset: 0, opacity: o,
        background: `radial-gradient(circle at ${x}px ${y}px, rgba(255,240,200,.12) 0px, rgba(0,0,0,0) ${r * 0.72}px, rgba(8,10,28,.62) ${r}px)` }} />
    </Dalam>
  );
};

// white cartoon glove (like Diki's) pointing up-left; its fingertip is at the top-left of the box
const Sarung: React.FC<{ s?: number }> = ({ s = 1 }) => (
  <svg width={150 * s} height={170 * s} viewBox="0 0 150 170" style={{ overflow: "visible", filter: "drop-shadow(0 8px 8px rgba(0,0,0,.35))" }}>
    <g transform="rotate(-32 20 8)" stroke={NAVY} strokeWidth={6} strokeLinejoin="round" fill="#fff">
      <rect x={6} y={6} width={30} height={92} rx={15} />
      <path d="M2 82 C -4 70, 4 58, 14 66 L26 76 L30 70 C 34 64, 48 62, 52 70 C 58 62, 72 62, 76 72 C 84 66, 98 70, 96 84 L96 116 C 96 136, 82 148, 60 148 L36 148 C 16 148, 6 132, 6 114 Z" />
      <path d="M52 72 L52 92 M76 74 L76 94" fill="none" strokeWidth={4} />
      <rect x={18} y={146} width={70} height={26} rx={8} fill={YEL} />
    </g>
  </svg>
);

// the glove points at a spot, taps twice (with a ripple), then glides to the next spot
const Tunjuk: React.FC<{ t: number; w: number; h: number }> = ({ t, w, h }) => {
  const iw = w - 28, ih = h - 16;
  const SEG = 100;
  const seg = Math.floor(t / SEG), l = t % SEG;
  const ps = titik(w, h, 5).map((q) => ({ x: 14 + Math.min(q.x, 0.62) * iw, y: 14 + Math.min(q.y, 0.6) * Math.max(ih - 120, ih * 0.5) }));
  const a = ps[(seg + 3) % 4], b = ps[seg % 4];
  const m = ez(l, 0, 24);
  const x = a.x + (b.x - a.x) * m, y = a.y + (b.y - a.y) * m;
  const tap = l > 26 && l < 70 ? Math.abs(Math.sin((l - 26) / 7)) : 0;
  const ripple = l > 26 && l < 80 ? ((l - 26) % 22) / 22 : -1;
  const o = Math.min(1, t / 10);
  const sz = Math.min(1, Math.max(0.7, ih / 520));
  return (
    <div style={{ position: "absolute", left: 0, top: 0, zIndex: 3, opacity: o, pointerEvents: "none" }}>
      {ripple >= 0 && (
        <div style={{ position: "absolute", left: x - 10 - 40 * ripple, top: y - 10 - 40 * ripple, width: 20 + 80 * ripple, height: 20 + 80 * ripple,
          borderRadius: "50%", border: `6px solid ${YEL}`, opacity: 1 - ripple }} />
      )}
      <div style={{ position: "absolute", left: x + 6 + tap * 10, top: y + 2 + tap * 12 }}>
        <Sarung s={sz} />
      </div>
    </div>
  );
};

// yellow marker: a rough circle draws itself around a spot, stays a moment, fades, then marks another spot
const Spidol: React.FC<{ t: number; w: number; h: number }> = ({ t, w, h }) => {
  const iw = w - 28, ih = h - 16;
  const SEG = 110;
  const seg = Math.floor(t / SEG), l = t % SEG;
  const p = titik(w, h, 11)[seg % 4];
  const rx = Math.min(iw * 0.22, 170), ry = Math.min(ih * 0.2, 120);
  const cx = Math.min(Math.max(p.x * iw, rx + 20), iw - rx - 20), cy = Math.min(Math.max(p.y * ih, ry + 20), ih - ry - 20);
  const draw = ez(l, 0, 22);
  const o = 1 - ez(l, SEG - 16, SEG);
  // slightly open, overshooting loop like a quick pen stroke
  const d = `M${cx - rx * 0.9} ${cy - ry * 0.35} C ${cx - rx * 0.7} ${cy - ry * 1.25}, ${cx + rx * 1.15} ${cy - ry * 1.15}, ${cx + rx * 1.02} ${cy + ry * 0.1}
    C ${cx + rx * 0.9} ${cy + ry * 1.2}, ${cx - rx * 1.2} ${cy + ry * 1.15}, ${cx - rx * 1.04} ${cy - ry * 0.05} C ${cx - rx * 0.95} ${cy - ry * 0.7}, ${cx - rx * 0.4} ${cy - ry * 1.0}, ${cx + rx * 0.05} ${cy - ry * 1.08}`;
  return (
    <Dalam w={w} h={h}>
      <svg width={iw} height={ih} style={{ position: "absolute", left: 0, top: 0, opacity: o, overflow: "visible", filter: "drop-shadow(0 3px 3px rgba(0,0,0,.45))" }}>
        <path d={d} fill="none" stroke={YEL} strokeWidth={11} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - draw} />
        {draw > 0.98 && [0, 1, 2].map((j) => {
          const k = ez(l, 22 + j * 3, 32 + j * 3);
          const ang = -0.9 + j * 0.45;
          const r0 = rx * 1.15, r1 = rx * 1.15 + 34 * k;
          return <line key={j} x1={cx + Math.cos(ang) * r0} y1={cy - ry * 0.9 + Math.sin(ang) * 20} x2={cx + Math.cos(ang) * r1} y2={cy - ry * 0.9 + Math.sin(ang) * 20 - 26 * k}
            stroke={YEL} strokeWidth={8} strokeLinecap="round" opacity={k} />;
        })}
      </svg>
    </Dalam>
  );
};

const HiasFoto: React.FC<{ jenis: Hias; t: number; w: number; h: number }> = ({ jenis, ...p }) =>
  jenis === "kilau" ? <Kilau {...p} /> : jenis === "bidik" ? <Bidik {...p} /> : jenis === "sorot" ? <Sorot {...p} /> :
  jenis === "tunjuk" ? <Tunjuk {...p} /> : jenis === "spidol" ? <Spidol {...p} /> : <Lens {...p} />;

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
      <path d="M10 100 C 50 30, 110 20, 150 40" fill="none" stroke="#fff" strokeWidth={7} strokeLinecap="round"
        strokeDasharray={200} strokeDashoffset={200 * (1 - p)} />
      {p > 0.9 && <path d="M128 22 L152 40 L126 56" fill="none" stroke="#fff" strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" />}
    </svg>
  );
};

// rough text widths (Poppins bold ~0.62em per char) so stickers can be kept inside the frame
const textW = (text: string, size: number) => text.length * size * 0.62;
const fitSize = (text: string, size: number, maxW: number) => Math.max(26, Math.min(size, maxW / Math.max(1, text.length * 0.62)));
const tapeW = (text: string, size: number) => textW(text.toUpperCase(), size * 0.85) + 68;
const labelW = (text: string, size = 36) => textW(text, size) + 60;
const numW = (text: string, size = 84) => textW(text, size) + 76;
// the number card's font size before the safe-area fit (only its height matters for keeping it above the subtitles)
const nSizeOf = (s: { angka?: string }) => (s.angka ? 84 : 0);
// keep a box of width w centred near x inside [lo, hi]
const fitX = (x: number, w: number, lo: number, hi: number) => (w >= hi - lo ? (lo + hi) / 2 : Math.min(Math.max(x, lo + w / 2), hi - w / 2));

const Tape: React.FC<{ text: string; size?: number }> = ({ text, size = 70 }) => (
  <div style={{
    display: "inline-block", background: NAVY, color: "#fff", fontFamily: POP, fontWeight: 800, fontSize: size * 0.85, lineHeight: 1.1,
    padding: "12px 30px 14px", borderRadius: 16, boxShadow: `8px 8px 0 ${YEL}`, whiteSpace: "nowrap", textTransform: "uppercase",
  }}>{text}</div>
);

const Label: React.FC<{ text: string; size?: number }> = ({ text, size = 36 }) => (
  <div style={{
    display: "inline-block", background: "#fff", color: NAVY, fontFamily: POP, fontWeight: 700, fontSize: size, padding: "8px 22px",
    borderRadius: 40, boxShadow: "0 6px 14px rgba(0,0,0,.2)", whiteSpace: "nowrap", border: `4px solid ${NAVY}`,
  }}>{text}</div>
);

const Scribble: React.FC<{ text: string; delay: number; size?: number }> = ({ text, delay, size = 64 }) => {
  const f = useCurrentFrame();
  const p = interpolate(f - delay, [0, 14], [0, 100], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{
      fontFamily: HAND, color: "#fff", fontSize: size, whiteSpace: "nowrap", clipPath: `inset(-20% ${100 - p}% -20% 0)`,
      WebkitTextStroke: `3px ${NAVY}`, paintOrder: "stroke fill", textShadow: `4px 4px 0 ${NAVY}`,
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
      <ellipse cx={(w + 80) / 2} cy={(h + 80) / 2} rx={w / 2 + 22 + Math.sin(f / 7) * 5} ry={h / 2 + 22 + Math.cos(f / 8) * 5} fill="none" stroke={YEL} strokeWidth={9}
        strokeLinecap="round" strokeDasharray={L} strokeDashoffset={L * (1 - p)} transform={`rotate(-8 ${(w + 80) / 2} ${(h + 80) / 2})`} />
    </svg>
  );
};

// a real map (Natural Earth data, see PetaAsli.tsx) on a torn piece of paper, with the place name scribbled under it
const PETA_W = 440, PETA_H = 330;
const PaperMap: React.FC<{ lok: NonNullable<KolaseScene["lokasi"]>; delay: number }> = ({ lok, delay }) => {
  const W = PETA_W, H = PETA_H;
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const drop = spring({ frame: f - delay - 10, fps, config: { damping: 9 } });
  return (
    <div style={{ position: "relative", width: W, filter: "drop-shadow(0 12px 14px rgba(0,0,0,.35))" }}>
      <div style={{ clipPath: "polygon(2% 4%, 30% 0, 62% 3%, 98% 1%, 100% 40%, 97% 96%, 60% 100%, 25% 97%, 0 100%, 3% 55%)" }}>
        <PetaAsli lok={lok} W={W} H={H} f={f} drop={drop} />
      </div>
      <div style={{ position: "absolute", left: 10, bottom: -54, transform: "rotate(-4deg)" }}>
        <Scribble text={lok.nama} delay={delay + 14} size={40} />
      </div>
    </div>
  );
};

const NumberCard: React.FC<{ text: string; size?: number }> = ({ text, size = 84 }) => (
  <div style={{
    display: "inline-block", background: YEL, padding: "14px 34px 16px", fontFamily: POP, fontWeight: 800, fontSize: size, color: NAVY,
    borderRadius: 22, boxShadow: `8px 8px 0 ${NAVY}`, whiteSpace: "nowrap",
  }}>{text}</div>
);

const Group: React.FC<{ s: KolaseScene; k: number; from: number; dur: number; hits: number[]; numAt: number | null; semua?: boolean }> = ({ s: s0, k, from, dur, hits, numAt, semua }) => {
  const c = spot(k);
  // a scene with narration objects: the old cut-out beside the photo is dropped (its object goes in the row instead)
  const rak = !!s0.objekKata?.length;
  const s = rak && s0.foto ? { ...s0, objek: null } : s0;
  // elements arrive one after another while the narration runs, not all at once (layout preview: all at once)
  const at = (q: number) => (semua ? from : from + Math.round(dur * q));
  const both = !!(s.foto && s.objek);
  const rot = (rnd(k + 5) - 0.5) * (s.foto && !both ? 3 : 8); // a full-width photo tilts at most 1.5 degrees
  const card = !s.foto && !!s.kartu;
  // safe area: what the camera shows of this group, also after the mid-scene push-in (zoom ~1.2, pan right on photo+object scenes)
  const LO = c.x - (both ? 310 : 390);
  const HI = c.x + (both ? 430 : 390);
  const SAFE = HI - LO;
  const tapeSize = s.judul ? fitSize(s.judul.toUpperCase(), (s.judul.length > 16 ? 58 : 72) * 0.85, SAFE - 80) / 0.85 : 0;
  const tW = s.judul ? tapeW(s.judul, tapeSize) : 0;
  const lSize = s.label ? fitSize(s.label, 36, SAFE - 80) : 36;
  const lW = s.label ? labelW(s.label, lSize) : 0;
  const nSize = s.angka ? fitSize(s.angka, 84, SAFE - 100) : 84;
  const nW = s.angka ? numW(s.angka, nSize) : 0;
  const scrW = Math.max(380, (s.coretan?.length ?? 0) * 46);
  // ojan 24 Des (Natal di Kampung Tugu): the title tape and the place label were pasted on the photo / cut-out itself
  // (tape across its top edge, label inside its top-right corner) and covered the ukulele. Now they stand in rows
  // above the main picture: tape, then label, and the picture starts under them. Its top may go no higher than the
  // board under the header (screen y ~485, clear of the vector sticker in the top band) and its bottom no lower
  // than before, so a picture that doesn't fit is made smaller (a tall photo also narrower) instead of being covered.
  // scene 1 starts under the hook line; photo + cut-out scenes too, because their push-in moves the picture up
  const TOPLIM = c.y - (k === 0 || both ? BESAR.atasPertama : BESAR.atas);
  const GAP = 12;
  const tapeH = s.judul ? tapeSize * 0.85 * 1.1 + 34 : 0;
  const labH = s.label ? lSize * 1.5 + 24 : 0;
  // with no free slot around the picture the red scribble also needs a row up here (in the label's row when both fit)
  const slotBebas = (both ? 0 : 1) + (s.lokasi ? 0 : 1) - (s.angka ? 1 : 0);
  const scrNaik = !!s.coretan && !card && slotBebas <= 0;
  const SCR_H = 90;
  const scrSebaris = scrNaik && (!s.label || lW + 20 + scrW <= SAFE);
  // tape and label side by side in one row when both fit (29 Des: more height for the picture)
  const labTape = !card && !!s.judul && !!s.label && !scrNaik && tW + 30 + lW + 20 + 30 <= SAFE;
  const rowH = labTape ? 0 : labH || (scrNaik ? SCR_H : 0);
  const scrAtas = scrNaik && !scrSebaris ? SCR_H + GAP : 0;
  const atas = card ? 0 : (tapeH ? tapeH + GAP : 0) + (rowH ? rowH + GAP : 0) + scrAtas;
  const fyNat = both ? c.y - 90 : c.y;
  const fBawahMaks = c.y + (rak ? RAK_FOTO : both ? BESAR.bawahSisi : BESAR.bawah);
  const mTopMin = TOPLIM + atas + (atas ? 4 : 0);
  const fhMaks = fBawahMaks - mTopMin;
  const fw0 = both ? BESAR.lebarSisi : BESAR.lebar;
  const fRasio = s.foto ? (both ? s.foto.h / s.foto.w : Math.max(s.foto.h / s.foto.w, BESAR.rasioMin)) : 1;
  const fw = s.foto && both && (fw0 - 28) * fRasio + 44 > fhMaks
    ? Math.min(fw0, Math.max(520, (fhMaks - 44) / (fRasio * BESAR.potong) + 28)) : fw0;
  const fMaxIn = fhMaks - 44;
  const fh = s.foto ? Math.min((fw - 28) * fRasio, fMaxIn) + 44 : 0;
  const fx = both ? c.x - 70 : c.x;
  // the rows and the picture together sit in the middle of the free band (no big gap above or under them)
  const sisaH = Math.max(0, fBawahMaks - mTopMin - fh);
  const fy = s.foto ? (both ? Math.max(fyNat, mTopMin + fh / 2) : mTopMin + sisaH / 2 + fh / 2) : fyNat;
  // ojan 24 Des (Sinterklas video): beside a photo the cut-out was 460 px wide and up to 820 px tall, centred on the photo's
  // lower-right corner, so a tall hourglass covered most of the photo and reached the subtitles after the push-in. Now it is
  // a small side piece: it fits in 330 x 360 px, only its upper-left corner touches the photo's lower-right corner, and it
  // stays above the subtitles (shrinking, then moving up, under a tall photo).
  const rasio = s.objek ? s.objek.h / s.objek.w : 1;
  const SISI_W = 330, SISI_H = 360;
  const sisiBawah = c.y + (SUB_BAWAH - 110 - 14 - CAM_Y) / 1.21 + 90; // lowest bottom edge that clears the subtitles (both: +90 pan)
  const fotoBawah = fy + fh / 2;
  const sisiH = both ? Math.min(SISI_H, SISI_W * rasio, Math.max(170, (sisiBawah - fotoBawah) / 0.78)) : 0;
  // a cut-out on its own: 700 px wide, shorter when it has to fit under the tape and label
  const ohMaks = c.y + (rak ? RAK_FOTO : BESAR.bawah - 40) - mTopMin;
  const ow = both ? sisiH / rasio : s.foto ? 0 : card ? 420 : Math.min(BESAR.objek, Math.min(900, ohMaks) / rasio);
  const oh = s.objek ? Math.min(ow * rasio, 900) : 0;
  const ox = both ? Math.min(fx + fw / 2 + ow * 0.18, c.x + 430 - ow / 2) : card ? c.x + 200 : c.x;
  const oy = both ? Math.min(fotoBawah + oh * 0.28, sisiBawah - oh / 2) : card ? c.y + 230
    : s.objek ? mTopMin + Math.max(0, ohMaks - oh) / 2 + oh / 2 : c.y;
  const topY = s.foto ? fy - fh / 2 : card ? c.y - (s.objek ? 220 : 0) - 190 : s.objek ? oy - oh / 2 : c.y - 120;
  // rows above the picture (centre y): the label right on top of it, the tape above the label
  const labelRowY = topY - 4 - GAP - rowH / 2;
  const tapeY = card ? topY - 10 : (rowH ? labelRowY - rowH / 2 - GAP : topY - 4 - GAP) - tapeH / 2;
  // free slots around the main item so extras never pile up on each other
  const mainBawah = s.foto ? fotoBawah : s.objek && !card ? oy + oh / 2 : c.y + Math.min(oh / 2, 430);
  const bottom = Math.min(mainBawah, c.y + 430);
  const BL = { x: c.x - 250, y: Math.min(bottom - 60, c.y + 300) };
  const BR = { x: c.x + 230, y: Math.min(bottom - 20, c.y + 360) };
  const TOP = { x: c.x + 170, y: topY - (s.judul ? 120 : 70) };
  const free = [both ? null : BR, s.lokasi ? null : BL].filter(Boolean) as { x: number; y: number }[];
  // ojan 22 Des (papyrus video): the subtitles covered the number card and the map. On screen a point at c.y + D lands at
  // CAM_Y + zoom * (D -/+ 90) during the mid-scene push-in (zoom up to ~1.21), and the subtitle box starts about 110 px
  // above SUB_BAWAH, so the lower extras are lifted until their bottom edge stays above the subtitles.
  const naik = (y: number, half: number) => rak ? Math.min(y, c.y + RAK_FOTO - half)
    : Math.min(y, c.y + (SUB_BAWAH - 110 - 14 - CAM_Y) / 1.21 - half + (both ? 90 : -90));
  const angkaAt0 = s.angka ? (free.shift() ?? { x: c.x + 250, y: c.y - 30 }) : null;
  const angkaAt = angkaAt0 ? { x: angkaAt0.x, y: naik(angkaAt0.y, (nSizeOf(s) * 1.2 + 40) / 2) } : null;
  const scrAt0 = free.shift() ?? TOP;
  // no free slot for the scribble: it goes into the label's row (label on the left, scribble on the right) when both fit,
  // otherwise above the tape, so it never lands on the picture either
  const scrAt = scrNaik
    ? { x: HI - scrW / 2 - 30, y: scrSebaris ? labelRowY : (tapeH ? tapeY - tapeH / 2 : labelRowY - rowH / 2) - GAP - SCR_H / 2 }
    : scrAt0 === TOP ? TOP : { x: scrAt0.x, y: naik(scrAt0.y + 40, 110) - 40 };
  // the map (300 px) and its place name under it; with a number card too the map moves up the left side, so the card
  // (lower right, now lifted) doesn't cover the place name
  const labelY = card ? c.y - (s.objek ? 220 : 0) + 175 : labTape ? tapeY : labelRowY;
  const petaY = naik(BL.y, 200) - (angkaAt ? 260 : 0);
  // the scribble sits in the label's row: then the label moves to the left
  const labelLeft = !!s.coretan && scrNaik && scrSebaris;
  const lX = card ? c.x + 240 - lW / 2
    : labTape ? HI - 10 - lW / 2
    : labelLeft ? LO + 10 + lW / 2
    : s.foto ? fx + fw / 2 - 30 - lW / 2 : s.objek ? ox + ow / 2 - 30 - lW / 2 : c.x + 240 - lW / 2;
  const circleOn = s.lingkari === "objek" && s.objek ? "objek" : s.lingkari ? (s.foto ? "foto" : s.objek ? "objek" : "") : "";
  return (
    <>
      {s.foto && (
        <Paste x={fx} y={fy} w={fw} rot={rot} delay={from} hits={both ? [] : hits}>
          <div style={{ position: "relative" }}>
            <Photo pic={s.foto} w={fw} maxH={fMaxIn} delay={from} tag={s.ilustrasi ? "ILUSTRASI" : undefined} rasio={fRasio}
              hias={pilihHias(k, SEED, circleOn === "foto" ? ["spidol"] : [])} />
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
      {!s.foto && s.kartu && (
        <Paste x={s.objek ? c.x - 40 : c.x} y={s.objek ? c.y - 220 : c.y} w={860} rot={rot} delay={from} hits={hits}>
          <NameCard nama={s.kartu.nama} ket={s.kartu.ket} />
        </Paste>
      )}
      {!s.foto && !s.objek && !s.kartu && s.angka && (
        <Paste x={fitX(c.x, nW + 20, LO, HI)} y={c.y} w={nW + 20} rot={-2} delay={from}>
          <div style={{ textAlign: "center" }}><NumberCard text={s.angka} size={nSize} /></div>
        </Paste>
      )}
      {s.judul && (
        <Paste x={labTape ? LO + 10 + (tW + 30) / 2 : fitX(fx - 20, tW + 30, LO, HI)} y={tapeY} w={tW + 30} rot={-3} delay={from + 5} z={4}>
          <div style={{ textAlign: "center" }}><Tape text={s.judul} size={tapeSize} /></div>
        </Paste>
      )}
      {s.label && (
        <Paste x={fitX(lX, lW + 20, LO, HI)} y={labelY} w={lW + 20} rot={4} delay={at(0.12)} z={4}>
          <div style={{ textAlign: "center" }}><Label text={s.label} size={lSize} /></div>
        </Paste>
      )}
      {s.angka && (s.foto || s.objek) && angkaAt && (
        <Paste x={fitX(angkaAt.x, nW + 20, LO, HI)} y={angkaAt.y} w={nW + 20} rot={-4} delay={semua ? from : numAt ?? at(0.45)} z={5} hits={semua ? [] : [(numAt ?? at(0.45)) + 12]}>
          <div style={{ textAlign: "center" }}><NumberCard text={s.angka} size={nSize} /></div>
        </Paste>
      )}
      {s.lokasi && (
        <Paste x={fitX(BL.x, 480, LO, HI)} y={petaY} w={PETA_W} rot={-5} delay={at(0.32)} z={4} from="left">
          <PaperMap lok={s.lokasi} delay={at(0.32)} />
        </Paste>
      )}
      {s.coretan && (
        <div style={{ position: "absolute", left: fitX(scrAt.x + 30, scrW, LO, HI - 40) - scrW / 2, top: scrAt.y - 40, width: scrW, textAlign: "center", transform: "rotate(-7deg)", zIndex: 6 }}>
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

// graph-paper grid drifting slowly
const PATTERNS = [
  { img: "linear-gradient(rgba(255,255,255,.9) 2px, transparent 2px), linear-gradient(90deg, rgba(255,255,255,.9) 2px, transparent 2px)", size: "72px 72px", op: 0.18 },
  { img: "radial-gradient(rgba(255,255,255,.95) 4px, transparent 5px)", size: "56px 56px", op: 0.22 },
  { img: "repeating-linear-gradient(45deg, rgba(255,255,255,.9) 0 3px, transparent 3px 40px)", size: "auto", op: 0.12 },
  { img: "linear-gradient(rgba(255,255,255,.9) 2px, transparent 2px)", size: "100% 64px", op: 0.2 },
];
const Grid: React.FC = () => {
  const f = useCurrentFrame();
  const pt = PATTERNS[Math.floor(SEED / PALETTES.length) % PATTERNS.length];
  return (
    <AbsoluteFill style={{
      opacity: pt.op, backgroundImage: pt.img,
      backgroundSize: pt.size, backgroundPosition: `${f * 0.4}px ${f * 0.7}px`,
    }} />
  );
};

// big soft colour blobs moving behind everything
const Blobs: React.FC = () => {
  const f = useCurrentFrame();
  const b = (x: number, y: number, r: number, c: string) => (
    <div style={{ position: "absolute", left: x - r, top: y - r, width: 2 * r, height: 2 * r, borderRadius: "50%", background: c, filter: "blur(60px)", opacity: 0.55 }} />
  );
  return (
    <AbsoluteFill>
      {b(200 + Math.sin(f / 60) * 120, 300 + Math.cos(f / 70) * 100, 320, pal().blobs[0])}
      {b(900 + Math.cos(f / 55) * 100, 1500 + Math.sin(f / 65) * 140, 380, pal().blobs[1])}
      {b(800 + Math.sin(f / 80) * 80, 700 + Math.cos(f / 50) * 120, 260, "#ffffff")}
    </AbsoluteFill>
  );
};

// stickers & shapes pasted on the board (move with the camera), each one gently spinning
const Shapes: React.FC<{ n: number }> = ({ n }) => {
  const f = useCurrentFrame();
  return (
    <>
      {Array.from({ length: n * 7 }).map((_, i) => {
        const x = rnd(i + 700) * 1180 - 50;
        const y = rnd(i + 800) * (n * SPOT_DY + 600) - 300;
        const c = pal().shapes[i % pal().shapes.length];
        const sz = 50 + rnd(i + 900) * 110;
        const kind = i % 6;
        const spin = (rnd(i + 3) - 0.5) * 2;
        const style: React.CSSProperties = {
          position: "absolute", left: x, top: y + Math.sin((f + i * 20) / 40) * 12, width: sz, height: sz,
          transform: `rotate(${f * spin + i * 30}deg)`, opacity: 0.9,
        };
        if (kind === 0) return <div key={i} style={{ ...style, borderRadius: "50%", background: c }} />;
        if (kind === 1) return <div key={i} style={{ ...style, borderRadius: "50%", border: `${sz / 7}px solid ${c}`, boxSizing: "border-box" }} />;
        if (kind === 2) return <svg key={i} viewBox="-50 -50 100 100" style={style}><path d="M0-48 L12-12 L48 0 L12 12 L0 48 L-12 12 L-48 0 L-12-12Z" fill={c} /></svg>;
        if (kind === 3) return <svg key={i} viewBox="0 0 120 40" style={{ ...style, height: sz / 3 }}><path d="M5 20 Q20 0 35 20 T65 20 T95 20 T115 20" fill="none" stroke={c} strokeWidth={9} strokeLinecap="round" /></svg>;
        if (kind === 4) return <div key={i} style={{ ...style, width: sz * 1.8, height: sz * 0.9, borderRadius: 18, background: c, opacity: 0.35 }} />;
        return <svg key={i} viewBox="-50 -50 100 100" style={style}><path d="M-10-40h20v30h30v20h-30v30h-20v-30h-30v-20h30z" fill={c} /></svg>;
      })}
    </>
  );
};

const Sparkles: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {Array.from({ length: 14 }).map((_, k) => {
        const period = 50 + Math.floor(rnd(k + 3) * 40);
        const ph = ((f + k * 17) % period) / period;
        const x = rnd(k + 400 + Math.floor((f + k * 17) / period)) * 1040;
        const y = rnd(k + 500 + Math.floor((f + k * 17) / period)) * 1800;
        const sc = Math.sin(ph * Math.PI);
        return (
          <svg key={k} viewBox="-50 -50 100 100" width={44} height={44} style={{ position: "absolute", left: x, top: y, transform: `scale(${sc}) rotate(${ph * 90}deg)` }}>
            <path d="M0-48 L10-10 L48 0 L10 10 L0 48 L-10 10 L-48 0 L-10-10Z" fill={k % 2 ? "#fff" : "#FFC93C"} />
          </svg>
        );
      })}
    </AbsoluteFill>
  );
};

// top header: brand pill + title + progress dots (fills the top of the frame)
const Header: React.FC<{ title: string; i: number; n: number; terang?: boolean; pancing?: string; pancingFrom?: number }> = ({ title, i, n, terang, pancing, pancingFrom = 0 }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: f - 4, fps, config: { damping: 14 } });
  const sp = spring({ frame: f - pancingFrom - 10, fps, config: { damping: 10 } });
  return (
    <div style={{ position: "absolute", top: 120, left: 0, width: 1080, display: "flex", flexDirection: "column", alignItems: "center", gap: 18, transform: `translateY(${(1 - s) * -200}px)` }}>
      <div style={{ display: "flex", gap: 14, alignItems: "center" }}>
        <div style={{ background: "#FFC93C", color: "#1F2A5C", fontFamily: "'Poppins', sans-serif", fontWeight: 800, fontSize: 30, padding: "6px 20px", borderRadius: 30, transform: `rotate(${Math.sin(f / 30) * 3}deg)` }}>TAU DIKIT</div>
        <div style={{ display: "flex", gap: 8 }}>
          {Array.from({ length: n }).map((_, k) => (
            <div key={k} style={{ width: k === i ? 40 : 14, height: 14, borderRadius: 7, background: terang ? (k <= i ? NAVY : "rgba(31,42,92,.3)") : (k <= i ? "#fff" : "rgba(255,255,255,.35)") }} />
          ))}
        </div>
      </div>
      <div style={{
        maxWidth: 940, textAlign: "center", fontFamily: "'Poppins', sans-serif", fontWeight: 800, fontSize: title.length > 26 ? 52 : 62,
        lineHeight: 1.1, color: terang ? NAVY : "#fff", textShadow: garisTepi(terang ? "#fff" : NAVY, 5) + (terang ? ", 6px 7px 0 rgba(255,201,60,.9)" : ", 6px 7px 0 rgba(0,0,0,.45)"),
      }}>{title}</div>
      {pancing && (
        <div style={{
          background: "#FF6B6B", color: "#fff", fontFamily: "'Poppins', sans-serif", fontWeight: 800, fontSize: 40,
          padding: "6px 26px", borderRadius: 14, textTransform: "uppercase", boxShadow: "6px 6px 0 #1F2A5C",
          transform: `rotate(-3deg) scale(${sp})`, opacity: Math.min(1, sp),
        }}>{pancing}</div>
      )}
    </div>
  );
};

// ojan 1 Jan: "Judul diatas objek foto dikasih outline biar terlihat": the video title gets a solid outline (white on light
// desks, navy on dark ones) drawn as a ring of text shadows, so it stays readable over the desk decorations.
const garisTepi = (c: string, r: number) =>
  Array.from({ length: 16 }, (_, k) => `${(Math.cos((k / 16) * 2 * Math.PI) * r).toFixed(1)}px ${(Math.sin((k / 16) * 2 * Math.PI) * r).toFixed(1)}px 0 ${c}`).join(", ");

/* ---------------- subtitles */
const norm = (w: string) => w.toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
const SUB_BAWAH = 1500;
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
    // Safe zone for TikTok, Reels, Shorts and Facebook: the caption and account name cover about the bottom 500 px and the
    // like/comment buttons the right 120 px, so the box ends at y SUB_BAWAH and stays inside x 130..950 (a second line grows upward).
    <AbsoluteFill style={{ top: SUB_BAWAH - 200, height: 200, alignItems: "center", justifyContent: "flex-end" }}>
      <div style={{
        background: NAVY, borderRadius: 14, padding: "12px 26px 16px", maxWidth: 780, textAlign: "center", fontFamily: SANS, fontWeight: 800,
        fontSize: 46, lineHeight: 1.2, color: "#F7F2E8", boxShadow: "0 8px 18px rgba(0,0,0,.35)",
        transform: `scale(${0.85 + 0.15 * pop}) rotate(${(1 - pop) * -2}deg)`,
      }}>
        {grp.map((w, i) => (
          <span key={i} style={{ color: keys.has(norm(w.text)) || /\d/.test(w.text) ? YEL : undefined }}>
            {w.text}{i < grp.length - 1 ? " " : ""}
          </span>
        ))}
      </div>
    </AbsoluteFill>
  );
};

const Cta: React.FC<{ handle: string; from: number; rig?: boolean; amp?: number[] }> = ({ handle, from, rig, amp = [] }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: f - from, fps, config: { damping: 12 } });
  const dk = spring({ frame: f - from - 6, fps, config: { damping: 11 } });
  if (f < from) return null;
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", top: -160, background: `rgba(0,0,0,${0.35 * s})` }}>
      <div style={{ transform: `rotate(-3deg) scale(${1.3 - 0.3 * s})`, opacity: Math.min(1, s * 3), textAlign: "center" }}>
        <div style={{ background: "#fff", padding: "34px 60px 40px", borderRadius: 30, boxShadow: `14px 14px 0 ${YEL}, 0 20px 40px rgba(0,0,0,.35)` }}>
          <div style={{ fontFamily: HAND, color: "#FF6B6B", fontSize: 56 }}>jangan lupa</div>
          <div style={{ fontFamily: POP, fontWeight: 800, fontSize: 120, color: NAVY, lineHeight: 1 }}>FOLLOW</div>
          <div style={{ fontFamily: POP, fontWeight: 700, fontSize: 44, color: "#fff", background: "#FF6B6B", borderRadius: 40, padding: "6px 26px", marginTop: 16 }}>{handle}</div>
        </div>
      </div>
      <div style={{ position: "absolute", right: 30, bottom: 330, transform: `translateX(${(1 - dk) * 500}px) rotate(${(1 - dk) * 30}deg)` }}>
        {rig ? (
          <DikiHidup events={[{ at: from + 6, aksi: "menyapa" }, { at: from + 45, aksi: "jempol" }]} amp={amp} height={600} />
        ) : (
          <Diki pose={f - from < 45 ? "menyapa" : "jempol"} talk={0} height={560} since={f - from < 45 ? from + 6 : from + 45} />
        )}
      </div>
    </AbsoluteFill>
  );
};


/* ---------------- animated host: Diki (Gemini frames) in the bottom-left corner reacting to the story */
const ROTASI: Aksi[] = ["menjelaskan", "mencari", "berpikir", "ide", "jempol", "menjelaskan"];
export const hostEvents = (scenes: KolaseScene[], fps: number, numAt: (sc: KolaseScene) => number | null): DikiEvent[] => {
  const ev: DikiEvent[] = [];
  const last = scenes.length - 1;
  scenes.forEach((sc, k) => {
    const at = Math.round(sc.start * fps) + (k === 0 ? 18 : 8);
    const want = String(sc.pose || "").toLowerCase();
    let aksi: Aksi = k === 0 ? "menyapa" : (AKSI as string[]).includes(want) && want !== "diam" ? (want as Aksi) : want === "lari" ? "menjelaskan" : ROTASI[(k - 1) % ROTASI.length];
    if (k === last && aksi === "terkejut") aksi = "menjelaskan";
    if (aksi === "berpikir") {
      // hand on the chin hides the mouth: think for a moment, then keep talking
      ev.push({ at, aksi: "berpikir" }, { at: at + 50, aksi: "diam" });
    } else if (aksi === "terkejut") {
      // a whole scene of surprise is too much: react, then go back to explaining
      ev.push({ at, aksi: "terkejut" }, { at: at + 40, aksi: "menjelaskan" });
    } else if (aksi === "menyapa") {
      ev.push({ at, aksi: "menyapa" }, { at: at + 60, aksi: "menjelaskan" });
    } else ev.push({ at, aksi });
    // big number / date spoken: Diki is surprised for a moment
    const n = numAt(sc);
    if (n !== null && aksi !== "terkejut" && n > at + 12 && n < Math.round(sc.end * fps) - 30) {
      ev.push({ at: n, aksi: "terkejut" }, { at: n + 36, aksi: k === 0 || aksi === "menyapa" ? "menjelaskan" : aksi === "berpikir" ? "diam" : aksi });
    }
  });
  return ev.sort((a, b) => a.at - b.at);
};

const Host: React.FC<{ events: DikiEvent[]; amp: number[]; hideFrom: number }> = ({ events, amp, hideFrom }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const inS = spring({ frame: f - 14, fps, config: { damping: 13, stiffness: 120 } });
  const out = spring({ frame: f - hideFrom, fps, config: { damping: 14 } });
  const y = (1 - inS) * 520 + out * 560;
  if (f < 14 || out > 0.99) return null;
  return (
    <div style={{ position: "absolute", left: -14, bottom: 6, transform: `translateY(${y}px)` }}>
      <DikiHidup events={events} amp={amp} height={400} />
    </div>
  );
};

// cover / thumbnail: big title, first photo, Diki. Also flashed in the first frames so IG/FB pick it as cover.
export const Cover: React.FC<{ p: KolaseProps }> = ({ p }) => {
  const sc = p.scenes.find((x) => x.foto) ?? p.scenes[0];
  const pic = sc?.foto ?? sc?.objek ?? null;
  const words = p.title.split(/\s+/);
  const key = norm((p.scenes[0]?.aksen?.[0] ?? "").split(/\s+/)[0] ?? "");
  const hi = Math.max(0, words.findIndex((w) => norm(w) === key));
  return (
    <AbsoluteFill style={{ background: `linear-gradient(165deg, ${pal().grads[0][0]}, ${pal().grads[0][1]})`, overflow: "hidden" }}>
      <Fonts />
      {isTema(p.latar) ? <Latar tema={p.latar} i={0} from={-100} lok={p.scenes.find((x) => x.lokasi)?.lokasi} /> : <>
        <Grid />
        <Blobs />
        <AbsoluteFill><div style={{ position: "absolute", inset: 0 }}><Shapes n={2} /></div></AbsoluteFill>
      </>}
      {pic && (
        <div style={{ position: "absolute", left: 120, top: 760, width: 840, transform: "rotate(-4deg)" }}>
          <div style={{ background: "#fff", padding: 16, borderRadius: 16, boxShadow: `26px 26px 0 ${YEL}, 0 30px 50px rgba(0,0,0,.35)` }}>
            <Img src={staticFile(pic.src)} style={{ width: 808, height: 620, objectFit: sc?.foto ? "cover" : "contain", display: "block", borderRadius: 10, background: "#fff" }} />
          </div>
        </div>
      )}
      <div style={{ position: "absolute", top: 150, left: 0, width: 1080, display: "flex", flexDirection: "column", alignItems: "center", gap: 26 }}>
        <div style={{ background: YEL, color: NAVY, fontFamily: POP, fontWeight: 800, fontSize: 40, padding: "8px 28px", borderRadius: 40, transform: "rotate(-3deg)" }}>TAU DIKIT</div>
        <div style={{ width: 980, textAlign: "center", fontFamily: POP, fontWeight: 800, fontSize: p.title.length > 30 ? 86 : 104, lineHeight: 1.05, color: temaTerang(p.latar) ? NAVY : "#fff", textShadow: `6px 6px 0 ${temaTerang(p.latar) ? YEL : NAVY}`, textTransform: "uppercase" }}>
          {words.map((w, k) => (
            <span key={k} style={k === hi ? { color: YEL } : undefined}>{w}{k < words.length - 1 ? " " : ""}</span>
          ))}
        </div>
      </div>
      <div style={{ position: "absolute", right: 10, bottom: 120 }}>
        <Diki pose="terkejut" talk={0} height={620} since={-30} />
      </div>
      <div style={{ position: "absolute", left: 60, bottom: 200, background: NAVY, color: "#fff", fontFamily: POP, fontWeight: 800, fontSize: 46, padding: "12px 30px", borderRadius: 18, transform: "rotate(-4deg)", boxShadow: `8px 8px 0 ${YEL}` }}>
        {(p.pancing || "Tahukah kamu?").toUpperCase()}
      </div>
    </AbsoluteFill>
  );
};

// 4:5 photo post for the Facebook Page: one striking fact, a different photo than the video cover, Diki explaining
export const FaktaCard: React.FC<KolaseProps> = (p) => {
  SEED = Math.max(0, Math.floor(p.varian ?? 0));
  const withPic = p.scenes.filter((x) => x.foto || x.objek);
  const sc = withPic[1] ?? withPic[0];
  const pic = sc?.foto ?? sc?.objek ?? null;
  const txt = p.fakta || p.title;
  const g = pal().grads[1];
  return (
    <AbsoluteFill style={{ background: `linear-gradient(160deg, ${g[0]}, ${g[1]})`, overflow: "hidden" }}>
      <Fonts />
      <Grid />
      <Blobs />
      <AbsoluteFill><div style={{ position: "absolute", inset: 0 }}><Shapes n={1} /></div></AbsoluteFill>
      <div style={{ position: "absolute", top: 70, left: 0, width: 1080, display: "flex", justifyContent: "center" }}>
        <div style={{ background: NAVY, color: "#fff", fontFamily: POP, fontWeight: 800, fontSize: 44, padding: "10px 34px", borderRadius: 40, transform: "rotate(-2deg)", boxShadow: `6px 6px 0 ${YEL}` }}>
          FAKTA TAU DIKIT
        </div>
      </div>
      <div style={{ position: "absolute", top: 190, left: 70, width: 940, background: "#FFF8E7", borderRadius: 24, padding: "46px 50px",
        boxShadow: `18px 18px 0 ${YEL}, 0 24px 40px rgba(0,0,0,.3)`, transform: "rotate(-1deg)" }}>
        <div style={{ fontFamily: SERIF, fontSize: txt.length > 110 ? 56 : txt.length > 70 ? 66 : 78, lineHeight: 1.12, color: NAVY }}>{txt}</div>
        <div style={{ marginTop: 22, fontFamily: TYPE, fontSize: 30, color: "#FF6B6B" }}>{p.title}</div>
      </div>
      {pic && (
        <div style={{ position: "absolute", left: 70, bottom: 90, width: 560, transform: "rotate(-5deg)" }}>
          <div style={{ background: "#fff", padding: 12, borderRadius: 14, boxShadow: "0 20px 36px rgba(0,0,0,.35)" }}>
            <Img src={staticFile(pic.src)} style={{ width: 536, height: 400, objectFit: sc?.foto ? "cover" : "contain", display: "block", borderRadius: 8, background: "#fff" }} />
          </div>
          <PhotoTape left />
        </div>
      )}
      <div style={{ position: "absolute", right: 0, bottom: 40 }}>
        <Diki pose="menjelaskan" talk={0} height={520} since={-30} />
      </div>
      <div style={{ position: "absolute", right: 40, bottom: 26, fontFamily: POP, fontWeight: 700, fontSize: 30, color: "rgba(255,255,255,.9)" }}>{p.handle}</div>
    </AbsoluteFill>
  );
};

export const KolaseThumb: React.FC<KolaseProps> = (p) => {
  SEED = Math.max(0, Math.floor(p.varian ?? 0));
  return <Cover p={p} />;
};

/* ---------------- narration objects: one row between photo and subtitles, each pops in at its word */
const RakTepi: React.FC = () => (
  <svg width={0} height={0} style={{ position: "absolute" }}>
    <filter id="rak-tepi" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur in="SourceAlpha" stdDeviation={5} result="kabur" />
      <feComponentTransfer in="kabur" result="tebal"><feFuncA type="linear" slope={25} intercept={-0.5} /></feComponentTransfer>
      <feFlood floodColor="#ffffff" />
      <feComposite in2="tebal" operator="in" result="tepi" />
      <feMerge><feMergeNode in="tepi" /><feMergeNode in="SourceGraphic" /></feMerge>
    </filter>
  </svg>
);

const Rak: React.FC<{ items: ObjekKata[]; ats: number[] }> = ({ items, ats }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const list = items.slice(0, 3);
  const n = list.length;
  // centres inside x 70..950 (the apps' like/comment buttons cover the right 120 px)
  const xs = n === 1 ? [510] : n === 2 ? [300, 720] : [190, 520, 850];
  const H = RAK.bawah - RAK.atas;
  const W = n === 3 ? 330 : n === 2 ? 420 : 560;
  return (
    <>
      <RakTepi />
      {list.map((o, j) => {
        const at = ats[j] ?? 0;
        if (f < at) return null;
        const sp = spring({ frame: f - at, fps, config: { damping: 10, stiffness: 160 } });
        const bob = Math.sin((f + j * 23) / 20) * 6;
        const rot = (j % 2 ? 5 : -5) + Math.sin((f + j * 11) / 26) * 3 + (1 - sp) * (j % 2 ? 30 : -30);
        const g = o.gambar;
        const r = g ? g.w / g.h : 1;
        const bw = g ? Math.min(W, H * r) : H - 20;
        const bh = g ? bw / r : H - 20;
        return (
          <div key={j} style={{
            position: "absolute", left: xs[j] - W / 2, top: RAK.atas + bob, width: W, height: H, zIndex: 8,
            display: "flex", alignItems: "center", justifyContent: "center",
            transform: `translateY(${(1 - sp) * 60}px) rotate(${rot}deg) scale(${sp})`,
            filter: "drop-shadow(0 12px 14px rgba(0,0,0,.4))",
          }}>
            {g ? (
              <Img src={staticFile(g.src)} style={{ width: bw, height: bh, display: "block" }} />
            ) : o.emoji ? (
              <div style={{ filter: "url(#rak-tepi)", padding: 8 }}><Emoji asset={o.emoji} size={bh - 16} /></div>
            ) : null}
          </div>
        );
      })}
    </>
  );
};

// Layout preview for the Telegram "Cek gambar" step (ojan 24 Des): pipeline/tata_letak.py renders one still of this
// composition per scene with tataLetak set, a moment after the camera arrived (tataLetakFrame): plain background,
// every sticker, label, map and number already in place, no push-in. It is the real layout code, so the preview shows
// where things land in the video.
export const Kolase: React.FC<KolaseProps> = (p) => {
  SEED = Math.max(0, Math.floor(p.varian ?? 0));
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
  const fotoSaja = !!s.foto && !s.objek; // full-width photo: no push-in (it would run off the screen sides)
  const punch = p.tataLetak || s.objekKata?.length || fotoSaja ? 0 : ease(interpolate(f, [sFrom + (sEndF - sFrom) * 0.45, sFrom + (sEndF - sFrom) * 0.45 + 24], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
  const both = !!(s.foto && s.objek);
  const px = (both ? 120 : 40 * (i % 2 ? 1 : -1)) * punch;
  const py = (both ? 90 : -90) * punch;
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
  // frame each narration object appears: when its word is spoken (first unused word of the scene that contains it;
  // "ikan" also finds "ikannya", "perikanan"), otherwise spread over the scene. Layout preview: all at once.
  const rakAt = (sc: KolaseScene) => {
    const a0 = Math.round(sc.start * fps), d = Math.round((sc.end - sc.start) * fps);
    if (p.tataLetak) return (sc.objekKata ?? []).map(() => a0);
    const ws = p.words.filter((w) => w.start >= sc.start - 0.05 && w.start < sc.end);
    const pakai = new Set<number>();
    return (sc.objekKata ?? []).map((o, j) => {
      const keys = o.kata.split(/\s+/).map(norm).filter((x) => x.length >= 3);
      const wi = ws.findIndex((w, x) => !pakai.has(x) && keys.some((key) => norm(w.text).includes(key)));
      if (wi >= 0) pakai.add(wi);
      const at = wi >= 0 ? Math.round(ws[wi].start * fps) : a0 + Math.round(d * (0.2 + 0.25 * j));
      return Math.max(at, a0 + 10);
    });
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
  const g0 = interpolateColors(move, [0, 1], [pal().grads[(prevB - 1) % 3][0], pal().grads[(curB - 1) % 3][0]]);
  const g1 = interpolateColors(move, [0, 1], [pal().grads[(prevB - 1) % 3][1], pal().grads[(curB - 1) % 3][1]]);
  const bg = `linear-gradient(${160 + Math.sin(f / 80) * 12}deg, ${g0}, ${g1})`;
  const dark = false;
  const ctaWord = p.words.findIndex((w) => /^follow/i.test(w.text) && w.start >= p.scenes[last].start);
  // tanpaCta: the talking closing bumper (pipeline/bumper.py) is appended after the render and asks for the follow itself
  const ctaFrom = p.tanpaCta ? Math.round(p.duration * fps) + 30 : Math.round((ctaWord >= 0 ? p.words[ctaWord].start : p.duration - 3) * fps);
  const events = useMemo(() => (p.dikiHidup ? hostEvents(p.scenes, fps, numFor) : []), [p.dikiHidup, p.scenes, fps]);
  const amp = p.amp ?? [];
  const tema = isTema(p.latar) && !p.tataLetak ? p.latar : null;
  const polos = !!p.tataLetak;
  const lokAt = (k: number) => {
    for (let j = k; j >= 0; j--) if (p.scenes[j].lokasi) return p.scenes[j].lokasi;
    return null;
  };
  return (
    <AbsoluteFill style={{ background: polos ? "#E6E2DA" : tema ? "#000" : bg, overflow: "hidden" }}>
      <Fonts />
      {polos ? null : tema ? <Latar tema={tema} i={i} from={sFrom} lok={lokAt(i)} prevLok={lokAt(i - 1)} /> : <><Grid /><Blobs /></>}
      <AbsoluteFill style={{ WebkitMaskImage: "linear-gradient(to bottom, transparent 0px, transparent 280px, black 345px)", maskImage: "linear-gradient(to bottom, transparent 0px, transparent 280px, black 345px)" }}>
      <div style={{
        position: "absolute", left: 0, top: 0, width: 1080, height: n * SPOT_DY + 1400,
        transform: `translate(540px, ${CAM_Y}px) rotate(${tilt}deg) scale(${zoom * zoomBump}) translate(${-camX + sway}px, ${-camY}px)`, transformOrigin: "0 0",
        filter: speed > 0.05 ? `blur(${speed * 5}px)` : undefined,
      }}>
        {!tema && !polos && <Shapes n={n} />}
        {p.scenes.map((sc, k) => (Math.abs(k - i) <= (polos ? 0 : 1) ? (
          <Group key={k} s={sc} k={k} from={Math.round(sc.start * fps) + (k === 0 ? 0 : 6)}
            dur={Math.round((sc.end - sc.start) * fps)} hits={polos ? [] : hitsFor(sc)} numAt={numFor(sc)} semua={polos} />
        ) : null))}
      </div>
      </AbsoluteFill>
      {!polos && (!tema || tema === "malam" || tema === "bola") && <Sparkles />}
      <Header title={p.title} i={i} n={n} terang={polos || temaTerang(tema ?? "")} pancing={i === 0 ? p.pancing : undefined} pancingFrom={15} />
      {p.dikiHidup && <Host events={events} amp={amp} hideFrom={ctaFrom - 4} />}
      <Subs words={p.words} aksen={[...(s.aksen ?? []), ...(s.objekKata ?? []).map((o) => o.kata)]} />
      {s.objekKata?.length ? <Rak items={s.objekKata} ats={rakAt(s)} key={`rak-${i}`} /> : null}
      {f < ctaFrom - 6 && !s.objekKata?.length && (s.stiker ?? []).slice(0, 2).map((nm, j) => {
        // vector stickers live in the free screen areas (never over photos, cut-outs, title, subtitles or Diki):
        // one in the top band just under the title (left/right alternating per scene), one bottom-right under the subtitles
        // (29 Des: the top one now sits beside the TAU DIKIT pill, small, since the bigger pictures start at y ~360)
        const pos = j === 0 ? { x: i % 2 ? 960 : 120, y: 140 } : { x: 800, y: 1765 };
        const dur = Math.round((s.end - s.start) * fps);
        return <StikerVektor key={`${i}-${nm}`} nama={nm} x={pos.x} y={pos.y} size={j === 0 ? 100 : 150} delay={polos ? sFrom : sFrom + Math.round(dur * (j === 0 ? 0.2 : 0.45))} rot={j === 0 ? (i % 2 ? 8 : -8) : 6} />;
      })}
      <Cta handle={p.handle} from={ctaFrom} rig={!!p.dikiHidup} amp={amp} />
      <div style={{ position: "absolute", right: 34, bottom: 60, fontFamily: POP, fontWeight: 700, fontSize: 28, color: polos || temaTerang(tema ?? "") ? "rgba(31,42,92,.75)" : "rgba(255,255,255,.8)" }}>
        {p.handle}
      </div>
      {f < 15 && !polos && <Cover p={p} />}
      {!polos && <Audio src={staticFile(p.audio)} />}
      {!polos && p.music && <Audio src={staticFile(p.music)} volume={p.musicVolume} loop />}
    </AbsoluteFill>
  );
};
