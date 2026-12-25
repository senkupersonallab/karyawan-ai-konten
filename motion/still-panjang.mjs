// Render several stills of the long horizontal video in one bundle: node still-panjang.mjs props.json outdir t1 t2 ...
// (times in seconds). Used for the layout preview photos ojan checks before the real render.
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import fs from "node:fs";
import path from "node:path";

const [propsPath, outDir, ...times] = process.argv.slice(2);
const inputProps = JSON.parse(fs.readFileSync(propsPath, "utf8"));
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts") });
const browserExecutable = process.env.CHROME_PATH || null;
const composition = await selectComposition({ serveUrl, id: "KolaseMendatar", inputProps, browserExecutable });
fs.mkdirSync(outDir, { recursive: true });
for (const [i, t] of times.entries()) {
  const frame = Math.min(composition.durationInFrames - 1, Math.round(Number(t) * composition.fps));
  const output = path.join(outDir, `still-${String(i + 1).padStart(2, "0")}.png`);
  await renderStill({ composition, serveUrl, output, inputProps, frame, browserExecutable });
  console.log("still", output, "frame", frame);
}
