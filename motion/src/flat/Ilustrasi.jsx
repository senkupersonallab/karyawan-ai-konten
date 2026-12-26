// Reusable animated flat illustrations for the long videos. A "teks" scene with a latar draws one of these as its
// whole background and puts its title in a card at the top left, so the drawings keep the top-left area light.
import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { Awan, BATA, BATU, BATU2, BATU3, Bel, Candi, clamp, Diki, EMAS, GELAP, K, KR, lerp, ORA, Palem, rng, sp, ss, Svg } from "./Borobudur";

const KULIT = "#B9784E", RAMBUT = "#2B1B24";
// a simple flat person: x,y = feet; ayun swings arms/legs (0..1 phase), bawa draws a stone on the head
export const Orang = ({ x, y, s = 1, baju = BATA, ayun = 0, bawa = false, palu = 0, balik = false }) => {
  const a = Math.sin(ayun * 6.283) * 18;
  return (
    <g transform={`translate(${x} ${y}) scale(${balik ? -s : s} ${s})`}>
      <line x1="-8" y1="-70" x2={-10 - a * 0.4} y2="0" stroke={RAMBUT} strokeWidth="11" strokeLinecap="round" />
      <line x1="8" y1="-70" x2={10 + a * 0.4} y2="0" stroke={RAMBUT} strokeWidth="11" strokeLinecap="round" />
      <rect x="-22" y="-150" width="44" height="86" rx="18" fill={baju} />
      {bawa ? (
        <>
          <line x1="-14" y1="-138" x2="-26" y2="-196" stroke={KULIT} strokeWidth="10" strokeLinecap="round" />
          <line x1="14" y1="-138" x2="26" y2="-196" stroke={KULIT} strokeWidth="10" strokeLinecap="round" />
          <rect x="-44" y="-230" width="88" height="40" rx="5" fill={BATU} stroke={BATU2} strokeWidth="4" />
        </>
      ) : (
        <>
          <line x1="-16" y1="-138" x2={-30 + a * 0.6} y2="-86" stroke={KULIT} strokeWidth="10" strokeLinecap="round" />
          <line x1="16" y1="-138" x2={palu ? 50 : 30 - a * 0.6} y2={palu ? -150 - palu * 40 : -86} stroke={KULIT} strokeWidth="10" strokeLinecap="round" />
          {palu ? <rect x="40" y={-178 - palu * 40} width="34" height="20" rx="4" fill={GELAP} /> : null}
        </>
      )}
      <circle cx="0" cy="-172" r="22" fill={KULIT} />
      <path d="M-24 -176C-22 -204 22 -204 24 -176C14 -186 -14 -186 -24 -176Z" fill={RAMBUT} />
    </g>
  );
};

const Langit = ({ atas = "#FFE3B0", bawah = "#FFF1D6" }) => (
  <defs>
    <linearGradient id="langit" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={atas} /><stop offset="1" stopColor={bawah} /></linearGradient>
  </defs>
);


/* ---------- a full layered landscape behind text, numbers, lists and timelines (ojan 26 Des: code scenes must not look
   empty): sky gradient, sun with glow and rays, drifting clouds, three mountain ranges with haze, a volcano, mist, rice
   terraces, a far temple, birds and swaying palms in front. tema: pagi, senja, malam, hijau ---------- */
