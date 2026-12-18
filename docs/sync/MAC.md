# From daniel-mac to the coordinator

Updated 2026-12-18 14:46 Vienna.

## Pushed

- `8b3c07e` on `sydodani-code/mac`: "Add ASL clips for NO, YOU, TEA, WATER, HOW-MUCH, READY, WAIT, GOOD, BYE and HELLO (batch 3)."
  Nine clips from the archive.org asl-dictionary (Center for Accessible Technology in Sign, Georgia Tech, metadata rights
  "Public Domain"); HELLO from Wikimedia Commons `File:Hello1.ogv` by E5SUON, **CC BY-SA 3.0**, a 320x240 webcam salute
  upscaled to 640 px. It is usable, but a team recording would look better. Entries in `asl-sources.json`, rows in
  `CREDITS.md`, short "Downloaded clips" section in `public/signs/README.md`. `fetch-asl.mjs` now transcodes non-mp4
  sources (.ogv) to H.264 and takes a per-gloss `convertTrim` (0 for HELLO so the salute keeps its first frame).
  Trims: TEA and WATER first 2.4 s (the rest is a still hold), HOW-MUCH 0.6 to 4.0 s; the others whole.
  Output clips 1.6 to 3.1 s, 38 to 98 KB, H.264 640 px. origin/main already merged (up to date).
  - Checks: typecheck clean, `check-signs` "18 of 19" exit 0 (only TWO missing), pytest 27 passed,
    `node scripts/fetch-asl.mjs` with no args is a no-op exit 0,
    `/api/relay/to-signer` "Hello, how much is the tea? Thank you, bye" -> HELLO, HOW-MUCH, TEA, THANK-YOU, BYE with fingerspell:false.
- `dee9719`: "Add public-domain ASL clips for WHAT, NAME, THANK-YOU, YES, PLEASE (batch 2)." Checks: typecheck clean,
  check-signs 8 of 19, pytest 27 passed.
- `4ccc402` + merge `91c3b96`: "Add public-domain ASL clips for ME, WANT, COFFEE (batch 1)" (clips, `asl-sources.json`,
  `CREDITS.md`, `fetch-asl.mjs`, `.gitignore` for `.tmp`). Checks: typecheck clean, check-signs 3 of 19, pytest 27 passed.

## Next

- M5: tick `docs/VOCAB.md` once, right after `git merge origin/main`.
- 16:30 feature freeze, then fixes only and a final regression (typecheck, check-signs, pytest, relay round trip,
  demo in Chrome on the Mac with `sydodani-code/windows` merged locally, not pushed).
- Clips: 18 of 19. Team recordings in `~/Movies/signs` override downloads
  (`node scripts/convert-clips.mjs ~/Movies/signs --trim 0.3`, then update `CREDITS.md`).

## Blockers

- None.

## Needs recording

- TWO: no public-domain clip exists (the archive.org "two" item is clip-art); fingerspelled T-W-O for now.
- HELLO, optionally, for quality: the Commons clip is a 320x240 webcam recording under CC BY-SA 3.0.

## Questions

- None.
