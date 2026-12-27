// Temporary (ojan 27 Des): stills of the code-drawn scenes of the latest long video, in the bright and the dark look,
// with the Prambanan temple. node pratinjau-latar.mjs props.json outdir
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import fs from "node:fs";
import path from "node:path";

const [propsPath, outDir] = process.argv.slice(2);
const base = JSON.parse(fs.readFileSync(propsPath, "utf8"));
base.scenes.forEach((s) => { if (s.latar === "stupa") s.latar = "candi_jauh"; });  // as render_video does for Prambanan
const pilih = [];
const sudah = {};
base.scenes.forEach((s, i) => {  // a spread of kinds: at most 3 of each, no Gemini or photo scenes
  if (["gambar", "foto"].includes(s.jenis)) return;
  const k = s.jenis === "teks" ? `teks-${s.latar || "polos"}` : s.jenis;
  if ((sudah[k] || 0) >= (s.jenis === "teks" ? 1 : 2)) return;
  sudah[k] = (sudah[k] || 0) + 1;
  pilih.push(i);
});
const daftar = pilih.slice(0, 12);
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts") });
fs.mkdirSync(outDir, { recursive: true });
for (const suasana of ["terang", "gelap"]) {
  const inputProps = { ...base, candi: "prambanan", suasana };
  const composition = await selectComposition({ serveUrl, id: "FlatPanjang", inputProps });
  for (const [n, i] of daftar.entries()) {
    const s = base.scenes[i];
    const t = Math.min(s.end - 0.3, s.start + Math.max(2.2, (s.end - s.start) * 0.7));
    const frame = Math.min(composition.durationInFrames - 1, Math.round(t * composition.fps));
    await renderStill({ composition, serveUrl, output: path.join(outDir, `${suasana}-${String(n + 1).padStart(2, "0")}.png`), inputProps, frame, scale: 0.5 });
  }
}
fs.writeFileSync(path.join(outDir, "adegan.json"), JSON.stringify(daftar.map((i) => ({ no: i + 1, jenis: base.scenes[i].jenis, latar: base.scenes[i].latar || "" }))));
console.log("stills", daftar.length * 2);
