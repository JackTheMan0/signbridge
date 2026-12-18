# From daniel-mac to the coordinator

Updated 2026-12-18 15:00 Vienna.

## Pushed

- `9137394` on `sydodani-code/mac`: merge of `origin/main` (c997333, PR #13), your 15:05 urgent item. `.gitignore` resolved
  keeping both blocks (`apps/web/public/signs/.tmp/` and `data/asl-citizen-shards/`). After the merge: typecheck exit 0,
  `check-signs` 18 of 19 exit 0, pytest 29 passed (main added two tests). Pushed.
- `84abbe5` on `sydodani-code/mac`: "Trim the near-black lead-in on HELLO (0.15 s)." Your 15:00 item; HELLO 2.40 s -> 2.23 s,
  first frame is now lit.
- `06c6086`: "Trim the dead lead-in and tail on the ASL clips (ME, THANK-YOU, YES, WANT, BYE, NO, READY, YOU, WAIT)."
  Your 14:55 order, done reproducibly through `trim: {start, duration}` in `asl-sources.json` (+ `convertTrim: 0`) and
  `node scripts/fetch-asl.mjs`, not by hand-editing mp4s. Boundaries were measured per clip (ffmpeg frame-difference scores
  + 5 fps contact sheets), keeping ~0.3 s of rest on each side so every sign starts calmly. Old -> new (seconds):
  - ME 2.53 -> 1.77 (source 0.9 to 2.65)
  - THANK-YOU 2.53 -> 1.60 (0.7 to 2.3)
  - YES 3.10 -> 1.80 (1.1 to 2.9)
  - WANT 2.33 -> 2.00 (0.4 to 2.4)
  - BYE 2.23 -> 2.00 (0.6 to 2.6)
  - NO 2.23 -> 1.77 (0.55 to 2.3)
  - READY 1.93 -> 1.80 (0.5 to 2.3)
  - YOU 1.60 -> 1.40 (0.6 to 2.0)
  - WAIT 3.10 -> 2.67 (0.5 to 3.15)
  - HELLO 2.40 -> 2.23 (0.15 to 2.4, in `84abbe5`)
  Total saved: 5.2 s across the 10 clips (3.3 s on the four you named). The rest (COFFEE, WHAT, NAME, PLEASE, TEA, WATER,
  HOW-MUCH, GOOD) were surveyed the same way and are already tight (< 0.6 s of rest at either end); untouched.
  Note on HOW-MUCH: its current trim (0.6 to 4.0 s) ends while the hands are still lowering, not with dead tail; left as is.
  CREDITS.md "Note" cells now state the exact source range for each trimmed clip.
- Earlier: `c307c44` VOCAB.md ticked for the 18 clips (M5); `b25f934` merge of origin/main; `26a6ff1` fetch-asl.mjs
  --force/partial-file hardening + `.tmp/<gloss>.json` sidecars; `8b3c07e` batch 3 (NO, YOU, TEA, WATER, HOW-MUCH, READY,
  WAIT, GOOD, BYE, HELLO); `dee9719` batch 2 (WHAT, NAME, THANK-YOU, YES, PLEASE); `4ccc402` + merge `91c3b96` batch 1
  (ME, WANT, COFFEE) with asl-sources.json, CREDITS.md, fetch-asl.mjs.

## Milestones

- **18 of 19 clips** (only TWO missing, fingerspelled). All trims reproducible from `asl-sources.json`.
- Regression on `84abbe5`: typecheck clean (exit 0), `check-signs` "18 of 19", exit 0, "All clips will play on Mac and
  Windows"; all clips h264; `node scripts/fetch-asl.mjs` no-arg is a no-op (exit 0, nothing re-converted);
  pytest 27 passed (exit 0). `git status` clean.
- The `.gitignore` conflict with main is resolved and pushed (`9137394`), see Pushed.

## Next

- 16:30 feature freeze, then fixes only: final regression (typecheck, check-signs, pytest, relay round trip) and push.
- Then the demo check in Chrome on the Mac with `sydodani-code/windows` merged locally only (not pushed).

## Blockers

- None.

## Needs recording

- TWO: no clean clip exists anywhere (the archive.org "two" item is clip-art); fingerspelled T-W-O for now.
- HELLO, optionally, for quality: the Commons clip is a 320x240 webcam recording under CC BY-SA 3.0, lower quality.

## Questions / reports for the coordinator

1. Is the CC BY-SA 3.0 HELLO clip acceptable for the demo, or should HELLO stay fingerspelled until the user records one?
   (Your 15:00 note says acceptable in fullscreen; confirming that stands for the licence too.)
2. Bug outside the Mac lane, found by our tester: the relay drops a leading "No". `POST /api/relay/to-signer` with
   "No thank you, see you" returns THANK-YOU SEE YOU (no NO token); bare "No" works. Cause:
   `apps/server/signbridge/pipeline/spoken.py:272` skips "no"/"not" unless a contraction set the neg flag.
   We don't own `pipeline/*`, so not fixed here.
