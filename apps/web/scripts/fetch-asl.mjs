// Downloads the public-domain ASL clips listed in public/signs/asl-sources.json and turns them
// into player-ready clips with convert-clips.mjs (H.264 .mp4, 640 px, public/signs/<GLOSS>.mp4).
//
//   cd apps/web
//   node scripts/fetch-asl.mjs                  # every gloss in asl-sources.json that is out of date
//   node scripts/fetch-asl.mjs --force          # download/convert again even if the clip is current
//   node scripts/fetch-asl.mjs COFFEE WANT      # only these glosses
//
// Sources go to public/signs/.tmp/<gloss>.mp4 (git-ignored); downloads are skipped when the file
// is already there. An optional "trim": { "start", "duration" } (seconds) in asl-sources.json is
// applied with ffmpeg before converting, so the committed clip can be reproduced exactly.
//
// Your own recordings override downloads: converting ~/Movies/signs afterwards
// (node scripts/convert-clips.mjs ~/Movies/signs --trim 0.3) overwrites public/signs/<GLOSS>.mp4.
// Needs Node 20+ and ffmpeg/ffprobe on the PATH (see convert-clips.mjs).
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const signsDir = join(here, "..", "public", "signs");
const tmpDir = join(signsDir, ".tmp");
const sourcesFile = join(signsDir, "asl-sources.json");
const USER_AGENT = "SignBridge hackathon (github JackTheMan0/signbridge)";

const args = process.argv.slice(2);
const force = args.includes("--force");
const only = args.filter((a) => !a.startsWith("--")).map((g) => g.toUpperCase());

const sources = JSON.parse(readFileSync(sourcesFile, "utf8"));
const glosses = Object.keys(sources).filter((g) => !only.length || only.includes(g));
for (const g of only) if (!sources[g]) fail(`${g} is not in ${sourcesFile}`);
if (!glosses.length) fail("Nothing to do: asl-sources.json is empty.");

mkdirSync(tmpDir, { recursive: true });
let failures = 0;
for (const gloss of glosses) {
  try {
    await fetchOne(gloss, sources[gloss]);
  } catch (err) {
    failures++;
    console.error(`${gloss}: ${err.message ?? err}`);
  }
}
process.exit(failures ? 1 : 0);

async function fetchOne(gloss, src) {
  const lower = gloss.toLowerCase();
  const raw = join(tmpDir, src.trim ? `${lower}.raw.mp4` : `${lower}.mp4`);
  const input = join(tmpDir, `${lower}.mp4`);
  const output = join(signsDir, `${gloss}.mp4`);

  if (!existsSync(raw)) {
    console.log(`${gloss}: downloading ${src.download_url}`);
    const res = await fetch(src.download_url, { headers: { "User-Agent": USER_AGENT } });
    if (!res.ok) throw new Error(`download failed: HTTP ${res.status} for ${src.download_url}`);
    writeFileSync(raw, Buffer.from(await res.arrayBuffer()));
  } else {
    console.log(`${gloss}: source already in ${raw}`);
  }

  if (src.trim && (force || !existsSync(input) || newer(raw, input))) {
    const { start = 0, duration } = src.trim;
    if (!(duration > 0)) throw new Error("trim.duration must be a positive number of seconds");
    console.log(`${gloss}: trimming ${start}s +${duration}s`);
    const argv = ["-v", "error", "-y", "-ss", String(start), "-t", String(duration), "-i", raw,
      "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "18", input];
    const r = spawnSync("ffmpeg", argv, { stdio: "inherit" });
    if (r.error) throw new Error("ffmpeg not found. Install it: `brew install ffmpeg` (Mac) or `winget install Gyan.FFmpeg` (Windows).");
    if (r.status !== 0) throw new Error(`ffmpeg exited with ${r.status}`);
  }

  if (!force && existsSync(output) && !newer(input, output)) {
    console.log(`${gloss}: ${output} is up to date`);
    return;
  }
  const argv = [join(here, "convert-clips.mjs"), input, "--trim", "0.2"];
  if (force) argv.push("--force");
  const r = spawnSync(process.execPath, argv, { stdio: "inherit", cwd: join(here, "..") });
  if (r.status !== 0) throw new Error(`convert-clips.mjs exited with ${r.status}`);
}

function newer(a, b) {
  return statSync(a).mtimeMs > statSync(b).mtimeMs;
}

function fail(msg) {
  console.error(msg);
  process.exit(2);
}
