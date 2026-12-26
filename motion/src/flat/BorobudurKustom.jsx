// More hand-drawn key scenes for the Borobudur video (flat style). Each fills the whole frame and animates over its
// own scene time; the master composition (Panjang.jsx) adds the subtitles, chapter pill and progress bar.
import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { Bayang, JudulDepan, Ruang } from "./Sinema";
import { Awan, BATA, BATU, BATU2, BATU3, BS, Candi, clamp, Diki, DS, EMAS, GELAP, H, K, KR, lerp, ORA, Palem, PJ, rng, sp, ss, Svg, T, TS, W } from "./Borobudur";

const Bukit = ({ cx, base, w, h, c = "#8C6A44" }) => <path d={`M${cx - w / 2} ${base}C${cx - w * 0.3} ${base - h} ${cx + w * 0.3} ${base - h} ${cx + w / 2} ${base}Z`} fill={c} />;

/* hill inside: a cutaway shows the natural hill wrapped in stone layers */
export const KBukit = () => {
  const f = useCurrentFrame();
  const potong = ss(10, 50, f), lapis = ss(40, 120, f);
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <Ruang palet="pasir" fx={960} fy={560} jauh="bukit" seed={21} />
      <Svg>
        <defs><clipPath id="kbk"><rect x="0" y="0" width="960" height="1080" /></clipPath><clipPath id="kbn"><rect x="960" y="0" width="960" height="1080" /></clipPath></defs>
        <Bayang cx={960} cy={902} rx={520} o={0.55} />
        <g>
          <g clipPath="url(#kbk)"><Candi cx={960} base={900} w={900} /></g>
          <g clipPath="url(#kbn)" opacity={1 - potong}><Candi cx={960} base={900} w={900} /></g>
          {/* cut the right half open */}
          <g opacity={potong}>
            {Array.from({ length: 7 }).map((_, i) => {
              const k = 1 - i * 0.12;
              const muncul = ss(40 + i * 10, 60 + i * 10, f);
              return <path key={i} d={`M960 900V${900 - 520 * k}C${960 + 140 * k} ${900 - 520 * k} ${960 + 300 * k} ${900 - 300 * k} ${960 + 450 * k} 900Z`} fill={i === 6 ? "#8C6A44" : i % 2 ? BATU2 : BATU} opacity={i === 6 ? 1 : muncul} />;
            })}
            <path d="M960 900V495C1010 495 1090 560 1160 680C1210 760 1250 840 1268 900Z" fill="#8C6A44" />
            <path d="M960 900V330" stroke={K} strokeWidth="6" strokeDasharray="18 12" />
          </g>
        </g>
        <g opacity={lapis}>
          <path d="M1120 720L1420 560" stroke={K} strokeWidth="5" /><circle cx="1120" cy="720" r="12" fill={K} />
          <rect x="1420" y="500" width="400" height="112" rx="18" fill="#fff" stroke={K} strokeWidth="5" />
          <text x="1450" y="548" fontFamily={PJ} fontWeight="800" fontSize="40" fill={K}>Bukit asli</text>
          <text x="1450" y="592" fontFamily={PJ} fontWeight="600" fontSize="30" fill="#6B4A3A">di dalam candi</text>
          <path d="M1300 860L1460 780" stroke={K} strokeWidth="5" /><circle cx="1300" cy="860" r="12" fill={K} />
          <rect x="1460" y="726" width="400" height="112" rx="18" fill={EMAS} stroke={K} strokeWidth="5" />
          <text x="1490" y="774" fontFamily={PJ} fontWeight="800" fontSize="40" fill={K}>Lapis batu</text>
          <text x="1490" y="818" fontFamily={PJ} fontWeight="600" fontSize="30" fill={K}>membungkus bukit</text>
        </g>
      </Svg>
      <Diki x={250} bawah={1050} t={520} pose="pikir" masuk={6} />
      <div style={{ position: "absolute", left: 0, top: 0, width: 1300, height: 560, background: "radial-gradient(ellipse at 0% 0%, rgba(0,0,0,.5), transparent 70%)" }} />
      <div style={{ opacity: ss(4, 20, f) }}><JudulDepan teks="Di dalamnya ada bukit" x={96} y={96} w={760} ukuran={96} /></div>
    </AbsoluteFill>
  );
};