const TEMA = {
  pagi: { langit: ["#F6D9A8", "#FCE9C6", "#FFF4DE"], gunung: ["#C7A98B", "#A88A70", "#7E6A55"], tanah: "#8DA35E", depan: "#4F6B3A", matahari: "#FFF6E0" },
  senja: { langit: ["#E8875A", "#F4B27A", "#FBD9A4"], gunung: ["#B0705A", "#8C5446", "#5E3B33"], tanah: "#6E6A3E", depan: "#3B3326", matahari: "#FFE2A8" },
  malam: { langit: ["#13324A", "#1E4A63", "#2F6A7A"], gunung: ["#2C4B5C", "#213B4A", "#162B37"], tanah: "#1F3A33", depan: "#0F2324", matahari: "#F4F1DC" },
  hijau: { langit: ["#BFE0D6", "#DCEFE3", "#F3F7E8"], gunung: ["#8FB3A1", "#6D9483", "#4C7465"], tanah: "#7FA45A", depan: "#3E5E36", matahari: "#FFFBEA" },
};
export const Panggung = ({ tema = "pagi", candi = true, kiri = false }) => {
  const f = useCurrentFrame();
  const t = TEMA[tema] || TEMA.pagi;
  const id = `pg-${tema}`;
  const r = rng(tema.length * 13 + 1);
  const awan = Array.from({ length: 6 }).map((_, i) => [r() * 2200, 90 + r() * 260, 0.6 + r() * 0.9, 0.15 + r() * 0.25]);
  const sx = kiri ? 1480 : 1450, sy = tema === "malam" ? 220 : 300;
  const goyang = (a) => Math.sin(f / 28 + a) * 1.6;
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <Svg>
        <defs>
          <linearGradient id={`${id}-l`} x1="0" y1="0" x2="0" y2="1">{t.langit.map((c, i) => <stop key={i} offset={i / 2} stopColor={c} />)}</linearGradient>
          <radialGradient id={`${id}-m`}><stop offset="0" stopColor={t.matahari} stopOpacity=".95" /><stop offset=".35" stopColor={t.matahari} stopOpacity=".35" /><stop offset="1" stopColor={t.matahari} stopOpacity="0" /></radialGradient>
          {t.gunung.map((c, i) => (
            <linearGradient key={i} id={`${id}-g${i}`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={c} /><stop offset="1" stopColor={t.langit[2]} stopOpacity={0.55 - i * 0.18} /></linearGradient>
          ))}
          <linearGradient id={`${id}-k`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={t.langit[2]} stopOpacity="0" /><stop offset="1" stopColor={t.langit[2]} stopOpacity=".75" /></linearGradient>
        </defs>
        <rect width="1920" height="1080" fill={`url(#${id}-l)`} />
        {tema === "malam" && Array.from({ length: 70 }).map((_, i) => <circle key={i} cx={(i * 389) % 1920} cy={(i * 211) % 560} r={1 + (i % 3)} fill="#fff" opacity={0.3 + 0.5 * Math.abs(Math.sin(f / 20 + i))} />)}
        <circle cx={sx} cy={sy} r="420" fill={`url(#${id}-m)`} />
        <circle cx={sx} cy={sy} r={tema === "malam" ? 70 : 105} fill={t.matahari} />
        {tema !== "malam" && Array.from({ length: 14 }).map((_, i) => { const a = i / 14 * 6.283 + f * 0.0025; return <path key={i} d={`M${sx} ${sy}L${sx + 2200 * Math.cos(a)} ${sy + 2200 * Math.sin(a)}L${sx + 2200 * Math.cos(a + 0.09)} ${sy + 2200 * Math.sin(a + 0.09)}Z`} fill={t.matahari} opacity=".09" />; })}
        {awan.map(([x, y, k, o], i) => { const xx = ((x + f * (0.25 + k * 0.3)) % 2400) - 300; return <g key={i} opacity={o + 0.35} transform={`translate(${xx} ${y}) scale(${k})`}><ellipse cx="0" cy="0" rx="150" ry="34" fill="#fff" /><ellipse cx="-60" cy="-22" rx="80" ry="40" fill="#fff" /><ellipse cx="50" cy="-30" rx="95" ry="48" fill="#fff" /></g>; })}
        {Array.from({ length: 5 }).map((_, i) => { const x = ((f * 2.2 + i * 90) % 2300) - 200, y = 330 + i * 22 + Math.sin(f / 7 + i) * 6; return <path key={i} d={`M${x} ${y}q14 -12 28 0q14 -12 28 0`} stroke={tema === "malam" ? "#cfe" : "#5A3A2A"} strokeWidth="4" fill="none" opacity=".55" />; })}
        <path d="M-40 760L180 600L340 650L560 520L760 640L980 560L1180 660L1380 540L1560 620L1760 520L1960 600V1100H-40Z" fill={`url(#${id}-g0)`} />
        <path d={`M${kiri ? 1080 : 380} 820L${kiri ? 1420 : 720} 470L${kiri ? 1500 : 800} 460L${kiri ? 1880 : 1180} 820Z`} fill={`url(#${id}-g1)`} />
        <path d={`M${kiri ? 1420 : 720} 470Q${kiri ? 1460 : 760} 440 ${kiri ? 1500 : 800} 460`} stroke={t.matahari} strokeWidth="6" fill="none" opacity=".5" />
        {Array.from({ length: 4 }).map((_, i) => { const tt = ((f / 140 + i / 4) % 1); return <circle key={i} cx={(kiri ? 1460 : 760) + Math.sin(i * 2 + f / 50) * 40 * tt} cy={455 - tt * 220} r={24 + tt * 60} fill={t.gunung[0]} opacity={(1 - tt) * 0.35} />; })}
        <path d="M-40 860C200 780 420 800 640 760C900 720 1100 800 1360 770C1600 740 1780 790 1960 760V1100H-40Z" fill={`url(#${id}-g2)`} />
        {candi && <g opacity=".85"><Candi cx={kiri ? 560 : 1360} base={800} w={300} /></g>}
        {[0, 1].map((i) => { const x = ((f * (0.8 + i * 0.4) + i * 900) % 3000) - 1000; return <ellipse key={i} cx={x} cy={800 + i * 40} rx="900" ry="60" fill="#fff" opacity={tema === "malam" ? 0.06 : 0.22} />; })}
        <rect y="700" width="1920" height="380" fill={`url(#${id}-k)`} />
        <path d="M-40 930C400 880 900 900 1300 880C1600 868 1800 890 1960 880V1100H-40Z" fill={t.tanah} />
        {Array.from({ length: 6 }).map((_, i) => <path key={i} d={`M-40 ${950 + i * 24}C500 ${930 + i * 22} 1200 ${945 + i * 23} 1960 ${935 + i * 24}`} stroke={t.depan} strokeWidth="3" fill="none" opacity=".35" />)}
        <path d="M-40 1010C500 990 1400 1000 1960 990V1100H-40Z" fill={t.depan} />
        <g transform={`rotate(${goyang(0)} 120 1080)`}><Palem x={120} y={1090} s={1.6} /></g>
        <g transform={`rotate(${goyang(1.5)} 300 1080)`}><Palem x={300} y={1100} s={1.15} /></g>
        <g transform={`rotate(${goyang(2.3)} 1820 1080)`}><Palem x={1820} y={1100} s={1.4} /></g>
        {Array.from({ length: 9 }).map((_, i) => { const x = 40 + i * 230 + (i % 2) * 60, h = 40 + (i % 3) * 22; return <path key={i} d={`M${x} 1080Q${x - 20 + goyang(i) * 4} ${1080 - h} ${x - 8} ${1080 - h * 1.6}M${x} 1080Q${x + 16 + goyang(i) * 4} ${1080 - h} ${x + 30} ${1080 - h * 1.4}`} stroke={t.depan} strokeWidth="9" fill="none" strokeLinecap="round" />; })}
      </Svg>
    </AbsoluteFill>
  );
};

/* Borobudur far away at sunrise, birds crossing */
const CandiJauh = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ background: "#FFD79A", overflow: "hidden" }}>
      <Panggung tema="pagi" candi={false} />
      <Svg>
        <circle cx="1400" cy={620 - ss(0, 120, f) * 160} r="170" fill="#FFF1D6" opacity=".9" />
        <path d="M600 860L980 470L1300 860Z" fill="#C98E62" opacity=".55" />
        <path d="M1150 860L1560 420L1980 860Z" fill="#B97E58" opacity=".55" />
        <path d="M-20 880C500 800 1400 800 1940 880V1100H-20Z" fill="#6E9450" />
        <Candi cx={1300} base={880} w={720} />
        {Array.from({ length: 5 }).map((_, i) => { const x = ((f * 4 + i * 160) % 2200) - 200, y = 260 + i * 34 + Math.sin(f / 6 + i) * 10; return <path key={i} d={`M${x} ${y}q18 -16 36 0q18 -16 36 0`} stroke={K} strokeWidth="5" fill="none" opacity=".6" />; })}
        <Palem x={260} y={890} s={1.1} r={Math.sin(f / 20) * 2} />
        <Palem x={420} y={900} s={0.8} r={Math.sin(f / 22 + 1) * 2} />
      </Svg>
    </AbsoluteFill>
  );
};

