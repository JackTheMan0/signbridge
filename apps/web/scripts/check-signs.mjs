// Checks the sign clips in public/signs/ against docs/VOCAB.md.
// Plain Node, no dependencies, so it runs the same on macOS, Windows and Linux:
//   cd apps/web && node scripts/check-signs.mjs
// Exits 1 if a clip would not play for everyone (wrong name, wrong format, HEVC, too big).
import { readdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const signsDir = join(here, "..", "public", "signs");
const vocabFile = join(here, "..", "..", "..", "docs", "VOCAB.md");
const MAX_BYTES = 2 * 1024 * 1024;

// First column of the VOCAB table, skipping the header and separator rows.
const vocab = readFileSync(vocabFile, "utf8")
  .split(/\r?\n/)
  .map((line) => line.match(/^\|\s*([A-Z][A-Z0-9-]*)\s*\|/)?.[1])
  .filter((g) => g && g !== "Gloss");

const files = readdirSync(signsDir).filter((f) => statSync(join(signsDir, f)).isFile());
const videos = files.filter((f) => /\.(mp4|mov|m4v|webm)$/i.test(f));
const problems = [];
const found = new Set();

for (const f of videos) {
  const path = join(signsDir, f);
  const stem = f.replace(/\.[^.]+$/, "");
  if (!f.endsWith(".mp4")) problems.push(`${f}: must be .mp4 (convert it with ffmpeg, see docs/DANIEL.md)`);
  // macOS and Windows ignore case, Linux and the deployed site do not. HELLO.mp4, not hello.mp4.
  if (stem !== stem.toUpperCase()) problems.push(`${f}: name must be uppercase, e.g. ${stem.toUpperCase()}.mp4`);
  const size = statSync(path).size;
  if (size > MAX_BYTES) problems.push(`${f}: ${(size / 1e6).toFixed(1)} MB, keep clips under 2 MB`);
  // Look at the codec fourcc in the mp4 header. Chrome on Windows can't play HEVC without an add-on,
  // and iPhone or QuickTime recordings are often HEVC.
  const head = readFileSync(path).subarray(0, Math.min(size, 4 * 1024 * 1024)).toString("latin1");
  if (/hvc1|hev1/.test(head)) problems.push(`${f}: HEVC video won't play in Chrome on Windows, re-encode as H.264`);
  else if (f.endsWith(".mp4") && !head.includes("avc1")) problems.push(`${f}: no H.264 track found, re-encode as H.264`);
  found.add(stem.toUpperCase());
}

const missing = vocab.filter((g) => !found.has(g));
const extra = [...found].filter((g) => !vocab.includes(g));

console.log(`Clips: ${found.size} of ${vocab.length} vocabulary glosses`);
if (missing.length) console.log(`Missing: ${missing.join(" ")}`);
if (extra.length) console.log(`Not in VOCAB.md (fine, but tell the team): ${extra.join(" ")}`);
for (const p of problems) console.log(`PROBLEM ${p}`);
if (problems.length) process.exit(1);
console.log("All clips will play on Mac and Windows.");
