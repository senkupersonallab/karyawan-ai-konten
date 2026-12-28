// ojan 27 Des: "di scene yg pake gambar gemini disitu ada bahas angka atau sesuatu bisa jga munculkan motion atau
// infograpic... biar tdk sepi". Small animated graphics over a Gemini picture, each appearing when its word is said:
// a number that counts up inside a ring, a year stamped like a seal, a pin dropped on a place, a fact card, a name tag.
import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { clamp, PJ, sp, ss } from "./Borobudur";

const MERAH = "#E23B3B";
const KACA = { background: "rgba(10,12,18,.62)", backdropFilter: "blur(10px)", border: "1px solid rgba(255,255,255,.18)", boxShadow: "0 18px 40px rgba(0,0,0,.35)" };

// "1.200 tahun" -> counts 0..1200 and keeps the words around it
const hitungNaik = (nilai, q) => {
  const m = String(nilai).match(/\d[\d.,]*/);
  if (!m) return nilai;
  const angka = parseFloat(m[0].replace(/\.(?=\d{3}(\D|$))/g, "").replace(",", "."));
  if (!isFinite(angka)) return nilai;
  const desimal = /,\d/.test(m[0]) ? 1 : 0;
  const v = angka * q;
  const teks = v.toLocaleString("id-ID", { minimumFractionDigits: desimal, maximumFractionDigits: desimal });
  return String(nilai).replace(m[0], teks);
};

const Angka = ({ x, f }) => {
  const q = clamp(ss(0, 26, f));
  const muncul = sp(f, 0, { damping: 11, stiffness: 150 });
  return (
    <div style={{ ...KACA, borderRadius: 26, padding: "26px 40px 28px 30px", display: "flex", alignItems: "center", gap: 26, transform: `scale(${0.6 + 0.4 * muncul})`, opacity: clamp(muncul * 1.5), transformOrigin: "right center" }}>
      <svg width="120" height="120" viewBox="0 0 120 120">
        <circle cx="60" cy="60" r="50" stroke="rgba(255,255,255,.18)" strokeWidth="10" fill="none" />
        <circle cx="60" cy="60" r="50" stroke={MERAH} strokeWidth="10" fill="none" strokeLinecap="round" strokeDasharray={`${314 * q} 314`} transform="rotate(-90 60 60)" />
        <circle cx="60" cy="60" r={18 + 4 * Math.sin(f / 6)} fill={MERAH} opacity=".85" />
      </svg>
      <div>
        <div style={{ fontFamily: PJ, fontWeight: 800, fontSize: 86, lineHeight: 1, color: "#fff", letterSpacing: -2, fontVariantNumeric: "tabular-nums" }}>{hitungNaik(x.nilai, q)}</div>
        {x.label && <div style={{ fontFamily: PJ, fontWeight: 700, fontSize: 30, color: "#FFD9A0", marginTop: 8, maxWidth: 520 }}>{x.label}</div>}
      </div>
    </div>
  );
};

const besarTahun = (s) => (s.length <= 4 ? 96 : s.length <= 5 ? 84 : s.length <= 7 ? 64 : 50);
// "Juli 1966" -> ["1966", "Juli"], "856 M" -> ["856", "M"], "Abad ke-9" -> ["Abad ke-9", ""] when no part holds digits alone
const pisahTahun = (nilai) => {
  const kata = String(nilai || "").trim().split(/\s+/);
  const i = kata.findIndex((w) => /\d/.test(w));
  if (kata.length < 2 || i < 0 || kata[i].length > 7) return [String(nilai || ""), ""];
  return [kata[i], kata.filter((_, j) => j !== i).join(" ")];
};