/* round terrace: bell stupas, the middle one opens to show a seated Buddha */
const Stupa = () => {
  const f = useCurrentFrame();
  const buka = ss(30, 70, f);
  return (
    <AbsoluteFill style={{ background: "#FFE3B0", overflow: "hidden" }}>
      <Panggung tema="pagi" candi={false} />
      <Svg>
        {Array.from({ length: 12 }).map((_, i) => <path key={i} d={`M1280 -50L${1280 + 1600 * Math.cos(i / 12 * 3.14 + 0.1)} ${-50 + 1600 * Math.sin(i / 12 * 3.14 + 0.1)}L${1280 + 1600 * Math.cos(i / 12 * 3.14 + 0.18)} ${-50 + 1600 * Math.sin(i / 12 * 3.14 + 0.18)}Z`} fill="#fff" opacity=".25" />)}
        <path d="M-20 860H1940V1100H-20Z" fill={BATU2} />
        <path d="M-20 820H1940V870H-20Z" fill={BATU} />
        {[620, 900, 1640].map((x, i) => <Bel key={i} x={x} yb={830} s={1.5} />)}
        <g transform={`translate(1270 830)`}>
          <path d="M-190 0C-190 -150 -120 -250 0 -260C120 -250 190 -150 190 0Z" fill={BATU} />
          <g opacity={buka}>
            <path d="M-120 -10C-120 -110 -70 -180 0 -186C70 -180 120 -110 120 -10Z" fill="#5E5146" />
            <ellipse cx="0" cy="-30" rx="80" ry="26" fill={BATU3} />
            <path d="M-56 -40C-56 -90 -30 -110 0 -112C30 -110 56 -90 56 -40Z" fill={BATU3} />
            <circle cx="0" cy="-132" r="26" fill={BATU3} />
            <circle cx="0" cy="-160" r="10" fill={BATU3} />
          </g>
          {Array.from({ length: 5 }).map((_, i) => <rect key={i} x={-150 + i * 62} y={-170 + Math.abs(i - 2) * 26} width="34" height="34" fill="#5E5146" transform={`rotate(45 ${-133 + i * 62} ${-153 + Math.abs(i - 2) * 26})`} opacity={1 - buka} />)}
          <rect x="-24" y="-330" width="48" height="80" fill={BATU} />
        </g>
      </Svg>
    </AbsoluteFill>
  );
};

