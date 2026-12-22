import React from "react";
import { Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

// "Diki hidup": ojan's Gemini drawings of Diki (motion/public/diki-hidup/<gambar>-<mulut|kedip>.webp). All are edits of
// one base picture so they line up pixel-exact; tools/diki_hidup.py pastes the mouth shapes (tutup / setengah / buka /
// o) and closed eyes (kedip) onto every pose. Swapping frames gives pose changes, lip-sync, blinking and a real wave.

export type Aksi = "diam" | "menyapa" | "menjelaskan" | "ide" | "berpikir" | "terkejut" | "jempol" | "mencari";
export const AKSI: Aksi[] = ["diam", "menyapa", "menjelaskan", "ide", "berpikir", "terkejut", "jempol", "mencari"];
export type DikiEvent = { at: number; aksi: Aksi };

// drawings (not all have every mouth / blink frame)
type Gambar = Aksi | "sapa_tinggi" | "angkat_kiri" | "angkat_kanan" | "kaget";
const NO_MOUTH: Gambar[] = ["berpikir", "kaget"]; // hand on the chin / screaming face
const NO_BLINK: Gambar[] = ["berpikir", "terkejut", "kaget"];
// in-between drawing (arm half raised) shown while Diki moves into a gesture
const LEWAT: Partial<Record<Aksi, Gambar>> = {
  menyapa: "angkat_kiri", jempol: "angkat_kiri", ide: "angkat_kiri", mencari: "angkat_kiri",
  menjelaskan: "angkat_kanan", berpikir: "angkat_kanan",
};
const WAVE: Gambar[] = ["menyapa", "sapa_tinggi", "menyapa", "angkat_kiri"];
const FADE = 4;

const rnd = (n: number) => {
  const x = Math.sin(n * 91.345 + 12.9898) * 43758.5453;
  return x - Math.floor(x);
};

type Props = { events: DikiEvent[]; amp: number[]; height: number; shadow?: boolean };

/** mouth for frame f, decided per 2-frame block (animation "on twos"): lively but no single-frame flicker */
const mouthAt = (amp: number[], f: number) => {
  const b = Math.floor(f / 2);
  const v = Math.max(amp[b * 2] ?? 0, amp[b * 2 + 1] ?? 0);
  const r = rnd(b);
  if (v > 0.6) return r > 0.75 ? "o" : "buka";
  if (v > 0.3) return r > 0.5 ? "buka" : "setengah";
  if (v > 0.12) return r > 0.4 ? "setengah" : "tutup";
  return "tutup";
};

/** drawing for an action `since` frames after it started */
const gambarFor = (aksi: Aksi, since: number, fromOther: boolean): Gambar => {
  if (fromOther && since < 3 && LEWAT[aksi]) return LEWAT[aksi]!;
  if (aksi === "menyapa") return WAVE[Math.floor(since / 4) % WAVE.length];
  if (aksi === "terkejut" && since < 10) return "kaget";
  return aksi;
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
  const mouth = mouthAt(amp, f);
  const period = 96;
  const ph = (f + 41) % period;
  const blinkAt = period - 7 - Math.floor(rnd(Math.floor((f + 41) / period)) * 30);
  const blinking = ph >= blinkAt && ph < blinkAt + 4 && mouth === "tutup";
  const file = (g: Gambar) => {
    let k = "tutup";
    if (!NO_MOUTH.includes(g) && mouth !== "tutup") k = g === "terkejut" && mouth === "buka" ? "o" : mouth;
    else if (blinking && !NO_BLINK.includes(g)) k = "kedip";
    return `diki-hidup/${g}-${k}.webp`;
  };
  const changed = !!prev && prev.aksi !== cur.aksi;
  const src = file(gambarFor(cur.aksi, since, changed));
  const old = prev && changed && since < FADE ? file(gambarFor(prev.aksi, cur.at - prev.at, false)) : null;
  const fadeIn = old ? interpolate(since, [0, FADE], [0.35, 1], { extrapolateRight: "clamp" }) : 1;
  // pose change: small anticipation squash, then a soft overshoot
  const pop = spring({ frame: since, fps, config: { damping: 14, stiffness: 160, mass: 0.8 } });
  const squash = since < 3 && changed ? 1 - 0.03 * Math.sin((since / 3) * Math.PI) : 1;
  const sy = (0.96 + 0.04 * pop) * squash * (1 + Math.sin(f / 18) * 0.01 + t * 0.015);
  const sx = (1.03 - 0.03 * pop) * (2 - squash) * (1 - t * 0.01);
  const jump = cur.aksi === "terkejut" ? -Math.max(0, Math.sin(Math.min(1, since / 14) * Math.PI)) * 34 : 0;
  const rot = Math.sin(f / 40) * 1.6 + (cur.aksi === "menjelaskan" || cur.aksi === "ide" ? 1.5 : 0);
  const hop = Math.sin(f / 16) * 3 - t * 5 + jump;
  const imgs = old && old !== src ? [old, src] : [src];
  return (
    <div style={{ height, width: (height * 642) / 720, position: "relative", transform: `translateY(${hop}px) rotate(${rot}deg) scale(${sx}, ${sy})`, transformOrigin: "50% 100%",
      filter: shadow ? "drop-shadow(0 14px 14px rgba(0,0,0,.28))" : undefined }}>
      {imgs.map((s) => (
        <Img key={s} src={staticFile(s)} style={{ position: "absolute", left: 0, bottom: 0, height, opacity: s === src ? fadeIn : 1 }} />
      ))}
    </div>
  );
};
