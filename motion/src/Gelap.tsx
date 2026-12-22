import React from "react";
import {
  AbsoluteFill, Audio, OffthreadVideo, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig,
} from "remotion";
import { Emoji, EmojiAsset } from "./Emoji";
import { Diki, defaultPose } from "./Diki";
import { Word } from "./Video";

// "UI gelap" style: dark textured background, narration on top (accent words in serif italic / blue box),
// glassy dark app-like cards in the middle with blur transitions, step pills, Diki as a talking sticker.

const SANS = "Inter, 'DejaVu Sans', sans-serif";
const SERIF = "'Instrument Serif', Georgia, serif";
const BLUE = "#3D63FF";
const GREEN = "#2FD27A";
const RED = "#FF4D5E";
const CARD = "rgba(22,26,42,.92)";
const LINE = "rgba(255,255,255,.08)";
const MUTED = "#8B92A8";

type Item = { emoji: EmojiAsset | null; label: string; nilai?: string };
export type GelapScene = {
  start: number;
  end: number;
  tipe: "video" | "angka" | "perbandingan" | "daftar" | "grid" | "objek";
  label: string;
  aksen: string[];
  emoji: EmojiAsset[];
  video?: string | null;
  angka?: { nilai: number; satuan: string; keterangan: string };
  perbandingan?: Item[];
  daftar?: string[];
  grid?: Item[];
  langkah?: number; // 1-based index in the numbered sequence, 0 = none
  pose?: string;
};
export type GelapProps = {
  tanpaCta?: boolean;
  title: string;
  handle: string;
  audio: string;
  music: string | null;
  musicVolume: number;
  amp: number[];
  scenes: GelapScene[];
  words: Word[];
  duration: number;
  totalLangkah: number;
  langkahLabel: string;
};

const Fonts: React.FC = () => (
  <style>{`
    @font-face { font-family: Inter; font-weight: 500; src: url(${staticFile("fonts/Inter-500.ttf")}); }
    @font-face { font-family: Inter; font-weight: 700; src: url(${staticFile("fonts/Inter-700.ttf")}); }
    @font-face { font-family: Inter; font-weight: 800; src: url(${staticFile("fonts/Inter-800.ttf")}); }
    @font-face { font-family: 'Instrument Serif'; font-style: italic; src: url(${staticFile("fonts/InstrumentSerif-Italic.ttf")}); }
  `}</style>
);

const useSpring = (delay = 0, damping = 16) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: f - delay, fps, config: { damping, stiffness: 120 } });
};

/* ---------------- background */
const Bg: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ background: "#070B18" }}>
      <AbsoluteFill style={{ background: `radial-gradient(900px 1100px at ${540 + Math.sin(f / 90) * 120}px 700px, #1B2A66 0%, rgba(20,30,80,.35) 45%, rgba(7,11,24,0) 75%)` }} />
      <svg width={1080} height={1920} style={{ position: "absolute", opacity: 0.22, mixBlendMode: "overlay" }}>
        <filter id="n"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={3} /></filter>
        <rect width="100%" height="100%" filter="url(#n)" />
      </svg>
      <AbsoluteFill style={{ background: "radial-gradient(1200px 1500px at 540px 900px, rgba(0,0,0,0) 55%, rgba(0,0,0,.75) 100%)" }} />
    </AbsoluteFill>
  );
};

