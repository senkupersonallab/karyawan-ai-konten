// Real map for the Kolase paper map (ojan 22 Des: "bisakah ketika ada peta, petanya asli?").
// Country shapes and borders: Natural Earth 1:10m Admin 0 (public domain) via the world-atlas package (ISC); the
// small globe uses the 1:110m set.
// The view fits the island or country part where the place is, the place's country is highlighted and named in
// Indonesian, big neighbours and one sea are labelled, and a small globe shows where on Earth it is.
import React, { useMemo } from "react";
import { geoArea, geoBounds, geoContains, geoGraticule, geoMercator, geoOrthographic, geoPath } from "d3-geo";
import { feature } from "topojson-client";
import countries10 from "world-atlas/countries-10m.json";
import countries110 from "world-atlas/countries-110m.json";
import NAMA from "./peta/nama-negara.json";
import LAUT from "./peta/laut.json";

type Lok = { nama: string; lat: number; lon: number };
type Feat = { type: "Feature"; properties: { name: string }; geometry: { type: string; coordinates: unknown } };

type Kotak = [[number, number], [number, number]];
const baca = (topo: unknown) =>
  (feature(topo as never, (topo as { objects: { countries: never } }).objects.countries) as never as { features: Feat[] }).features
    .map((f) => {
      // a few tiny Maldives rings are wound the wrong way and would cover the whole Earth: drop any such ring
      const g = f.geometry;
      const polys = (g.type === "Polygon" ? [g.coordinates] : (g.coordinates as unknown[]))
        .filter((c) => geoArea({ type: "Polygon", coordinates: c } as never) < Math.PI);
      return { ...f, geometry: { type: "MultiPolygon", coordinates: polys } } as Feat;
    })
    .filter((f) => (f.geometry.coordinates as unknown[]).length);
const NEGARA = baca(countries10);
const BATAS: Kotak[] = NEGARA.map((f) => geoBounds(f as never));
const DUNIA = baca(countries110);
const nama = (f: Feat) => (NAMA as Record<string, string>)[f.properties.name] ?? f.properties.name;

const LAUT_ = "#A9C9CC";
const DARAT = "#EADCBB";
const SOROT = "#FFC93C";
const GARIS = "#7A6A4C";
const TINTA = "#3D3426";

// the polygon (island / mainland part) of a country that holds the point
function bagian(f: Feat, p: [number, number]) {
  const g = f.geometry;
  const polys = g.type === "Polygon" ? [g.coordinates] : g.type === "MultiPolygon" ? (g.coordinates as unknown[]) : [];
  for (const c of polys) {
    const poly = { type: "Polygon", coordinates: c } as never;
    if (geoContains(poly, p)) return poly;
  }
  return null;
}

