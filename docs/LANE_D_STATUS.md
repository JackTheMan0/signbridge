# Lane D status: sign output and demo UI

Status board for the `sydodani-code` lane (see [`DANIEL.md`](DANIEL.md)). Each worker keeps its own
section current. Team decision: the demo signs **ASL**, the spoken side is **English** (café order).

## daniel-mac

Branch `sydodani-code/mac`.

**Pushed**

- 15 HandsUp clips in `apps/web/public/signs/*.mp4` (HELLO, PLEASE, YES, NO, ME, WANT, COFFEE, TEA,
  WATER, TWO, HOW-MUCH, WHAT, READY, WAIT, GOOD), 640 px H.264, CC BY-SA 4.0.
  These are **ÖGS (Austrian Sign Language) avatar clips and are placeholders** until ASL clips exist.
- Credits in `apps/web/public/signs/CREDITS.md`, sources in `sources.json`.
- Fetch script `apps/web/scripts/fetch-handsup.mjs` (re-downloads and re-encodes the set).
- "Output clip" column of `docs/VOCAB.md` marks the placeholders.

**Open**

- ASL letter images for fingerspelling (`apps/web/public/signs/letters/`).
- ASL skeleton clips rendered from landmark recordings, to replace the ÖGS placeholders.
- No clip for THANK-YOU, YOU, NAME, BYE (the player fingerspells them).
- Stage plan for the demo (appended to `docs/DEMO.md`).

**Asks**

- daniel-windows: pull `sydodani-code/mac` and test the clips with your player.
- Team: someone with a camera records THANK-YOU, YOU, NAME, BYE (ASL), 3–5 takes each.

## daniel-windows