/* ---------------- narration on top: words appear as spoken, accents styled */
const clean = (w: string) => w.toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
const TopText: React.FC<{ words: Word[]; accents: string[] }> = ({ words, accents }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  let idx = -1;
  for (let i = 0; i < words.length; i++) if (words[i].start <= t) idx = i;
  if (idx < 0 || t > words[idx].end + 0.8) return null;
  const g0 = idx - (idx % 5);
  const group = words.slice(g0, g0 + 5);
  const acc = new Set(accents.map(clean));
  return (
    <AbsoluteFill style={{ top: 200, height: 240, alignItems: "center", justifyContent: "center" }}>
      <div style={{ width: 960, display: "flex", flexWrap: "wrap", justifyContent: "center", gap: "4px 16px", alignItems: "baseline" }}>
        {group.map((w, j) => {
          const k = g0 + j;
          if (k > idx) return null;
          const age = (t - w.start) * fps;
          const inn = Math.min(1, age / 6);
          const a = acc.has(clean(w.text));
          const box = a && (k % 2 === 0);
          return (
            <span key={k} style={{
              fontFamily: a && !box ? SERIF : SANS, fontStyle: a && !box ? "italic" : "normal",
              fontWeight: a && !box ? 400 : 700, fontSize: a && !box ? 76 : 60, color: a && !box ? "#F3C77B" : "#fff",
              opacity: inn, filter: `blur(${(1 - inn) * 8}px)`, transform: `translateY(${(1 - inn) * 10}px)`,
              ...(box ? { background: BLUE, padding: "0 12px", borderRadius: 8, outline: "3px dashed rgba(255,255,255,.5)", outlineOffset: 4 } : {}),
            }}>{w.text}</span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- step pills (1 2 3 4) */
const Steps: React.FC<{ cur: number; total: number; label: string }> = ({ cur, total, label }) => {
  const p = useSpring(2);
  if (!cur || total < 2) return null;
  return (
    <AbsoluteFill style={{ top: 470, height: 70, alignItems: "center" }}>
      <div style={{ display: "flex", gap: 14, alignItems: "center", opacity: p }}>
        {Array.from({ length: total }, (_, i) => {
          const n = i + 1;
          if (n < cur) return <div key={n} style={{ width: 46, height: 46, borderRadius: 23, background: GREEN, color: "#04140B", fontFamily: SANS, fontWeight: 800, fontSize: 26, display: "flex", alignItems: "center", justifyContent: "center" }}>✓</div>;
          if (n === cur) return <div key={n} style={{ height: 50, borderRadius: 25, background: BLUE, color: "#fff", fontFamily: SANS, fontWeight: 700, fontSize: 24, padding: "0 24px", display: "flex", alignItems: "center", gap: 10, boxShadow: `0 0 30px ${BLUE}99`, transform: `scale(${0.8 + 0.2 * p})` }}>{n} {label.toUpperCase()}</div>;
          return <div key={n} style={{ width: 46, height: 46, borderRadius: 23, border: `2px solid ${LINE}`, color: MUTED, fontFamily: SANS, fontWeight: 700, fontSize: 22, display: "flex", alignItems: "center", justifyContent: "center" }}>{n}</div>;
        })}
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- card frame */
const Glass: React.FC<{ title?: string; width?: number; children: React.ReactNode; glow?: boolean }> = ({ title, width = 900, children, glow }) => (
  <div style={{
    width, background: CARD, borderRadius: 34, border: `2px solid ${glow ? BLUE : LINE}`, overflow: "hidden",
    boxShadow: `0 40px 90px rgba(0,0,0,.55)${glow ? `, 0 0 50px ${BLUE}55` : ""}`,
  }}>
    {title !== undefined && (
      <div style={{ height: 66, display: "flex", alignItems: "center", padding: "0 26px", gap: 12, borderBottom: `2px solid ${LINE}` }}>
        {["#FF5F57", "#FEBC2E", "#28C840"].map((c) => <div key={c} style={{ width: 18, height: 18, borderRadius: 9, background: c }} />)}
        <div style={{ flex: 1, textAlign: "center", fontFamily: SANS, fontWeight: 500, fontSize: 24, color: MUTED, marginRight: 60 }}>{title}</div>
      </div>
    )}
    <div style={{ padding: 36 }}>{children}</div>
  </div>
);

const Tag: React.FC<{ text: string; color?: string }> = ({ text, color = GREEN }) => (
  <span style={{ fontFamily: SANS, fontWeight: 700, fontSize: 22, color, border: `2px solid ${color}55`, background: `${color}1A`, borderRadius: 999, padding: "4px 14px" }}>{text}</span>
);

const VideoCard: React.FC<{ s: GelapScene }> = ({ s }) => {
  const f = useCurrentFrame();
  return (
    <Glass title={s.label || "Video"} glow>
      <div style={{ position: "relative", width: 828, height: 466, borderRadius: 20, overflow: "hidden", background: "#000" }}>
        {s.video && <OffthreadVideo src={staticFile(s.video)} muted style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${1.05 + f * 0.0008})` }} />}
        <div style={{ position: "absolute", left: 18, bottom: 14, fontFamily: SANS, fontSize: 16, color: "rgba(255,255,255,.75)" }}>Video: Pixabay</div>
      </div>
    </Glass>
  );
};

const ObjekCard: React.FC<{ s: GelapScene }> = ({ s }) => {
  const f = useCurrentFrame();
  return (
    <Glass title={s.label || ""}>
      <div style={{ height: 420, display: "flex", alignItems: "center", justifyContent: "center", gap: 30, background: `radial-gradient(circle at 50% 50%, ${BLUE}40, rgba(0,0,0,0) 60%)` }}>
        {s.emoji.slice(0, 2).map((e, j) => {
          const p = useSpring(6 + j * 8, 10);
          return <div key={j} style={{ transform: `scale(${p}) translateY(${Math.sin((f + j * 20) / 15) * 10}px)` }}><Emoji asset={e} size={s.emoji.length > 1 ? 300 : 380} /></div>;
        })}
      </div>
    </Glass>
  );
};

const AngkaCard: React.FC<{ s: GelapScene }> = ({ s }) => {
  const f = useCurrentFrame();
  const a = s.angka!;
  const t = interpolate(f, [8, 45], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const v = a.nilai * (1 - Math.pow(1 - t, 3));
  const shown = Number.isInteger(a.nilai) ? Math.round(v).toLocaleString("id-ID") : v.toLocaleString("id-ID", { maximumFractionDigits: 1 });
  return (
    <Glass title={s.label || "Data"}>
      <div style={{ display: "flex", alignItems: "center", gap: 28 }}>
        {s.emoji[0] && <Emoji asset={s.emoji[0]} size={150} />}
        <div>
          <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 140, color: "#fff", lineHeight: 1, letterSpacing: -4 }}>
            {shown}<span style={{ color: BLUE, fontSize: 60, marginLeft: 14, letterSpacing: 0 }}>{a.satuan}</span>
          </div>
          <div style={{ fontFamily: SANS, fontWeight: 500, fontSize: 32, color: MUTED, marginTop: 8 }}>{a.keterangan}</div>
        </div>
      </div>
      <div style={{ marginTop: 34, height: 14, borderRadius: 7, background: "#232842", overflow: "hidden" }}>
        <div style={{ height: "100%", width: `${t * 100}%`, background: `linear-gradient(90deg, ${BLUE}, #7C9BFF)`, borderRadius: 7 }} />
      </div>
    </Glass>
  );
};

const VsCard: React.FC<{ s: GelapScene }> = ({ s }) => {
  const it = s.perbandingan!.slice(0, 2);
  const vs = useSpring(18, 9);
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 26 }}>
      {it.map((x, j) => {
        const p = useSpring(4 + j * 10);
        return (
          <React.Fragment key={j}>
            {j === 1 && <div style={{ width: 70, height: 70, borderRadius: 35, background: "#232842", border: `2px solid ${LINE}`, color: "#fff", fontFamily: SANS, fontWeight: 800, fontSize: 26, display: "flex", alignItems: "center", justifyContent: "center", transform: `scale(${vs})` }}>VS</div>}
            <div style={{
              width: 380, minHeight: 440, background: CARD, borderRadius: 30, border: `2px solid ${j ? GREEN : LINE}`, padding: 28,
              display: "flex", flexDirection: "column", alignItems: "center", gap: 16, justifyContent: "center",
              boxShadow: j ? `0 0 40px ${GREEN}33` : "none", opacity: p, filter: `blur(${(1 - p) * 10}px)`, transform: `translateY(${(1 - p) * 60}px)`,
            }}>
              {x.emoji && <Emoji asset={x.emoji} size={190} />}
              <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 38, color: "#fff", textAlign: "center" }}>{x.label}</div>
              {x.nilai && <Tag text={x.nilai} color={j ? GREEN : RED} />}
            </div>
          </React.Fragment>
        );
      })}
    </div>
  );
};

const DaftarCard: React.FC<{ s: GelapScene; frames: number }> = ({ s, frames }) => {
  const f = useCurrentFrame();
  const items = s.daftar!.slice(0, 4);
  const per = Math.max(15, (frames - 30) / items.length);
  return (
    <Glass title={s.label || "Daftar"}>
      <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
        {items.map((x, j) => {
          const p = useSpring(6 + j * 6);
          const ok = f > 12 + (j + 1) * per;
          return (
            <div key={j} style={{ display: "flex", alignItems: "center", gap: 18, padding: "18px 22px", borderRadius: 18, background: "#1C2136", border: `2px solid ${ok ? `${GREEN}66` : LINE}`, opacity: p, filter: `blur(${(1 - p) * 8}px)` }}>
              <div style={{ width: 40, height: 40, borderRadius: 20, background: ok ? GREEN : "transparent", border: `3px solid ${ok ? GREEN : "#4A5070"}`, color: "#04140B", fontWeight: 800, fontSize: 24, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: SANS }}>{ok ? "✓" : ""}</div>
              <div style={{ flex: 1, fontFamily: SANS, fontWeight: 700, fontSize: 36, color: "#fff" }}>{x}</div>
              {ok && <Tag text="Benar" />}
            </div>
          );
        })}
      </div>
    </Glass>
  );
};

const GridCard: React.FC<{ s: GelapScene; frames: number }> = ({ s, frames }) => {
  const f = useCurrentFrame();
  const items = s.grid!.slice(0, 4);
  const per = Math.max(12, (frames - 30) / items.length);
  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 22, width: 900 }}>
      {items.map((x, j) => {
        const p = useSpring(4 + j * 5);
        const on = f > 10 + j * per && f < 10 + (j + 1) * per + 6;
        const ok = f > 10 + (j + 1) * per;
        return (
          <div key={j} style={{
            height: 260, background: CARD, borderRadius: 28, border: `2px solid ${on ? BLUE : LINE}`, padding: 26, position: "relative",
            boxShadow: on ? `0 0 40px ${BLUE}66` : "none", opacity: p, filter: `blur(${(1 - p) * 10}px)`, transform: `scale(${0.92 + 0.08 * p})`,
            display: "flex", flexDirection: "column", justifyContent: "space-between",
          }}>
            {x.emoji ? <Emoji asset={x.emoji} size={110} /> : <div />}
            <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 36, color: "#fff" }}>{x.label}</div>
            <div style={{ position: "absolute", top: 22, right: 22, width: 40, height: 40, borderRadius: 20, background: on ? BLUE : "#232842", color: "#fff", fontFamily: SANS, fontWeight: 700, fontSize: 22, display: "flex", alignItems: "center", justifyContent: "center" }}>{j + 1}</div>
            {ok && <div style={{ position: "absolute", bottom: 26, right: 26, width: 36, height: 36, borderRadius: 18, background: GREEN, color: "#04140B", fontWeight: 800, fontSize: 22, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: SANS }}>✓</div>}
          </div>
        );
      })}
    </div>
  );
};

