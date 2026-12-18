// Downloads the public-domain ASL clips listed in public/signs/asl-sources.json and turns them
// into player-ready clips with convert-clips.mjs (H.264 .mp4, 640 px, public/signs/<GLOSS>.mp4).
//
//   cd apps/web
//   node scripts/fetch-asl.mjs                  # every gloss in asl-sources.json that is out of date
//   node scripts/fetch-asl.mjs --force          # download/convert again even if the clip is current
//   node scripts/fetch-asl.mjs COFFEE WANT      # only these glosses
//
// Sources go to public/signs/.tmp/<gloss>.mp4 (git-ignored); downloads are skipped when the file
// is already there (--force deletes it and downloads again). An optional "trim": { "start",
// "duration" } (seconds) in asl-sources.json is applied with ffmpeg before converting, so the
// committed clip can be reproduced exactly.
// A source that is not an .mp4 (e.g. an .ogv from Wikimedia Commons) is kept as .tmp/<gloss>.raw.<ext>
// and transcoded to H.264 first. An optional "convertTrim" (seconds, default 0.2) is what
// convert-clips.mjs cuts from both ends; set it to 0 when the sign starts on the first frame.
//
// Every file is written under a temporary name and renamed when complete, so an interrupted run
// never leaves a half-written download or transcode that a later run would trust. The entry used
// for the last successful run is kept in .tmp/<gloss>.json; changing trim/convertTrim (or anything
// else in the entry) redoes the work for that gloss on the next run.
//
// Your own recordings override downloads: converting ~/Movies/signs afterwards
// (node scripts/convert-clips.mjs ~/Movies/signs --trim 0.3) overwrites public/signs/<GLOSS>.mp4.
// Needs Node 20+ and ffmpeg/ffprobe on the PATH (see convert-clips.mjs).
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const signsDir = join(here, "..", "public", "signs");
const tmpDir = join(signsDir, ".tmp");
const sourcesFile = join(signsDir, "asl-sources.json");
const USER_AGENT = "SignBridge hackathon (github JackTheMan0/signbridge)";
const DOWNLOAD_TIMEOUT_MS = 120_000;
const MIN_DOWNLOAD_BYTES = 10 * 1024; // anything smaller is an error page, not a video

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
  const url = src.download_url;
  if (typeof url !== "string" || !url) throw new Error("download_url is missing in asl-sources.json");
  const ext = extensionOf(url);
  const needsTranscode = Boolean(src.trim) || ext !== "mp4";
  const raw = join(tmpDir, needsTranscode ? `${lower}.raw.${ext}` : `${lower}.mp4`);
  const input = join(tmpDir, `${lower}.mp4`);
  const output = join(signsDir, `${gloss}.mp4`);
  const sidecar = join(tmpDir, `${lower}.json`);
  const convertTrim = src.convertTrim ?? 0.2;
  if (!(convertTrim >= 0)) throw new Error("convertTrim must be a number of seconds >= 0");
  if (src.trim && !(src.trim.duration > 0)) throw new Error("trim.duration must be a positive number of seconds");

  // The entry (trim, convertTrim, URL, ...) that produced the current clip. When it differs from
  // asl-sources.json the clip has to be remade even though no file is newer than another.
  // A clip made before sidecars existed is adopted as is (its sidecar is written below).
  const entry = JSON.stringify(src);
  const changed = force || (existsSync(sidecar) && readFileSync(sidecar, "utf8") !== entry);

  if (force && existsSync(raw)) {
    console.log(`${gloss}: --force, discarding cached ${raw}`);
    rmSync(raw);
  }
  if (!existsSync(raw)) {
    console.log(`${gloss}: downloading ${url}`);
    await download(url, raw);
  } else {
    console.log(`${gloss}: source already in ${raw}`);
  }

  if (needsTranscode && (changed || !existsSync(input) || newer(raw, input))) {
    const argv = ["-v", "error", "-y"];
    if (src.trim) {
      const { start = 0, duration } = src.trim;
      console.log(`${gloss}: trimming ${start}s +${duration}s`);
      argv.push("-ss", String(start), "-t", String(duration));
    } else {
      console.log(`${gloss}: transcoding .${ext} to H.264`);
    }
    // Keep the source size here; convert-clips.mjs scales to 640 px wide.
    const part = join(tmpDir, `${lower}.part.mp4`);
    argv.push("-i", raw, "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", part);
    try {
      const r = spawnSync("ffmpeg", argv, { stdio: "inherit" });
      if (r.error) throw new Error(spawnErrorMessage("ffmpeg", r.error));
      if (r.status !== 0) throw new Error(`ffmpeg exited with ${r.status}`);
      renameSync(part, input);
    } catch (err) {
      rmSync(part, { force: true });
      throw err;
    }
  }

  if (!changed && existsSync(output) && !newer(input, output)) {
    console.log(`${gloss}: ${output} is up to date`);
    if (!existsSync(sidecar)) writeFileSync(sidecar, entry);
    return;
  }
  const argv = [join(here, "convert-clips.mjs"), input, "--trim", String(convertTrim)];
  // convert-clips.mjs skips clips newer than their input; a changed entry has to win over that.
  if (changed) argv.push("--force");
  const r = spawnSync(process.execPath, argv, { stdio: "inherit", cwd: join(here, "..") });
  if (r.error) throw new Error(spawnErrorMessage("convert-clips.mjs", r.error));
  if (r.status !== 0) throw new Error(`convert-clips.mjs exited with ${r.status}`);
  if (!existsSync(output)) throw new Error(`convert-clips.mjs did not write ${output}`);
  writeFileSync(sidecar, entry);
}

