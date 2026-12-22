import React from "react";
import { useCurrentFrame } from "remotion";

// "Otak Penasaran" mascot v2: based on branding/final-otak (brain m3), redrawn with shading,
// expressive eyes + brows, open talking mouth, gloved hands, golden magnifier and sneakers.
export const NAVY = "#1F2A5C";
export const PINK = "#FF9EB5";
export const DP = "#E0607E";
export const CORAL = "#FF6B6B";
export const TEAL = "#2EC4B6";
export const YEL = "#FFC93C";
export const CREAM = "#FFF8E7";

const LINE = 26; // outline width

const BUMPS: [number, number, number][] = [
  [540, 300, 150], [380, 350, 140], [700, 350, 140], [290, 500, 140], [790, 500, 140],
  [360, 640, 150], [720, 640, 150], [540, 660, 170], [540, 470, 220],
];

// brain folds (gyri): soft darker curves + a light edge next to each for depth
const FOLDS = [
  "M540 175 Q500 250 548 330 Q580 380 540 420",
  "M300 410 Q370 415 385 480",
  "M780 410 Q710 415 695 480",
  "M240 560 Q310 570 330 630",
  "M840 560 Q770 570 750 630",
  "M410 245 Q445 295 405 340",
  "M670 245 Q635 295 675 340",
  "M300 690 Q350 700 385 745",
  "M780 690 Q730 700 695 745",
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
  const o = Math.max(0, Math.min(1, mouth));

  // blink: 5 frames every ~3.3s, plus a quick double blink now and then
  const cyc = (f + 40) % 100;
  const lid = cyc < 5 ? [0.5, 1, 1, 0.6, 0.2][cyc] : (f + 40) % 300 >= 108 && (f + 40) % 300 < 112 ? 0.9 : 0;

  // look around a little
  const lookX = Math.sin(f / 40) * 9 + Math.sin(f / 13) * 2;
  const lookY = Math.cos(f / 55) * 5 - 3;

  // brows lift when talking louder
  const brow = -10 - o * 14 + Math.sin(f / 26) * 3;

  // squash & stretch body with talking
  const squash = 1 + Math.sin(f / 7) * 0.012 + o * 0.015;

  const armRot = point + Math.sin(f / 18) * 5;
  const leftRot = wave ? 115 + Math.sin(f / 4) * 22 : Math.sin(f / 22) * 6;

  // mouth geometry
  const mw = 62 + o * 8; // half width
  const mTop = 622 - o * 6;
  const mBot = 650 + o * 62;

  // left arm (waves during the follow call; then drawn in front of the body)
  const leftArm = (
    <g transform={`rotate(${leftRot} 262 640)`}>
      <path d="M262 640 Q180 700 195 790" fill="none" stroke={NAVY} strokeWidth={22} strokeLinecap="round" />
      <Glove x={195} y={800} />
    </g>
  );

  const Eye: React.FC<{ cx: number }> = ({ cx }) => (
    <g>
      <ellipse cx={cx} cy={520} rx={58} ry={66} fill="#fff" stroke={NAVY} strokeWidth={14} />
      <g clipPath={`url(#eye${cx})`}>
        <circle cx={cx + lookX} cy={532 + lookY} r={38} fill={NAVY} />
        <circle cx={cx + lookX} cy={532 + lookY} r={22} fill="#0E1638" />
        <circle cx={cx + lookX + 13} cy={516 + lookY} r={13} fill="#fff" />
        <circle cx={cx + lookX - 12} cy={548 + lookY} r={6} fill="#fff" opacity={0.85} />
        {/* eyelid */}
        <rect x={cx - 70} y={448} width={140} height={140 * lid} fill={PINK} />
        {lid > 0.5 && <path d={`M${cx - 58} ${448 + 140 * lid} h116`} stroke={NAVY} strokeWidth={12} strokeLinecap="round" />}
      </g>
    </g>
  );

  return (
    <svg width={size} height={size} viewBox="120 120 940 940" style={{ overflow: "visible" }}>
      <defs>
        <radialGradient id="brainFill" gradientUnits="userSpaceOnUse" cx={440} cy={330} r={560}>
          <stop offset="0" stopColor="#FFD3DE" />
          <stop offset="0.45" stopColor="#FFA9BF" />
          <stop offset="1" stopColor="#F27A99" />
        </radialGradient>
        <radialGradient id="blush" cx="0.5" cy="0.5" r="0.5">
          <stop offset="0" stopColor="#FF5C86" stopOpacity={0.55} />
          <stop offset="1" stopColor="#FF5C86" stopOpacity={0} />
        </radialGradient>
        <linearGradient id="gold" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#FFE07A" />
          <stop offset="1" stopColor="#F2A900" />
        </linearGradient>
        <radialGradient id="glass" cx="0.35" cy="0.3" r="0.8">
          <stop offset="0" stopColor="#FFFFFF" stopOpacity={0.95} />
          <stop offset="0.5" stopColor="#CFF5F1" stopOpacity={0.7} />
          <stop offset="1" stopColor="#8FE3DA" stopOpacity={0.6} />
        </radialGradient>
        <clipPath id="eye470"><ellipse cx={470} cy={520} rx={51} ry={59} /></clipPath>
        <clipPath id="eye610"><ellipse cx={610} cy={520} rx={51} ry={59} /></clipPath>
        <clipPath id="mouthClip">
          <path d={`M${540 - mw} ${mTop} Q540 ${mTop + 14} ${540 + mw} ${mTop} Q${540 + mw * 0.75} ${mBot} 540 ${mBot} Q${540 - mw * 0.75} ${mBot} ${540 - mw} ${mTop}Z`} />
        </clipPath>
      </defs>

      {/* ground shadow */}
      <ellipse cx={540} cy={985} rx={230 - o * 10} ry={26} fill="#000" opacity={0.18} />

      {/* legs + sneakers */}
      <path d="M455 800 Q445 870 440 925 M625 800 Q635 870 640 925" stroke={NAVY} strokeWidth={24} strokeLinecap="round" fill="none" />
      {[[420, 1], [660, -1]].map(([x, d]) => (
        <g key={x}>
          <path d={`M${x - 62 * d} 960 Q${x - 66 * d} 905 ${x - 5 * d} 905 Q${x + 50 * d} 905 ${x + 62 * d} 945 L${x + 62 * d} 962 Z`} fill={CORAL} stroke={NAVY} strokeWidth={16} strokeLinejoin="round" />
          <rect x={x - 66} y={952} width={132} height={22} rx={11} fill="#fff" stroke={NAVY} strokeWidth={14} />
        </g>
      ))}

      <g transform={`translate(540 800) scale(${1 / squash} ${squash}) translate(-540 -800)`}>
        {!wave && leftArm}

        {/* brain body: outline layer, gradient fill layer, then folds and shine */}
        {BUMPS.map(([x, y, r], i) => (
          <circle key={`s${i}`} cx={x} cy={y} r={r} fill={NAVY} stroke={NAVY} strokeWidth={LINE * 2} />
        ))}
        {BUMPS.map(([x, y, r], i) => (
          <circle key={`f${i}`} cx={x} cy={y} r={r} fill="url(#brainFill)" />
        ))}
        {FOLDS.map((d, i) => (
          <g key={i}>
            <path d={d} fill="none" stroke="#FFE4EB" strokeWidth={10} strokeLinecap="round" transform="translate(-6 -7)" opacity={0.8} />
            <path d={d} fill="none" stroke={DP} strokeWidth={13} strokeLinecap="round" />
          </g>
        ))}
        <ellipse cx={400} cy={260} rx={70} ry={34} fill="#fff" opacity={0.55} transform="rotate(-30 400 260)" />
        <circle cx={330} cy={315} r={14} fill="#fff" opacity={0.55} />

        {wave && leftArm}

        {/* brows */}
        <path d={`M410 ${445 + brow} Q470 ${420 + brow} 520 ${440 + brow}`} stroke={NAVY} strokeWidth={16} strokeLinecap="round" fill="none" />
        <path d={`M560 ${440 + brow} Q610 ${418 + brow} 670 ${443 + brow}`} stroke={NAVY} strokeWidth={16} strokeLinecap="round" fill="none" />

        <Eye cx={470} />
        <Eye cx={610} />

        {/* cheeks */}
        <ellipse cx={375} cy={612} rx={54} ry={34} fill="url(#blush)" />
        <ellipse cx={705} cy={612} rx={54} ry={34} fill="url(#blush)" />

        {/* mouth: dark inside, teeth, tongue */}
        <g clipPath="url(#mouthClip)">
          <rect x={440} y={600} width={200} height={140} fill="#5A1530" />
          <rect x={490} y={mTop - 6} width={100} height={14 + o * 6} rx={6} fill="#fff" />
          <ellipse cx={540} cy={mBot - 8} rx={44} ry={16 + o * 18} fill={CORAL} />
        </g>
        <path
          d={`M${540 - mw} ${mTop} Q540 ${mTop + 14} ${540 + mw} ${mTop} Q${540 + mw * 0.75} ${mBot} 540 ${mBot} Q${540 - mw * 0.75} ${mBot} ${540 - mw} ${mTop}Z`}
          fill="none" stroke={NAVY} strokeWidth={13} strokeLinejoin="round"
        />

        {/* right arm with golden magnifier */}
        <g transform={`rotate(${armRot} 805 630)`}>
          <path d="M805 630 Q870 680 870 610" fill="none" stroke={NAVY} strokeWidth={22} strokeLinecap="round" />
          <line x1={880} y1={570} x2={903} y2={490} stroke={NAVY} strokeWidth={40} strokeLinecap="round" />
          <line x1={880} y1={570} x2={903} y2={490} stroke="#8B5A2B" strokeWidth={20} strokeLinecap="round" />
          <circle cx={925} cy={410} r={84} fill="url(#glass)" />
          <circle cx={925} cy={410} r={84} fill="none" stroke={NAVY} strokeWidth={34} />
          <circle cx={925} cy={410} r={84} fill="none" stroke="url(#gold)" strokeWidth={18} />
          <path d="M880 380 Q895 352 928 346" stroke="#fff" strokeWidth={14} fill="none" strokeLinecap="round" />
          <circle cx={958} cy={448} r={7} fill="#fff" opacity={0.8} />
          <Glove x={870} y={600} />
        </g>
      </g>
    </svg>
  );
};

const Glove: React.FC<{ x: number; y: number }> = ({ x, y }) => (
  <g>
    <circle cx={x} cy={y} r={38} fill="#fff" stroke={NAVY} strokeWidth={16} />
    <path d={`M${x - 14} ${y - 10} q10 -10 22 -4`} stroke="#D9DEEA" strokeWidth={8} fill="none" strokeLinecap="round" />
    <path d={`M${x - 30} ${y + 26} h60`} stroke={NAVY} strokeWidth={14} strokeLinecap="round" />
  </g>
);
