# Daniel's lane: sign output and demo UI

> **State at hand-in (18 Dec, 17:45).** These are the working notes from the afternoon; the lane split below
> is how the work was organised, not open tasks. What shipped from this lane, all on `main`:
> the sign player (`SignPlayer.tsx`: captions under the clip, gapless clips, held last sign, fullscreen,
> fingerspelling with ASL handshape images, no request for clips that don't exist), the demo page design,
> **25 ASL clips** (public domain except one CC BY-SA; credits in `apps/web/public/signs/CREDITS.md`),
> the clip tools (`check-signs.mjs`, `convert-clips.mjs`, `fetch-asl.mjs`), the "Teach & type" button,
> Claude as an optional backup translator, and the demo scripts (`docs/DEMO.md`, `docs/DEMO-PHARMACY.md`).


This is the `sydodani-code` lane from [`TEAM_PLAN.md`](TEAM_PLAN.md), split into three sub-lanes so
three workers never edit the same file. Each worker reads this page and `WORKFLOW.md` before editing.

**Order:** get daniel-mac and daniel-windows running first (setup below, then the "works" check).
daniel-grok starts only after both of them are working.

| Worker | Branch | Owns |
|---|---|---|
| **daniel-mac** | `sydodani-code/mac` | `apps/web/public/signs/*.mp4`, `apps/web/public/signs/CREDITS.md`, the "Output clip" column of `docs/VOCAB.md`|
| **daniel-windows** | `sydodani-code/windows` | `apps/web/src/components/SignPlayer.tsx`, the `.sign-player` rules in `apps/web/src/styles.css`|
| **daniel-grok** (later) | `sydodani-code/grok` | `apps/web/public/signs/letters/*.png`, the demo script and rehearsal notes|

Shared by all three: this file, `apps/web/scripts/check-signs.mjs` and `apps/web/scripts/convert-clips.mjs`.

**Sign language: ASL** (with English speech), the server default `SIGN_LANGUAGE=ASL`.

Rules for every worker:

- Branch from the latest `main`. Merge `main` into your branch before you open a PR.
- `SignerPanel.tsx`, `SpeakerPanel.tsx`, `api.ts` and `main.py` belong to Jack. If you need a change
  there (for example passing "who is talking" into `SignPlayer`), ask Jack.
- Another branch (`cursor/asl-citizen-lexicon-9eff`) also edits `styles.css`. Keep the player rules
  together in one block so merges stay clean.
- `docs/DEMO.md` (the demo runbook) is on `main`. daniel-grok builds on it rather than starting a second one.

## Setup on the Mac (daniel-mac)

```bash
brew install uv node ffmpeg git
brew install --cask google-chrome
```

```bash
git clone https://github.com/JackTheMan0/signbridge.git && cd signbridge
git checkout -b sydodani-code/mac origin/main
```

Terminal 1, the API (copy `.env` the first time only):

```bash
cd apps/server && cp .env.example .env && uv sync
uv run uvicorn signbridge.main:app --reload --timeout-graceful-shutdown 2 --port 8000
```

Terminal 2, the web page:

```bash
cd apps/web && npm install && npm run dev
```

Open http://localhost:5173 in Chrome. If the webcam stays black, allow Chrome under System Settings,
Privacy & Security, Camera, then restart Chrome.

## Setup on Windows (daniel-windows)

Use PowerShell. Install the tools once, then close and reopen PowerShell so the new `PATH` applies:

```powershell
winget install --id astral-sh.uv -e
winget install --id OpenJS.NodeJS.LTS -e
winget install --id Git.Git -e
winget install --id Gyan.FFmpeg -e
```

```powershell
git clone https://github.com/JackTheMan0/signbridge.git; cd signbridge
git config core.autocrlf true
git checkout -b sydodani-code/windows origin/main
```

PowerShell 1, the API (copy `.env` the first time only; `uv sync` downloads Python 3.11+ itself if you have none):

```powershell
cd apps\server; Copy-Item .env.example .env; uv sync
uv run uvicorn signbridge.main:app --reload --timeout-graceful-shutdown 2 --port 8000
```

PowerShell 2, the web page:

```powershell
cd apps\web; npm install; npm run dev
```

Open http://localhost:5173 in Chrome.

Common problems on Windows:

- **"running scripts is disabled on this system"** when you run `npm`: run
  `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or type `npm.cmd` instead of `npm`.
- **Webcam black or "device in use":** close Teams, Zoom or the Camera app. Windows lets only one
  app use the camera at a time. Check Settings, Privacy & security, Camera too.
- **The Claude desktop preview won't start the web app:** `.claude/launch.json` starts it with
  `sh -c`, which Windows doesn't have. Start the two servers by hand as shown above.
- **Windows Defender asks about Python or Node:** allow private networks only.

## The "works" check (both machines)

Do all four on each machine before starting lane work. Tell the others when you're green.

1. `cd apps/server; uv run pytest`. Expect all tests to pass (24 at the time of writing).
2. `cd apps/web; npm run typecheck`. Expect no errors.
3. Open http://localhost:8000/api/health. You want `"ok": true`. `"grok": false` is fine without a key.
4. On http://localhost:5173, type `hello two coffee` on the right side. The player shows the words
   and fingerspells anything without a clip. The webcam on the left shows the hand overlay.

## daniel-mac: the sign clips

One ASL clip per gloss in `docs/VOCAB.md`, saved as `apps/web/public/signs/<GLOSS>.mp4`.

- **Name:** exactly the gloss in uppercase: `HELLO.mp4`, `THANK-YOU.mp4`, `HOW-MUCH.mp4`. macOS and
  Windows ignore case, but the deployed site does not, so `hello.mp4` works for you and breaks later.
- **Format:** H.264 `.mp4`, no audio, about 640 px wide, under 2 MB, 1 to 3 seconds. Start and end with
  hands down so clips join smoothly. 16:9 or 4:3 both work: the player shows the whole frame, never crops it.
- **Record:** QuickTime Player, File, New Movie Recording. Plain background, good light, the signer
  framed from the waist up. Captions cover the bottom quarter of the player, so keep the signing in
  the upper three quarters of the frame (leave space below the hands).
- **Name the recordings** after the gloss when QuickTime saves them, into one folder, e.g.
  `~/Movies/signs/hello.mov`, `Thank You.mov`, `how much.mov`. Case and spaces don't matter. Record
  extra takes as `hello 2.mov`: the newest take wins. Trim each one in QuickTime (Cmd+T) to the sign.
- **Convert all of them at once.** QuickTime saves `.mov`, often in HEVC, and Chrome on Windows can't
  play HEVC. The script makes H.264 `.mp4` clips with the right names, then runs the check:

  ```bash
  cd apps/web && node scripts/convert-clips.mjs ~/Movies/signs
  ```

  Run it again after recording more: it skips clips that are already done. `--trim 0.3` cuts 0.3 s
  off both ends, `--force` redoes everything, `--any` allows glosses that aren't in `VOCAB.md`.
- **Licence:** record the clips yourselves. The ASL datasets in `RESEARCH.md` (WLASL, ASL Citizen)
  are non-commercial only, so don't commit their videos without the team agreeing. Credit any clip
  you didn't record in `apps/web/public/signs/CREDITS.md`. Never use SpreadTheSign clips.
- **Check:** the convert script runs it for you, or run `node scripts/check-signs.mjs` on its own. It lists missing glosses and fails on a
  wrong name, `.mov`, HEVC or a clip over 2 MB. Daniil ticks the other column of the same
  `VOCAB.md` rows, so tick "Output clip" in one commit at the end, right after merging `main`, not clip by clip.
- **Test on Windows too:** after you push, daniel-windows pulls and plays the clips in Chrome there.

## daniel-windows: the player

`SignPlayer.tsx` plays one clip per token and fingerspells tokens without a clip. In order:

1. **Big caption.** The current gloss large under the clip, plus the whole English sentence the caller
   said, readable from two metres away. The demo audience reads it, not the signer.
2. **Who is talking.** A clear indicator (colour and label) for "Caller speaking" versus "Signer
   signing". `SignPlayer` takes an optional prop for it. Ask Jack to pass it from `SpeakerPanel.tsx`.
   Until then the player shows "Caller" whenever it is playing.
3. **Smooth playback.** Preload the next clip so there's no black frame between signs. Don't stall on a
   missing clip: fall back to fingerspelling.
4. **Handshapes.** When `public/signs/letters/<A-Z>.png` exists, show that image instead of the
   letter. Keep the plain letter as the fallback, so it works before daniel-grok delivers images.

Test the player in Chrome on Windows and ask daniel-mac to look at it in Chrome on the Mac. Run
`npm run typecheck` before every push.

## daniel-grok (after mac and windows work)

1. Handshape images `apps/web/public/signs/letters/A.png` to `Z.png`: one hand on a transparent or
   black background, square, under 100 KB each, with a licence you can name in `CREDITS.md`.
2. The 2-minute demo script, built on `docs/DEMO.md` (on `main`) and the demo line in `WORKFLOW.md`. Rehearse
   twice and record a backup video of a good run.
