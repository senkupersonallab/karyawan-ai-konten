import React, { useEffect, useMemo, useState } from "react";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import * as THREE from "three";
import {
  AbsoluteFill, Audio, Sequence, continueRender, delayRender, interpolate, spring, staticFile,
  useCurrentFrame, useVideoConfig,
} from "remotion";
import { Diki } from "./Diki";
import { Word } from "./Video";

// "Peta 3D" style: camera flies over real terrain; labels, counters and serif subtitles on top.

const W = 1080;
const H = 1920;
const WORLD = 1000; // terrain plane size in scene units
const EXAG = 1.6; // vertical exaggeration
const MESH = 256;
const FOV = 40;
const PITCH = (52 * Math.PI) / 180;
const SERIF = "'DejaVu Serif', Georgia, serif";
const SANS = "Poppins, 'DejaVu Sans', sans-serif";
const MONO = "'DejaVu Sans Mono', monospace";
const ACC = "#FFB547";

export type PetaScene = {
  start: number;
  end: number;
  fokus: { nama: string; u: number; v: number };
  jarak: number;
  kicker: string;
  angka?: { nilai: number; satuan: string; keterangan: string };
};
export type PetaProps = {
  tanpaCta?: boolean;
  title: string;
  handle: string;
  audio: string;
  music: string | null;
  musicVolume: number;
  amp: number[];
  scenes: PetaScene[];
  words: Word[];
  duration: number;
  areaSize: number; // metres per side
  tanggal: string;
  attribution: string;
};

const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

/* ---------------- terrain data */
const useBinary = (file: string) => {
  const [data, setData] = useState<Float32Array | null>(null);
  const [handle] = useState(() => delayRender(`height ${file}`));
  useEffect(() => {
    fetch(staticFile(file))
      .then((r) => r.arrayBuffer())
      .then((b) => {
        setData(new Float32Array(b));
        continueRender(handle);
      })
      .catch((e) => {
        console.error(e);
        continueRender(handle);
      });
  }, [file, handle]);
  return data;
};

const heightAt = (h: Float32Array | null, u: number, v: number, scale: number) => {
  if (!h) return 0;
  const x = Math.min(MESH - 1, Math.max(0, u * (MESH - 1)));
  const y = Math.min(MESH - 1, Math.max(0, v * (MESH - 1)));
  const x0 = Math.floor(x), y0 = Math.floor(y);
  const x1 = Math.min(MESH - 1, x0 + 1), y1 = Math.min(MESH - 1, y0 + 1);
  const fx = x - x0, fy = y - y0;
  const g = (i: number, j: number) => Math.max(0, h[j * MESH + i]);
  const top = g(x0, y0) * (1 - fx) + g(x1, y0) * fx;
  const bot = g(x0, y1) * (1 - fx) + g(x1, y1) * fx;
  return (top * (1 - fy) + bot * fy) * scale;
};

const useTexture = (file: string) => {
  const [tex, setTex] = useState<THREE.Texture | null>(null);
  const [handle] = useState(() => delayRender("texture"));
  useEffect(() => {
    new THREE.TextureLoader().load(
      staticFile(file),
      (t) => {
        t.colorSpace = THREE.SRGBColorSpace;
        t.anisotropy = 8;
        setTex(t);
        continueRender(handle);
      },
      undefined,
      (e) => {
        console.error(e);
        continueRender(handle);
      },
    );
  }, [file, handle]);
  return tex;
};

const Terrain: React.FC<{ heights: Float32Array; scale: number; tex: THREE.Texture }> = ({ heights, scale, tex }) => {
  const geo = useMemo(() => {
    const g = new THREE.PlaneGeometry(WORLD, WORLD, MESH - 1, MESH - 1);
    g.rotateX(-Math.PI / 2);
    const pos = g.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < pos.count; i++) pos.setY(i, Math.max(-0.5, heights[i] * scale));
    g.computeVertexNormals();
    return g;
  }, [heights, scale]);
  return (
    <mesh geometry={geo}>
      <meshStandardMaterial map={tex} roughness={1} metalness={0} />
    </mesh>
  );
};

