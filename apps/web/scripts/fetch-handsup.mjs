// Downloads the HandsUp ÖGS clips listed in public/signs/sources.json and converts each one to
// a small H.264 mp4 at public/signs/<GLOSS>.mp4, then rewrites public/signs/CREDITS.md.
// Plain Node 20+ (fetch) plus ffmpeg on the PATH (or ~/.local/bin/ffmpeg):
//   cd apps/web && node scripts/fetch-handsup.mjs            # all glosses
//   cd apps/web && node scripts/fetch-handsup.mjs COFFEE TWO # only these
// Source clips are 1080x1080 avatar animations, CC BY-SA 4.0 (equalizent ST GmbH), found through
// the Kulturpool API: https://api.kulturpool.at/search/?q=<word>&filter_by=dataProvider:=`equalizent ST GmbH`
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const signsDir = join(here, "..", "public", "signs");
const sources = JSON.parse(readFileSync(join(signsDir, "sources.json"), "utf8"));
const only = process.argv.slice(2).map((g) => g.toUpperCase());
const ffmpeg = ["ffmpeg", join(homedir(), ".local", "bin", "ffmpeg")].find((f) => {
  try {
    execFileSync(f, ["-version"], { stdio: "ignore" });
    return true;
  } catch {
    return false;
  }
});
if (!ffmpeg) throw new Error("ffmpeg not found: install it or put it in ~/.local/bin");

const tmp = join(signsDir, ".tmp");
mkdirSync(tmp, { recursive: true });

for (const [gloss, s] of Object.entries(sources)) {
  if (only.length && !only.includes(gloss)) continue;
  const out = join(signsDir, `${gloss}.mp4`);
  if (existsSync(out) && !only.length) {
    console.log(`${gloss}: exists, skipping`);
    continue;
  }
  const raw = join(tmp, `${gloss}.src.mp4`);
  const r = await fetch(s.mp4, { headers: { "User-Agent": "Mozilla/5.0 (SignBridge hackathon)" } });
  if (!r.ok) throw new Error(`${gloss}: ${s.mp4} -> ${r.status}`);
  writeFileSync(raw, Buffer.from(await r.arrayBuffer()));
  // 640 px square, 30 fps, no audio, H.264 baseline-ish, faststart: plays in Chrome on Mac and Windows.
  execFileSync(
    ffmpeg,
    ["-y", "-loglevel", "error", "-i", raw, "-an", "-vf", "scale=640:-2,fps=30", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26", "-movflags", "+faststart", out],
    { stdio: "inherit" },
  );
  console.log(`${gloss}: ${s.title} -> ${(statSync(out).size / 1e6).toFixed(2)} MB`);
}

// Credits: every clip we did not record ourselves, with its source and licence.
const lines = [
  "# Sign clip credits",
  "",
  "Clips in this folder that we did not record ourselves. All are ÖGS (Austrian Sign Language) 3D-avatar",
  "animations from **HandsUp digital** by equalizent ST GmbH (Vienna), licensed **CC BY-SA 4.0**",
  "(https://creativecommons.org/licenses/by-sa/4.0/), found through the Kulturpool portal (https://kulturpool.at).",
  "Re-encoded to 640 px H.264 for the web app; otherwise unchanged. Share-alike applies to these files.",
  "",
  "| Clip | ÖGS title | Record | Note |",
  "|---|---|---|---|",
  ...Object.entries(sources).map(([g, s]) => `| \`${g}.mp4\` | ${s.title} | [Kulturpool](${s.page}) | ${s.note} |`),
  "",
  "Letter images in `letters/`, if present, are credited in `letters/CREDITS.md`.",
  "",
];
writeFileSync(join(signsDir, "CREDITS.md"), lines.join("\n"));
console.log(`CREDITS.md written for ${Object.keys(sources).length} clips`);
