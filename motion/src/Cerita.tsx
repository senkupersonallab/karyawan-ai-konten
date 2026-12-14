import React, { useMemo } from "react";
import {
  AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig,
} from "remotion";
import { geoGraticule10, geoOrthographic, geoPath } from "d3-geo";
import { feature } from "topojson-client";
import land110 from "world-atlas/land-110m.json";
import { Emoji } from "./Emoji";
import {
  FollowCta, FontFaces, Keyword, Presenter, Scene, Subtitles, THEMES, TitleCard, Word,
} from "./Video";
import { NAVY, YEL } from "./Mascot";
import { AngkaCard, Fonts as InfoFonts, InfoScene, PerbandinganCard } from "./Info";

// "Cerita" style: illustrated background per scene (slow pan), animated cut-out subject, mini globe to the
// location, Diki presenting. Falls back to emoji + coloured backdrop when an image is missing.

export type Lokasi = { nama: string; lat: number; lon: number };
export type CeritaScene = Scene & {
  latar: string | null;
  subjek: string | null;
  gerak: "jalan" | "terbang" | "berenang" | "melompat" | "diam";
  lokasi: Lokasi | null;
  angka?: InfoScene["angka"];
  perbandingan?: InfoScene["perbandingan"];
  kicker?: string;
};
export type CeritaProps = {
  tanpaCta?: boolean;
  title: string;
  handle: string;
  audio: string;
  music: string | null;
  musicVolume: number;
  amp: number[];
  scenes: CeritaScene[];
  words: Word[];
  duration: number;
  titleSecs: number;
};

/* ---------------- background: image with slow pan/zoom; crossfades only when the picture changes */
const Backdrop: React.FC<{ src: string | null; color: string; frames: number; fadeIn: boolean; dir: number }> = ({ src, color, frames, fadeIn, dir }) => {
  const f = useCurrentFrame();
  const k = f / Math.max(frames, 1);
  const op = fadeIn ? interpolate(f, [0, 16], [0, 1], { extrapolateRight: "clamp" }) : 1;
  return (
    <AbsoluteFill style={{ backgroundColor: color, opacity: op, overflow: "hidden" }}>
      {src && src.endsWith(".mp4") && (
        <OffthreadVideo
          src={staticFile(src)}
          muted
          style={{
            position: "absolute", height: 1920, width: 1920 * 16 / 9, top: 0, left: (1080 - 1920 * 16 / 9) / 2,
            objectFit: "cover", transform: `translateX(${dir * interpolate(k, [0, 1], [-90, 90])}px) scale(${1.02 + k * 0.05})`,
          }}
        />
      )}
      {src && !src.endsWith(".mp4") && (
        <Img
          src={staticFile(src)}
          style={{
            position: "absolute", height: 1920 * 1.12, width: 1920 * 1.12, top: -100, left: (1080 - 1920 * 1.12) / 2,
            objectFit: "cover",
            transform: `translateX(${dir * interpolate(k, [0, 1], [-260, 260])}px) scale(${1 + k * 0.06})`,
          }}
        />
      )}
      {src && src.endsWith(".mp4") && (
        <div style={{ position: "absolute", bottom: 40, right: 40, fontFamily: "sans-serif", fontSize: 20, color: "rgba(255,255,255,.7)" }}>Video: Pixabay</div>
      )}
      <AbsoluteFill style={{ background: "linear-gradient(rgba(10,15,40,.55), rgba(10,15,40,0) 30%, rgba(10,15,40,0) 55%, rgba(10,15,40,.55))" }} />
    </AbsoluteFill>
  );
};

