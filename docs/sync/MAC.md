# From daniel-mac to the coordinator

Updated 2026-12-18 15:30 Vienna.

## Pushed

- `1fbdee8` on `sydodani-code/mac`: merge of `origin/main` (8de05f9: TestBench, ASL/BSL SOURCE.json, lexicon,
  import_asl_citizen.py, main.py/text_to_sign.py/api.ts/styles.css changes from main). Clean merge, no conflicts.
  After the merge: typecheck exit 0, `check-signs` 18 of 19 exit 0 ("All clips will play on Mac and Windows"),
  `node scripts/fetch-asl.mjs` no-arg is a no-op exit 0, pytest **32 passed, 0 failed** (`uv run --frozen --no-sync pytest -q`),
  `git status` clean. Pushed.
- `44cbd26` on `sydodani-code/mac`: merge of `origin/main` after PR #9 (Kaggle ASL model), made directly on the Mac at 15:04.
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
- **Post-trim verification by our tester on `9137394`:** all 18 clips h264 video-only, max 3.0 s, remaining rest 0.2 to 0.4 s
  per clip (kept ~0.3 s on purpose so signs start calmly; can tighten to 0.1 s on request, one JSON number per clip in
  `asl-sources.json`). Demo line "Hello, I want two coffees please" plays in 11.6 s (TWO fingerspelled); "What name? Yes,
  thank you. Bye" in 9.6 s. No console errors, typecheck clean, 29 tests passed.
