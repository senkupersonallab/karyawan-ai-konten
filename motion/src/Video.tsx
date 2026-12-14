import React from "react";
import {
  AbsoluteFill, Audio, Sequence, interpolate, interpolateColors, spring, staticFile,
  useCurrentFrame, useVideoConfig,
} from "remotion";
import { Emoji, EmojiAsset } from "./Emoji";
import { Diki, defaultPose } from "./Diki";
import { CORAL, CREAM, NAVY, PINK, TEAL, YEL } from "./Mascot";

export type Scene = { start: number; end: number; keyword: string; emoji: EmojiAsset[]; pose?: string };
export type Word = { start: number; end: number; text: string };
export type Props = {
  tanpaCta?: boolean;
  title: string;
  handle: string;
  audio: string;
  music: string | null;
  musicVolume: number;
  amp: number[];
  scenes: Scene[];
  words: Word[];
  duration: number;
  titleSecs: number;
};

const FONT = "Fredoka, 'DejaVu Sans', sans-serif";
// background / accent pairs, cycled per scene
export const THEMES = [
  { bg: NAVY, blob: "#2B3A7A", accent: YEL },
  { bg: TEAL, blob: "#4FD6CA", accent: NAVY },
  { bg: "#6C4AB6", blob: "#8466C8", accent: YEL },
  { bg: CORAL, blob: "#FF8A80", accent: NAVY },
  { bg: "#1B8A7A", blob: "#2AA592", accent: YEL },
];

export const FontFaces: React.FC = () => (
  <style>{`
    @font-face { font-family: Fredoka; font-weight: 500; src: url(${staticFile("fonts/Fredoka-500.ttf")}); }
    @font-face { font-family: Fredoka; font-weight: 700; src: url(${staticFile("fonts/Fredoka-700.ttf")}); }
  `}</style>
);

export const sceneAt = (scenes: Scene[], t: number) => {
  for (let i = scenes.length - 1; i >= 0; i--) if (t >= scenes[i].start) return i;
  return 0;
};

/* ---------------- background: colour per scene with soft crossfade + drifting shapes */
const Background: React.FC<{ scenes: Scene[] }> = ({ scenes }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const i = sceneAt(scenes, t);
  const cur = THEMES[i % THEMES.length];
  const prev = THEMES[(i + THEMES.length - 1) % THEMES.length];
  const k = i === 0 ? 1 : interpolate(t - scenes[i].start, [0, 0.35], [0, 1], { extrapolateRight: "clamp" });
  const bg = interpolateColors(k, [0, 1], [prev.bg, cur.bg]);
  const blob = interpolateColors(k, [0, 1], [prev.blob, cur.blob]);
  const dots = Array.from({ length: 14 }, (_, n) => {
    const x = (n * 263) % 1080;
    const y = ((n * 541 + f * (1.2 + (n % 3) * 0.5)) % 2100) - 100;
    return <circle key={n} cx={x} cy={1920 - y} r={10 + (n % 4) * 7} fill="#fff" opacity={0.08 + (n % 3) * 0.03} />;
  });
  return (
    <AbsoluteFill style={{ backgroundColor: bg }}>
      <svg width={1080} height={1920}>
        <circle cx={540} cy={760} r={470 + Math.sin(f / 20) * 18} fill={blob} />
        <g transform={`rotate(${f * 0.4} 540 760)`} opacity={0.12}>
          {Array.from({ length: 16 }, (_, n) => (
            <path key={n} d="M540 760 L515 0 L565 0Z" fill="#fff" transform={`rotate(${n * 22.5} 540 760)`} />
          ))}
        </g>
        {dots}
      </svg>
    </AbsoluteFill>
  );
};

