import React, { useId } from "react";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";

// "Diki" redrawn as a vector character with separate parts (head/globe, helmet, eyes, brows, mouth, arms, hands,
// body, legs) so it can act: wave, point, think, be surprised, thumbs-up, search with a magnifier, and lip-sync
// to the narration (mouth driven by the voice loudness). Drawn from scratch after ojan's model sheet.

export type Aksi = "menyapa" | "menjelaskan" | "berpikir" | "terkejut" | "jempol" | "mencari" | "diam";
export const AKSI: Aksi[] = ["menyapa", "menjelaskan", "berpikir", "terkejut", "jempol", "mencari", "diam"];
type Hand = "open" | "fist" | "point" | "thumb" | "lup";

type G = {
  aL: number; aR: number; // arm angle, degrees from straight down; + = towards viewer's right
  bL: number; bR: number; // elbow bend (rubber hose), px
  hL: Hand; hR: Hand;
  gx: number; gy: number; // gaze
  brow: number; // brow raise px
  tilt: number; // head tilt deg
  lean: number; // body lean deg
  lenR?: number;
};

const POSE: Record<Aksi, G> = {
  diam: { aL: -18, aR: 18, bL: 6, bR: -6, hL: "fist", hR: "fist", gx: 0, gy: 0, brow: 0, tilt: 0, lean: 0 },
  menyapa: { aL: -20, aR: 150, bL: 6, bR: 10, hL: "fist", hR: "open", gx: 0, gy: 0, brow: 4, tilt: -4, lean: 2 },
  menjelaskan: { aL: -30, aR: 138, bL: 14, bR: 6, hL: "fist", hR: "point", gx: 5, gy: -5, brow: 3, tilt: 5, lean: 3 },
  berpikir: { lenR: 52, aL: -22, aR: -168, bL: 6, bR: -30, hL: "fist", hR: "fist", gx: -5, gy: -6, brow: 0, tilt: -6, lean: -2 },
  terkejut: { aL: -140, aR: 140, bL: -10, bR: 10, hL: "open", hR: "open", gx: 0, gy: -2, brow: 10, tilt: 0, lean: 0 },
  jempol: { aL: -20, aR: 100, bL: 6, bR: 16, hL: "fist", hR: "thumb", gx: 0, gy: 0, brow: 4, tilt: 6, lean: 3 },
  mencari: { aL: -22, aR: 118, bL: 6, bR: 10, hL: "fist", hR: "lup", gx: 6, gy: -3, brow: 6, tilt: 4, lean: 4 },
};

export type DikiEvent = { at: number; aksi: Aksi };

const NAVY = "#1F2A5C";
const BLUE = "#3E9BE0";
const BLUE_D = "#2B78B8";
const GREEN = "#7DC67A";
const TAN = "#D9B98A";
const TAN_D = "#A8875A";
const VEST = "#A87C4F";
const YEL = "#F7B733";
const BOOT = "#8A5A34";
const SW = 5; // outline width

const mix = (a: number, b: number, t: number) => a + (b - a) * t;
const rnd = (n: number) => {
  const x = Math.sin(n * 91.345 + 12.9898) * 43758.5453;
  return x - Math.floor(x);
};