const Tahun = ({ x, f }) => {
  const [pokok, sisa] = pisahTahun(x.nilai);
  const q = sp(f, 0, { damping: 9, stiffness: 120 });
  const debu = clamp(ss(4, 22, f));
  return (
    <div style={{ position: "relative", transform: `scale(${2.2 - 1.2 * q}) rotate(${-14 + 6 * q}deg)`, opacity: clamp(q * 1.6), transformOrigin: "center" }}>
      <div style={{ position: "absolute", inset: -30, borderRadius: "50%", border: `3px solid rgba(255,220,170,${0.6 * (1 - debu)})`, transform: `scale(${1 + debu * 0.6})` }} />
      <div style={{ width: 300, height: 300, borderRadius: "50%", border: `8px solid ${MERAH}`, outline: "3px solid rgba(226,59,59,.6)", outlineOffset: 8, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", background: "rgba(20,8,8,.55)", backdropFilter: "blur(6px)" }}>
        <div style={{ fontFamily: PJ, fontWeight: 700, fontSize: 22, letterSpacing: 3, lineHeight: 1.2, color: "#FFD9A0", textTransform: "uppercase", textAlign: "center", maxWidth: 230 }}>{x.label || "Tahun"}</div>
        {/* ojan 28 Des ("dilingkaran tahun msh ada yg kekecilan"): the number itself big on its own line, the words beside it
            ("Juli", "M", "abad ke") smaller under it */}
        <div style={{ fontFamily: PJ, fontWeight: 800, fontSize: besarTahun(pokok), color: "#fff", lineHeight: 1, whiteSpace: "nowrap", letterSpacing: -2, marginTop: 4 }}>{pokok}</div>
        {sisa && <div style={{ fontFamily: PJ, fontWeight: 800, fontSize: 34, color: "#fff", lineHeight: 1.1, whiteSpace: "nowrap", maxWidth: 240, overflow: "hidden", textOverflow: "ellipsis" }}>{sisa}</div>}
      </div>
    </div>
  );
};

const Tempat = ({ x, f }) => {
  const jatuh = sp(f, 0, { damping: 8, stiffness: 160 });
  const garis = clamp(ss(8, 22, f));
  const label = sp(f, 14, { damping: 13 });
  const denyut = (f % 40) / 40;
  return (
    <div style={{ position: "relative", width: 640, height: 260 }}>
      <svg width="640" height="260" style={{ position: "absolute", inset: 0, overflow: "visible" }}>
        <ellipse cx="80" cy="220" rx={20 + denyut * 70} ry={(20 + denyut * 70) * 0.35} fill="none" stroke="#fff" strokeWidth="3" opacity={1 - denyut} />
        <ellipse cx="80" cy="220" rx="18" ry="6" fill="rgba(0,0,0,.45)" />
        <g transform={`translate(80 ${220 - (1 - jatuh) * 220})`}>
          <path d="M0 0C-8 -18 -34 -40 -34 -66A34 34 0 0 1 34 -66C34 -40 8 -18 0 0Z" fill={MERAH} stroke="#fff" strokeWidth="4" />
          <circle cy="-66" r="12" fill="#fff" />
        </g>
        <path d={`M118 150H${118 + 120 * garis}`} stroke="#fff" strokeWidth="3" strokeDasharray="8 6" />
      </svg>
      <div style={{ ...KACA, position: "absolute", left: 250, top: 100, borderRadius: 18, padding: "16px 28px 18px", opacity: clamp(label * 1.4), transform: `translateX(${(1 - label) * 40}px)` }}>
        <div style={{ fontFamily: PJ, fontWeight: 800, fontSize: 46, color: "#fff", whiteSpace: "nowrap" }}>{x.nilai}</div>
        {x.label && <div style={{ fontFamily: PJ, fontWeight: 700, fontSize: 26, color: "#FFD9A0" }}>{x.label}</div>}
      </div>
    </div>
  );
};

const Fakta = ({ x, f }) => {
  const q = sp(f, 0, { damping: 13 });
  const sapu = clamp(ss(6, 26, f));
  return (
    <div style={{ ...KACA, position: "relative", overflow: "hidden", borderRadius: 22, padding: "24px 36px 26px 30px", display: "flex", gap: 22, alignItems: "center", maxWidth: 760, transform: `translateX(${(1 - q) * 300}px)`, opacity: clamp(q * 1.5) }}>
      <div style={{ flex: "0 0 74px", height: 74, borderRadius: 18, background: MERAH, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: PJ, fontWeight: 800, fontSize: 52, color: "#fff", transform: `rotate(${(1 - sp(f, 4, { damping: 7 })) * -90}deg)` }}>!</div>
      <div>
        {x.label && <div style={{ fontFamily: PJ, fontWeight: 700, fontSize: 24, letterSpacing: 4, color: "#FFD9A0", textTransform: "uppercase" }}>{x.label}</div>}
        <div style={{ fontFamily: PJ, fontWeight: 800, fontSize: 44, lineHeight: 1.12, color: "#fff" }}>{x.nilai}</div>
      </div>
      <div style={{ position: "absolute", top: 0, bottom: 0, width: 160, left: `${sapu * 120 - 20}%`, background: "linear-gradient(90deg, transparent, rgba(255,255,255,.22), transparent)", transform: "skewX(-20deg)" }} />
    </div>
  );
};

const Tokoh = ({ x, f }) => {
  const bar = clamp(ss(0, 10, f));
  const teks = sp(f, 6, { damping: 14 });
  return (
    <div style={{ display: "flex", alignItems: "stretch" }}>
      <div style={{ width: 14, background: MERAH, transform: `scaleY(${bar})`, transformOrigin: "bottom" }} />
      <div style={{ ...KACA, borderRadius: "0 14px 14px 0", padding: "16px 34px 18px", clipPath: `inset(0 ${(1 - teks) * 100}% 0 0)` }}>
        <div style={{ fontFamily: PJ, fontWeight: 800, fontSize: 52, color: "#fff", whiteSpace: "nowrap" }}>{x.nilai}</div>
        {x.label && <div style={{ fontFamily: PJ, fontWeight: 700, fontSize: 28, color: "#FFD9A0" }}>{x.label}</div>}
      </div>
    </div>
  );
};

const JENIS = { angka: Angka, tahun: Tahun, tempat: Tempat, fakta: Fakta, tokoh: Tokoh };

// right side for most, a name tag low on the left; a second graphic in the same scene stacks under the first
export const InfoGambar = ({ s, dur }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isi = (s.info || []).filter((x) => JENIS[x.tipe] && x.nilai);
  if (!isi.length) return null;
  const keluar = clamp(ss(dur - 10, dur, f));
  let kanan = 0;
  return (
    <AbsoluteFill style={{ pointerEvents: "none", opacity: 1 - keluar }}>
      {isi.map((x, i) => {
        const mulai = Math.max(6, Math.round(((x.at ?? s.start + 1) - s.start) * fps));
        if (f < mulai) return null;
        const C = JENIS[x.tipe];
        const pos = x.tipe === "tokoh" ? { left: 90, bottom: 230 } : x.tipe === "tahun" ? { right: 150, top: 230 + kanan++ * 360 } : { right: 90, top: 300 + kanan++ * 250 };
        return <div key={i} style={{ position: "absolute", ...pos }}><C x={x} f={f - mulai} /></div>;
      })}
    </AbsoluteFill>
  );
};