/* andesite: blocks carried from the river Progo, with the volume counting up */
export const KAndesit = () => {
  const f = useCurrentFrame();
  const n = Math.round(lerp(0, 55000, ss(20, 110, f)));
  const r = rng(3);
  const balok = Array.from({ length: 22 }, (_, i) => ({ x: 980 + (i % 6) * 120 + (Math.floor(i / 6) % 2) * 60, y: 900 - Math.floor(i / 6) * 70, d: 10 + i * 4, c: r() }));
  return (
    <AbsoluteFill style={{ background: "#FFD79A", overflow: "hidden" }}>
      <Svg>
        <path d="M1100 700L1500 260L1550 276L1600 256L1980 700Z" fill="#A86D55" /><path d="M1550 276L1600 256L1980 700H1640L1580 470Z" fill="#8A5644" />
        <path d="M-20 700C400 650 1400 660 1940 700V1100H-20Z" fill="#7FA45A" />
        {/* river */}
        <path d={`M-20 820C200 780 420 860 640 820S900 760 940 780V1100H-20Z`} fill="#4AA3C8" />
        {[0, 1, 2, 3].map((i) => <path key={i} d={`M${(f * 3 + i * 260) % 1000 - 100} ${880 + i * 40}q30 -14 60 0t60 0`} stroke="#BFE7F5" strokeWidth="7" fill="none" strokeLinecap="round" />)}
        {balok.map((b, i) => {
          const m = clamp(sp(f, b.d, { damping: 14 }));
          return (
            <g key={i} transform={`translate(${b.x + (1 - m) * -600} ${b.y - (1 - m) * 120})`} opacity={clamp(m * 2)}>
              <rect x="0" y="0" width="110" height="64" fill={b.c > 0.5 ? "#6F6A66" : "#7D7873"} />
              <rect x="0" y="0" width="110" height="12" fill="#9B958F" />
              <rect x="80" y="0" width="30" height="64" fill="#5D5854" />
            </g>
          );
        })}
      </Svg>
      <T x={96} y={92} s={40} w={700} c="#fff" style={{ ...BS, background: BATA, padding: "14px 26px 17px", borderRadius: 14 }}>Batu andesit · Sungai Progo</T>
      <T x={96} y={196} s={150} c={K} style={{ ...TS, letterSpacing: -4, fontVariantNumeric: "tabular-nums" }}>{n.toLocaleString("id-ID")}</T>
      <T x={104} y={360} s={52} w={700} c={K}>meter kubik batu</T>
    </AbsoluteFill>
  );
};