const HandShape: React.FC<{ kind: Hand; worldRot: number; wave: number }> = ({ kind, worldRot, wave }) => {
  // drawn at the wrist (0,0); local +y points along the arm. Upright shapes undo the arm rotation.
  if (kind === "point") {
    return (
      <g transform="scale(1.3)">
        <rect x={-6} y={8} width={12} height={34} rx={6} fill={BLUE} stroke={NAVY} strokeWidth={SW} />
        <circle cx={0} cy={8} r={15} fill={BLUE} stroke={NAVY} strokeWidth={SW} />
        <path d="M -9 6 Q 0 14 9 6" fill="none" stroke={NAVY} strokeWidth={3} strokeLinecap="round" />
      </g>
    );
  }
  if (kind === "open") {
    return (
      <g transform={`rotate(${-worldRot + wave}) scale(1.35)`}>
        {[-14, -5, 4, 13].map((x, k) => (
          <rect key={k} x={x - 5} y={-36 + Math.abs(x) * 0.25} width={10} height={26} rx={5} fill={BLUE} stroke={NAVY} strokeWidth={4} />
        ))}
        <rect x={-30} y={-14} width={22} height={10} rx={5} fill={BLUE} stroke={NAVY} strokeWidth={4} transform="rotate(-30 -18 -9)" />
        <ellipse cx={0} cy={-6} rx={18} ry={15} fill={BLUE} stroke={NAVY} strokeWidth={SW} />
        <ellipse cx={0} cy={-6} rx={14} ry={11} fill={BLUE} />
      </g>
    );
  }
  if (kind === "thumb") {
    return (
      <g transform={`rotate(${-worldRot}) scale(1.3)`}>
        <rect x={-6} y={-40} width={13} height={28} rx={6.5} fill={BLUE} stroke={NAVY} strokeWidth={SW} />
        <rect x={-17} y={-16} width={32} height={30} rx={11} fill={BLUE} stroke={NAVY} strokeWidth={SW} />
        <path d="M -12 -2 H 10 M -12 6 H 10" stroke={NAVY} strokeWidth={3} strokeLinecap="round" />
      </g>
    );
  }
  if (kind === "lup") {
    // magnifying glass held outwards along the arm
    return (
      <g transform="scale(1.4)">
        <rect x={-5} y={8} width={10} height={30} rx={4} fill={TAN_D} stroke={NAVY} strokeWidth={4} />
        <circle cx={0} cy={66} r={30} fill="rgba(190,232,255,.55)" stroke="#C9922E" strokeWidth={9} />
        <circle cx={0} cy={66} r={30} fill="none" stroke={NAVY} strokeWidth={3} />
        <path d="M -14 54 Q -8 46 2 46" stroke="#fff" strokeWidth={5} fill="none" strokeLinecap="round" opacity={0.85} />
        <circle cx={0} cy={6} r={15} fill={BLUE} stroke={NAVY} strokeWidth={SW} />
      </g>
    );
  }
  return <circle cx={0} cy={6} r={15} fill={BLUE} stroke={NAVY} strokeWidth={SW} />;
};

const Arm: React.FC<{ sx: number; sy: number; a: number; bend: number; hand: Hand; wave: number; len?: number }> = ({ sx, sy, a, bend, hand, wave, len = 96 }) => {
  const r = (a * Math.PI) / 180;
  const ex = sx + len * Math.sin(r);
  const ey = sy + len * Math.cos(r);
  const mx = (sx + ex) / 2 + bend * Math.cos(r);
  const my = (sy + ey) / 2 - bend * Math.sin(r);
  const d = `M ${sx} ${sy} Q ${mx} ${my} ${ex} ${ey}`;
  // svg rotate that turns local +y into the arm direction
  const rot = -a;
  return (
    <g>
      <path d={d} stroke={NAVY} strokeWidth={26} fill="none" strokeLinecap="round" />
      <path d={d} stroke={BLUE} strokeWidth={16} fill="none" strokeLinecap="round" />
      <g transform={`translate(${ex} ${ey}) rotate(${rot})`}>
        <HandShape kind={hand} worldRot={rot} wave={wave} />
      </g>
    </g>
  );
};

/** continent blobs on the globe, drawn twice so the globe can spin endlessly */
const Continents: React.FC<{ off: number }> = ({ off }) => {
  const blobs = (
    <>
      <path d="M 18 120 q 10 -34 44 -40 q 30 -4 34 18 q 2 18 -18 26 q -8 22 -30 22 q -22 0 -30 -26 z" />
      <path d="M 60 182 q 16 -10 30 4 q 10 22 -2 46 q -10 16 -22 8 q -12 -20 -6 -58 z" />
      <path d="M 130 96 q 26 -18 58 -6 q 30 14 26 34 q -6 16 -30 12 q -20 30 -40 18 q -10 -10 -4 -24 q -18 -12 -10 -34 z" />
      <path d="M 150 176 q 20 -8 30 10 q 6 22 -14 30 q -18 2 -20 -16 z" />
      <path d="M 196 214 q 14 -6 22 6 q 2 12 -12 14 q -12 -2 -10 -20 z" />
    </>
  );
  return (
    <g fill={GREEN} opacity={0.95}>
      <g transform={`translate(${off} 0)`}>{blobs}</g>
      <g transform={`translate(${off - 230} 0)`}>{blobs}</g>
    </g>
  );
};

