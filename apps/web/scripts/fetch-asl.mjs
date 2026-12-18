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
// A source that is not an .mp4 (e.g. an .ogv from Wikimedia Commons) is kept as .tmp/<gloss>.raw.<ext>
// and transcoded to H.264 first. An optional "convertTrim" (seconds, default 0.2) is what
// convert-clips.mjs cuts from both ends; set it to 0 when the sign starts on the first frame.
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
  const ext = extensionOf(src.download_url);
  const needsTranscode = Boolean(src.trim) || ext !== "mp4";
  const raw = join(tmpDir, needsTranscode ? `${lower}.raw.${ext}` : `${lower}.mp4`);
  const input = join(tmpDir, `${lower}.mp4`);
  const output = join(signsDir, `${gloss}.mp4`);
  const convertTrim = src.convertTrim ?? 0.2;
  if (!(convertTrim >= 0)) throw new Error("convertTrim must be a number of seconds >= 0");

  if (!existsSync(raw)) {
    console.log(`${gloss}: downloading ${src.download_url}`);
    const res = await fetch(src.download_url, { headers: { "User-Agent": USER_AGENT } });
    if (!res.ok) throw new Error(`download failed: HTTP ${res.status} for ${src.download_url}`);
    writeFileSync(raw, Buffer.from(await res.arrayBuffer()));
  } else {
    console.log(`${gloss}: source already in ${raw}`);
  }

  if (needsTranscode && (force || !existsSync(input) || newer(raw, input))) {
    const argv = ["-v", "error", "-y"];
    if (src.trim) {
      const { start = 0, duration } = src.trim;
      if (!(duration > 0)) throw new Error("trim.duration must be a positive number of seconds");
      console.log(`${gloss}: trimming ${start}s +${duration}s`);
      argv.push("-ss", String(start), "-t", String(duration));
    } else {
      console.log(`${gloss}: transcoding .${ext} to H.264`);
    }
    // Keep the source size here; convert-clips.mjs scales to 640 px wide.
    argv.push("-i", raw, "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", input);
    const r = spawnSync("ffmpeg", argv, { stdio: "inherit" });
    if (r.error) throw new Error("ffmpeg not found. Install it: `brew install ffmpeg` (Mac) or `winget install Gyan.FFmpeg` (Windows).");
    if (r.status !== 0) throw new Error(`ffmpeg exited with ${r.status}`);
  }

  if (!force && existsSync(output) && !newer(input, output)) {
    console.log(`${gloss}: ${output} is up to date`);
    return;
  }
  const argv = [join(here, "convert-clips.mjs"), input, "--trim", String(convertTrim)];
  if (force) argv.push("--force");
  const r = spawnSync(process.execPath, argv, { stdio: "inherit", cwd: join(here, "..") });
  if (r.status !== 0) throw new Error(`convert-clips.mjs exited with ${r.status}`);
}

// "https://host/path/clip.ogv?x=1" -> "ogv"; anything without a usable extension counts as "mp4".
function extensionOf(url) {
  const path = decodeURIComponent(new URL(url).pathname);
  const m = path.match(/\.([a-z0-9]{2,4})$/i);
  return m ? m[1].toLowerCase() : "mp4";
}

function newer(a, b) {
  return statSync(a).mtimeMs > statSync(b).mtimeMs;
}

function fail(msg) {
  console.error(msg);
  process.exit(2);
}
