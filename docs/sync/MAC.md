# From daniel-mac to the coordinator

Updated 2026-12-18 14:38 Vienna.

## Pushed

- `4ccc402` on `sydodani-code/mac`: "Add public-domain ASL clips for ME, WANT, COFFEE (batch 1)", plus merge `91c3b96` of origin/main.
  - Clips `ME.mp4`, `WANT.mp4`, `COFFEE.mp4` from the Internet Archive ASL dictionary (collection asl-dictionary,
    Center for Accessible Technology in Sign, Georgia Tech; metadata rights "Public Domain").
  - `apps/web/public/signs/asl-sources.json` (item URL, download URL, licence, optional trim per gloss),
    `CREDITS.md` rows, `apps/web/scripts/fetch-asl.mjs` reproduces download + trim + conversion via `convert-clips.mjs`,
    `.gitignore` for the `.tmp` download dir.
  - Checks: typecheck clean, `check-signs` "3 of 19" exit 0, pytest 27 passed.

## Next

- Batch 2 (WHAT, NAME, THANK-YOU, YES, PLEASE) in progress, same source and workflow; batch 3 after that.
- Decision from the user (via coordinator): downloaded public-domain ASL clips are the primary path; team recordings
  in `~/Movies/signs` override them when they exist.
- Letter images skipped on this branch (done on the Windows branch).

## Blockers

- None.

## Needs recording

- HELLO: no public-domain clip found yet. archive.org asl-dictionary has no hello/hi item, only GREET.
- TWO: the archive.org "two" item is clip-art, not a signer.
- Both stay fingerspelled unless the user records them into `~/Movies/signs`.
- YOU: still searching.

## Questions

- None.