/* corridor between relief walls, the camera walks forward past carved panels */
const Lorong = () => {
  const f = useCurrentFrame();
  const maju = (f * 5) % 360;
  // a point on the left (s=-1) or right wall at depth k (0 far .. 1 near) and height v (0 top .. 1 bottom of the wall)
  const titik = (sisi, k, v) => {
    const x = sisi < 0 ? lerp(690, 0, k) : lerp(1230, 1920, k);
    return [x, lerp(lerp(420, 0, k), lerp(640, 1080, k), v)];
  };
  const quad = (sisi, k1, k2, v1, v2) => [titik(sisi, k1, v1), titik(sisi, k2, v1), titik(sisi, k2, v2), titik(sisi, k1, v2)].map((q) => q.join(" ")).join("L");
  return (
    <AbsoluteFill style={{ background: "#FFF1D6", overflow: "hidden" }}>
      <Svg>
        <path d="M0 0H1920L1230 420H690Z" fill="#FFE3B0" />
        <path d="M690 640H1230L1920 1080H0Z" fill={BATU2} />
        <path d="M0 0L690 420V640L0 1080Z" fill={BATU} />
        <path d="M1920 0L1230 420V640L1920 1080Z" fill={BATU} />
        {[-1, 1].map((sisi) => [0.24, 0.7].map((v) => <path key={`${sisi}${v}`} d={`M${quad(sisi, 0, 1, v, v + 0.03)}Z`} fill={BATU2} />))}
        {Array.from({ length: 7 }).flatMap((_, i) => {
          const t = ((i * 360 + maju) % 2520) / 2520, k1 = t * t, k2 = Math.min(1.2, (t + 0.11) * (t + 0.11));
          return [-1, 1].map((sisi) => {
            const [cx, cy] = titik(sisi, (k1 + k2) / 2, 0.47), sk = 0.2 + k1 * 1.6;
            return (
              <g key={`${i}${sisi}`} opacity={clamp(t * 5)}>
                <path d={`M${quad(sisi, k1, k2, 0.3, 0.66)}Z`} fill={BATU3} stroke={GELAP} strokeWidth={1 + k1 * 5} />
                <g transform={`translate(${cx} ${cy}) scale(${sk})`} stroke={GELAP} strokeWidth="5" fill="none" strokeLinecap="round">
                  <circle cx="-30" cy="-40" r="14" /><path d="M-30 -26V20M-50 -6H-10M-30 20L-44 50M-30 20L-16 50" />
                  <circle cx="30" cy="-34" r="12" /><path d="M30 -22V22M14 0H46M30 22L18 50M30 22L42 50" />
                </g>
              </g>
            );
          });
        })}
      </Svg>
    </AbsoluteFill>
  );
};

