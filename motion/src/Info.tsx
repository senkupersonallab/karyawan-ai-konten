import React from "react";
import {
  AbsoluteFill, Audio, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig,
} from "remotion";
import { Emoji, EmojiAsset } from "./Emoji";
import { Diki } from "./Diki";
import { Word } from "./Video";

// "Infografis UI" style: warm cream background, kicker + bold title with accent word,
// one animated card in the middle, tilted sticker, white subtitle pill.

const INK = "#1B1E2B";
const ACC = "#EE6A2C";
const GREEN = "#2FB36B";
const CARD_DARK = "#1E1F26";
const FONT = "Poppins, 'DejaVu Sans', sans-serif";

type Compare = { emoji: EmojiAsset | null; label: string; nilai: string };
export type InfoScene = {
  start: number;
  end: number;
  kicker: string;
  judul: string;
  aksen: string;
  tipe: "objek" | "angka" | "perbandingan" | "daftar";
  emoji: EmojiAsset[];
  angka?: { nilai: number; satuan: string; keterangan: string };
  perbandingan?: Compare[];
  daftar?: string[];
  stiker?: string;
};
export type InfoProps = {
  tanpaCta?: boolean;
  title: string;
  handle: string;
  audio: string;
  music: string | null;
  musicVolume: number;
  amp: number[];
  scenes: InfoScene[];
  words: Word[];
  duration: number;
};

export const Fonts: React.FC = () => (
  <style>{`
    @font-face { font-family: Poppins; font-weight: 500; src: url(${staticFile("fonts/Poppins-500.ttf")}); }
    @font-face { font-family: Poppins; font-weight: 700; src: url(${staticFile("fonts/Poppins-700.ttf")}); }
    @font-face { font-family: Poppins; font-weight: 800; src: url(${staticFile("fonts/Poppins-800.ttf")}); }
  `}</style>
);

const useIn = (delay = 0, damping = 14) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: f - delay, fps, config: { damping, stiffness: 140 } });
};

/* ---------------- warm animated background */
const Bg: React.FC = () => {
  const f = useCurrentFrame();
  const x = 540 + Math.sin(f / 50) * 160;
  const y = 900 + Math.cos(f / 60) * 220;
  return (
    <AbsoluteFill style={{ background: "linear-gradient(180deg,#FBF1E9 0%,#F7DCC8 55%,#F4CDB2 100%)" }}>
      <AbsoluteFill style={{ background: `radial-gradient(700px 700px at ${x}px ${y}px, rgba(255,160,110,.45), rgba(255,160,110,0))` }} />
      <AbsoluteFill style={{ background: "radial-gradient(900px 500px at 540px 0px, rgba(255,255,255,.7), rgba(255,255,255,0))" }} />
    </AbsoluteFill>
  );
};

