import React from "react";
import { Img, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

// "Diki hidup": ojan's Gemini drawings of Diki (motion/public/diki-hidup/<aksi>-<tutup|buka|kedip>.webp), all edits of
// one base picture so they line up pixel-exact. Swapping frames gives pose changes, a talking mouth (buka = open,
// driven by the voice loudness) and blinking (kedip). tools/diki_hidup.py rebuilds the files from the originals.

export type Aksi = "diam" | "menyapa" | "menjelaskan" | "ide" | "berpikir" | "terkejut" | "jempol" | "mencari";
export const AKSI: Aksi[] = ["diam", "menyapa", "menjelaskan", "ide", "berpikir", "terkejut", "jempol", "mencari"];
export type DikiEvent = { at: number; aksi: Aksi };
// poses whose face was redrawn by Gemini: no blink frame (kedip = tutup)
const NO_BLINK: Aksi[] = ["berpikir", "terkejut", "mencari"];
const ALL = AKSI.flatMap((a) => ["tutup", "buka", "kedip"].map((k) => `diki-hidup/${a}-${k}.webp`));

const rnd = (n: number) => {
  const x = Math.sin(n * 91.345 + 12.9898) * 43758.5453;
  return x - Math.floor(x);
};

type Props = { events: DikiEvent[]; talk: number; height: number; shadow?: boolean };

export const DikiHidup: React.FC<Props> = ({ events, talk, height, shadow = true }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  let cur: DikiEvent = { at: -999, aksi: "diam" };
  for (const e of events) if (f >= e.at) cur = e;
  const since = f - cur.at;
  const pop = spring({ frame: since, fps, config: { damping: 9, stiffness: 190 } });
  const t = Math.max(0, Math.min(1, talk));
  // mouth: open on loud frames; a tiny per-4-frame jitter so long vowels still flap a bit
  const open = t > 0.42 || (t > 0.18 && rnd(Math.floor(f / 3)) > 0.45);
  // blink about every 3 s
  const period = 96;
  const ph = (f + 41) % period;
  const blinkAt = period - 7 - Math.floor(rnd(Math.floor((f + 41) / period)) * 30);
  const blink = !NO_BLINK.includes(cur.aksi) && ph >= blinkAt && ph < blinkAt + 5 && !open;
  const k = open ? "buka" : blink ? "kedip" : "tutup";
  const src = `diki-hidup/${cur.aksi}-${k}.webp`;
  // squash & stretch: pop on every pose change, bob while talking, gentle idle sway
  const jump = cur.aksi === "terkejut" ? -Math.max(0, Math.sin(Math.min(1, since / 12) * Math.PI)) * 40 : 0;
  const sy = (0.88 + 0.12 * pop) * (1 + t * 0.025 + Math.sin(f / 9) * 0.008);
  const sx = (1.08 - 0.08 * pop) * (1 - t * 0.015);
  const rot = Math.sin(f / 26) * 2 + (cur.aksi === "menjelaskan" || cur.aksi === "ide" ? 2 : 0);
  const hop = -t * 8 + Math.sin(f / 11) * 3 + jump;
  return (
    <div style={{ height, width: (height * 642) / 720, position: "relative", transform: `translateY(${hop}px) rotate(${rot}deg) scale(${sx}, ${sy})`, transformOrigin: "50% 100%" }}>
      {/* every frame stays mounted (hidden) so swaps never flash while an image loads */}
      {ALL.map((s) => (
        <Img key={s} src={staticFile(s)} style={{
          position: "absolute", left: 0, bottom: 0, height, opacity: s === src ? 1 : 0,
          filter: shadow && s === src ? "drop-shadow(0 14px 14px rgba(0,0,0,.28))" : undefined,
        }} />
      ))}
    </div>
  );
};