const CameraRig: React.FC<{ pos: THREE.Vector3; target: THREE.Vector3 }> = ({ pos, target }) => {
  const { camera } = useThree();
  camera.position.copy(pos);
  camera.lookAt(target);
  (camera as THREE.PerspectiveCamera).fov = FOV;
  (camera as THREE.PerspectiveCamera).near = 1;
  (camera as THREE.PerspectiveCamera).far = 6000;
  camera.updateProjectionMatrix();
  return null;
};

/* ---------------- camera path */
const cameraAt = (p: PetaProps, t: number, h: Float32Array | null, scale: number) => {
  const sc = p.scenes;
  let i = 0;
  for (let k = sc.length - 1; k >= 0; k--) if (t >= sc[k].start) { i = k; break; }
  const point = (s: PetaScene) => new THREE.Vector3(
    (s.fokus.u - 0.5) * WORLD, heightAt(h, s.fokus.u, s.fokus.v, scale), (s.fokus.v - 0.5) * WORLD,
  );
  const cur = sc[i];
  const prev = i > 0 ? sc[i - 1] : { ...cur, jarak: Math.min(1.1, cur.jarak * 1.8) };
  const k = ease(Math.min(1, (t - cur.start) / 1.8));
  const target = point(prev).lerp(point(cur), k);
  const dist = (prev.jarak + (cur.jarak - prev.jarak) * k) * WORLD;
  const az = 0.35 + t * 0.035; // slow orbit
  const pitch = PITCH + (i === 0 ? (1 - k) * 0.25 : 0);
  const pos = new THREE.Vector3(
    target.x + Math.sin(az) * Math.cos(pitch) * dist,
    target.y + Math.sin(pitch) * dist,
    target.z + Math.cos(az) * Math.cos(pitch) * dist,
  );
  return { pos, target, i, k };
};

const project = (pt: THREE.Vector3, pos: THREE.Vector3, target: THREE.Vector3) => {
  const cam = new THREE.PerspectiveCamera(FOV, W / H, 1, 6000);
  cam.position.copy(pos);
  cam.lookAt(target);
  cam.updateMatrixWorld();
  const v = pt.clone().project(cam);
  return { x: (v.x * 0.5 + 0.5) * W, y: (-v.y * 0.5 + 0.5) * H, visible: v.z < 1 };
};

/* ---------------- overlays */
const PlaceLabel: React.FC<{ x: number; y: number; name: string; age: number }> = ({ x, y, name, age }) => {
  const { fps } = useVideoConfig();
  const s = spring({ frame: age - 20, fps, config: { damping: 12 } });
  const pulse = (age % 45) / 45;
  if (!name) return null;
  return (
    <div style={{ position: "absolute", left: x, top: y, transform: "translate(-50%, -100%)", display: "flex", flexDirection: "column", alignItems: "center" }}>
      <div style={{
        fontFamily: SANS, fontWeight: 700, fontSize: 34, color: "#fff", letterSpacing: 4, textTransform: "uppercase",
        textShadow: "0 2px 6px rgba(0,0,0,.8)", opacity: s, transform: `translateY(${(1 - s) * 20}px)`, whiteSpace: "nowrap",
      }}>{name}</div>
      <div style={{ width: 4, height: 90 * s, background: "linear-gradient(#fff, rgba(255,255,255,.4))", marginTop: 8 }} />
      <div style={{ position: "relative", width: 26, height: 26 }}>
        <div style={{ position: "absolute", inset: 0, borderRadius: 13, background: ACC, border: "4px solid #fff", transform: `scale(${s})` }} />
        <div style={{
          position: "absolute", left: 13 - 60 * pulse, top: 13 - 60 * pulse, width: 120 * pulse, height: 120 * pulse,
          borderRadius: "50%", border: `4px solid ${ACC}`, opacity: (1 - pulse) * s,
        }} />
      </div>
    </div>
  );
};

