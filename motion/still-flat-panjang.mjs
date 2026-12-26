// Stills of the flat long video: node still-flat-panjang.mjs props.json outdir t1 t2 ... (seconds)
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import fs from "node:fs";
import path from "node:path";

const [propsPath, outDir, ...times] = process.argv.slice(2);
const inputProps = JSON.parse(fs.readFileSync(propsPath, "utf8"));
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts") });
const composition = await selectComposition({ serveUrl, id: "FlatPanjang", inputProps });
fs.mkdirSync(outDir, { recursive: true });
for (const [i, t] of times.entries()) {
  const frame = Math.min(composition.durationInFrames - 1, Math.round(Number(t) * composition.fps));
  await renderStill({ composition, serveUrl, output: path.join(outDir, `still-${String(i + 1).padStart(2, "0")}.png`), inputProps, frame });
}
console.log("stills", times.length);
