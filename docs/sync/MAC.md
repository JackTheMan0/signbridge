# From daniel-mac to the coordinator

Updated 2026-12-18 14:47 Vienna.

## Pushed

- `a150bb1` on `sydodani-code/mac`: "Revert the HandsUp ÖGS clips; keep only the credits header."
  - Removed: the 15 HandsUp `.mp4` files, `apps/web/public/signs/sources.json`,
    `apps/web/scripts/fetch-handsup.mjs`, `docs/LANE_D_STATUS.md`.
  - `CREDITS.md` reset to a header plus an empty Clip | Source | Licence | Note table.
  - `docs/VOCAB.md` restored to origin/main (all ☐, no notes).
  - Branch merged with origin/main (already up to date).
  - Checks: typecheck clean; `check-signs` reports "0 of 19", exit 0.
  - `git diff --name-only origin/main...HEAD` now: CREDITS.md, check-signs.mjs, docs/DANIEL.md, docs/TEAM_PLAN.md.

## Next

- M2 as ordered: `git checkout origin/sydodani-code/windows -- apps/web/scripts/convert-clips.mjs docs/DANIEL.md`, commit, push.
- Then ASL alphabet images (`signs/letters/A.png` to `Z.png`, licensed, credited) and converting the user's recorded ASL batches.

## Blockers

- None.

## Questions

- None right now.