/* a carver at work: hammer, chisel, flying chips */
const Pahat = () => {
  const f = useCurrentFrame();
  const ketuk = Math.abs(Math.sin(f / 5));
  const r = rng(Math.floor(f / 10));
  return (
    <AbsoluteFill style={{ background: "#FFD79A", overflow: "hidden" }}>
      <Svg>
        <path d="M-20 900H1940V1100H-20Z" fill="#C98E62" />
        <rect x="1040" y="380" width="620" height="520" fill={BATU} stroke={BATU2} strokeWidth="8" />
        {[0, 1, 2].map((i) => <line key={i} x1="1040" y1={553 + i * 173} x2="1660" y2={553 + i * 173} stroke={BATU2} strokeWidth="5" />)}
        <g opacity={ss(10, 120, f)} stroke={GELAP} strokeWidth="7" fill="none" strokeLinecap="round">
          <circle cx="1300" cy="520" r="38" /><path d="M1300 558V680M1250 610H1350M1300 680L1260 760M1300 680L1340 760" />
          <path d="M1420 760C1460 640 1540 600 1600 640" />
        </g>
        <Orang x={900} y={900} s={2.1} baju={ORA} palu={ketuk} />
        {Array.from({ length: 6 }).map((_, i) => { const t = (f % 10) / 10; return <rect key={i} x={1050 + t * (40 + r() * 120)} y={560 - t * (60 + r() * 80) + t * t * 160} width="10" height="10" fill={BATU3} opacity={1 - t} />; })}
      </Svg>
    </AbsoluteFill>
  );
};

/* a line of workers carrying stones up a ramp */
const Pekerja = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ background: "#FFE3B0", overflow: "hidden" }}>
      <Svg>
        <circle cx="1650" cy="230" r="120" fill="#FFF1D6" />
        <path d="M-20 900H1940V1100H-20Z" fill="#7FA45A" />
        <path d="M300 900L1500 560H1940V900Z" fill="#C98E62" />
        <path d="M1500 560H1940V900H1500Z" fill={BATU} />
        {[0, 1, 2, 3].map((i) => <rect key={i} x={1520 + i * 100} y={470} width="90" height="90" fill={BATU3} stroke={BATU2} strokeWidth="5" />)}
        {Array.from({ length: 7 }).map((_, i) => {
          const p = ((f * 0.004 + i / 7) % 1), x = lerp(260, 1480, p), y = lerp(900, 562, clamp((x - 300) / 1200));
          return <Orang key={i} x={x} y={y} s={1.1} baju={[BATA, ORA, "#0E5A66"][i % 3]} ayun={f / 22 + i * 0.3} bawa />;
        })}
      </Svg>
    </AbsoluteFill>
  );
};