/* reliefs: carved scenes run across many stones, carved after the stones were placed */
export const KRelief = () => {
  const f = useCurrentFrame();
  const pahat = ss(20, 140, f);
  const kolom = 9, baris = 4, bw = 1500 / kolom, bh = 520 / baris;
  return (
    <AbsoluteFill style={{ background: "#3B2E2A", overflow: "hidden" }}>
      <Svg>
        <defs><clipPath id="relief"><rect x="210" y="260" width="1500" height="520" /></clipPath></defs>
        <rect x="210" y="260" width="1500" height="520" fill={BATU} />
        {Array.from({ length: baris }).map((_, j) => Array.from({ length: kolom }).map((__, i) => (
          <rect key={`${i}-${j}`} x={210 + i * bw + (j % 2) * bw / 2} y={260 + j * bh} width={bw} height={bh} fill="none" stroke={BATU2} strokeWidth="4" />
        )))}
        <g clipPath="url(#relief)">
          <rect x="210" y="260" width={1500 * pahat} height="520" fill="#000" opacity=".0" />
          <g stroke={GELAP} strokeWidth="10" fill="none" strokeLinecap="round" strokeLinejoin="round" opacity=".85">
            <path d="M260 700C360 600 420 640 520 560S700 460 820 540S1000 680 1120 560S1360 420 1480 520S1640 640 1680 600" pathLength="1" strokeDasharray="1" strokeDashoffset={1 - pahat} />
            {[380, 640, 900, 1160, 1420].map((x, i) => (
              <g key={i} opacity={ss(30 + i * 20, 50 + i * 20, f)}>
                <circle cx={x} cy="380" r="34" /><path d={`M${x} 414V520M${x - 50} 460H${x + 50}M${x} 520L${x - 40} 610M${x} 520L${x + 40} 610`} />
              </g>
            ))}
          </g>
        </g>
        <rect x="210" y="260" width="1500" height="520" fill="none" stroke={BATU3} strokeWidth="10" />
      </Svg>
      <T x={210} y={110} s={92} c={KR} style={{ letterSpacing: -3 }}>2.672 panel relief</T>
      <T x={210} y={830} s={40} w={600} c={EMAS}>Dipahat setelah batunya terpasang, jadi gambarnya menyambung</T>
    </AbsoluteFill>
  );
};

/* the hidden foot: extra stones cover the original base with its reliefs; only the southeast corner stays open */
export const KKaki = () => {
  const f = useCurrentFrame();
  const buka = ss(30, 90, f);
  return (
    <AbsoluteFill style={{ background: "#FFE3B0", overflow: "hidden" }}>
      <Svg>
        <path d="M-20 860H1940V1100H-20Z" fill="#7FA45A" />
        <rect x="260" y="380" width="1400" height="480" fill={BATU} /><rect x="960" y="380" width="700" height="480" fill={BATU2} />
        {/* original foot reliefs */}
        <g>
          <rect x="300" y="640" width="1320" height="170" fill="#C8B89F" />
          {Array.from({ length: 8 }).map((_, i) => <rect key={i} x={320 + i * 162} y="660" width="140" height="130" fill="none" stroke={GELAP} strokeWidth="5" />)}
          {Array.from({ length: 8 }).map((_, i) => <g key={i} stroke={GELAP} strokeWidth="5" fill="none"><circle cx={390 + i * 162} cy="700" r="14" /><path d={`M${390 + i * 162} 714V760M${370 + i * 162} 735H${410 + i * 162}`} /></g>)}
        </g>
        {/* covering stones slide away at the corner */}
        <path d={`M260 620H1660V860H260Z`} fill={BATU3} opacity={1} />
        <path d={`M${lerp(1660, 1300, buka)} 620H1660V860H${lerp(1660, 1300, buka)}Z`} fill="none" />
        <g transform={`translate(0 0)`}>
          <path d={`M1300 620H1660V860H1300Z`} fill="#FFE3B0" opacity={buka} />
          <g opacity={buka}>
            <rect x="1310" y="640" width="340" height="170" fill="#C8B89F" />
            {[0, 1].map((i) => <rect key={i} x={1326 + i * 162} y="660" width="140" height="130" fill="none" stroke={GELAP} strokeWidth="5" />)}
            {[0, 1].map((i) => <g key={i} stroke={GELAP} strokeWidth="5" fill="none"><circle cx={1396 + i * 162} cy="700" r="14" /><path d={`M${1396 + i * 162} 714V760M${1376 + i * 162} 735H${1416 + i * 162}`} /></g>)}
          </g>
        </g>
        {Array.from({ length: 12 }).map((_, i) => <path key={i} d={`M${260 + i * 104} 620V860`} stroke={BATU2} strokeWidth="3" opacity={i * 104 + 260 < 1300 ? 1 : 1 - buka} />)}
        <g opacity={ss(80, 100, f)}>
          <path d="M1480 600L1560 470" stroke={K} strokeWidth="5" />
          <rect x="1380" y="380" width="480" height="96" rx="18" fill={EMAS} stroke={K} strokeWidth="5" />
          <text x="1410" y="440" fontFamily={PJ} fontWeight="800" fontSize="36" fill={K}>Sudut tenggara, terbuka</text>
        </g>
      </Svg>
      <T x={96} y={96} s={96} c={K} style={{ ...TS, letterSpacing: -3 }}>{"Kaki yang\ndisembunyikan"}</T>
      <T x={300} y={890} s={40} w={700} c={K}>160 panel relief Karmawibhangga</T>
    </AbsoluteFill>
  );
};

