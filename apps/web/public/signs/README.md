Put one clip per sign here as `<GLOSS>.mp4` (uppercase gloss, e.g. `HELLO.mp4`). `letters/A.png` to `Z.png` are the
handshapes the player uses to fingerspell words that have no clip.
The server offers these glosses to Grok as the vocabulary for speech → sign.
Only add clips you recorded yourselves or that have a licence allowing reuse, e.g. the public-domain ASL clips from the Internet Archive ASL dictionary (credited in CREDITS.md, reproducible with `scripts/fetch-asl.mjs`): credit every source in CREDITS.md.

## Downloaded clips

Clips we did not record are listed in `asl-sources.json` (source, licence, trim) and reproduced with
`node scripts/fetch-asl.mjs`; their credits are in `CREDITS.md`. A team recording in `~/Movies/signs`
converted with `node scripts/convert-clips.mjs ~/Movies/signs --trim 0.3` overrides the downloaded clip
for the same gloss; update `CREDITS.md` when that happens.
