import React from "react";
import { Img, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

// Vector stickers (Noto Emoji SVGs, Apache 2.0, in motion/public/stiker/) with a thick white sticker edge.
// They pop onto the board, then bob and wiggle a little while the scene runs.
const EdgeFilter: React.FC = () => (
  <svg width={0} height={0} style={{ position: "absolute" }}>
    <filter id="stiker-tepi" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur in="SourceAlpha" stdDeviation={6} result="kabur" />
      <feComponentTransfer in="kabur" result="tebal"><feFuncA type="linear" slope={25} intercept={-0.5} /></feComponentTransfer>
      <feFlood floodColor="#ffffff" />
      <feComposite in2="tebal" operator="in" result="tepi" />
      <feMerge><feMergeNode in="tepi" /><feMergeNode in="SourceGraphic" /></feMerge>
    </filter>
  </svg>
);

export const StikerVektor: React.FC<{ nama: string; x: number; y: number; size?: number; delay: number; rot?: number }> = ({
  nama, x, y, size = 210, delay, rot = -8,
}) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (f < delay) return null;
  const s = spring({ frame: f - delay, fps, config: { damping: 9, stiffness: 170 } });
  const seed = (x * 3 + y) % 50;
  const bob = Math.sin((f + seed) / 22) * 8;
  const wig = Math.sin((f + seed) / 17) * 5;
  return (
    <div style={{
      position: "absolute", left: x - size / 2, top: y - size / 2 + bob, width: size, height: size, zIndex: 7,
      transform: `rotate(${rot + wig + (1 - s) * -40}deg) scale(${s})`,
      filter: "drop-shadow(0 12px 14px rgba(0,0,0,.35))",
    }}>
      <EdgeFilter />
      <div style={{ filter: "url(#stiker-tepi)", padding: 10 }}>
        <Img src={staticFile(`stiker/${nama}.svg`)} style={{ width: size - 20, height: size - 20, display: "block" }} />
      </div>
    </div>
  );
};
