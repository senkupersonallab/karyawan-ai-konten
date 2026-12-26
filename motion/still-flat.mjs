// Stills of the flat-design sample scenes: node still-flat.mjs outdir
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import fs from "node:fs";
import path from "node:path";

const out = process.argv[2] || "out-flat";
fs.mkdirSync(out, { recursive: true });
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts") });
const pilih = [["FlatBorobudur1", 120], ["FlatBorobudur2", 150], ["FlatBorobudur3", 130], ["FlatBorobudur4", 140], ["FlatBorobudur3", 40]];
for (const [id, frame] of pilih) {
  const composition = await selectComposition({ serveUrl, id, inputProps: {} });
  const output = path.join(out, `${id}-${frame}.png`);
  await renderStill({ composition, serveUrl, output, frame, inputProps: {} });
  console.log("still", output);
}