/* rain on the terraces, water running down channels */
const Hujan = () => {
  const f = useCurrentFrame();
  const r = rng(3);
  const tetes = Array.from({ length: 120 }).map(() => [r() * 2100, r() * 1100, 30 + r() * 30]);
  return (
    <AbsoluteFill style={{ background: "#3D4F6B", overflow: "hidden" }}>
      <Panggung tema="malam" candi={false} />
      <Svg>
        <Awan x={300} y={130} k={1.6} c="#5D6E8A" /><Awan x={1100} y={90} k={2} c="#56677F" />
        {[0, 1, 2, 3].map((i) => <rect key={i} x={700 + i * 90} y={500 + i * 110} width={1400 - i * 180} height="110" fill={i % 2 ? BATU2 : BATU} />)}
        {[0, 1, 2].map((i) => <path key={i} d={`M${700 + i * 90} ${560 + i * 110}h-60`} stroke="#8FD3FF" strokeWidth="14" strokeLinecap="round" strokeDasharray="20 20" strokeDashoffset={-f * 4} />)}
        {tetes.map(([x, y, l], i) => { const yy = (y + f * 28) % 1150 - 50; return <line key={i} x1={x - yy * 0.15} y1={yy} x2={x - yy * 0.15 - 6} y2={yy + l} stroke="#CFE6FF" strokeWidth="3" opacity=".55" />; })}
      </Svg>
    </AbsoluteFill>
  );
};

/* a volcano erupting, ash clouds rolling */
const Gunung = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ background: "#E8C59A", overflow: "hidden" }}>
      <Svg>
        {Array.from({ length: 9 }).map((_, i) => { const t = ((f / 90 + i / 9) % 1); return <circle key={i} cx={1340 + Math.sin(i * 2.1) * 140 * t} cy={420 - t * 420} r={70 + t * 170} fill={i % 2 ? "#8C7D70" : "#A39283"} opacity={0.9 - t * 0.6} />; })}
        <path d="M760 920L1240 400H1440L1940 920Z" fill="#7C5A44" />
        <path d="M1240 400H1440L1400 470C1380 440 1300 440 1280 470Z" fill="#E2552E" opacity={0.6 + Math.sin(f / 4) * 0.3} />
        <path d="M1290 440C1300 560 1250 640 1220 760" stroke="#E2552E" strokeWidth="18" fill="none" strokeDasharray="900" strokeDashoffset={900 - ss(10, 90, f) * 900} strokeLinecap="round" />
        <path d="M-20 900C500 860 1400 880 1940 900V1100H-20Z" fill="#8D8A5C" />
        {Array.from({ length: 40 }).map((_, i) => { const r = rng(i)(); const y = (r * 1100 + f * 3) % 1100; return <circle key={i} cx={(i * 53) % 1920} cy={y} r="4" fill="#6E6258" opacity=".5" />; })}
      </Svg>
    </AbsoluteFill>
  );
};

/* palm-leaf manuscript: strips unroll and lines of script appear */
const Kitab = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ background: "#6B3B2A", overflow: "hidden" }}>
      <Panggung tema="senja" candi={false} kiri />
      <Svg>
        {Array.from({ length: 5 }).map((_, i) => {
          const m = ss(6 + i * 8, 30 + i * 8, f), y = 380 + i * 120;
          return (
            <g key={i} opacity={m} transform={`translate(${(1 - m) * 200} 0)`}>
              <rect x="760" y={y} width="1060" height="96" rx="18" fill="#E9C98B" stroke="#B48A52" strokeWidth="5" />
              <circle cx="1060" cy={y + 48} r="10" fill="#6B3B2A" /><circle cx="1520" cy={y + 48} r="10" fill="#6B3B2A" />
              {[0, 1].map((j) => <path key={j} d={`M800 ${y + 32 + j * 34}h${ss(30 + i * 10, 80 + i * 10, f) * 980}`} stroke="#5A3420" strokeWidth="5" strokeDasharray="22 10 8 10" />)}
            </g>
          );
        })}
      </Svg>
    </AbsoluteFill>
  );
};

/* an inscription stone; script lines carve in one by one */
const Prasasti = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ background: "#FFE3B0", overflow: "hidden" }}>
      <Panggung tema="pagi" candi={false} kiri />
      <Svg>
        <path d="M-20 920H1940V1100H-20Z" fill="#C98E62" />
        <path d="M1080 920V420C1080 300 1220 240 1340 240C1460 240 1600 300 1600 420V920Z" fill={BATU} stroke={BATU2} strokeWidth="10" />
        {Array.from({ length: 9 }).map((_, i) => <path key={i} d={`M1140 ${380 + i * 56}h${ss(10 + i * 9, 30 + i * 9, f) * 400}`} stroke={GELAP} strokeWidth="9" strokeDasharray="26 10 12 14 30 8" strokeLinecap="round" />)}
        <ellipse cx="1340" cy="930" rx="320" ry="24" fill="#3A1A10" opacity=".15" />
      </Svg>
    </AbsoluteFill>
  );
};