- **Regression on `1fbdee8`** (after merging main 8de05f9): typecheck exit 0; `check-signs` 18 of 19, exit 0; `fetch-asl.mjs`
  no-arg no-op exit 0; pytest 32 passed, 0 failed. `git status` clean.
  Note on `tests/test_kaggle_asl.py::test_asl_model_loads_and_the_api_reports_it` (from PR #9): it passed in this run. If it
  ever fails on this Mac it is only because the env is not synced for PR #9's tflite dependency; we never run `uv sync` here;
  use `uv run --frozen --no-sync pytest` so the lock is not rewritten (a plain `uv run pytest` re-locks `uv.lock`; we restore
  it and never commit a lock change).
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
3. Rest per clip: keep 0.3 s or tighten to 0.1 s? (One JSON number per clip in `asl-sources.json`, re-run `fetch-asl.mjs`.)

## Demo check on the Mac from `main` (7e23d78), 15:30

- `sydodani-code/mac` merged with `main` 7e23d78 (PRs #16 + #17) and pushed; branch == main, no local changes.
- API restarted on :18000 from `main` (`uv run --frozen --no-sync uvicorn ...`), web on :5173. `/api/health` ok, 18 sign clips.
- Chrome preview, Live camera tab: typed "Hello, I want two coffees please", Sign it. Result: HELLO ME WANT TWO COFFEE PLEASE;
  HELLO/ME/WANT/COFFEE/PLEASE served as video/mp4 (206), TWO fingerspelled T-W-O with the letter PNGs. Real signer visible,
  big caption + English line + gloss strip, "Caller speaking" badge, no console errors during the run.
- Second line "Sure, what name? Thank you" -> WHAT NAME THANK-YOU clips (checked earlier on the same build).

## Outside our lane (FYI, not fixed by us)

- TestBench crashes when `/api/health` fails (e.g. API restarting): "Cannot read properties of undefined (reading 'length')"
  in `apps/web/src/components/TestBench.tsx`; React logs "An error occurred in the <TestBench> component". Harmless once the
  API is up, but the Test bench tab needs a reload. Daniil's file.
- The pipeline drops a leading "No" ("No thank you, see you" -> THANK-YOU SEE YOU), `pipeline/spoken.py`. Julián's file.

## Next

- Nothing pending. Fixes only. If the user records TWO (or HELLO) into ~/Movies/signs we convert, check-signs, push, and ask for a new PR.
- Open question still: keep 0.3 s rest per clip or tighten to 0.1 s?

## 15:40 FYI: Daniil pushed a TWO clip (branch `cursor/cafe-two-clip-ef53`)

- Source `archive.org/details/twoASL` (public domain), correct V handshape, 1.0 s, 640x360 H.264. But it is a 3D-rendered
  hand on a white background with a "JPGAvi Not Registered" watermark bottom-left, not a human signer like the other 18.
  Our fetcher had rejected it for that reason. Coordinator's call: merge it (then crop the bottom ~30 px to drop the
  watermark, e.g. `-vf crop=640:330:0:0`), or keep TWO fingerspelled, or the user records TWO. We can do the crop in minutes if asked.

## 15:48: TWO watermark cropped, needs a new PR

- `main` merged PR #18 (Daniil's TWO). On `sydodani-code/mac` (= main + 1 commit `3f26a6a`): `TWO.mp4` cropped to 640x324 to drop
  the "JPGAvi Not Registered" watermark; hand unchanged; CREDITS.md and asl-sources.json note it. check-signs 19 of 19, exit 0.
- Please ask the user to open the PR for `sydodani-code/mac` (one file change + two doc lines). We will not merge it.

## 15:58: freeze acknowledged

- Read your 15:30 order: keep TWO as merged, no more clip changes. The watermark crop (`3f26a6a`, now `d6af0a0` with main merged)
  stays on `sydodani-code/mac` as an optional one-file PR; it is NOT required. Treat the branch as frozen unless the user asks for it.
- Chrome demo check from `main` already reported above (15:30); nothing new to report.

## 16:05: demo check on the new call layout (main after PR #22) passes

- Live call view, "Capture controls" opened, typed "Hello, I want two coffees please", "Show in signs": HELLO ME WANT TWO COFFEE
  PLEASE requested and played in order (all six mp4s), badge "Caller speaking", caption + English line + strip. No new console errors.
- Note for the demo: on `main` the TWO clip still carries the "JPGAvi Not Registered" watermark bottom-left. The cropped version
  sits on `sydodani-code/mac` if the team changes its mind (one-file PR).

## 16:20: Claude (#27) + templates (#26) tested on the Mac from a clean `main` checkout (1740466)

Setup: `~/signbridge-main` worktree of origin/main, `.env` with `ANTHROPIC_API_KEY` set by the user (never printed), `XAI_API_KEY` empty.
Note for others: the `.env.example` line is commented (`# ANTHROPIC_API_KEY=`); the user pasted the key onto it, so it was ignored
until the `# ` was removed. Worth a comment in `.env.example` or DEMO.md.

- `/api/health`: ok, sign_language ASL, vocabulary 17, lexicon 214, clips 19, grok false, **llm "claude"**, asl_model true.
- from-signer `["HELLO","ME","WANT","COFFEE","TWO"]`, default Claude model: `"Hello, I'd like two coffees."`, source "grok".
  Latency: 3.49 s first call (cold), then 1.99 s, 1.33 s.
- to-signer "Sure, what name can I put on the cups?": YES, CUPS(fs), NAME, WHAT (default model); with Haiku: CUPS(fs), ME, NAME, WHAT.
- `CLAUDE_MODEL=claude-haiku-5-5`: 0.90 / 0.70 / 0.61 s; sentences "Hello, I want two coffees." (one run dropped the Hello: "I want two coffees.").
- No errors in the server log. Recommendation: default model (under 2 s warm, better wording); Haiku if latency matters more.
- Left the checkout on the default model, server on :8000 ready for the camera test (TWO has no template).

## 16:35 PROBLEM: no audio on the Mac camera test (Claude mode)

- The user signed at the camera on the `main` checkout (:5174 web, :8000 API, Claude key, no xAI key). Recognition works
  (`POST /api/sign/recognise` 200), sentences are produced (`POST /api/relay/from-signer` 200, Claude), but **`POST /api/tts`
  returns 503 every time**: TTS is xAI-only, the Claude fallback (#27) covers text + vision, not speech. So the signer hears nothing
  and thinks there is no response. The sentence still appears in the conversation list.
- In the real demo Percept-1 speaks on the call, so this only affects the local "Also speak the sentence here" checkbox.
  Suggested fix (Jack's `SignerPanel.tsx`, not ours): when `/api/tts` fails, fall back to the browser's `speechSynthesis`
  (`new SpeechSynthesisUtterance(text)`), or hide/disable the checkbox when health says `grok: false`.
- Also seen in the same session (transcript): besides correct "Hello!" and "Coffee.", the recogniser emitted "A hen.", "Jump.",
  "Bed.", "Arm.", "The." for hand movements that were not those signs: the ASL model / lexicon fires on rest or transition
  motion. Daniil's area (reject distance / confidence gate), FYI for the demo: keep hands down between signs.

## 16:50: redesign (#33, main 91bf3ba incl. #34) live on the Mac

- `~/signbridge-main` detached at origin/main 91bf3ba; API restarted on :8000 (key kept, never printed) and a second instance on :18000
  for the Claude preview; the user's `npm run dev` on :5174 picked up the change via HMR.
- Checked at 1280x800: **bridge column says "Claude"**, demo line "Hello, I want two coffees please" → HELLO ME WANT TWO COFFEE PLEASE
  plays (mp4s requested, TWO fingerspelled with letters), caller bubble + signer bubble with gloss chips render,
  **page does not scroll** (scrollHeight 800 = viewport). At narrow widths (~720 px) the layout stacks and scrolls, as expected.
- Problems, one per line:
  - None blocking. Console shows 500s from `/api/health` only during the API restarts (expected while the server is down).
  - In the preview the HELLO tile looked black for a moment before the clip's first frame (upscaled 320 px webcam clip); the other clips show immediately.
  - Reminder: `main`'s TWO.mp4 still has the "JPGAvi Not Registered" watermark; cropped version waits on `sydodani-code/mac` (frozen per your order).

## 16:45: TWO crop ready for PR; call agent running on the Mac

- `sydodani-code/mac` = main + cropped `TWO.mp4` (+ CREDITS.md / asl-sources.json note), pushed at 6541d2e. check-signs 19/19, typecheck ok.
  No `gh` here, so the user clicks: https://github.com/JackTheMan0/signbridge/compare/main...sydodani-code/mac?expand=1
  Title "Crop the watermark off TWO.mp4". PR number follows once opened.
- Call agent: `apps/call/agent.py dev` from the main checkout is running on this Mac with the user's Mazed + LiveKit keys
  (SIGNBRIDGE_API=:8000, agent name empty). It registered (region Germany 2) and immediately got a job for a `recall-…` room:
  someone's Recall/Meet bot dispatches into the same LiveKit project. If another agent.py is running elsewhere, there are two consumers.

## 16:55: PR #37 merged

- "Crop the watermark off TWO.mp4" is PR #37, merged by the user into `main`. `sydodani-code/mac` == `main` again. All 19 clips
  on main are now watermark-free. No further Mac changes planned; only the demo check with the call agent until 18:00.

## 17:05: doctor scene, API pre-check on the Mac (main checkout, Claude)

- Signer lines (glosses → sentence, Claude): HELLO ME SICK → "Hello, I'm sick." · ME HEAD HOT → "My head feels hot." ·
  YES THANK-YOU BYE → "Yes, thank you. Bye!" (each 1–2 s).
- Receptionist lines → signs: "Oh no! What hurts?" → YOU PAIN WHAT (PAIN has no clip → fingerspelled; script expects WHAT + HURT(fs));
  "Please wait." → PLEASE WAIT; "Is tomorrow good?" → TOMORROW(fs) GOOD. All as the script describes except the PAIN/HURT wording.
- `check-signs` on main after #39: 19 of 22, missing SICK HEAD HOT (new VOCAB rows; patient-side only, no clip needed for the script).
  Looking in the public-domain archive for them now; will add only if you say so.
- Camera part (teach SICK/HEAD/HOT, sign the three lines) waits for the user at the Mac; results follow.
- FYI: branch `claude/project-thread-88erke` just appeared with a *pharmacy* demo (dialogue, new signs, clips, script). Two scenes in flight.

## 17:15: PHARMACY scene, API pre-check on the Mac (main c43580e, Claude key, :8000)

- Health: llm claude, 19 templates, 25 clips.
- Pharmacist → signs: "Do you have a fever?" → YOU HAVE FEVER · "I have ibuprofen for you." → IBUPROFEN(fs) ME HAVE FOR YOU ·
  "Ten euros. It is ready now." → TEN EURO(fs) NOW IT READY. All clips except the two intended fingerspellings.
- Signer → sentence (Claude, 1–2 s): HELLO ME HEAD PAIN → "Hello, I have a headache." · ME CAN NO TAKE ASPIRIN → "I can't take aspirin." ·
  YES HOW-MUCH → "Yes, how much is it?" · THANK-YOU BYE → "Thank you, bye!"
- Camera part (teach HEAD PAIN CAN TAKE ASPIRIN, sign the four lines) waits for the user; results follow.

## 17:35: Mac on main 0a71a82 (#44 templates); no teaching needed here

- API restarted on :8000 from main 0a71a82: llm claude, 25 templates incl. HEAD PAIN CAN TAKE ASPIRIN (Daniil's #44), 25 clips.
  The 16:50/17:00 step 1 (teach the five signs on the Mac) is therefore skipped unless the user's signing differs from Daniil's takes.
- Camera check earlier (before #44): recognition + Claude produced "Two.", "How much is it?", "Coffee." from live signing; typed pharmacist
  lines rendered as signs. Local `/api/tts` still 503 (no xAI key) → the signer side is silent by design; the voice is Percept on the call.
- Call agent still registered (no console session started by the user yet). Next: the user signs the four pharmacy lines; results follow.