export function rencanaPeta(lok: Lok, W: number, H: number) {
  const p: [number, number] = [lok.lon, lok.lat];
  let negara = NEGARA.find((f) => geoContains(f as never, p)) ?? null;
  let pulau = negara ? bagian(negara, p) : null;
  const diDarat = !!pulau;
  // a place on a tiny island the data doesn't have (Banda Neira) or at sea (Selat Lombok): use the nearest land
  for (const rad of [0.1, 0.25, 0.5, 1, 2, 3]) {
    if (negara) break;
    for (let k = 0; k < 24 && !negara; k++) {
      const q: [number, number] = [p[0] + rad * Math.cos((k * Math.PI) / 12), p[1] + rad * Math.sin((k * Math.PI) / 12)];
      negara = NEGARA.find((f) => geoContains(f as never, q)) ?? null;
      if (negara) pulau = bagian(negara, q);
    }
  }
  // window: the island/mainland part, but never smaller than ~4 degrees or wider than ~26 degrees across
  // at sea or on an island too small for the data: a window centred on the place itself, nearest country highlighted
  let [[x0, y0], [x1, y1]] = diDarat && pulau ? geoBounds(pulau) : [[p[0] - 2.6, p[1] - 2], [p[0] + 2.6, p[1] + 2]];
  if (x1 < x0) x1 += 360; // crosses the date line
  let cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  let sx = Math.max(x1 - x0, 4), sy = Math.max(y1 - y0, 3);
  if (sx > 26 || sy > 20) {
    // a big country (Indonesia's Sumatra is fine, Russia or the USA is not): a window around the place itself
    sx = Math.min(sx, 22); sy = Math.min(sy, 16);
    cx = p[0]; cy = p[1];
  }
  sx *= 1.35; sy *= 1.35; // some sea and neighbours around it
  const box = {
    type: "MultiPoint",
    coordinates: [[cx - sx / 2, cy - sy / 2], [cx + sx / 2, cy + sy / 2], [cx - sx / 2, cy + sy / 2], [cx + sx / 2, cy - sy / 2], p],
  } as never;
  const proj = geoMercator().fitExtent([[14, 14], [W - 14, H - 14]], box).clipExtent([[-20, -20], [W + 20, H + 20]]);
  const path = geoPath(proj);
  const kotak: [number, number, number, number][] = [];
  const pin = proj(p) ?? [W / 2, H / 2];
  kotak.push([pin[0] - 24, pin[1] - 24, pin[0] + 24, pin[1] + 24]);
  const bebas = (r: [number, number, number, number]) =>
    r[0] > 6 && r[1] > 6 && r[2] < W - 6 && r[3] < H - 6 && (r[2] < W - 92 || r[1] > 92) && // the globe sits top-right
    !kotak.some((q) => r[0] < q[2] + 4 && q[0] < r[2] + 4 && r[1] < q[3] + 4 && q[1] < r[3] + 4);
  const label: { teks: string; x: number; y: number; size: number; jenis: "negara" | "tetangga" | "laut" }[] = [];
  const pasang = (teks: string, x: number, y: number, size: number, jenis: "negara" | "tetangga" | "laut") => {
    const w = teks.length * size * (jenis === "laut" ? 0.52 : 0.62) + 8;
    for (const [dx, dy] of [[0, 0], [0, size * 1.3], [0, -size * 1.3], [w * 0.35, 0], [-w * 0.35, 0]]) {
      const r: [number, number, number, number] = [x + dx - w / 2, y + dy - size * 0.6, x + dx + w / 2, y + dy + size * 0.6];
      if (bebas(r)) {
        kotak.push(r);
        label.push({ teks, x: x + dx, y: y + dy, size, jenis });
        return true;
      }
    }
    return false;
  };
  // only countries whose bounding box meets the window are drawn (the 1:10m data is big)
  const rr = Math.max(sx, sy) * 1.2;
  const [[wx0, wy0], [wx1, wy1]] = [[cx - rr, cy - rr], [cx + rr, cy + rr]];
  const tampak = NEGARA.filter((f, k) => {
    const [[a0, b0], [a1, b1]] = BATAS[k];
    return f === negara || (b1 >= wy0 && b0 <= wy1 && (a1 < a0 || (a1 >= wx0 && a0 <= wx1)));
  }).map((f) => ({ f, d: path(f as never) ?? "" })).filter((x) => x.d);
  // the place's own country first, at the middle of what is visible of it (not under the pin)
  if (negara) {
    const c = path.centroid(negara as never);
    const n = nama(negara);
    if (n && Number.isFinite(c[0])) {
      const inView = c[0] > 30 && c[0] < W - 30 && c[1] > 20 && c[1] < H - 20;
      pasang(n.toUpperCase(), inView ? c[0] : pin[0], inView ? c[1] : pin[1] + 44, 21, "negara");
    }
  }
  // up to two big neighbours
  const luas = W * H;
  tampak
    .filter((x) => x.f !== negara && nama(x.f))
    .map((x) => ({ ...x, a: path.area(x.f as never), c: path.centroid(x.f as never) }))
    .filter((x) => x.a > luas * 0.06 && Number.isFinite(x.c[0]))
    .sort((a, b) => b.a - a.a)
    .slice(0, 3)
    .reduce((n, x) => (n < 2 && pasang(nama(x.f), x.c[0], x.c[1], 17, "tetangga") ? n + 1 : n), 0);
  // one sea or strait that suits this zoom
  const lebar = sx;
  const kelas = (k: number) => (k === 1 ? lebar > 14 : k === 2 ? lebar > 4 && lebar < 70 : lebar < 14);
  for (const s of LAUT as { nama: string; lon: number; lat: number; kelas: number }[]) {
    if (!kelas(s.kelas)) continue;
    const q = proj([s.lon, s.lat]);
    if (!q || q[0] < 40 || q[0] > W - 40 || q[1] < 20 || q[1] > H - 20) continue;
    if (pasang(s.nama, q[0], q[1], 18, "laut")) break;
  }
  return {
    pin,
    garis: geoPath(proj)(geoGraticule().step(lebar > 20 ? [10, 10] : [5, 5])()) ?? "",
    negara: tampak.map((x) => ({ d: x.d, sorot: x.f === negara })),
    label,
  };
}