/* a royal pavilion: parasols and flags in the wind */
const Kerajaan = () => {
  const f = useCurrentFrame();
  const kibar = Math.sin(f / 7) * 12;
  return (
    <AbsoluteFill style={{ background: "#FFD79A", overflow: "hidden" }}>
      <Svg>
        <circle cx="1400" cy="300" r="260" fill="#FFE3B0" />
        <path d="M-20 900H1940V1100H-20Z" fill="#7FA45A" />
        <path d="M900 900V760H1800V900Z" fill={BATU} />
        {[960, 1180, 1520, 1740].map((x) => <rect key={x} x={x - 14} y="560" width="28" height="200" fill="#8C4A2A" />)}
        <path d="M860 580L1350 380L1840 580Z" fill={BATA} />
        <path d="M1110 480L1350 300L1590 480Z" fill="#A8301F" />
        {[760, 1940].map((x, i) => (
          <g key={i}>
            <line x1={x} y1="900" x2={x} y2="480" stroke={K} strokeWidth="8" />
            <path d={`M${x} 480C${x + 60} ${470 + kibar} ${x + 110} ${500 - kibar} ${x + 160} ${490 + kibar}V${570 + kibar}C${x + 110} ${580 - kibar} ${x + 60} ${550 + kibar} ${x} ${560}Z`} fill={i ? EMAS : BATA} />
          </g>
        ))}
        <g transform="translate(1350 900)">
          <line x1="70" y1="-300" x2="70" y2="0" stroke={K} strokeWidth="7" />
          <path d="M-40 -300C-20 -360 160 -360 180 -300Z" fill={EMAS} />
          <Orang x={0} y={0} s={1.5} baju="#5B3FA0" />
          <path d="M-22 -296L-14 -320L0 -304L14 -320L22 -296Z" fill={EMAS} />
        </g>
      </Svg>
    </AbsoluteFill>
  );
};

/* an old sepia photo of the temple, a magnifier sweeps over it */
const Arsip = () => {
  const f = useCurrentFrame();
  const mx = lerp(1060, 1560, (Math.sin(f / 40) + 1) / 2), my = 560 + Math.cos(f / 33) * 60;
  return (
    <AbsoluteFill style={{ background: "#4A2F24", overflow: "hidden" }}>
      <Panggung tema="senja" candi={false} kiri />
      <Svg>
        <defs><clipPath id="foto"><rect x="900" y="300" width="840" height="560" /></clipPath><filter id="sepia"><feColorMatrix type="matrix" values=".39 .77 .19 0 0 .35 .69 .17 0 0 .27 .53 .13 0 0 0 0 0 1 0" /></filter></defs>
        <g transform={`rotate(${-3 + ss(0, 30, f) * 2} 1320 580)`}>
          <rect x="870" y="270" width="900" height="660" fill="#F4E6C8" />
          <g clipPath="url(#foto)" filter="url(#sepia)">
            <rect x="900" y="300" width="840" height="560" fill="#C9B48A" />
            {Array.from({ length: 8 }).map((_, i) => <circle key={i} cx={940 + i * 110} cy={760 - (i % 3) * 30} r={70 + (i % 2) * 30} fill="#5C7A3A" />)}
            <Candi cx={1320} base={840} w={560} />
          </g>
          <text x="1320" y="905" textAnchor="middle" fontFamily="Share Tech Mono" fontSize="30" fill="#6B4A2A">arsip lama</text>
        </g>
        <g transform={`translate(${mx} ${my})`}>
          <circle r="110" fill="#fff" opacity=".18" stroke={K} strokeWidth="16" />
          <line x1="78" y1="78" x2="190" y2="190" stroke={K} strokeWidth="30" strokeLinecap="round" />
        </g>
      </Svg>
    </AbsoluteFill>
  );
};