/* ---------------- heading: kicker + title with accent word */
const Heading: React.FC<{ kicker: string; judul: string; aksen: string }> = ({ kicker, judul, aksen }) => {
  const k = useIn(0);
  const words = judul.split(/\s+/);
  const acc = aksen.toLowerCase();
  return (
    <AbsoluteFill style={{ top: 250, height: 330, alignItems: "center" }}>
      <div style={{
        opacity: k, transform: `translateY(${(1 - k) * 20}px)`, fontFamily: FONT, fontWeight: 700, fontSize: 30,
        letterSpacing: 8, color: ACC, textTransform: "uppercase", marginBottom: 18,
      }}>
        {kicker}
      </div>
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: "0 22px", maxWidth: 960 }}>
        {words.map((w, j) => {
          const s = useIn(3 + j * 3);
          const isAcc = acc && acc.split(/\s+/).includes(w.toLowerCase().replace(/[^\p{L}\p{N}]/gu, ""));
          return (
            <span key={j} style={{
              fontFamily: FONT, fontWeight: 800, fontSize: judul.length > 22 ? 74 : 88, lineHeight: 1.12,
              color: isAcc ? ACC : INK, display: "inline-block", letterSpacing: -1.5,
              opacity: Math.min(1, s * 1.5), transform: `translateY(${(1 - s) * 40}px)`,
            }}>{w}</span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- window chrome used by the dark cards */
export const Window: React.FC<{ title: string; children: React.ReactNode; width?: number }> = ({ title, children, width = 900 }) => (
  <div style={{
    width, background: CARD_DARK, borderRadius: 34, overflow: "hidden",
    boxShadow: "0 40px 80px rgba(120,60,20,.28), 0 0 0 2px rgba(255,255,255,.06) inset",
  }}>
    <div style={{ height: 64, display: "flex", alignItems: "center", padding: "0 26px", gap: 12, background: "#272830" }}>
      {["#FF5F57", "#FEBC2E", "#28C840"].map((c) => <div key={c} style={{ width: 20, height: 20, borderRadius: 10, background: c }} />)}
      <div style={{ flex: 1, textAlign: "center", fontFamily: FONT, fontWeight: 500, fontSize: 24, color: "#9A9BA6", marginRight: 70 }}>{title}</div>
    </div>
    <div style={{ padding: 40 }}>{children}</div>
  </div>
);

/* ---------------- card types */
const ObjekCard: React.FC<{ s: InfoScene }> = ({ s }) => {
  const f = useCurrentFrame();
  const n = Math.min(s.emoji.length, 2);
  return (
    <div style={{
      width: 860, height: 640, background: "#fff", borderRadius: 48, display: "flex", alignItems: "center",
      justifyContent: "center", gap: 30, boxShadow: "0 40px 80px rgba(120,60,20,.22)", position: "relative",
    }}>
      <div style={{ position: "absolute", inset: 30, borderRadius: 36, background: "radial-gradient(circle at 50% 45%, #FFF1E7, #FFFFFF 70%)" }} />
      {s.emoji.slice(0, 2).map((e, j) => {
        const p = useIn(6 + j * 8, 9);
        return (
          <div key={j} style={{ transform: `scale(${p}) translateY(${Math.sin((f + j * 15) / 14) * 12}px)`, position: "relative" }}>
            <Emoji asset={e} size={n === 2 ? 340 : 470} />
          </div>
        );
      })}
    </div>
  );
};

export const AngkaCard: React.FC<{ s: InfoScene }> = ({ s }) => {
  const f = useCurrentFrame();
  const a = s.angka ?? { nilai: 0, satuan: "", keterangan: "" };
  const t = interpolate(f, [8, 45], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const ease = 1 - Math.pow(1 - t, 3);
  const val = a.nilai * ease;
  const shown = Number.isInteger(a.nilai) ? Math.round(val).toLocaleString("id-ID") : val.toLocaleString("id-ID", { maximumFractionDigits: 1 });
  const bars = [0.35, 0.55, 0.45, 0.75, 0.6, 1];
  return (
    <Window title={s.kicker || "Data"}>
      <div style={{ display: "flex", alignItems: "center", gap: 30 }}>
        {s.emoji[0] && <Emoji asset={s.emoji[0]} size={170} />}
        <div>
          <div style={{ fontFamily: FONT, fontWeight: 800, fontSize: 150, color: "#fff", lineHeight: 1, letterSpacing: -4 }}>
            {shown}<span style={{ color: ACC, fontSize: 70, marginLeft: 14 }}>{a.satuan}</span>
          </div>
          <div style={{ fontFamily: FONT, fontWeight: 500, fontSize: 34, color: "#B8B9C4", marginTop: 10 }}>{a.keterangan}</div>
        </div>
      </div>
      <div style={{ display: "flex", alignItems: "flex-end", gap: 18, height: 170, marginTop: 34 }}>
        {bars.map((b, j) => {
          const g = interpolate(f, [10 + j * 4, 30 + j * 4], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
          return <div key={j} style={{ flex: 1, height: `${b * g * 100}%`, borderRadius: 12, background: j === bars.length - 1 ? ACC : "#3A3C48" }} />;
        })}
      </div>
    </Window>
  );
};

export const PerbandinganCard: React.FC<{ s: InfoScene }> = ({ s }) => {
  const items = (s.perbandingan ?? []).slice(0, 2);
  const vs = useIn(22, 8);
  return (
    <div style={{ display: "flex", gap: 40, alignItems: "center", position: "relative" }}>
      {items.map((it, j) => {
        const p = useIn(4 + j * 10);
        return (
          <div key={j} style={{
            width: 410, height: 560, borderRadius: 40, background: j ? CARD_DARK : "#fff", padding: 30,
            display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 14,
            boxShadow: "0 36px 70px rgba(120,60,20,.25)",
            transform: `translateY(${(1 - p) * 300}px) rotate(${(j ? 4 : -4) * p}deg)`, opacity: Math.min(1, p * 2),
          }}>
            {it.emoji && <Emoji asset={it.emoji} size={220} />}
            <div style={{ fontFamily: FONT, fontWeight: 700, fontSize: 40, color: j ? "#fff" : INK, textAlign: "center" }}>{it.label}</div>
            <div style={{
              fontFamily: FONT, fontWeight: 800, fontSize: 46, color: "#fff", background: j ? ACC : INK,
              borderRadius: 18, padding: "6px 22px", textAlign: "center",
            }}>{it.nilai}</div>
          </div>
        );
      })}
      <div style={{
        position: "absolute", left: "50%", top: "50%", width: 130, height: 130, marginLeft: -65, marginTop: -65,
        borderRadius: 65, background: ACC, color: "#fff", fontFamily: FONT, fontWeight: 800, fontSize: 50,
        display: "flex", alignItems: "center", justifyContent: "center", transform: `scale(${vs})`,
        border: "8px solid #FBF1E9",
      }}>VS</div>
    </div>
  );
};

export const DaftarCard: React.FC<{ s: InfoScene }> = ({ s }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const items = (s.daftar ?? []).slice(0, 4);
  const per = Math.max(18, Math.min(40, ((s.end - s.start) * fps - 30) / Math.max(items.length, 1)));
  const done = items.filter((_, j) => f > 12 + (j + 1) * per).length;
  return (
    <Window title={s.kicker || "Daftar"}>
      <div style={{ display: "flex", gap: 30 }}>
        <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 20 }}>
          {items.map((it, j) => {
            const p = useIn(6 + j * 6);
            const ok = j < done;
            return (
              <div key={j} style={{
                display: "flex", alignItems: "center", gap: 18, padding: "20px 24px", borderRadius: 20,
                background: ok ? "rgba(47,179,107,.16)" : "#2A2B33", border: `2px solid ${ok ? GREEN : "#34353F"}`,
                transform: `translateX(${(1 - p) * -120}px)`, opacity: p,
              }}>
                <div style={{
                  width: 46, height: 46, borderRadius: 23, background: ok ? GREEN : "transparent",
                  border: `4px solid ${ok ? GREEN : "#5B5D6B"}`, color: "#fff", fontSize: 30, fontWeight: 800,
                  display: "flex", alignItems: "center", justifyContent: "center", fontFamily: FONT,
                }}>{ok ? "✓" : ""}</div>
                <div style={{ fontFamily: FONT, fontWeight: 700, fontSize: 36, color: "#fff" }}>{it}</div>
              </div>
            );
          })}
          <div style={{ height: 16, borderRadius: 8, background: "#2A2B33", marginTop: 10, overflow: "hidden" }}>
            <div style={{ height: "100%", width: `${(done / Math.max(items.length, 1)) * 100}%`, background: ACC, borderRadius: 8 }} />
          </div>
        </div>
        {s.emoji[0] && <div style={{ alignSelf: "center" }}><Emoji asset={s.emoji[0]} size={200} /></div>}
      </div>
    </Window>
  );
};

/* ---------------- sticker stamp */
const Sticker: React.FC<{ text: string }> = ({ text }) => {
  const p = useIn(26, 7);
  if (!text) return null;
  return (
    <div style={{
      position: "absolute", top: 585, left: 0, right: 70, display: "flex", justifyContent: "flex-end", pointerEvents: "none", zIndex: 5,
    }}>
      <div style={{
        background: "#fff", color: ACC, border: `6px solid ${ACC}`, borderRadius: 18, padding: "10px 34px",
        fontFamily: FONT, fontWeight: 800, fontSize: 56, textTransform: "uppercase", letterSpacing: -0.5,
        boxShadow: "0 18px 36px rgba(120,60,20,.25)",
        transform: `scale(${interpolate(p, [0, 1], [2.2, 1])}) rotate(6deg)`, opacity: Math.min(1, p * 3),
      }}>{text}</div>
    </div>
  );
};

/* ---------------- one scene */
const SceneView: React.FC<{ s: InfoScene; frames: number }> = ({ s, frames }) => {
  const f = useCurrentFrame();
  const p = useIn(2);
  const out = interpolate(f, [frames - 8, frames], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const card =
    s.tipe === "angka" && s.angka ? <AngkaCard s={s} /> :
    s.tipe === "perbandingan" && (s.perbandingan?.length ?? 0) >= 2 ? <PerbandinganCard s={s} /> :
    s.tipe === "daftar" && (s.daftar?.length ?? 0) >= 2 ? <DaftarCard s={s} /> :
    <ObjekCard s={s} />;
  return (
    <AbsoluteFill style={{ opacity: 1 - out, transform: `translateY(${-out * 60}px)` }}>
      <Heading kicker={s.kicker} judul={s.judul} aksen={s.aksen} />
      <AbsoluteFill style={{ top: 630, height: 720, alignItems: "center", justifyContent: "center" }}>
        <div style={{ transform: `translateY(${(1 - p) * 220}px) scale(${1.0 + 0.1 * p})`, opacity: Math.min(1, p * 1.6) }}>{card}</div>
      </AbsoluteFill>
      {s.stiker ? <Sticker text={s.stiker} /> : null}
    </AbsoluteFill>
  );
};

/* ---------------- follow CTA with cursor click */
const Cta: React.FC<{ handle: string; amp: number[]; from: number }> = ({ handle, amp, from }) => {
  const f = useCurrentFrame();
  const p = useIn(0);
  const cur = interpolate(f, [12, 34], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const ease = 1 - Math.pow(1 - cur, 3);
  const click = f > 36 && f < 44;
  const followed = f >= 42;
  return (
    <AbsoluteFill style={{ top: 520, height: 800, alignItems: "center", justifyContent: "center" }}>
      <div style={{ transform: `translateY(${(1 - p) * 200}px)`, opacity: p }}>
        <Window title="Tau Dikit" width={860}>
          <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 20 }}>
            <div style={{ width: 230, height: 230, borderRadius: 115, background: "#FFC93C", display: "flex", alignItems: "center", justifyContent: "center", overflow: "hidden" }}>
              <div style={{ marginTop: 40 }}><Diki pose="menyapa" talk={amp[from + f] ?? 0} height={230} since={0} /></div>
            </div>
            <div style={{ fontFamily: FONT, fontWeight: 800, fontSize: 54, color: "#fff" }}>{handle}</div>
            <div style={{ fontFamily: FONT, fontWeight: 500, fontSize: 32, color: "#B8B9C4" }}>Fakta seru tiap hari</div>
            <div style={{
              marginTop: 10, background: followed ? GREEN : ACC, color: "#fff", fontFamily: FONT, fontWeight: 800,
              fontSize: 48, padding: "18px 70px", borderRadius: 999, transform: `scale(${click ? 0.92 : 1})`,
            }}>{followed ? "✓ Diikuti" : "+ Follow"}</div>
          </div>
        </Window>
      </div>
      <svg width={90} height={90} viewBox="0 0 24 24" style={{
        position: "absolute", left: interpolate(ease, [0, 1], [900, 600]), top: interpolate(ease, [0, 1], [760, 600]),
        transform: `scale(${click ? 0.85 : 1})`, filter: "drop-shadow(0 6px 8px rgba(0,0,0,.3))",
      }}>
        <path d="M4 2 L4 19 L8.5 15 L11.5 22 L14.5 20.7 L11.6 14 L17.5 14 Z" fill="#fff" stroke={INK} strokeWidth={1.4} strokeLinejoin="round" />
      </svg>
    </AbsoluteFill>
  );
};

/* ---------------- subtitle pill */
const Pill: React.FC<{ words: Word[] }> = ({ words }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  let idx = -1;
  for (let i = 0; i < words.length; i++) if (words[i].start <= t) idx = i;
  if (idx < 0 || t > words[idx].end + 0.6) return null;
  const g0 = idx - (idx % 4);
  const group = words.slice(g0, g0 + 4);
  return (
    <AbsoluteFill style={{ top: 1420, height: 160, alignItems: "center", justifyContent: "center" }}>
      <div style={{
        background: "#fff", borderRadius: 22, padding: "14px 34px", maxWidth: 960, display: "flex", flexWrap: "wrap",
        justifyContent: "center", gap: "0 14px", boxShadow: "0 14px 30px rgba(120,60,20,.18)",
      }}>
        {group.map((w, j) => (
          <span key={j} style={{ fontFamily: FONT, fontWeight: 700, fontSize: 50, color: g0 + j === idx ? ACC : INK }}>{w.text}</span>
        ))}
      </div>
    </AbsoluteFill>
  );
};

const Brand: React.FC = () => (
  <AbsoluteFill style={{ top: 170, height: 60, alignItems: "center" }}>
    <div style={{
      fontFamily: FONT, fontWeight: 700, fontSize: 24, letterSpacing: 4, color: ACC, background: "#fff",
      borderRadius: 999, padding: "8px 24px", boxShadow: "0 6px 16px rgba(120,60,20,.12)",
    }}>TAU DIKIT • FAKTA SERU</div>
  </AbsoluteFill>
);

export const Info: React.FC<InfoProps> = (p) => {
  const { fps } = useVideoConfig();
  const last = p.scenes.length - 1;
  const ctaWord = p.words.findIndex((w) => /^follow/i.test(w.text) && w.start >= p.scenes[last].start);
  // tanpaCta: the talking closing bumper (pipeline/bumper.py) is appended after the render and asks for the follow itself
  const ctaFrom = p.tanpaCta ? Math.round(p.duration * fps) + 30 : Math.round((ctaWord >= 0 ? p.words[ctaWord].start : p.duration - 3) * fps);
  const total = Math.round(p.duration * fps);
  return (
    <AbsoluteFill>
      <Fonts />
      <Bg />
      <Brand />
      {p.scenes.map((s, i) => {
        const from = Math.round(s.start * fps);
        const to = i === last ? Math.max(from + 1, ctaFrom) : Math.round(p.scenes[i + 1].start * fps);
        return (
          <Sequence key={i} from={from} durationInFrames={to - from}>
            <SceneView s={s} frames={to - from} />
          </Sequence>
        );
      })}
      <Sequence from={ctaFrom} durationInFrames={Math.max(1, total - ctaFrom)}>
        <Cta handle={p.handle} amp={p.amp} from={ctaFrom} />
      </Sequence>
      <Pill words={p.words} />
      <Audio src={staticFile(p.audio)} />
      {p.music && <Audio src={staticFile(p.music)} volume={p.musicVolume} loop />}
    </AbsoluteFill>
  );
};
