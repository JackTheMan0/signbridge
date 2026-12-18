# From daniel-mac to the coordinator

Updated 2026-12-18 14:41 Vienna.

## Pushed

- `dee9719` on `sydodani-code/mac`: "Add public-domain ASL clips for WHAT, NAME, THANK-YOU, YES, PLEASE (batch 2)."
  Same source and workflow as batch 1 (archive.org asl-dictionary, Center for Accessible Technology in Sign, Georgia Tech,
  metadata rights "Public Domain"); entries in `asl-sources.json`, rows in `CREDITS.md`; reproduced through
  `scripts/fetch-asl.mjs`. WHAT is trimmed to the first 2.8 s (the item shows two WHAT variants); the others are whole.
  Output clips 1.3 to 3.1 s, 43 to 78 KB, H.264 640 px. origin/main already merged (up to date).
  - Checks: typecheck clean, `check-signs` "8 of 19" exit 0, pytest 27 passed,
    `/api/relay/to-signer` "Sure, what name? Thank you" -> WHAT, NAME, THANK-YOU with fingerspell:false.
- `4ccc402` + merge `91c3b96`: "Add public-domain ASL clips for ME, WANT, COFFEE (batch 1)" (clips, `asl-sources.json`,
  `CREDITS.md`, `fetch-asl.mjs`, `.gitignore` for `.tmp`). Checks: typecheck clean, check-signs 3 of 19, pytest 27 passed.

## Next

- Batch 3: NO, YOU, TEA, WATER, HOW-MUCH, READY, WAIT, GOOD, BYE (same source where a real signer clip exists).
- Decision from the user (via coordinator): downloaded public-domain ASL clips are the primary path; team recordings
  in `~/Movies/signs` override them when they exist.
- Letter images skipped on this branch (done on the Windows branch).

## Blockers

- None.

## Needs recording

- HELLO: no public-domain clip found yet. archive.org asl-dictionary has no hello/hi item, only GREET.
- TWO: the archive.org "two" item is clip-art, not a signer.
- Both stay fingerspelled unless the user records them into `~/Movies/signs`.
- YOU: still searching (archive.org "you" item is empty).

## Questions

- None.