/* abandoned: ash falls and the jungle grows over the temple */
export const KAbu = () => {
  const f = useCurrentFrame();
  const tutup = ss(20, 200, f);
  const r = rng(11);
  const abu = Array.from({ length: 90 }, () => [r() * W, r() * H, 1 + r() * 2]);
  return (
    <AbsoluteFill style={{ background: "#B9A68C", overflow: "hidden" }}>
      <Svg>
        <path d="M1180 760L1560 300L1610 316L1660 296L2000 760Z" fill="#6E5446" />
        {[[1630, 250, 60], [1600, 170, 80], [1680, 100, 100], [1580, 40, 110]].map(([a, b, rr], i) => <circle key={i} cx={a + Math.sin(f / 20 + i) * 10} cy={b - f * 0.1} r={rr} fill="#7A6A5C" opacity=".85" />)}
        <path d="M-20 800C400 760 1500 760 1940 800V1100H-20Z" fill="#6F7E4A" />
        <Candi cx={820} base={860} w={820} />
        <path d={`M300 860C380 ${860 - 260 * tutup} 1260 ${860 - 300 * tutup} 1340 860Z`} fill="#9E8D76" />
        {Array.from({ length: 9 }).map((_, i) => {
          const m = ss(40 + i * 14, 90 + i * 14, f);
          const x = 360 + i * 115;
          return <g key={i} transform={`translate(${x} ${860 - 180 * tutup}) scale(${0.3 + 0.7 * m})`} opacity={m}>
            <rect x="-10" y="-10" width="20" height="120" fill="#5A3B2A" />
            <circle cx="0" cy="-40" r="70" fill={i % 2 ? "#4F7A35" : "#3F6A2C"} /><circle cx="-40" cy="-10" r="50" fill="#5E8A3E" />
          </g>;
        })}
        {abu.map(([x, y, v], i) => <circle key={i} cx={x + Math.sin(f / 30 + i) * 20} cy={(y + f * v) % H} r={3 + (i % 3)} fill="#E8E0D2" opacity=".6" />)}
      </Svg>
      <T x={96} y={92} s={40} w={700} c="#fff" style={{ ...BS, background: K, padding: "14px 26px 17px", borderRadius: 14 }}>Berabad-abad kemudian</T>
      <T x={96} y={196} s={96} c={KR} style={{ letterSpacing: -3, textShadow: "0 6px 16px rgba(0,0,0,.35)" }}>{"Tertimbun abu\ndan hutan"}</T>
    </AbsoluteFill>
  );
};