type Props = {
  events: DikiEvent[];
  /** voice loudness 0..1 for this frame */
  talk: number;
  height: number;
  /** mirror so Diki faces left (points to the left) */
  flip?: boolean;
  shadow?: boolean;
};

export const DikiRig: React.FC<Props> = ({ events, talk, height, flip, shadow = true }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const uid = useId().replace(/:/g, "");
  let idx = -1;
  for (let k = 0; k < events.length; k++) if (f >= events[k].at) idx = k;
  const cur = idx >= 0 ? events[idx] : { at: -999, aksi: "diam" as Aksi };
  const prev = idx >= 1 ? events[idx - 1].aksi : "diam";
  const A = POSE[prev];
  const B = POSE[cur.aksi];
  const s = spring({ frame: f - cur.at, fps, config: { damping: 11, stiffness: 140 } });
  const g: G = {
    aL: mix(A.aL, B.aL, s), aR: mix(A.aR, B.aR, s), bL: mix(A.bL, B.bL, s), bR: mix(A.bR, B.bR, s),
    hL: s < 0.5 ? A.hL : B.hL, hR: s < 0.5 ? A.hR : B.hR,
    gx: mix(A.gx, B.gx, s), gy: mix(A.gy, B.gy, s), brow: mix(A.brow, B.brow, s), tilt: mix(A.tilt, B.tilt, s), lean: mix(A.lean, B.lean, s),
    lenR: mix(A.lenR ?? 96, B.lenR ?? 96, s),
  };
  const since = f - cur.at;
  const act = cur.aksi;
  const t = Math.max(0, Math.min(1, talk));
  // living motion
  const breathe = Math.sin(f / 14) * 2;
  let wave = 0;
  let aR = g.aR;
  let aL = g.aL;
  if (act === "menyapa") { wave = Math.sin(since / 3.2) * 18; aR += Math.sin(since / 3.2) * 10; }
  if (act === "menjelaskan") aR += Math.sin(f / 9) * 4 + t * 6; // beat gestures while talking
  if (act === "mencari") { aR += Math.sin(f / 16) * 12; }
  if (act === "terkejut") { aR += Math.sin(since / 2.2) * 4 * Math.max(0, 1 - since / 20); aL -= Math.sin(since / 2.2) * 4 * Math.max(0, 1 - since / 20); }
  if (act === "berpikir") aR += Math.sin(f / 7) * 2;
  if (act === "diam") { aL += Math.sin(f / 20) * 3; aR -= Math.sin(f / 20) * 3; }
  // jump when surprised, little hop on every new action
  const jump = act === "terkejut" ? -Math.max(0, Math.sin(Math.min(1, since / 14) * Math.PI)) * 34 : -Math.max(0, Math.sin(Math.min(1, since / 10) * Math.PI)) * 10;
  const headBob = -t * 5 + Math.sin(f / 11) * 1.5;
  const headTilt = g.tilt + Math.sin(f / 37) * 2.5 + (act === "berpikir" ? Math.sin(f / 23) * 2 : 0);
  // gaze: wander a little, look at the viewer while talking hard
  const scan = act === "mencari" ? Math.sin(f / 12) * 6 : 0;
  const gx = g.gx * (1 - t * 0.5) + scan;
  const gy = g.gy * (1 - t * 0.5);
  // blink every ~3 s (not while surprised)
  const period = 96;
  const ph = (f + 37) % period;
  const blinkJitter = Math.floor(rnd(Math.floor((f + 37) / period)) * 30);
  const bp = ph - (period - 8 - blinkJitter);
  const blink = act !== "terkejut" && bp >= 0 && bp < 6 ? Math.abs(Math.cos(((bp + 0.5) / 6) * Math.PI)) : 1;
  const eyeOpen = act === "terkejut" ? 1.15 : act === "jempol" && since > 20 && since < 34 ? 0.15 : blink; // wink-ish squint at thumbs-up
  // mouth: open with loudness; alternate wide / round shapes so it reads like speech
  const shapeSeed = rnd(Math.floor(f / 4));
  let mw = 40 - shapeSeed * 16 * t;
  let mh = 4 + t * 30;
  if (act === "terkejut" && since < 40) { mw = Math.max(mw * 0.7, 22); mh = Math.max(mh, 26); }
  const closed = mh < 7;
  const globeSpin = (f * 0.35) % 230;
  const blush = act === "terkejut" ? 0.35 : 0.6;

  // geometry (viewBox 0 0 320 460): head centre 160,170 r 104
  const HX = 160, HY = 172, HR = 104;
  const eyeY = HY + 16;
  const eyeDX = 38;
  return (
    <svg viewBox="-60 -40 440 520" height={height} style={{ overflow: "visible", filter: shadow ? "drop-shadow(0 14px 14px rgba(0,0,0,.28))" : undefined }}>
      <defs>
        <radialGradient id={`hg${uid}`} cx="38%" cy="32%" r="75%">
          <stop offset="0%" stopColor="#7CC8F5" />
          <stop offset="60%" stopColor={BLUE} />
          <stop offset="100%" stopColor={BLUE_D} />
        </radialGradient>
        <clipPath id={`hc${uid}`}><circle cx={HX} cy={HY} r={HR} /></clipPath>
      </defs>
      <g transform={`${flip ? "translate(320 0) scale(-1 1)" : ""} translate(0 ${jump}) rotate(${g.lean} 160 420)`}>
        {/* legs + boots */}
        <g>
          <rect x={122} y={360} width={26} height={44} rx={10} fill={BLUE} stroke={NAVY} strokeWidth={SW} />
          <rect x={172} y={360} width={26} height={44} rx={10} fill={BLUE} stroke={NAVY} strokeWidth={SW} />
          <path d="M 108 420 q 0 -24 28 -24 q 22 0 22 24 z" fill={BOOT} stroke={NAVY} strokeWidth={SW} strokeLinejoin="round" />
          <path d="M 162 420 q 0 -24 24 -24 q 26 0 26 24 z" fill={BOOT} stroke={NAVY} strokeWidth={SW} strokeLinejoin="round" />
        </g>
        {/* left arm behind body */}
        <Arm sx={116} sy={292} a={aL} bend={g.bL} hand={g.hL} wave={0} />
        {/* body */}
        <g transform={`translate(0 ${breathe * 0.5})`}>
          <path d="M 112 276 Q 108 372 128 372 L 192 372 Q 212 372 208 276 Z" fill={BLUE} stroke={NAVY} strokeWidth={SW} strokeLinejoin="round" />
          {/* vest */}
          <path d="M 110 282 Q 106 360 126 368 L 150 368 L 146 296 Z" fill={VEST} stroke={NAVY} strokeWidth={4} strokeLinejoin="round" />
          <path d="M 210 282 Q 214 360 194 368 L 170 368 L 174 296 Z" fill={VEST} stroke={NAVY} strokeWidth={4} strokeLinejoin="round" />
          <rect x={118} y={326} width={22} height={18} rx={3} fill="#C29466" stroke={NAVY} strokeWidth={3} />
          <rect x={180} y={326} width={22} height={18} rx={3} fill="#C29466" stroke={NAVY} strokeWidth={3} />
        </g>
        {/* head group */}
        <g transform={`translate(0 ${headBob}) rotate(${headTilt} 160 270)`}>
          {/* bandana (sits under the chin) */}
          <path d="M 98 262 Q 160 300 222 262 L 214 286 Q 160 314 106 286 Z" fill={YEL} stroke={NAVY} strokeWidth={SW} strokeLinejoin="round" />
          <path d="M 146 290 L 160 340 L 176 290 Z" fill={YEL} stroke={NAVY} strokeWidth={4} strokeLinejoin="round" transform={`rotate(${Math.sin(f / 9) * 4} 160 292)`} />
          <circle cx={160} cy={292} r={11} fill="#E9A21F" stroke={NAVY} strokeWidth={4} />
          {/* globe head */}
          <circle cx={HX} cy={HY} r={HR} fill={`url(#hg${uid})`} />
          <g clipPath={`url(#hc${uid})`}>
            <g transform={`translate(${HX - 115} ${HY - 115})`}><Continents off={globeSpin} /></g>
            <ellipse cx={HX - 38} cy={HY - 52} rx={34} ry={18} fill="#fff" opacity={0.22} transform={`rotate(-30 ${HX - 38} ${HY - 52})`} />
            <circle cx={HX + 30} cy={HY + 40} r={HR} fill="none" stroke="rgba(10,40,90,.18)" strokeWidth={30} />
          </g>
          <circle cx={HX} cy={HY} r={HR} fill="none" stroke={NAVY} strokeWidth={SW + 1} />
          {/* blush */}
          <ellipse cx={HX - 64} cy={HY + 48} rx={16} ry={9} fill="#FF8C9E" opacity={blush} />
          <ellipse cx={HX + 64} cy={HY + 48} rx={16} ry={9} fill="#FF8C9E" opacity={blush} />
          {/* eyes */}
          {[-1, 1].map((sd) => (
            <g key={sd} transform={`translate(${HX + sd * eyeDX} ${eyeY}) scale(1 ${eyeOpen})`}>
              <ellipse cx={0} cy={0} rx={22} ry={27} fill="#fff" stroke={NAVY} strokeWidth={SW} />
              <circle cx={gx} cy={gy + 3} r={act === "terkejut" ? 11 : 14} fill={NAVY} />
              <circle cx={gx} cy={gy + 3} r={act === "terkejut" ? 6 : 8} fill="#2E5E8C" />
              <circle cx={gx - 5} cy={gy - 3} r={5} fill="#fff" />
              <circle cx={gx + 5} cy={gy + 8} r={2.2} fill="#fff" />
            </g>
          ))}
          {/* brows */}
          {[-1, 1].map((sd) => {
            const raise = g.brow + t * 2 + (act === "berpikir" && sd === 1 ? 8 : 0);
            const ang = act === "berpikir" ? (sd === -1 ? 10 : -6) : sd * -6;
            return (
              <path key={sd} d={`M ${HX + sd * eyeDX - 16} ${eyeY - 34 - raise} Q ${HX + sd * eyeDX} ${eyeY - 44 - raise} ${HX + sd * eyeDX + 16} ${eyeY - 34 - raise}`}
                stroke={NAVY} strokeWidth={6} fill="none" strokeLinecap="round" transform={`rotate(${ang} ${HX + sd * eyeDX} ${eyeY - 40})`} />
            );
          })}
          {/* mouth */}
          {closed ? (
            act === "berpikir" ? (
              <path d={`M ${HX - 10} ${HY + 68} Q ${HX + 2} ${HY + 62} ${HX + 14} ${HY + 68}`} stroke={NAVY} strokeWidth={5} fill="none" strokeLinecap="round" />
            ) : (
              <path d={`M ${HX - 24} ${HY + 60} Q ${HX} ${HY + 80} ${HX + 24} ${HY + 60}`} stroke={NAVY} strokeWidth={5} fill="#B83A4B" strokeLinecap="round" />
            )
          ) : (
            <g>
              <path
                d={`M ${HX - mw / 2} ${HY + 60} Q ${HX} ${HY + 56} ${HX + mw / 2} ${HY + 60} Q ${HX + mw / 2} ${HY + 60 + mh} ${HX} ${HY + 62 + mh} Q ${HX - mw / 2} ${HY + 60 + mh} ${HX - mw / 2} ${HY + 60} Z`}
                fill="#8E2236" stroke={NAVY} strokeWidth={SW} strokeLinejoin="round" />
              <ellipse cx={HX} cy={HY + 56 + mh * 0.85} rx={mw * 0.28} ry={Math.max(2, mh * 0.22)} fill="#FF7A8A" />
              {mh > 14 && <rect x={HX - mw * 0.3} y={HY + 59} width={mw * 0.6} height={5} rx={2} fill="#fff" />}
            </g>
          )}
          {/* pith helmet */}
          <g>
            <path d={`M ${HX - 98} ${HY - 52} Q ${HX - 96} ${HY - 156} ${HX} ${HY - 158} Q ${HX + 96} ${HY - 156} ${HX + 98} ${HY - 52} Z`} fill={TAN} stroke={NAVY} strokeWidth={SW} strokeLinejoin="round" />
            <path d={`M ${HX - 60} ${HY - 140} Q ${HX - 30} ${HY - 150} ${HX - 6} ${HY - 150}`} stroke="#fff" strokeWidth={6} opacity={0.4} fill="none" strokeLinecap="round" />
            <path d={`M ${HX - 98} ${HY - 74} Q ${HX} ${HY - 92} ${HX + 98} ${HY - 74} L ${HX + 98} ${HY - 54} Q ${HX} ${HY - 70} ${HX - 98} ${HY - 54} Z`} fill={TAN_D} stroke={NAVY} strokeWidth={4} />
            <ellipse cx={HX} cy={HY - 50} rx={136} ry={24} fill={TAN} stroke={NAVY} strokeWidth={SW} />
            <ellipse cx={HX} cy={HY - 54} rx={98} ry={12} fill={TAN_D} opacity={0.55} />
            <circle cx={HX} cy={HY - 160} r={9} fill={TAN_D} stroke={NAVY} strokeWidth={4} />
            {/* goggles */}
            {[-1, 1].map((sd) => (
              <g key={sd}>
                <circle cx={HX + sd * 30} cy={HY - 108} r={24} fill="#7A5634" stroke={NAVY} strokeWidth={4} />
                <circle cx={HX + sd * 30} cy={HY - 108} r={16} fill="#A9DCF2" stroke={NAVY} strokeWidth={3} />
                <path d={`M ${HX + sd * 30 - 8} ${HY - 114} l 9 -5`} stroke="#fff" strokeWidth={4} strokeLinecap="round" />
              </g>
            ))}
            <rect x={HX - 8} y={HY - 112} width={16} height={8} rx={3} fill="#7A5634" stroke={NAVY} strokeWidth={3} />
            {/* compass badge */}
            <circle cx={HX + 74} cy={HY - 82} r={13} fill="#F2D27A" stroke={NAVY} strokeWidth={4} />
            <path d={`M ${HX + 74} ${HY - 91} L ${HX + 78} ${HY - 82} L ${HX + 74} ${HY - 73} L ${HX + 70} ${HY - 82} Z`} fill="#D7263D" />
          </g>
        </g>
        {/* right arm in front */}
        <Arm sx={204} sy={292} a={aR} bend={g.bR} hand={g.hR} wave={wave} len={g.lenR} />
        {/* surprise marks */}
        {act === "terkejut" && since < 40 && (
          <g opacity={Math.min(1, since / 4) * Math.max(0, 1 - (since - 28) / 12)} stroke={YEL} strokeWidth={8} strokeLinecap="round">
            <path d="M 40 40 l -22 -18" /><path d="M 30 82 l -28 -2" /><path d="M 280 40 l 22 -18" /><path d="M 290 82 l 28 -2" />
          </g>
        )}
      </g>
    </svg>
  );
};

/** quick preview: all actions in a row (for checking the drawing) */
export const DikiRigSheet: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <div style={{ display: "flex", flexWrap: "wrap", background: "#2EC4B6", width: 1600, height: 900, alignItems: "flex-end", padding: 30, boxSizing: "border-box", gap: 10 }}>
      {AKSI.map((a, k) => (
        <div key={a} style={{ width: 360, textAlign: "center", fontFamily: "sans-serif", fontSize: 28, color: "#fff" }}>
          <DikiRig events={[{ at: -30, aksi: a }]} talk={k % 2 ? 0.8 : 0.1 + 0.4 * Math.abs(Math.sin(f / 3))} height={380} />
          <div>{a}</div>
        </div>
      ))}
    </div>
  );
};
