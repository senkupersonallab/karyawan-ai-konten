// Temporary (ojan 27 Des): stills of the map zoom in the latest long video: before, during and after the flight.
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import fs from "node:fs";
import path from "node:path";

const [propsPath, outDir] = process.argv.slice(2);
const pr = JSON.parse(fs.readFileSync(propsPath, "utf8"));
const norm = (w) => (w || "").normalize("NFKD").replace(/[^\w]/g, "").toLowerCase();
pr.candi = "prambanan";
const peta = [];
pr.scenes.forEach((s, i) => {  // same rule as pipeline/flat.py waktu_zoom
  if (s.jenis !== "peta" || !(s.titik || []).length) return;
  let best = null;
  s.titik.forEach((t, k) => {
    const kata = norm(((t.nama || "").match(/[A-Za-z]+/g) || [""]).sort((a, b) => b.length - a.length)[0]);
    const w = pr.words.find((w) => w.start >= s.start && w.start < s.end && kata && (norm(w.text) === kata || (kata.length > 3 && norm(w.text).startsWith(kata))));
    if (w && (!best || w.start > best[0])) best = [w.start, k];
  });
  const [t, k] = best || [Math.max(s.start + 1.2, s.end - 2.7), s.titik.length - 1];
  s.zoom_at = Math.max(s.start + 0.8, Math.min(t, s.end - 1.9));
  s.zoom_ke = k;
  peta.push(i);
});
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts") });
const composition = await selectComposition({ serveUrl, id: "FlatPanjang", inputProps: pr });
fs.mkdirSync(outDir, { recursive: true });
let n = 0;
for (const i of peta.slice(0, 4)) {
  const s = pr.scenes[i];
  for (const [nama, dt] of [["a", -0.4], ["b", 0.45], ["c", 1.9]]) {
    const frame = Math.min(composition.durationInFrames - 1, Math.round((s.zoom_at + dt) * composition.fps));
    await renderStill({ composition, serveUrl, output: path.join(outDir, `peta${n + 1}-${nama}.png`), inputProps: pr, frame, scale: 0.5 });
  }
  n++;
}
fs.writeFileSync(path.join(outDir, "peta.json"), JSON.stringify(peta.map((i) => ({ no: i + 1, titik: pr.scenes[i].titik.map((t) => t.nama), zoom_at: pr.scenes[i].zoom_at }))));
console.log("peta", n);