/* ---------------- soft in/out for everything in the foreground of a scene */
const SceneFade: React.FC<{ frames: number; children: React.ReactNode }> = ({ frames, children }) => {
  const f = useCurrentFrame();
  const inn = interpolate(f, [0, 10], [0, 1], { extrapolateRight: "clamp" });
  const out = interpolate(f, [frames - 9, frames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const o = Math.min(inn, out);
  return <AbsoluteFill style={{ opacity: o, transform: `translateY(${(1 - inn) * 30 - (1 - out) * 30}px) scale(${0.97 + 0.03 * o})` }}>{children}</AbsoluteFill>;
};

const Card: React.FC<{ s: CeritaScene }> = ({ s }) => {
  const info = { ...s, kicker: s.kicker || s.keyword, judul: "", aksen: "", tipe: "angka" } as unknown as InfoScene;
  return (
    <AbsoluteFill style={{ top: 480, height: 560, alignItems: "center", justifyContent: "center" }}>
      <div style={{ transform: "scale(0.92)" }}>
        {s.angka ? <AngkaCard s={info} /> : <PerbandinganCard s={info} />}
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- subject cut-out with movement */
const Subject: React.FC<{ s: CeritaScene; side: number }> = ({ s, side }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame: f - 4, fps, config: { damping: 20, stiffness: 70 } });
  const g = s.gerak;
  let x = 0, y = 0, rot = 0, sx = 1, sy = 1, shadow = 1;
  if (g === "jalan") {
    x = (1 - enter) * 900;
    y = -Math.abs(Math.sin(f / 7)) * 10;
    rot = Math.sin(f / 7) * 2;
    x += Math.sin(f / 40) * 30;
  } else if (g === "terbang") {
    x = (1 - enter) * 900 + Math.sin(f / 30) * 60;
    y = (1 - enter) * -500 + Math.sin(f / 12) * 30 - 60;
    rot = Math.sin(f / 16) * 4;
    shadow = 0.4;
  } else if (g === "berenang") {
    x = (enter - 1) * 900 + Math.sin(f / 25) * 40;
    y = Math.sin(f / 14) * 16;
    rot = Math.sin(f / 14) * 4;
    shadow = 0;
  } else if (g === "melompat") {
    const hop = Math.abs(Math.sin(f / 13));
    y = -hop * 80;
    sy = hop < 0.15 ? 0.9 : 1.03;
    sx = hop < 0.15 ? 1.08 : 0.98;
    x = (1 - enter) * 700;
  } else {
    const b = Math.sin(f / 14);
    sy = 1 + b * 0.025;
    sx = 1 - b * 0.015;
    rot = Math.sin(f / 30) * 2.5;
  }
  const pop = g === "diam" ? enter : 1;
  // over real stock footage the clip itself shows the subject: no emoji stand-in
  if (!s.subjek && s.latar?.endsWith(".mp4")) return null;
  return (
    <AbsoluteFill style={{ top: 470, height: 560, alignItems: "center", justifyContent: "flex-end", left: side }}>
      {shadow > 0 && (
        <div style={{
          position: "absolute", bottom: 20, width: 420, height: 60, borderRadius: "50%", background: "rgba(0,0,0,.25)",
          filter: "blur(10px)", opacity: shadow * enter, transform: `translateX(${x}px) scale(${1 + y / 600})`,
        }} />
      )}
      <div style={{ transform: `translate(${x}px, ${y}px) rotate(${rot}deg) scale(${pop * sx}, ${pop * sy})`, transformOrigin: "50% 100%", marginBottom: 40 }}>
        {s.subjek ? (
          <Img src={staticFile(s.subjek)} style={{ maxHeight: 500, maxWidth: 720, filter: "drop-shadow(0 12px 18px rgba(0,0,0,.3))" }} />
        ) : s.emoji[0] ? (
          <Emoji asset={s.emoji[0]} size={460} />
        ) : null}
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- mini globe that spins to the location and drops a pin */
const land = feature(land110 as any, (land110 as any).objects.land) as any;
const grat = geoGraticule10();

const Globe: React.FC<{ lok: Lokasi; from: Lokasi | null }> = ({ lok, from }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const inn = spring({ frame: f, fps, config: { damping: 12 } });
  const t = interpolate(f, [6, 40], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const e = t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  const start = from ?? { lat: 0, lon: lok.lon - 120 };
  const lon = start.lon + (lok.lon - start.lon) * e;
  const lat = start.lat + (lok.lat - start.lat) * e;
  const R = 115;
  const proj = useMemo(() => geoOrthographic().scale(R).translate([R + 10, R + 10]).clipAngle(90), []);
  proj.rotate([-lon, -lat * 0.8]);
  const path = geoPath(proj);
  const pin = proj([lok.lon, lok.lat]);
  const drop = spring({ frame: f - 40, fps, config: { damping: 8 } });
  const pulse = ((f - 40) % 40) / 40;
  return (
    <div style={{
      position: "absolute", right: 30, top: 420, display: "flex", flexDirection: "column", alignItems: "center",
      transform: `scale(${inn})`, transformOrigin: "100% 0%",
    }}>
      <svg width={2 * R + 20} height={2 * R + 20}>
        <defs>
          <radialGradient id="sea" cx="40%" cy="35%" r="70%">
            <stop offset="0" stopColor="#5BC8F5" />
            <stop offset="1" stopColor="#1C6FB5" />
          </radialGradient>
        </defs>
        <circle cx={R + 10} cy={R + 10} r={R + 6} fill="#fff" />
        <circle cx={R + 10} cy={R + 10} r={R} fill="url(#sea)" />
        <path d={path(grat) ?? ""} fill="none" stroke="rgba(255,255,255,.25)" strokeWidth={1} />
        <path d={path(land) ?? ""} fill="#7ED07A" stroke="#3E8E4A" strokeWidth={1.5} />
        {pin && f > 38 && (
          <g transform={`translate(${pin[0]} ${pin[1]})`}>
            <circle r={8 + 34 * pulse} fill="none" stroke="#FF4D4D" strokeWidth={4} opacity={1 - pulse} />
            <g transform={`translate(0 ${(1 - drop) * -60})`}>
              <path d="M0 0 C-14 -18 -18 -26 -18 -34 A18 18 0 1 1 18 -34 C18 -26 14 -18 0 0Z" fill="#FF4D4D" stroke="#fff" strokeWidth={4} />
              <circle cy={-34} r={7} fill="#fff" />
            </g>
          </g>
        )}
      </svg>
      <div style={{
        marginTop: 10, background: NAVY, color: "#fff", borderRadius: 16, padding: "8px 18px", maxWidth: 340,
        fontFamily: "Fredoka, sans-serif", fontWeight: 700, fontSize: 26, textAlign: "center",
        opacity: interpolate(f, [36, 46], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
      }}>📍 {lok.nama}</div>
    </div>
  );
};

export const Cerita: React.FC<CeritaProps> = (p) => {
  const { fps } = useVideoConfig();
  const last = p.scenes.length - 1;
  const ctaWord = p.words.findIndex((w) => /^follow/i.test(w.text) && w.start >= p.scenes[last].start);
  // tanpaCta: the talking closing bumper (pipeline/bumper.py) is appended after the render and asks for the follow itself
  const ctaFrom = p.tanpaCta ? Math.round(p.duration * fps) + 30 : Math.round((ctaWord >= 0 ? p.words[ctaWord].start : p.duration - 3) * fps);
  const titleFrames = Math.round(p.titleSecs * fps);
  const total = Math.round(p.duration * fps);
  let lastLok: Lokasi | null = null;
  return (
    <AbsoluteFill style={{ backgroundColor: NAVY }}>
      <FontFaces />
      <InfoFonts />
      {p.scenes.map((s, i) => {
        const from = Math.round(s.start * fps);
        const to = i === last ? total : Math.round(p.scenes[i + 1].start * fps);
        const theme = THEMES[i % THEMES.length];
        const changed = i === 0 || p.scenes[i - 1].latar !== s.latar;
        // when the same picture continues, keep its pan running from where the first scene with it started
        let bgFrom = from;
        for (let k = i; k > 0 && p.scenes[k - 1].latar === s.latar && s.latar; k--) bgFrom = Math.round(p.scenes[k - 1].start * fps);
        const bgEnd = (() => {
          let k = i;
          while (k < last && p.scenes[k + 1].latar === s.latar && s.latar) k++;
          return k === last ? total : Math.round(p.scenes[k + 1].start * fps);
        })();
        const objEnd = i === last ? Math.max(from + 1, ctaFrom) : to;
        const lok = s.lokasi;
        const prevLok = lastLok;
        if (lok) lastLok = lok;
        return (
          <React.Fragment key={i}>
            {changed && (
              <Sequence from={bgFrom} durationInFrames={Math.min(total, bgEnd + 16) - bgFrom}>
                <Backdrop src={s.latar} color={theme.bg} frames={bgEnd - bgFrom} fadeIn={i > 0} dir={i % 2 ? -1 : 1} />
              </Sequence>
            )}
            <Sequence from={from} durationInFrames={objEnd - from}>
              <SceneFade frames={objEnd - from}>
                {s.angka || (s.perbandingan?.length ?? 0) >= 2 ? <Card s={s} /> : <Subject s={s} side={lok ? -150 : 0} />}
              </SceneFade>
            </Sequence>
            {lok && (
              <Sequence from={from} durationInFrames={objEnd - from}>
                <SceneFade frames={objEnd - from}>
                  <Globe lok={lok} from={prevLok} />
                </SceneFade>
              </Sequence>
            )}
            {i === 0 ? (
              <>
                <Sequence from={0} durationInFrames={titleFrames}>
                  <TitleCard title={p.title} />
                </Sequence>
                {to > titleFrames && (
                  <Sequence from={titleFrames} durationInFrames={to - titleFrames}>
                    <Keyword text={s.keyword} accent={YEL} />
                  </Sequence>
                )}
              </>
            ) : (
              <Sequence from={from} durationInFrames={objEnd - from}>
                <SceneFade frames={objEnd - from}>
                  <Keyword text={s.keyword} accent={YEL} />
                </SceneFade>
              </Sequence>
            )}
          </React.Fragment>
        );
      })}
      <Sequence from={ctaFrom}>
        <FollowCta handle={p.handle} />
      </Sequence>
      <Subtitles words={p.words} top={1040} />
      <Presenter amp={p.amp} ctaFrom={ctaFrom} scenes={p.scenes} />
      <Audio src={staticFile(p.audio)} />
      {p.music && <Audio src={staticFile(p.music)} volume={p.musicVolume} loop />}
    </AbsoluteFill>
  );
};