const Globe: React.FC<{ lok: Lok; r: number }> = ({ lok, r }) => {
  const d = useMemo(() => {
    const proj = geoOrthographic().rotate([-lok.lon, -lok.lat]).scale(r).translate([r, r]).clipAngle(90);
    const path = geoPath(proj);
    return DUNIA.map((f) => path(f as never) ?? "").join("");
  }, [lok.lat, lok.lon, r]);
  return (
    <svg width={r * 2 + 6} height={r * 2 + 6} viewBox={`-3 -3 ${r * 2 + 6} ${r * 2 + 6}`} style={{ display: "block" }}>
      <circle cx={r} cy={r} r={r} fill={LAUT_} stroke={TINTA} strokeWidth={2.5} />
      <path d={d} fill={DARAT} stroke={GARIS} strokeWidth={0.4} />
      <circle cx={r} cy={r} r={4.5} fill="#D7263D" stroke="#fff" strokeWidth={1.5} />
    </svg>
  );
};

export const PetaAsli: React.FC<{ lok: Lok; W: number; H: number; f: number; drop: number }> = ({ lok, W, H, f, drop }) => {
  const r = useMemo(() => rencanaPeta(lok, W, H), [lok.lat, lok.lon, W, H]);
  const RED = "#D7263D";
  return (
    <div style={{ position: "relative", width: W, height: H }}>
      <svg width={W} height={H} style={{ display: "block" }}>
        <rect width={W} height={H} fill={LAUT_} />
        <path d={r.garis} fill="none" stroke="rgba(60,90,95,.28)" strokeWidth={1} />
        {r.negara.map((n, k) => (
          <path key={k} d={n.d} fill={n.sorot ? SOROT : DARAT} stroke={GARIS} strokeWidth={n.sorot ? 1.8 : 1}
            strokeLinejoin="round" />
        ))}
        <rect width={W} height={H} fill="rgba(120,90,40,.10)" />
        {r.label.map((l, k) => (
          <text key={k} x={l.x} y={l.y} textAnchor="middle" dominantBaseline="middle"
            style={{
              fontFamily: l.jenis === "laut" ? "Georgia, 'DM Serif Display', serif" : "'Poppins', 'Inter', sans-serif",
              fontStyle: l.jenis === "laut" ? "italic" : "normal", fontWeight: l.jenis === "negara" ? 800 : l.jenis === "tetangga" ? 600 : 400,
              fontSize: l.size, letterSpacing: l.jenis === "negara" ? 1.5 : 0.3,
              fill: l.jenis === "laut" ? "#1F4C55" : TINTA, paintOrder: "stroke", stroke: l.jenis === "laut" ? "rgba(255,255,255,.55)" : "rgba(255,250,235,.85)",
              strokeWidth: l.jenis === "negara" ? 4 : 3,
            }}>{l.teks}</text>
        ))}
        <g transform={`translate(${r.pin[0]} ${r.pin[1]}) scale(${drop})`}>
          <circle r={16 + ((f % 36) / 36) * 34} fill="none" stroke={RED} strokeWidth={4} opacity={1 - (f % 36) / 36} />
          <circle r={16} fill="none" stroke={RED} strokeWidth={4} />
          <circle r={7} fill={RED} />
        </g>
      </svg>
      <div style={{ position: "absolute", right: 10, top: 10 }}>
        <Globe lok={lok} r={36} />
      </div>
    </div>
  );
};
