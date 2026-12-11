import React from "react";
import { Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

// "Diki hidup": ojan's Gemini drawings of Diki (motion/public/diki-hidup/<aksi>-<tutup|buka|kedip>.webp), all edits of
// one base picture so they line up pixel-exact. Swapping frames gives pose changes, a talking mouth (buka = open,
// driven by the voice loudness) and blinking (kedip). tools/diki_hidup.py rebuilds the files from the originals.

export type Aksi = "diam" | "menyapa" | "menjelaskan" | "ide" | "berpikir" | "terkejut" | "jempol" | "mencari";
export const AKSI: Aksi[] = ["diam", "menyapa", "menjelaskan", "ide", "berpikir", "terkejut", "jempol", "mencari"];
export type DikiEvent = { at: number; aksi: Aksi };
// poses whose face was redrawn by Gemini: no blink frame (kedip = tutup)
const NO_BLINK: Aksi[] = ["berpikir", "terkejut", "mencari"];
const ALL_BASE = AKSI.flatMap((a) => ["tutup", "buka", "kedip"].map((k) => `diki-hidup/${a}-${k}.webp`));

const rnd = (n: number) => {
  const x = Math.sin(n * 91.345 + 12.9898) * 43758.5453;
  return x - Math.floor(x);
};

// poses that have a half-open mouth drawing (<aksi>-setengah.webp); empty until ojan sends those frames
const SETENGAH: Aksi[] = [];
const ALL = [...ALL_BASE, ...SETENGAH.map((a) => `diki-hidup/${a}-setengah.webp`)];
const FADE = 6; // frames of crossfade between two poses

type Props = { events: DikiEvent[]; amp: number[]; height: number; shadow?: boolean };

const mouthAt = (amp: number[], f: number) => {
  // decided per 2-frame block (animation "on twos"): lively like the first sample, without single-frame flicker
  const b = Math.floor(f / 2);
  const v = Math.max(amp[b * 2] ?? 0, amp[b * 2 + 1] ?? 0);
  if (v > 0.6) return 2;
  if (v > 0.15) return rnd(b) > 0.5 ? 2 : 1; // mid loudness: open/close like syllables (~4-5 per second)
  return 0; // 0 closed, 1 half, 2 open
};

export const DikiHidup: React.FC<Props> = ({ events, amp, height, shadow = true }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  let cur: DikiEvent = { at: -999, aksi: "diam" };
  let prev: DikiEvent | null = null;
  for (const e of events) if (f >= e.at) { prev = cur; cur = e; }
  const since = f - cur.at;
  // smoothed loudness for body motion (raw per-frame values make the body shake)
  let sum = 0;
  for (let k = -4; k <= 4; k++) sum += amp[f + k] ?? 0;
  const t = Math.min(1, sum / 9);
  const m = mouthAt(amp, f);
  const mouthFor = (a: Aksi) => (m === 2 ? "buka" : m === 1 ? (SETENGAH.includes(a) ? "setengah" : "tutup") : null);
  // blink about every 3 s, only while the mouth is closed
  const period = 96;
  const ph = (f + 41) % period;
  const blinkAt = period - 7 - Math.floor(rnd(Math.floor((f + 41) / period)) * 30);
  const blinking = ph >= blinkAt && ph < blinkAt + 4;
  const frameFor = (a: Aksi) => {
    const mo = mouthFor(a);
    if (mo) return `diki-hidup/${a}-${mo}.webp`;
    return `diki-hidup/${a}-${blinking && !NO_BLINK.includes(a) ? "kedip" : "tutup"}.webp`;
  };
  const src = frameFor(cur.aksi);
  const old = prev && since < FADE ? frameFor(prev.aksi) : null;
  const fadeIn = old ? interpolate(since, [0, FADE], [0, 1], { extrapolateRight: "clamp" }) : 1;
  // pose change: small anticipation squash, then a soft overshoot
  const pop = spring({ frame: since, fps, config: { damping: 14, stiffness: 160, mass: 0.8 } });
  const squash = since < 3 && prev ? 1 - 0.03 * Math.sin((since / 3) * Math.PI) : 1;
  const sy = (0.95 + 0.05 * pop) * squash * (1 + Math.sin(f / 18) * 0.01 + t * 0.015);
  const sx = (1.04 - 0.04 * pop) * (2 - squash) * (1 - t * 0.01);
  const jump = cur.aksi === "terkejut" ? -Math.max(0, Math.sin(Math.min(1, since / 14) * Math.PI)) * 34 : 0;
  const wave = cur.aksi === "menyapa" ? Math.sin(f / 5) * 2.2 : 0;
  const rot = Math.sin(f / 40) * 1.6 + wave + (cur.aksi === "menjelaskan" || cur.aksi === "ide" ? 1.5 : 0);
  const hop = Math.sin(f / 16) * 3 - t * 5 + jump;
  return (
    <div style={{ height, width: (height * 642) / 720, position: "relative", transform: `translateY(${hop}px) rotate(${rot}deg) scale(${sx}, ${sy})`, transformOrigin: "50% 100%",
      filter: shadow ? "drop-shadow(0 14px 14px rgba(0,0,0,.28))" : undefined }}>
      {/* every frame stays mounted (hidden) so swaps never flash while an image loads */}
      {ALL.map((s) => (
        <Img key={s} src={staticFile(s)} style={{
          position: "absolute", left: 0, bottom: 0, height,
          opacity: s === src ? fadeIn : s === old ? 1 - fadeIn * fadeIn : 0,
        }} />
      ))}
    </div>
  );
};
