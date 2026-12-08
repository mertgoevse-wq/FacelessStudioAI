#!/usr/bin/env node
// Render one code-based film through the vendored Higgsfield Video Engineer
// path tracer. Python owns the production pipeline; this file owns the GPU.
//
//   node code_film_render.mjs <spec.json> <out-dir>
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { sceneFor } from "./code_film_scene.mjs";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ENGINE = path.resolve(
  HERE,
  "../../vendor/higgsfield-video-engineer/skills/code-based-films/engine",
);
const { PathTracer } = await import(pathToFileURL(path.join(ENGINE, "src/host.mjs")).href);

const specPath = process.argv[2];
const outDir = process.argv[3];
if (!specPath || !outDir) {
  console.error("usage: code_film_render.mjs <spec.json> <out-dir>");
  process.exit(2);
}
const spec = JSON.parse(fs.readFileSync(specPath, "utf8"));
fs.mkdirSync(outDir, { recursive: true });

console.log(`launching ${ENGINE}`);
const pt = await PathTracer.launch({
  log: (line) => {
    if (!/404|powerPreference/.test(line)) console.log(`[renderer] ${line}`);
  },
});
console.log(`adapter: ${JSON.stringify(pt.adapter)}`);
let total = 0;
const started = Date.now();
let failed = false;
try {
  for (const shot of spec.shots) {
    const frames = Math.max(2, Number(shot.frames) || 2);
    for (let frame = 0; frame < frames; frame++) {
      console.log(`BUILD shot ${shot.index} frame ${frame}`);
      const scene = sceneFor(spec, shot, frame, frames);
      scene.render.maxSeconds = spec.maxSeconds;
      const file = path.join(
        outDir,
        `s${String(shot.index).padStart(2, "0")}_f${String(frame).padStart(4, "0")}.png`,
      );
      const stats = await pt.render(scene, { out: file });
      total += 1;
      console.log(
        `FRAME ${shot.index} ${frame} ${stats.spp} ${stats.width} ${stats.height} ` +
          `${(stats.renderMs / 1000).toFixed(2)}`,
      );
    }
  }
} catch (error) {
  failed = true;
  console.error(`render failed: ${error && error.stack ? error.stack : error}`);
} finally {
  // A headless Chrome can keep the event loop alive after its last frame.
  // Frames are already written synchronously, so a bounded close is enough.
  await Promise.race([
    pt.close().catch(() => {}),
    new Promise((resolve) => setTimeout(resolve, 5000)),
  ]);
}
console.log(`rendered ${total} frames in ${((Date.now() - started) / 1000).toFixed(1)} s`);
process.exit(failed ? 1 : 0);