/* ---------------- the explained object(s): animated emoji popping in */
const Objects: React.FC<{ scene: Scene }> = ({ scene }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const n = Math.min(scene.emoji.length, 2);
  const size = n === 2 ? 440 : 600;
  return (
    <AbsoluteFill style={{ top: 420, height: 700, flexDirection: "row", justifyContent: "center", alignItems: "center", gap: 20 }}>
      {scene.emoji.slice(0, 2).map((e, j) => {
        const s = spring({ frame: f - j * 10, fps, config: { damping: 9, stiffness: 120 } });
        const bob = Math.sin((f + j * 20) / 14) * 14;
        const rot = interpolate(s, [0, 1], [j ? 25 : -25, 0]);
        return (
          <div key={j} style={{ transform: `translateY(${bob}px) scale(${s}) rotate(${rot}deg)` }}>
            <Emoji asset={e} size={size} />
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

/* ---------------- kinetic keyword at the top */
export const Keyword: React.FC<{ text: string; accent: string }> = ({ text, accent }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const words = text.toUpperCase().split(/\s+/).filter(Boolean);
  const fontSize = text.length > 16 ? 92 : 112;
  return (
    <AbsoluteFill style={{ top: 230, height: 240, justifyContent: "center", alignItems: "center" }}>
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: "0 26px", maxWidth: 980 }}>
        {words.map((w, j) => {
          const s = spring({ frame: f - 4 - j * 5, fps, config: { damping: 10, stiffness: 160 } });
          return (
            <span
              key={j}
              style={{
                fontFamily: FONT, fontWeight: 700, fontSize, lineHeight: 1.1,
                color: j % 2 ? accent === NAVY ? "#fff" : accent : "#fff",
                WebkitTextStroke: `14px ${NAVY}`, paintOrder: "stroke fill",
                display: "inline-block", transform: `translateY(${(1 - s) * 80}px) scale(${0.4 + 0.6 * s})`,
                opacity: Math.min(1, s * 2),
              }}
            >
              {w}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- big title card for the opening seconds (also the thumbnail frame) */
export const TitleCard: React.FC<{ title: string }> = ({ title }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: f, fps, config: { damping: 11 } });
  return (
    <AbsoluteFill style={{ top: 200, height: 300, justifyContent: "center", alignItems: "center" }}>
      <div
        style={{
          background: YEL, border: `12px solid ${NAVY}`, borderRadius: 48, padding: "18px 40px",
          maxWidth: 960, textAlign: "center", transform: `scale(${s}) rotate(${(1 - s) * -8 - 2}deg)`,
          boxShadow: `0 16px 0 ${NAVY}`,
        }}
      >
        <span style={{ fontFamily: FONT, fontWeight: 700, fontSize: title.length > 26 ? 84 : 100, lineHeight: 1.05, color: NAVY }}>
          {title}
        </span>
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- follow call-to-action */
export const FollowCta: React.FC<{ handle: string }> = ({ handle }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: f, fps, config: { damping: 9 } });
  const tap = f > 25 ? spring({ frame: (f - 25) % 45, fps, config: { damping: 8 } }) : 0;
  return (
    <AbsoluteFill style={{ top: 520, height: 520, justifyContent: "center", alignItems: "center", flexDirection: "column", gap: 30 }}>
      <div style={{ fontFamily: FONT, fontWeight: 700, fontSize: 84, color: "#fff", WebkitTextStroke: `12px ${NAVY}`, paintOrder: "stroke fill", transform: `scale(${s})` }}>
        Biar tau banyak hal
      </div>
      <div
        style={{
          transform: `scale(${s * (1 - tap * 0.06 + 0.06)})`, background: CORAL, color: "#fff",
          border: `10px solid ${NAVY}`, borderRadius: 999, padding: "26px 60px", boxShadow: `0 14px 0 ${NAVY}`,
          fontFamily: FONT, fontWeight: 700, fontSize: 84,
        }}
      >
        + Follow {handle}
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- karaoke subtitles (3 words at a time, current word highlighted) */
export const Subtitles: React.FC<{ words: Word[]; top?: number }> = ({ words, top = 960 }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  let idx = -1;
  for (let i = 0; i < words.length; i++) if (words[i].start <= t) idx = i;
  if (idx < 0 || t > words[idx].end + 0.6) return null;
  const g0 = idx - (idx % 3);
  const group = words.slice(g0, g0 + 3);
  return (
    <AbsoluteFill style={{ top, height: 250, justifyContent: "flex-end", alignItems: "center" }}>
      <div style={{ display: "flex", gap: "0 34px", flexWrap: "wrap", justifyContent: "center", maxWidth: 1000 }}>
        {group.map((w, j) => {
          const on = g0 + j === idx;
          return (
            <span
              key={j}
              style={{
                fontFamily: FONT, fontWeight: 700, fontSize: 82, color: on ? YEL : "#fff",
                WebkitTextStroke: `12px ${NAVY}`, paintOrder: "stroke fill",
                transform: `scale(${on ? 1.1 : 1})`, display: "inline-block",
              }}
            >
              {w.text}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- presenter mascot (Diki), bottom left, bouncing with the voice; pose follows the scene */
export const Presenter: React.FC<{ amp: number[]; ctaFrom: number; scenes: Scene[] }> = ({ amp, ctaFrom, scenes }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame: f - 6, fps, config: { damping: 12 } });
  const t = f / fps;
  const i = sceneAt(scenes, t);
  const last = scenes.length - 1;
  const cta = f >= ctaFrom;
  const pose = cta ? "menyapa" : scenes[i]?.pose || defaultPose(i, last);
  const since = cta ? ctaFrom : Math.round((scenes[i]?.start ?? 0) * fps);
  return (
    <AbsoluteFill style={{ top: 1300, left: interpolate(enter, [0, 1], [-550, 10]), width: 480, height: 520 }}>
      <Diki pose={pose} talk={amp[f] ?? 0} height={500} since={since} />
    </AbsoluteFill>
  );
};

export const Video: React.FC<Props> = (p) => {
  const { fps } = useVideoConfig();
  const last = p.scenes.length - 1;
  const ctaWord = p.words.findIndex((w) => /^follow/i.test(w.text) && w.start >= p.scenes[last].start);
  // tanpaCta: the talking closing bumper (pipeline/bumper.py) is appended after the render and asks for the follow itself
  const ctaFrom = p.tanpaCta ? Math.round(p.duration * fps) + 30 : Math.round((ctaWord >= 0 ? p.words[ctaWord].start : p.duration - 3) * fps);
  const titleFrames = Math.round(p.titleSecs * fps);
  return (
    <AbsoluteFill style={{ backgroundColor: NAVY }}>
      <FontFaces />
      <Background scenes={p.scenes} />
      {p.scenes.map((s, i) => {
        const from = Math.round(s.start * fps);
        const to = i === last ? Math.round(p.duration * fps) : Math.round(p.scenes[i + 1].start * fps);
        const theme = THEMES[i % THEMES.length];
        const objEnd = i === last ? Math.max(from + 1, ctaFrom) : to;
        return (
          <React.Fragment key={i}>
            <Sequence from={from} durationInFrames={objEnd - from}>
              <Objects scene={s} />
            </Sequence>
            {i === 0 ? (
              <>
                <Sequence from={0} durationInFrames={titleFrames}>
                  <TitleCard title={p.title} />
                </Sequence>
                {to > titleFrames && (
                  <Sequence from={titleFrames} durationInFrames={to - titleFrames}>
                    <Keyword text={s.keyword} accent={theme.accent} />
                  </Sequence>
                )}
              </>
            ) : (
              <Sequence from={from} durationInFrames={objEnd - from}>
                <Keyword text={s.keyword} accent={theme.accent} />
              </Sequence>
            )}
          </React.Fragment>
        );
      })}
      <Sequence from={ctaFrom}>
        <FollowCta handle={p.handle} />
      </Sequence>
      <Subtitles words={p.words} />
      <Presenter amp={p.amp} ctaFrom={ctaFrom} scenes={p.scenes} />
      <Audio src={staticFile(p.audio)} />
      {p.music && <Audio src={staticFile(p.music)} volume={p.musicVolume} loop />}
    </AbsoluteFill>
  );
};

export { PINK, CREAM };
