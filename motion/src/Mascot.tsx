import React from "react";
import { useCurrentFrame } from "remotion";

// "Otak Penasaran" mascot, ported from branding/final-otak/masc.py (brain m3).
export const NAVY = "#1F2A5C";
export const PINK = "#FF9EB5";
export const DP = "#E0607E";
export const CORAL = "#FF6B6B";
export const TEAL = "#2EC4B6";
export const YEL = "#FFC93C";
export const CREAM = "#FFF8E7";

const BUMPS: [number, number, number][] = [
  [540, 300, 150], [380, 350, 140], [700, 350, 140], [290, 500, 140], [790, 500, 140],
  [360, 640, 150], [720, 640, 150], [540, 660, 170], [540, 470, 220],
];

type Props = {
  /** mouth openness 0..1 for the current frame */
  mouth: number;
  size: number;
  /** extra rotation of the magnifier arm, degrees */
  point?: number;
  wave?: boolean;
};

export const Mascot: React.FC<Props> = ({ mouth, size, point = 0, wave = false }) => {
  const f = useCurrentFrame();
  // blink: 4 frames every ~3.3s (offset so it doesn't blink at frame 0)
  const cyc = (f + 40) % 100;
  const blink = cyc < 4 ? [1, 0.15, 0.1, 0.6][cyc] : 1;
  const ry = 50 * blink;
  const o = Math.max(0, Math.min(1, mouth));
  const mouthY = 650 + 70 * o; // control point of the lower lip
  const lookX = Math.sin(f / 45) * 6;
  const armRot = point + Math.sin(f / 18) * 4;
  const leftRot = wave ? Math.sin(f / 4) * 22 - 25 : Math.sin(f / 22) * 5;

  return (
    <svg width={size} height={size} viewBox="140 140 900 900" style={{ overflow: "visible" }}>
      <ellipse cx={540} cy={975} rx={220} ry={24} fill="#000" opacity={0.15} />
      <path d="M450 790 L430 920 M630 790 L650 920" stroke={NAVY} strokeWidth={24} strokeLinecap="round" />
      <ellipse cx={415} cy={935} rx={55} ry={28} fill={NAVY} />
      <ellipse cx={665} cy={935} rx={55} ry={28} fill={NAVY} />
      {/* left arm */}
      <g transform={`rotate(${leftRot} 260 620)`}>
        <path d="M260 620 Q170 700 190 800" fill="none" stroke={NAVY} strokeWidth={22} strokeLinecap="round" />
        <circle cx={190} cy={800} r={34} fill="#fff" stroke={NAVY} strokeWidth={18} />
      </g>
      {BUMPS.map(([x, y, r], i) => (
        <circle key={`s${i}`} cx={x} cy={y} r={r} fill={NAVY} stroke={NAVY} strokeWidth={44} />
      ))}
      {BUMPS.map(([x, y, r], i) => (
        <circle key={`f${i}`} cx={x} cy={y} r={r} fill={PINK} />
      ))}
      <path
        d="M540 190 Q510 260 545 320 M300 420 Q360 430 380 480 M780 420 Q720 430 700 480 M270 560 Q320 580 330 620 M810 560 Q760 580 750 620 M420 260 Q440 300 410 330 M660 260 Q640 300 670 330"
        fill="none" stroke={DP} strokeWidth={16} strokeLinecap="round"
      />
      {/* right arm with magnifier */}
      <g transform={`rotate(${armRot} 790 640)`}>
        <path d="M790 640 Q850 680 860 610" fill="none" stroke={NAVY} strokeWidth={22} strokeLinecap="round" />
        <line x1={870} y1={580} x2={895} y2={495} stroke={NAVY} strokeWidth={30} strokeLinecap="round" />
        <circle cx={915} cy={420} r={72} fill="#DFF7F4" fillOpacity={0.75} stroke={NAVY} strokeWidth={22} />
        <path d="M880 395 Q893 372 920 368" stroke="#fff" strokeWidth={14} fill="none" strokeLinecap="round" />
        <circle cx={862} cy={602} r={34} fill="#fff" stroke={NAVY} strokeWidth={18} />
      </g>
      {/* eyes */}
      <ellipse cx={450 + lookX} cy={530} rx={40} ry={ry} fill={NAVY} />
      <ellipse cx={630 + lookX} cy={530} rx={40} ry={ry} fill={NAVY} />
      {blink > 0.5 && (
        <>
          <circle cx={463 + lookX} cy={512} r={14} fill="#fff" />
          <circle cx={643 + lookX} cy={512} r={14} fill="#fff" />
        </>
      )}
      <ellipse cx={380} cy={620} rx={40} ry={24} fill={DP} opacity={0.5} />
      <ellipse cx={700} cy={620} rx={40} ry={24} fill={DP} opacity={0.5} />
      {/* mouth */}
      <path d={`M480 625 Q540 ${mouthY} 600 625Z`} fill={NAVY} stroke={NAVY} strokeWidth={16} strokeLinejoin="round" />
      <path d={`M${510 - o * 6} ${640 + o * 30} Q540 ${mouthY - 8} ${570 + o * 6} ${640 + o * 30}`} fill={CORAL} />
    </svg>
  );
};
