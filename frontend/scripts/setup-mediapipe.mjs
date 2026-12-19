// Self-hosts the MediaPipe files used by the live skeleton overlay:
//   public/mediapipe/wasm/                    <- copied from node_modules
//   public/mediapipe/holistic_landmarker.task <- downloaded once (~13 MB)
// Run after `npm install`:  npm run setup:mediapipe
import { cp, mkdir, stat, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const outDir = join(root, "public", "mediapipe");
const MODEL_URL =
  "https://storage.googleapis.com/mediapipe-models/holistic_landmarker/holistic_landmarker/float16/1/holistic_landmarker.task";
const modelPath = join(outDir, "holistic_landmarker.task");

await mkdir(outDir, { recursive: true });
await cp(
  join(root, "node_modules", "@mediapipe", "tasks-vision", "wasm"),
  join(outDir, "wasm"),
  { recursive: true }
);
console.log("Copied MediaPipe wasm runtime.");

const exists = await stat(modelPath).then((s) => s.size > 0).catch(() => false);
if (exists) {
  console.log("Holistic model already present.");
} else {
  const res = await fetch(MODEL_URL);
  if (!res.ok) throw new Error(`Model download failed: HTTP ${res.status}`);
  await writeFile(modelPath, Buffer.from(await res.arrayBuffer()));
  console.log("Downloaded holistic_landmarker.task.");
}