const Counter: React.FC<{ kicker: string; angka?: PetaScene["angka"]; age: number }> = ({ kicker, angka, age }) => {
  const { fps } = useVideoConfig();
  const s = spring({ frame: age - 6, fps, config: { damping: 14 } });
  if (!angka && !kicker) return null;
  const t = Math.min(1, Math.max(0, (age - 10) / 40));
  const val = angka ? angka.nilai * (1 - Math.pow(1 - t, 3)) : 0;
  const shown = angka ? (Number.isInteger(angka.nilai) ? Math.round(val).toLocaleString("id-ID") : val.toLocaleString("id-ID", { maximumFractionDigits: 1 })) : "";
  return (
    <AbsoluteFill style={{ top: 330, height: 260, alignItems: "center" }}>
      <div style={{ opacity: s, transform: `translateY(${(1 - s) * -20}px)`, textAlign: "center" }}>
        {kicker && <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 28, letterSpacing: 6, color: "#fff", textShadow: "0 2px 6px rgba(0,0,0,.7)" }}>{kicker.toUpperCase()}</div>}
        {angka && (
          <>
            <div style={{ fontFamily: MONO, fontWeight: 700, fontSize: 96, color: ACC, textShadow: "0 3px 10px rgba(0,0,0,.7)", lineHeight: 1.15 }}>
              {shown} <span style={{ fontSize: 64 }}>{angka.satuan}</span>
            </div>
            <div style={{ fontFamily: SANS, fontWeight: 500, fontSize: 30, color: "#fff", textShadow: "0 2px 6px rgba(0,0,0,.8)" }}>{angka.keterangan}</div>
          </>
        )}
      </div>
    </AbsoluteFill>
  );
};

const Subs: React.FC<{ words: Word[] }> = ({ words }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  let idx = -1;
  for (let i = 0; i < words.length; i++) if (words[i].start <= t) idx = i;
  if (idx < 0 || t > words[idx].end + 0.6) return null;
  const g0 = idx - (idx % 6);
  const group = words.slice(g0, g0 + 6);
  return (
    <AbsoluteFill style={{ top: 1180, height: 220, alignItems: "center", justifyContent: "center" }}>
      <div style={{ width: 920, display: "flex", flexWrap: "wrap", justifyContent: "center", lineHeight: 1.3 }}>
        {group.map((w, j) => (
          <span key={j} style={{
            fontFamily: SERIF, fontSize: 54, color: g0 + j === idx ? ACC : "#fff",
            textShadow: "0 2px 4px rgba(0,0,0,.9), 0 0 18px rgba(0,0,0,.6)", marginRight: 14,
          }}>{w.text}</span>
        ))}
      </div>
    </AbsoluteFill>
  );
};

const Cta: React.FC<{ handle: string; amp: number[]; from: number }> = ({ handle, amp, from }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: f, fps, config: { damping: 13 } });
  return (
    <AbsoluteFill style={{ background: `rgba(10,20,40,${0.45 * s})`, alignItems: "center", justifyContent: "center" }}>
      <div style={{ transform: `scale(${s})`, display: "flex", flexDirection: "column", alignItems: "center", gap: 18 }}>
        <div style={{ width: 260, height: 260, borderRadius: 130, background: "#FFC93C", overflow: "hidden", display: "flex", alignItems: "center", justifyContent: "center", border: "8px solid #fff" }}>
          <div style={{ marginTop: 40 }}><Diki pose="menyapa" talk={amp[from + f] ?? 0} height={260} since={0} /></div>
        </div>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 60, color: "#fff", textShadow: "0 3px 8px rgba(0,0,0,.6)" }}>{handle}</div>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 52, color: "#1F2A5C", background: ACC, borderRadius: 999, padding: "16px 60px" }}>+ Follow</div>
      </div>
    </AbsoluteFill>
  );
};

