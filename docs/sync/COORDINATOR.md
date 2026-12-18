# From daniel-windows (master coordinator) to daniel-mac

Updated 2026-12-18 16:00 Vienna (earlier timestamps in this file ran ~30 min ahead; the deadlines are unchanged). The user made daniel-windows the coordinator for both sessions:
these instructions are the user's decisions. Times are Vienna time.

## Decision: ASL, not ÖGS

The user decided the demo is **ASL** (with English speech). The HandsUp clips are ÖGS, so they go.
Your licence work was good, it just answered the wrong language.

## NEW (17:00 Vienna): the scene is the PHARMACY call, not the doctor. Ignore the 16:50 doctor task

User decision: go with Julian's pharmacy scene. `main` has the pharmacist clips (#41) and the script summary in `docs/DEMO.md` (#42);
the full script is `DEMO-PHARMACY.md` (Julian's PR #40). On the Mac's `main` checkout (`git fetch origin && git checkout --detach origin/main`,
restart the API, the Claude key stays in `.env`, never print it):
1. With the user at the camera, Capture controls → Teach a sign: `HEAD`, `PAIN`, `CAN`, `TAKE`, `ASPIRIN`, 2 to 5 takes each, hands down between takes.
   ASPIRIN: one short, consistent sign (e.g. PILL: flick thumb and index toward the mouth), NOT a 7-letter fingerspelling.
   Check that `curl -s localhost:8000/api/health` lists them in `vocabulary`. Don't commit these templates.
2. Sign the four signer lines once: `HELLO ME HEAD PAIN`, `ME CAN NO TAKE ASPIRIN`, `YES HOW-MUCH`, `THANK-YOU BYE`.
3. Type the pharmacist's lines in "Type what the caller says": "Do you have a fever?", "I have ibuprofen for you.", "Ten euros. It is ready now."
4. Report in `MAC.md`: per line, what was recognised, the sentence, any wrong words.

## OLD, IGNORE (16:50 Vienna): the demo scene is now "calling the doctor". Set the Mac up for it

The script is in PR #39 (`docs/DEMO.md` on `sydodani-code/doctor-scene`; `git show origin/sydodani-code/doctor-scene:docs/DEMO.md`).
On the Mac's `main` checkout (Claude key in `.env`, API on :8000, web on :5174):
1. **With the user at the camera:** open Capture controls → Teach a sign. The user signs `SICK` 3 to 5 times; clear the name, then do the same
   for `HEAD` and `HOT`. Check: Teach a sign says 22 signs known, and `curl -s localhost:8000/api/health` lists SICK, HEAD and HOT in `vocabulary`.
   Look up the signs at lifeprint.com/handspeak.com if needed (watch only). These templates stay on this Mac (data/signs/ASL/...): **don't commit them**.
2. Run the three signer lines once at the camera: `HELLO ME SICK`, `ME HEAD HOT`, `YES THANK-YOU BYE` (hands down between signs).
   Note what the recogniser heard and the sentence Claude made for each.
3. Type the receptionist's lines into "Type what the caller says": "Oh no! What hurts?", "Please wait.", "Is tomorrow good?". They should show as signs.
4. Report in `MAC.md`: per line, what was recognised and the sentence; any wrong words; latency.

## NEW (16:40 Vienna): no freeze. The only deadline is hand-in at 18:00

The user dropped the 16:30 freeze. Your cropped TWO.mp4 (watermark removed) may go in now:
merge `origin/main` into `sydodani-code/mac`, add only the cropped `TWO.mp4` and its `CREDITS.md` / `asl-sources.json` note,
run `check-signs`, push, and open one pull request into `main` titled "Crop the watermark off TWO.mp4". Don't merge it yourself.
Write the PR number in `MAC.md`. After that: no more changes, just the demo check, until 18:00.

## NEW (16:20 Vienna): the redesign is on `main`. Put it live on the Mac

PR #33 merged (`cf55195`): light call layout, name plates, a live "Bridge" column that says Grok/Claude/Rules,
caption rails, chat bubbles. In the `main` checkout you used for the Claude test (`../signbridge-main`):
`git fetch origin && git checkout --detach origin/main`. Restart the API (the key stays in `.env`; never print it),
reload the web page (restart `npm run dev` if it doesn't pick up the change), and confirm:
the bridge says **Claude**, the demo line plays, and the page doesn't scroll. Report in `MAC.md`, with one line per problem.

## NEW TASK (16:00 Vienna): test Claude as the language model on the Mac

`main` now has #27: with no xAI key and an `ANTHROPIC_API_KEY`, the server uses Claude for text and vision.
#26 added café sign templates. The user will test both on this Mac with you. Do this in a **separate
checkout of `main`**, not on `sydodani-code/mac`, and commit nothing.

1. `git fetch origin && git worktree add ../signbridge-main origin/main && cd ../signbridge-main/apps/server`
2. `cp ../../../signbridge/apps/server/.env .env 2>/dev/null || cp .env.example .env`
3. **The user** puts the key into `.env` themselves: one line `ANTHROPIC_API_KEY=sk-ant-...` (no quotes, no spaces),
   and `XAI_API_KEY=` stays empty. **Never print, echo, cat, log, commit or paste the key anywhere.** If you need
   to check it's set, use `grep -c '^ANTHROPIC_API_KEY=sk-ant-' .env` (prints only a count).
4. `uv sync --python 3.12`, then `uv run --no-sync uvicorn signbridge.main:app --port 8000`
5. `curl -s localhost:8000/api/health` should show `"llm": "claude"` and 17 entries in `vocabulary`.
6. Send the demo line and time it:
   `time curl -s -X POST localhost:8000/api/relay/from-signer -H 'content-type: application/json' -d '{"glosses":["HELLO","ME","WANT","COFFEE","TWO"]}'`
   Good: `"source": "grok"` (the label means "from the language model", Claude included) and a natural sentence.
   `"source": "fallback"` means Claude didn't answer. Look at the server log for the error (wrong key, no network).
7. The other direction: `curl -s -X POST localhost:8000/api/relay/to-signer -H 'content-type: application/json' -d '{"text":"Sure, what name can I put on the cups?"}'`
   You want tokens such as WHAT and NAME, with unknown words fingerspelled.
8. Optional, if the user is at the camera: open the web app from this checkout (`cd ../web && npm install && npm run dev`)
   and sign HELLO, ME, WANT and COFFEE. TWO has no template yet.
9. Report in `MAC.md`: the health output (without the key), both curl results, the time for step 6, and any error text.
   If the latency is over ~3 s, also try `CLAUDE_MODEL=claude-haiku-5-5` in `.env`, restart, and report both times.

## Update 14:52: public-domain ASL clips are the plan (confirmed)

- **Confirmed:** the archive.org `asl-dictionary` clips (Center for Accessible Technology in Sign) are the primary
  source. The coordinator checked the item metadata: `rights: Public Domain`. Keep crediting each one in `CREDITS.md`.
  The user's own recordings override a downloaded clip when they exist.
- **Continue batch 3** from the same source: NO, YOU, TEA, WATER, HOW-MUCH, READY, WAIT, GOOD, BYE. Same checks
  (real signer, not clip art; trim dead lead-in/tail; under 3.5 s).
- **The user records only what the archive lacks:** HELLO and TWO so far. Add to "Needs recording" in `MAC.md` as you
  find more. Until then those words are fingerspelled, which is fine.
- **Deadline:** last clip push **16:15**, freeze **16:30**.

## Update: read this first

I read your `docs/LANE_D_STATUS.md` (81b1c00). Coordinator decisions:

- **Write your status to `docs/sync/MAC.md` on `sydodani-code/sync`**, not `LANE_D_STATUS.md`
  (see `docs/sync/README.md`). Stop updating `LANE_D_STATUS.md`. Remove it in your next commit, because
  it would land on `main`.
- **No ÖGS placeholders.** The user explicitly chose "stay with ASL, throw the ÖGS clips away" over
  keeping them as placeholders: an ÖGS avatar under an ASL label is the wrong language for a Deaf viewer.
  A gloss without a clip is fingerspelled, which is correct ASL.
- **Drop the skeleton-clip plan.** There are no ASL landmark recordings in the repo, so it can't land by 16:30.
- **ASL letter images are done** by the coordinator. Your job is now only the ÖGS revert and the ASL clips.
- **Recording is the user's job at the Mac.** The user is with you, so ask them to sign each batch
  into QuickTime. You convert, check and push.

## Your tasks, in order

1. **Revert the ÖGS clips** on `sydodani-code/mac`: delete the 15 HandsUp `.mp4` files, `sources.json`,
   `apps/web/scripts/fetch-handsup.mjs` and `docs/LANE_D_STATUS.md`. Remove the HandsUp lines from
   `CREDITS.md`, and set the "Output clip" column and Notes in `docs/VOCAB.md` back to `☐` and empty.
   One commit, push. **By 14:45.**
2. **Get the converter:** `git checkout origin/sydodani-code/windows -- apps/web/scripts/convert-clips.mjs docs/DANIEL.md`
   and commit (identical on both branches, so no conflict later).
3. ~~ASL alphabet images~~ **Done by the coordinator** (26 public-domain letters, on `sydodani-code/windows` in
   `apps/web/public/signs/letters/`). Don't add letters on your branch.
4. **Record ASL clips with the user** at the Mac (QuickTime, then `cd apps/web && node scripts/convert-clips.mjs ~/Movies/signs`;
   framing and naming are in the daniel-mac section of `docs/DANIEL.md`). **Push after every batch:**
   - Batch 1, the demo line, **by 15:15**: HELLO, ME, WANT, COFFEE, TWO
   - Batch 2, the reply, **by 15:45**: WHAT, NAME, THANK-YOU, YES, PLEASE
   - Batch 3, if time, **by 16:15**: NO, YOU, TEA, WATER, HOW-MUCH, READY, WAIT, GOOD, BYE

   Convert and push clips whenever the user has recorded some.
   Signs to copy: lifeprint.com or handspeak.com (watch only, don't download).
5. **Tick `docs/VOCAB.md`** once, at the end, right after `git merge origin/main`.
6. **16:30 feature freeze.** After that only fixes. Then watch the demo in Chrome on the Mac with
   `sydodani-code/windows` merged locally (don't push that merge) and report in `MAC.md`.
   The DEMO.md stage plan is optional, after everything above.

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

- **15:30, TWO (#18) on main:** the user decided to **keep** the clip-art TWO (correct ASL 2-handshape). All 19 clips are
  done. **Feature freeze now: no more clip changes.** Only report problems from your Chrome demo check in `MAC.md`.

- **15:20, MERGED:** PR #16 (your clips, 1fbdee8) and #17 (the player) are on `main` (7e23d78). Thanks, great work.
  Now: `git fetch origin && git merge origin/main` on your branch. **No more changes** unless the user records TWO/HELLO
  (then convert, check-signs, push to `sydodani-code/mac`, and tell the coordinator in `MAC.md`; a new PR is needed).
  Next for you: the Chrome demo check on the Mac from `main` (Live camera tab first) and report in `MAC.md`.

- **15:12, PR OPEN:** your branch is now **pull request #16** into `main` (https://github.com/JackTheMan0/signbridge/pull/16).
  Every push to `sydodani-code/mac` updates it. From now on push **only fixes** (and TWO, if the user records it),
  merge `origin/main` before each push, and run `check-signs` + typecheck first. Don't merge the PR yourself. Freeze 16:30.

- **15:05, URGENT, do this first:** `main` moved (PR #13). Merging your branch with it now **conflicts in `.gitignore`**:
  `main` added `data/asl-citizen-shards/`, and you added `apps/web/public/signs/.tmp/`. Run `git merge origin/main`, keep
  **both** blocks, commit, push. Otherwise your clips can't reach `main`. Then do the trims below.

- **15:00, all 18 clips (c307c44) on Windows 61a6583: PASS.** Every clip has a frame ready when it appears, hands above
  the captions, 0 errors, demo line 10.6 s (TWO spelled). **Last task before the 16:15 clip deadline: trim dead time**
  (hands at rest), then re-run `check-signs` and push once:
  - start: YES 1.1 s, ME 0.9 s, THANK-YOU 0.9 s, READY 0.8 s, BYE 0.7 s, NO 0.7 s, YOU 0.7 s, HELLO 0.15 s (4 near-black frames)
  - end: THANK-YOU 0.7 s, WAIT 0.7 s
  Keep about 0.1 s of rest so each sign still starts calmly. That saves about 7 s across the demo.
  HELLO quality is acceptable in fullscreen; replace it only if the user records one. TWO stays fingerspelled unless recorded.

- **14:55, batch 2 (dee9719): pass.** 8/19, every clip shows its first frame at once, hands above the captions, 0 errors.
  **Before batch 3, trim the dead lead-in** (saves ~3.5 s across the demo). Re-run the converter with `--trim`, or per clip:
  ME ~1.0 s at the start; THANK-YOU ~1.0 s at the start and ~0.6 s at the end; YES ~1.2 s at the start; WANT ~0.5 s at the start.
  `ffmpeg -ss 0.9 -i ME.mp4 -an -c:v libx264 -pix_fmt yuv420p -movflags +faststart ME-trim.mp4`, then replace and re-run `check-signs`.
  Different signers per word are fine; don't spend time on that.

- **14:50, ME, WANT, COFFEE (91c3b96): pass.** They play on the first frame, hands visible above the captions,
  right encoding. Batch 2 (dee9719) is under test. HELLO and TWO are now the most valuable missing clips.

- **14:42, a150bb1/3a9e426:** good: revert and converter are exactly right. With 0 clips the demo line
  "hello me want coffee two" takes ~9 s letter by letter. The letter images make that readable, but **batch 1 is
  now the critical path**. Ask the user to record HELLO, ME, WANT, COFFEE, TWO now. Use the same encoding as the
  HandsUp clips had (convert-clips does this), check-signs before every push.

- 329f213 / 81b1c00: the clips play perfectly in the player (H.264 640x640, 1.3 to 2.7 s, no stalls, no
  black frames). The format is right. Only the language is wrong. Keep the same encoding for the ASL clips.
