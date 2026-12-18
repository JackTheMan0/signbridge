// Turns sign recordings (QuickTime .mov, phone videos, anything ffmpeg reads) into player-ready clips:
// H.264 .mp4, no audio, 640 px wide, saved as public/signs/<GLOSS>.mp4, then runs check-signs.mjs.
//
//   cd apps/web
//   node scripts/convert-clips.mjs ~/Movies/signs            # every video in a folder
//   node scripts/convert-clips.mjs ~/Desktop/hello.mov       # or single files
//
// Name each recording after its gloss. Case, spaces and take numbers don't matter:
// "hello.mov" -> HELLO, "Thank You.mov" -> THANK-YOU, "how much 2.mov" -> HOW-MUCH.
// With several takes of one gloss, the newest file wins.
//
// Options:
//   --trim 0.3   cut 0.3 s from the start and the end (the reach for the record button)
//   --force      convert again even if the clip is newer than its recording
//   --any        also convert names that aren't in docs/VOCAB.md (tell the team if you add a gloss)
// Needs ffmpeg and ffprobe: `brew install ffmpeg` on macOS, `winget install Gyan.FFmpeg` on Windows.
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { basename, dirname, extname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const signsDir = join(here, "..", "public", "signs");
const vocabFile = join(here, "..", "..", "..", "docs", "VOCAB.md");
const VIDEO = /\.(mov|mp4|m4v|webm|mkv|avi)$/i;
const MAX_BYTES = 2 * 1024 * 1024;

const args = process.argv.slice(2);
const flag = (name) => {
  const i = args.indexOf(name);
  return i >= 0 ? args.splice(i, 1).length > 0 : false;
};
const force = flag("--force");
const any = flag("--any");
let trim = 0;
const t = args.indexOf("--trim");
if (t >= 0) {
  trim = Number(args[t + 1]);
  args.splice(t, 2);
  if (!(trim >= 0)) fail("--trim needs a number of seconds, e.g. --trim 0.3");
}
if (!args.length) fail("Usage: node scripts/convert-clips.mjs <folder or video files> [--trim 0.3] [--force] [--any]");

function fail(msg) {
  console.error(msg);
  process.exit(2);
}
const run = (cmd, argv) => spawnSync(cmd, argv, { encoding: "utf8" });
if (run("ffmpeg", ["-version"]).error) {
  fail("ffmpeg not found. Install it: `brew install ffmpeg` (Mac) or `winget install Gyan.FFmpeg` (Windows), then open a new terminal.");
}

const vocab = new Set(
  readFileSync(vocabFile, "utf8")
    .split(/\r?\n/)
    .map((line) => line.match(/^\|\s*([A-Z][A-Z0-9-]*)\s*\|/)?.[1])
    .filter((g) => g && g !== "Gloss"),
);

// "how much 2" -> HOW-MUCH. A trailing number is a take number unless the gloss itself ends in one.
function glossOf(file) {
  const g = basename(file, extname(file))
    .toUpperCase()
    .replace(/[\s_]+/g, "-")
    .replace(/[^A-Z0-9-]/g, "")
    .replace(/-+/g, "-")
    .replace(/^-|-$/g, "");
  if (vocab.has(g)) return g;
  const noTake = g.replace(/-?\d+$/, "");
  return vocab.has(noTake) || !any ? noTake : g;
}

// Collect inputs. A leading ~ is expanded because Windows shells don't do it.
const inputs = [];
for (const a of args) {
  const p = resolve(a.replace(/^~(?=$|[\\/])/, homedir()));
  if (!existsSync(p)) fail(`Not found: ${a}`);
  if (statSync(p).isDirectory()) {
    for (const f of readdirSync(p)) if (VIDEO.test(f) && !f.startsWith(".")) inputs.push(join(p, f));
  } else inputs.push(p);
}
if (!inputs.length) fail("No video files found.");

// One recording per gloss: the newest take.
const byGloss = new Map();
const skipped = [];
for (const file of inputs) {
  const gloss = glossOf(file);
  if (!gloss || (!vocab.has(gloss) && !any)) {
    skipped.push(`${basename(file)}: not a gloss in docs/VOCAB.md. Rename it, e.g. HELLO.mov (or use --any)`);
    continue;
  }
  const prev = byGloss.get(gloss);
  if (!prev || statSync(file).mtimeMs > statSync(prev).mtimeMs) {
    if (prev) skipped.push(`${basename(prev)}: older take of ${gloss}, using ${basename(file)}`);
    byGloss.set(gloss, file);
  } else skipped.push(`${basename(file)}: older take of ${gloss}, using ${basename(prev)}`);
}

function duration(file) {
  const r = run("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", file]);
  return Number(r.stdout.trim()) || 0;
}

function encode(input, output, crf) {
  const cut = [];
  if (trim > 0) {
    const d = duration(input);
    if (d > 2 * trim + 0.3) cut.push("-ss", String(trim), "-t", (d - 2 * trim).toFixed(3));
    else console.log(`  ${basename(input)} is only ${d.toFixed(1)} s, not trimming it`);
  }
  // Even height for H.264, 30 fps, yuv420p so every browser plays it, moov atom first so it starts at once.
  return run("ffmpeg", [
    "-y", "-loglevel", "error", ...cut, "-i", input, "-an",
    "-vf", "scale=640:-2,fps=30,format=yuv420p",
    "-c:v", "libx264", "-preset", "medium", "-crf", String(crf), "-profile:v", "high",
    "-movflags", "+faststart", output,
  ]);
}

mkdirSync(signsDir, { recursive: true });
let made = 0;
let failed = 0;
for (const [gloss, input] of [...byGloss].sort()) {
  const output = join(signsDir, `${gloss}.mp4`);
  if (!force && existsSync(output) && statSync(output).mtimeMs > statSync(input).mtimeMs) {
    console.log(`= ${gloss}.mp4 is up to date (use --force to redo it)`);
    continue;
  }
  let r = encode(input, output, 26);
  // Long or busy recordings: squeeze harder until they fit under 2 MB.
  for (let crf = 30; !r.status && statSync(output).size > MAX_BYTES && crf <= 38; crf += 4) r = encode(input, output, crf);
  if (r.status) {
    failed += 1;
    console.log(`✗ ${basename(input)}: ffmpeg failed\n  ${r.stderr.trim().split("\n").slice(-2).join("\n  ")}`);
    continue;
  }
  made += 1;
  const secs = duration(output);
  console.log(`✓ ${basename(input)} -> public/signs/${gloss}.mp4 (${(statSync(output).size / 1024).toFixed(0)} KB, ${secs.toFixed(1)} s)`);
  // The player gives up on a clip after 8 s, and a long clip slows the whole sentence down.
  if (secs > 4) console.log(`  ⚠ ${secs.toFixed(0)} s is long for one sign (aim for 1 to 3 s). Trim it in QuickTime (Cmd+T) or use --trim.`);
}
for (const s of skipped) console.log(`- skipped ${s}`);
console.log(`\nConverted ${made}, failed ${failed}, skipped ${skipped.length}.\n`);

const check = spawnSync(process.execPath, [join(here, "check-signs.mjs")], { stdio: "inherit" });
process.exit(failed ? 1 : (check.status ?? 0));