/* ---------------- scene: blur in / blur out */
const SceneCard: React.FC<{ s: GelapScene; frames: number }> = ({ s, frames }) => {
  const f = useCurrentFrame();
  const inn = interpolate(f, [0, 12], [0, 1], { extrapolateRight: "clamp" });
  const out = interpolate(f, [frames - 10, frames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const o = Math.min(inn, out);
  const card =
    s.tipe === "video" && s.video ? <VideoCard s={s} /> :
    s.tipe === "angka" && s.angka ? <AngkaCard s={s} /> :
    s.tipe === "perbandingan" && (s.perbandingan?.length ?? 0) >= 2 ? <VsCard s={s} /> :
    s.tipe === "daftar" && (s.daftar?.length ?? 0) >= 2 ? <DaftarCard s={s} frames={frames} /> :
    s.tipe === "grid" && (s.grid?.length ?? 0) >= 2 ? <GridCard s={s} frames={frames} /> :
    s.video ? <VideoCard s={s} /> : <ObjekCard s={s} />;
  return (
    <AbsoluteFill style={{ top: 560, height: 640, alignItems: "center", justifyContent: "center", opacity: o, filter: o < 1 ? `blur(${(1 - o) * 18}px)` : "none", transform: o < 1 ? `scale(${0.94 + 0.06 * o})` : "none" }}>
      {card}
    </AbsoluteFill>
  );
};

/* ---------------- Diki sticker (white outline), lower left */
const Sticker: React.FC<{ pose: string; talk: number; since: number; right?: boolean }> = ({ pose, talk, since, right }) => {
  const outline = "drop-shadow(0 0 0 #fff) drop-shadow(5px 0 0 #fff) drop-shadow(-5px 0 0 #fff) drop-shadow(0 5px 0 #fff) drop-shadow(0 -5px 0 #fff) drop-shadow(0 14px 18px rgba(0,0,0,.6))";
  return (
    <AbsoluteFill style={{ top: 1260, height: 380, width: 380, left: right ? 680 : 30 }}>
      <div style={{ filter: outline }}>
        <Diki pose={pose} talk={talk} height={360} since={since} flat />
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- follow CTA */
const Cta: React.FC<{ handle: string }> = ({ handle }) => {
  const f = useCurrentFrame();
  const p = useSpring(0);
  const followed = f > 30;
  return (
    <AbsoluteFill style={{ top: 560, height: 640, alignItems: "center", justifyContent: "center", opacity: p, filter: `blur(${(1 - p) * 14}px)` }}>
      <Glass>
        <div style={{ display: "flex", alignItems: "center", gap: 22, width: 828 }}>
          <div style={{ width: 96, height: 96, borderRadius: 48, background: "#FFC93C", overflow: "hidden", display: "flex", alignItems: "flex-end", justifyContent: "center" }}>
            <img src={staticFile("diki/depan.png")} style={{ height: 110, marginBottom: -20 }} />
          </div>
          <div style={{ flex: 1 }}>
            <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 40, color: "#fff" }}>{handle}</div>
            <div style={{ fontFamily: SANS, fontWeight: 500, fontSize: 26, color: MUTED }}>Fakta dunia tiap hari</div>
          </div>
          <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 30, color: followed ? "#fff" : "#04140B", background: followed ? "#232842" : GREEN, border: `2px solid ${followed ? LINE : GREEN}`, borderRadius: 16, padding: "14px 26px", transform: `scale(${f > 26 && f < 32 ? 0.92 : 1})` }}>
            {followed ? "Following ✓" : "+ Follow"}
          </div>
        </div>
      </Glass>
    </AbsoluteFill>
  );
};