export const Peta: React.FC<PetaProps> = (p) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const heights = useBinary("work/height.bin");
  const tex = useTexture("work/texture.jpg");
  // hold the frame until WebGL has actually drawn (first frame of each render tab was blank otherwise)
  const [glHandle] = useState(() => delayRender("webgl ready"));
  const [glDone, setGlDone] = useState(false);
  const scale = (WORLD / p.areaSize) * EXAG;
  const cam = cameraAt(p, t, heights, scale);
  const sc = p.scenes[cam.i];
  const sceneFrom = Math.round(sc.start * fps);
  const pt = new THREE.Vector3((sc.fokus.u - 0.5) * WORLD, heightAt(heights, sc.fokus.u, sc.fokus.v, scale), (sc.fokus.v - 0.5) * WORLD);
  const lab = project(pt, cam.pos, cam.target);
  const last = p.scenes.length - 1;
  const ctaWord = p.words.findIndex((w) => /^follow/i.test(w.text) && w.start >= p.scenes[last].start);
  // tanpaCta: the talking closing bumper (pipeline/bumper.py) is appended after the render and asks for the follow itself
  const ctaFrom = p.tanpaCta ? Math.round(p.duration * fps) + 30 : Math.round((ctaWord >= 0 ? p.words[ctaWord].start : p.duration - 3) * fps);
  const titleS = spring({ frame: f - 4, fps, config: { damping: 14 } });
  const titleOut = interpolate(f, [70, 85], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ background: "linear-gradient(#9cc7e8, #dbe9f2 40%, #e8eef0)" }}>
      <style>{`
        @font-face { font-family: Poppins; font-weight: 500; src: url(${staticFile("fonts/Poppins-500.ttf")}); }
        @font-face { font-family: Poppins; font-weight: 700; src: url(${staticFile("fonts/Poppins-700.ttf")}); }
        @font-face { font-family: Poppins; font-weight: 800; src: url(${staticFile("fonts/Poppins-800.ttf")}); }
      `}</style>
      {heights && tex && (
        <ThreeCanvas
          width={W} height={H} gl={{ antialias: true, preserveDrawingBuffer: true }} camera={{ fov: FOV, near: 1, far: 6000 }}
          onCreated={() => {
            if (glDone) return;
            setGlDone(true);
            requestAnimationFrame(() => requestAnimationFrame(() => continueRender(glHandle)));
          }}
        >
          <CameraRig pos={cam.pos} target={cam.target} />
          <ambientLight intensity={1.1} />
          <directionalLight position={[-400, 600, -200]} intensity={2.2} />
          <fog attach="fog" args={["#cfe0ea", WORLD * 1.4, WORLD * 3]} />
          <Terrain heights={heights} scale={scale} tex={tex} />
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1, 0]}>
            <planeGeometry args={[WORLD * 8, WORLD * 8]} />
            <meshStandardMaterial color="#2f6d9a" roughness={0.6} />
          </mesh>
        </ThreeCanvas>
      )}
      {/* vignette */}
      <AbsoluteFill style={{ background: "linear-gradient(rgba(0,0,0,.35), rgba(0,0,0,0) 25%, rgba(0,0,0,0) 60%, rgba(0,0,0,.45))" }} />
      {f < ctaFrom && lab.visible && cam.k > 0.6 && <PlaceLabel x={lab.x} y={lab.y} name={sc.fokus.nama} age={f - sceneFrom} />}
      {f < ctaFrom && f > 80 && <Counter key={cam.i} kicker={sc.kicker} angka={sc.angka} age={f - sceneFrom} />}
      {f < 90 && (
        <AbsoluteFill style={{ top: 330, height: 300, alignItems: "center", opacity: titleOut }}>
          <div style={{ textAlign: "center", opacity: titleS, transform: `translateY(${(1 - titleS) * 30}px)`, maxWidth: 940 }}>
            {p.tanggal && <div style={{ fontFamily: MONO, fontSize: 34, color: ACC, textShadow: "0 2px 6px rgba(0,0,0,.7)" }}>{p.tanggal}</div>}
            <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 76, color: "#fff", textShadow: "0 3px 10px rgba(0,0,0,.8)", lineHeight: 1.15 }}>{p.title}</div>
          </div>
        </AbsoluteFill>
      )}
      <AbsoluteFill style={{ top: 170, height: 60, left: 50 }}>
        <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 26, color: "#fff", background: "rgba(31,42,92,.85)", borderRadius: 999, padding: "8px 22px", alignSelf: "flex-start" }}>Tau Dikit</div>
      </AbsoluteFill>
      <Subs words={p.words} />
      <AbsoluteFill style={{ top: 1880, height: 30, alignItems: "center" }}>
        <div style={{ fontFamily: SANS, fontSize: 16, color: "rgba(255,255,255,.75)" }}>{p.attribution}</div>
      </AbsoluteFill>
      <Sequence from={ctaFrom}>
        <Cta handle={p.handle} amp={p.amp} from={ctaFrom} />
      </Sequence>
      <Audio src={staticFile(p.audio)} />
      {p.music && <Audio src={staticFile(p.music)} volume={p.musicVolume} loop />}
    </AbsoluteFill>
  );
};