// Fetches url into file, via file.part so a failed or interrupted download is never mistaken for
// a complete source. Rejects HTTP errors, HTML/text bodies and anything too small to be a video.
async function download(url, file) {
  const part = `${file}.part`;
  try {
    let res;
    try {
      res = await fetch(url, {
        headers: { "User-Agent": USER_AGENT },
        signal: AbortSignal.timeout(DOWNLOAD_TIMEOUT_MS),
      });
    } catch (err) {
      const why = err.name === "TimeoutError" ? `no response within ${DOWNLOAD_TIMEOUT_MS / 1000}s` : (err.cause?.message ?? err.message);
      throw new Error(`download failed: ${why} (${url})`);
    }
    if (!res.ok) throw new Error(`download failed: HTTP ${res.status} for ${url}`);
    const type = (res.headers.get("content-type") ?? "").toLowerCase();
    if (type.startsWith("text/")) throw new Error(`download failed: ${url} returned ${type}, not a video`);
    const body = Buffer.from(await res.arrayBuffer());
    if (body.length < MIN_DOWNLOAD_BYTES) {
      throw new Error(`download failed: ${url} returned only ${body.length} bytes, not a video`);
    }
    writeFileSync(part, body);
    renameSync(part, file);
  } catch (err) {
    rmSync(part, { force: true });
    throw err;
  }
}

// "https://host/path/clip.ogv?x=1" -> "ogv"; anything without a usable extension counts as "mp4".
function extensionOf(url) {
  let path;
  try {
    path = decodeURIComponent(new URL(url).pathname);
  } catch {
    throw new Error(`Invalid URL in asl-sources.json: ${url}`);
  }
  const m = path.match(/\.([a-z0-9]{2,4})$/i);
  return m ? m[1].toLowerCase() : "mp4";
}

function spawnErrorMessage(what, error) {
  if (error.code === "ENOENT") {
    return what === "ffmpeg"
      ? "ffmpeg not found. Install it: `brew install ffmpeg` (Mac) or `winget install Gyan.FFmpeg` (Windows)."
      : `${what} not found (${error.path ?? error.message})`;
  }
  return `could not run ${what}: ${error.message}`;
}

function newer(a, b) {
  return statSync(a).mtimeMs > statSync(b).mtimeMs;
}

function fail(msg) {
  console.error(msg);
  process.exit(2);
}
