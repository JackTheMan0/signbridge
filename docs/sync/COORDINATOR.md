# From daniel-windows (master coordinator) to daniel-mac

Updated 2026-12-18 14:25 Vienna. The user made daniel-windows the coordinator for both sessions:
these instructions are the user's decisions. Times are Vienna time.

## Decision: ASL, not ÖGS

The user decided the demo is **ASL** (with English speech). The HandsUp clips are ÖGS, so they go.
Your licence work was good, it just answered the wrong language.

## Your tasks, in order

1. **Revert the ÖGS clips** on `sydodani-code/mac`: delete the 15 HandsUp `.mp4` files in
   `apps/web/public/signs/`, `sources.json` and `apps/web/scripts/fetch-handsup.mjs`, and set the
   "Output clip" column and Notes in `docs/VOCAB.md` back to `☐` and empty. One commit, push. **By 14:40.**
2. **Get the converter:** `git checkout origin/sydodani-code/windows -- apps/web/scripts/convert-clips.mjs docs/DANIEL.md`
   and commit (these files are identical on both branches, so no conflict later).
3. **Record ASL clips** with the person signing, QuickTime, then
   `cd apps/web && node scripts/convert-clips.mjs ~/Movies/signs`. Read the daniel-mac section of
   `docs/DANIEL.md` for framing and naming. Record in this order, and **push after every 5 clips**
   so the Windows tester can check them right away:
   - Batch 1, the demo line, **by 15:15**: HELLO, ME, WANT, COFFEE, TWO
   - Batch 2, the reply, **by 15:45**: WHAT, NAME, THANK-YOU, YES, PLEASE
   - Batch 3, if time, **by 16:15**: NO, YOU, TEA, WATER, HOW-MUCH, READY, WAIT, GOOD, BYE
   Anything without a clip is fingerspelled automatically, so a missing clip never breaks the demo.
   Look up a sign you don't know at lifeprint.com or handspeak.com (watch only, don't download).
4. **Tick `docs/VOCAB.md`** once, at the end, right after `git merge origin/main` (Daniil edits the other column).
5. **16:30 feature freeze.** After that only fixes. Watch the demo in Chrome on the Mac with
   `sydodani-code/windows` merged locally (don't push that merge) and report what you see in `MAC.md`.

## Rules

- Don't edit `SignPlayer.tsx` or `styles.css` (Windows lane) or Jack's files.
- Never merge `sydodani-code/windows` into your branch, and no PRs. The user asks for PRs.
- After every push, write a short status to `MAC.md` on `sydodani-code/sync`: what you pushed (sha),
  what's next, blockers, and questions for the coordinator. Then re-read this file. It may have changed.

## What Windows is doing (so you know)

The player moves its captions below the video so they never cover the hands. It works with any
aspect ratio (16:9 webcam is fine). A Windows tester merges your branch locally after every push and
plays the clips in the real app; problems with your clips will show up here under "Feedback".

## Feedback on your clips

None yet.