/* found again in 1814: trees cut, the temple comes out of the jungle */
export const KPenemuan = () => {
  const f = useCurrentFrame();
  const buka = ss(20, 200, f);
  return (
    <AbsoluteFill style={{ background: "#FFD79A", overflow: "hidden" }}>
      <Svg>
        {[520, 400].map((r, i) => <circle key={i} cx="1500" cy="320" r={r} fill={["#FFE0AE", "#FFE9C4"][i]} />)}
        <path d="M-20 820C400 780 1500 780 1940 820V1100H-20Z" fill="#7FA45A" />
        <Candi cx={1080} base={860} w={760} />
        {Array.from({ length: 12 }).map((_, i) => {
          const x = 720 + (i % 6) * 140, y = 860 - Math.floor(i / 6) * 160;
          const tebang = ss(20 + i * 12, 40 + i * 12, f);
          return <g key={i} transform={`translate(${x} ${y}) rotate(${tebang * (i % 2 ? 80 : -80)})`} opacity={1 - tebang * 0.9}>
            <rect x="-12" y="-150" width="24" height="150" fill="#5A3B2A" />
            <circle cx="0" cy="-190" r="80" fill={i % 2 ? "#4F7A35" : "#3F6A2C"} />
          </g>;
        })}
        {[0, 1, 2, 3, 4].map((i) => (
          <g key={i} transform={`translate(${560 + i * 70} ${880 + (i % 2) * 20})`}>
            <circle cx="0" cy="-92" r="18" fill="#5A3328" /><rect x="-16" y="-72" width="32" height="56" rx="10" fill={i % 2 ? "#E9B878" : "#C9402E"} />
            <rect x="-14" y="-18" width="10" height="34" fill="#3A2A20" /><rect x="4" y="-18" width="10" height="34" fill="#3A2A20" />
            <path d={`M14 -60L${38 + Math.sin(f / 4 + i) * 10} -96`} stroke="#3A2A20" strokeWidth="6" />
          </g>
        ))}
      </Svg>
      <T x={96} y={92} s={40} w={700} c="#fff" style={{ ...BS, background: BATA, padding: "14px 26px 17px", borderRadius: 14 }}>1814 · Hermann Cornelius</T>
      <T x={96} y={196} s={96} c={K} style={{ ...TS, letterSpacing: -3 }}>{"200 pekerja\nmembuka hutan"}</T>
    </AbsoluteFill>
  );
};

/* the UNESCO restoration: stones taken down, numbered and set back */
export const KPemugaran = () => {
  const f = useCurrentFrame();
  const n = Math.round(lerp(0, 1000000, ss(20, 140, f)));
  return (
    <AbsoluteFill style={{ background: "#0E5A66", overflow: "hidden" }}>
      <Svg>
        <path d="M-20 820H1940V1100H-20Z" fill="#0B4652" />
        {Array.from({ length: 30 }).map((_, i) => {
          const m = clamp(sp(f, 10 + i * 4, { damping: 15 }));
          const x = 120 + (i % 10) * 170, y = 860 + Math.floor(i / 10) * 70;
          return <g key={i} opacity={m} transform={`translate(${x} ${y - (1 - m) * 80})`}>
            <rect width="150" height="58" fill={BATU} /><rect x="110" width="40" height="58" fill={BATU2} />
            <text x="55" y="40" textAnchor="middle" fontFamily="Share Tech Mono" fontSize="28" fill="#fff">{`${String.fromCharCode(65 + (i % 5))}${100 + i * 7}`}</text>
          </g>;
        })}
        {/* crane */}
        <g stroke="#FFC94A" strokeWidth="14" fill="none"><path d="M1600 820V200H1000M1600 260L1300 200" /><path d={`M1100 200V${300 + Math.sin(f / 20) * 30}`} strokeWidth="5" /></g>
        <rect x="1060" y={300 + Math.sin(f / 20) * 30} width="90" height="50" fill={BATU} />
      </Svg>
      <T x={96} y={92} s={40} w={700} c={K} style={{ ...BS, background: EMAS, padding: "14px 26px 17px", borderRadius: 14 }}>UNESCO · 1973-1983</T>
      <T x={96} y={196} s={130} c="#EAFBF8" style={{ letterSpacing: -4, fontVariantNumeric: "tabular-nums" }}>{n.toLocaleString("id-ID")}+</T>
      <T x={104} y={340} s={48} w={700} c="#8FD6D0">batu dibongkar, diberi kode, dipasang lagi</T>
    </AbsoluteFill>
  );
};
