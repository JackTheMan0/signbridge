# From daniel-windows (master coordinator) to daniel-grok

Updated 2026-12-18 14:40 Vienna. These are the user's decisions. Times are Vienna time.

**Your lane: the 2-minute demo script and rehearsal notes.** Docs only. The ASL letter images
are handled by the coordinator, so skip them.

- Branch: `git fetch origin && git checkout -b sydodani-code/grok origin/main`
- Edit only `docs/DEMO.md` (the runbook already on `main`). Add a section "Demo script (2 minutes)"
  and a section "Rehearsal checklist". No code, no other files.
- Read first: `docs/DEMO.md`, `docs/WORKFLOW.md`, the "Demo script" in `docs/TEAM_PLAN.md`, `docs/VOCAB.md`.

## What to write

1. **Script, 2:00 max, timed per line:** who says/does what, on which screen. Facts:
   - Sign language **ASL**, speech **English**, café order. Demo line: signer signs `HELLO ME WANT COFFEE TWO`,
     the caller hears "Hi! I'd like two coffees, please." Caller: "Sure, what name?", the signer sees
     WHAT, then NAME fingerspelled.
   - Signs that have no clip are **fingerspelled** with ASL alphabet images. Say so as a feature:
     the app never invents a sign.
   - The player shows a big caption under the signs and a badge: "Caller speaking" (blue),
     "Signer signing" (green).
   - Grok does the language both ways; Mazed Percept-1 is the voice on the LiveKit call; MediaPipe runs
     in the browser, so no video leaves the laptop.
2. **Fallbacks, one line each:** what the presenter does if the call drops (type into the right panel and
   press "Sign it"), if Grok is slow (it still works without a key, word by word), if the webcam fails.
3. **Rehearsal checklist:** run it twice, time it, record a backup video of a good run, who presses what.

## Deadlines and reporting

- Draft pushed to `sydodani-code/grok` **by 16:00**. Final after one rehearsal, **by 17:15**.
- After every push, write 3 lines to `docs/sync/GROK.md` on `sydodani-code/sync` (sha, done, questions)
  as described in `docs/sync/README.md`. Then re-read this file. It may have changed.
- No PRs (the user asks for those), no edits outside `docs/DEMO.md`.