/* cross-section under the temple floor: pipes and layers, water flows out */
const Saluran = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ background: "#0E5A66", overflow: "hidden" }}>
      <Panggung tema="hijau" candi={false} kiri />
      <Svg>
        {[0, 1, 2, 3].map((i) => <rect key={i} x="700" y={420 + i * 120} width="1300" height="120" fill={["#9A8A78", "#C9B28A", "#7C6D5E", "#5E4A3A"][i]} />)}
        <path d="M700 420H2000" stroke={EMAS} strokeWidth="6" strokeDasharray="20 14" />
        <path d="M820 300V600H1900" stroke="#CFE6FF" strokeWidth="38" fill="none" strokeLinejoin="round" opacity=".35" />
        <path d="M820 300V600H1900" stroke="#8FD3FF" strokeWidth="18" fill="none" strokeDasharray="40 30" strokeDashoffset={-f * 6} strokeLinejoin="round" />
        {[1100, 1400, 1700].map((x, i) => <path key={i} d={`M${x} 420V600`} stroke="#8FD3FF" strokeWidth="12" strokeDasharray="20 20" strokeDashoffset={-f * 5} opacity={ss(10 + i * 10, 30 + i * 10, f)} />)}
        <Bel x={1300} yb={420} s={1.2} />
      </Svg>
    </AbsoluteFill>
  );
};

/* Diki thinking, question marks floating */
const Tanya = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ background: "#5B3FA0", overflow: "hidden" }}>
      <Panggung tema="malam" candi={false} kiri />
      <Svg>
        {Array.from({ length: 7 }).map((_, i) => { const t = (f / 80 + i / 7) % 1; return <text key={i} x={1000 + (i * 137) % 800} y={1000 - t * 900} fontFamily="Anton" fontSize={90 + (i % 3) * 50} fill={i % 2 ? EMAS : "#fff"} opacity={Math.sin(t * 3.14) * 0.8}>?</text>; })}
      </Svg>
      <Diki x={1420} bawah={1050} t={700} pose="pikir" masuk={4} />
    </AbsoluteFill>
  );
};

/* a heritage medal with laurels and confetti (no real logo) */
const Warisan = () => {
  const f = useCurrentFrame();
  const m = sp(f, 4, { damping: 11 });
  const r = rng(9);
  return (
    <AbsoluteFill style={{ background: "#0E5A66", overflow: "hidden" }}>
      <Panggung tema="malam" candi={false} kiri />
      <Svg>
        {Array.from({ length: 60 }).map((_, i) => { const x = r() * 1920, s = r(), y = (r() * 1100 + f * (3 + s * 4)) % 1150 - 50; return <rect key={i} x={x} y={y} width="16" height="9" fill={[EMAS, BATA, ORA, "#fff"][i % 4]} transform={`rotate(${f * 4 + i * 30} ${x} ${y})`} opacity=".8" />; })}
        <g transform={`translate(1360 560) scale(${m})`}>
          <path d="M-110 120L-170 400L-60 330L0 420L0 160Z" fill={BATA} /><path d="M110 120L170 400L60 330L0 420L0 160Z" fill="#A8301F" />
          <circle r="230" fill={EMAS} /><circle r="185" fill="#F2B52E" />
          {Array.from({ length: 9 }).map((_, i) => [-1, 1].map((d) => { const a = 2.4 + i * 0.17; return <ellipse key={`${i}${d}`} cx={d * 205 * Math.cos(a)} cy={-205 * Math.sin(a) * -1} rx="34" ry="15" fill="#5C8A3A" transform={`rotate(${d * (i * 10 - 60)} ${d * 205 * Math.cos(a)} ${205 * Math.sin(a)})`} />; }))}
          <Candi cx={0} base={90} w={240} />
        </g>
      </Svg>
    </AbsoluteFill>
  );
};

export const ILUSTRASI = { candi_jauh: CandiJauh, stupa: Stupa, lorong: Lorong, pahat: Pahat, pekerja: Pekerja, hujan: Hujan, gunung: Gunung,
  kitab: Kitab, prasasti: Prasasti, kerajaan: Kerajaan, arsip: Arsip, saluran: Saluran, tanya: Tanya, warisan: Warisan };
