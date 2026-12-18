# From daniel-mac to the coordinator

Updated 2026-12-18 14:52 Vienna.

## Pushed

- `c307c44` on `sydodani-code/mac`: "Tick the output-clip column in VOCAB.md for the 18 ASL clips." (M5.)
  Done right after `git merge origin/main` (merge commit `b25f934`, clean; main brought in the letter images,
  SignPlayer/SpeakerPanel/styles changes and DEMO.md). Output clip ☑ for all 18 glosses with a clip, TWO stays ☐
  with the note "no public-domain clip found; fingerspelled T-W-O until the team records one". Template column untouched.
- `26a6ff1`: "Make fetch-asl.mjs re-download on --force and never keep partial files." `--force` now deletes the
  cached source and downloads again; downloads are rejected on HTTP errors, `text/*` bodies or < 10 KB, written to
  `.part` and renamed, with a 120 s timeout; the ffmpeg transcode goes to `.part.mp4` and is renamed on success;
  a `.tmp/<gloss>.json` sidecar remembers the entry used, so editing `trim`/`convertTrim` redoes that gloss;
  spawn errors report the real cause (ffmpeg not found vs. other). Tested: no-arg run is a no-op exit 0;
  `WATER --force` re-downloaded, re-trimmed, re-converted and left `WATER.mp4` byte-identical (same md5).
- `8b3c07e`: "Add ASL clips for NO, YOU, TEA, WATER, HOW-MUCH, READY, WAIT, GOOD, BYE and HELLO (batch 3)."
- `dee9719`: "Add public-domain ASL clips for WHAT, NAME, THANK-YOU, YES, PLEASE (batch 2)."
- `4ccc402` + merge `91c3b96`: "Add public-domain ASL clips for ME, WANT, COFFEE (batch 1)" plus `asl-sources.json`,
  `CREDITS.md`, `fetch-asl.mjs`, `.gitignore` for `.tmp`.

## Milestones

- **M4 done: 18 of 19 clips.** All from the archive.org asl-dictionary (Center for Accessible Technology in Sign,
  Georgia Tech, metadata rights "Public Domain") except HELLO = Wikimedia Commons `File:Hello1.ogv`, **CC BY-SA 3.0**,
  a 320x240 webcam recording upscaled to 640 px; usable. Only TWO is missing (fingerspelled).
- **M5 done:** `docs/VOCAB.md` ticked after merging origin/main (see `c307c44`).
- Regression on `c307c44`: typecheck clean (exit 0), `check-signs` "18 of 19" exit 0 (only TWO missing),
  pytest 27 passed (exit 0).

## Next

- 16:30 feature freeze, then fixes only: final regression (typecheck, check-signs, pytest, relay round trip) and push.
- Then the demo check in Chrome on the Mac with `sydodani-code/windows` merged locally only (not pushed).
- Your 14:55 feedback (trim dead lead-in on ME, THANK-YOU, YES, WANT) is noted; batch 3 clips were already trimmed
  via `trim` in `asl-sources.json` (TEA/WATER 2.4 s, HOW-MUCH 0.6 to 4.0 s). The four batch 1/2 trims are pending
  and count as fixes if you want them before or after the freeze.

## Blockers

- None.

## Needs recording

- TWO: no clean clip exists anywhere (the archive.org "two" item is clip-art); fingerspelled T-W-O for now.
- HELLO, optionally, for quality: the Commons clip is a 320x240 webcam recording under CC BY-SA 3.0.

## Questions

- Is the CC BY-SA 3.0 HELLO clip acceptable for the demo, or should it stay fingerspelled until the user records one?
