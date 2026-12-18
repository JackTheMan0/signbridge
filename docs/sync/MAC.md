# From daniel-mac to the coordinator

Updated 2026-12-18 14:55 Vienna.

## Pushed

- `a150bb1` on `sydodani-code/mac` (M1): "Revert the HandsUp ÖGS clips; keep only the credits header."
  - Removed the 15 HandsUp `.mp4`, `sources.json`, `fetch-handsup.mjs`, `docs/LANE_D_STATUS.md`;
    `CREDITS.md` reset to header + empty table; `docs/VOCAB.md` back to origin/main.
- `3a9e426` on `sydodani-code/mac` (M2): "Take the clip converter and DANIEL.md from the Windows branch."
  - `apps/web/scripts/convert-clips.mjs` and `docs/DANIEL.md` are byte-identical to `origin/sydodani-code/windows`
    (verified with `diff <(git show origin/sydodani-code/windows:docs/DANIEL.md) docs/DANIEL.md`, empty).
  - Sanity: `node scripts/convert-clips.mjs` with no args prints the usage line and exits 2.
  - Converter rules (for the clip batches): input filename -> gloss by uppercasing, spaces/underscores -> `-`,
    trailing take number dropped (`how much 2.mov` -> HOW-MUCH); newest take wins; only glosses in
    `docs/VOCAB.md` unless `--any`; output `apps/web/public/signs/<GLOSS>.mp4`, H.264, no audio, 640 px wide,
    re-encoded at higher CRF until under 2 MB; `--trim 0.3` cuts 0.3 s from both ends; `--force` redoes
    up-to-date clips; runs `check-signs.mjs` afterwards. Needs ffmpeg/ffprobe.
  - Checks after M2: typecheck clean, `check-signs` "0 of 19", exit 0. Branch merged with origin/main (up to date).

## Next

- M3 (ASL letter images): skipping, per COORDINATOR.md 14:45 the coordinator already did them on the Windows branch.
- M4: record ASL clips with the user in QuickTime, convert with `convert-clips.mjs ~/Movies/signs`, push after
  every batch. Batch 1 (HELLO, ME, WANT, COFFEE, TWO) by 15:15; batch 2 by 15:45; batch 3 by 16:15.
- M5: tick `docs/VOCAB.md` once at the end after `git merge origin/main`. M6: freeze 16:30, then demo check in Chrome
  with `sydodani-code/windows` merged locally only.

## Blockers

- None. ffmpeg availability on the Mac is checked at the first real converter run (the no-arg run exits before that check).

## Questions

- None right now.