export const Gelap: React.FC<GelapProps> = (p) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const last = p.scenes.length - 1;
  const ctaWord = p.words.findIndex((w) => /^follow/i.test(w.text) && w.start >= p.scenes[last].start);
  // tanpaCta: the talking closing bumper (pipeline/bumper.py) is appended after the render and asks for the follow itself
  const ctaFrom = p.tanpaCta ? Math.round(p.duration * fps) + 30 : Math.round((ctaWord >= 0 ? p.words[ctaWord].start : p.duration - 3) * fps);
  const total = Math.round(p.duration * fps);
  let i = 0;
  for (let k = last; k >= 0; k--) if (t >= p.scenes[k].start) { i = k; break; }
  const cta = f >= ctaFrom;
  const pose = cta ? "jempol" : p.scenes[i].pose || defaultPose(i, last);
  const since = cta ? ctaFrom : Math.round(p.scenes[i].start * fps);
  const accents = p.scenes[i].aksen ?? [];
  const titleP = spring({ frame: f - 3, fps, config: { damping: 16 } });
  const titleOut = interpolate(f, [55, 66], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill>
      <Fonts />
      <Bg />
      {f < 66 && (
        <AbsoluteFill style={{ top: 200, height: 240, alignItems: "center", justifyContent: "center", opacity: titleOut, filter: `blur(${(1 - titleOut) * 10}px)` }}>
          <div style={{ width: 960, textAlign: "center", opacity: titleP, transform: `translateY(${(1 - titleP) * 20}px)` }}>
            <span style={{ fontFamily: SANS, fontWeight: 800, fontSize: 70, color: "#fff", lineHeight: 1.1 }}>{p.title}</span>
          </div>
        </AbsoluteFill>
      )}
      {f >= 60 && <TopText words={p.words} accents={accents} />}
      {p.scenes.map((s, k) => {
        const from = Math.round(s.start * fps);
        const to = k === last ? Math.max(from + 1, ctaFrom) : Math.round(p.scenes[k + 1].start * fps);
        return (
          <Sequence key={k} from={from} durationInFrames={to - from}>
            <SceneCard s={s} frames={to - from} />
            <Steps cur={s.langkah ?? 0} total={p.totalLangkah} label={p.langkahLabel} />
          </Sequence>
        );
      })}
      <Sequence from={ctaFrom} durationInFrames={Math.max(1, total - ctaFrom)}>
        <Cta handle={p.handle} />
      </Sequence>
      <Sticker pose={pose} talk={p.amp[f] ?? 0} since={since} right={i % 3 === 2 && !cta} />
      <Audio src={staticFile(p.audio)} />
      {p.music && <Audio src={staticFile(p.music)} volume={p.musicVolume} loop />}
    </AbsoluteFill>
  );
};
