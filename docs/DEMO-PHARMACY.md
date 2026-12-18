# Demo: pharmacy call (replaces the café)

Decided by Julian at 16:50 on 18 Dec. The jury demo is now a Deaf person calling a pharmacy, not a
café. Same app, same relay, no code changes. This file says what each person needs to do before
judging.

Every signer line below was checked against the no-key phrasebook (`compose_glosses` on `main` at
`602ac27`). Every caller line was checked against the no-key English-to-sign path. With
`XAI_API_KEY` set, Grok words the sentences more naturally; without it they still come out as
shown.

## The conversation

Sign language ASL, speech English. Signer = Daniil at the webcam. Caller = the pharmacist, on the
LiveKit console with Percept-1.

| # | Who | Signs or says | What the other side gets |
|---|---|---|---|
| 1 | Signer | `HELLO ME HEAD PAIN` | Percept says: *"Hi! My head hurts."* |
| 2 | Pharmacist | "Do you have a fever?" | Signs: `YOU HAVE FEVER` |
| 3 | Signer | `ME CAN NO TAKE ASPIRIN` | Percept says: *"I can't take an aspirin."* |
| 4 | Pharmacist | "I have ibuprofen for you." | Signs: `ME HAVE IBUPROFEN FOR YOU`, with **IBUPROFEN fingerspelled** |
| 5 | Signer | `YES HOW-MUCH` | Percept says: *"Yes. How much is that?"* |
| 6 | Pharmacist | "Ten euros. It is ready now." | Signs: `TEN EURO IT READY NOW` |
| 7 | Signer | `THANK-YOU BYE` | Percept says: *"Thank you. Bye."* |

For a 90-second demo, play lines 1 to 5 and 7. Skip 6 if time is short.

Sign each line, then lower the hands and wait. Each line is one sentence. Two ideas in one line
(for example `HELLO ME HEAD PAIN ME NEED MEDICINE`) lose the second idea without Grok.

Talking point for line 4: drug names are fingerspelled in real ASL too, so this is correct
behaviour, not a gap.

## Daniil: new sign templates (2 takes each, like the café signs)

Already recorded and reused: `HELLO`, `ME`, `NO`, `YES`, `HOW-MUCH`, `THANK-YOU`, `BYE`.

Record these five. Type the gloss exactly as written in the record field.

| Gloss | Used in |
|---|---|
| `HEAD` | line 1 |
| `PAIN` | line 1 (also in the 214-sign ASL model, but record it so the template wins) |
| `CAN` | line 3 |
| `TAKE` | line 3 |
| `ASPIRIN` | line 3 (any consistent sign, for example PILL; it is a template) |

Optional, only if time is left: `NEED`, `MEDICINE` (for the backup line `ME NEED MEDICINE`, which
becomes *"I need a medicine, please."*).

After recording, check `curl localhost:8000/api/health`: `vocabulary` must list the new glosses.

## sydodani: clips for the pharmacist's lines

Without a clip a word is fingerspelled. That works, but it is slow for common words. In order of
value:

1. `HAVE`, `FEVER` (line 2)
2. `FOR`, `NOW` (lines 4 and 6)
3. `TEN`, `EURO`, `IT` (line 6; fine to leave fingerspelled)

Do **not** add a clip for `IBUPROFEN`. The fingerspelling is part of the demo.

## Fallback injects (Jack's terminal)

Same as the café runbook in [`DEMO.md`](DEMO.md), with the new lines:

```bash
curl -X POST localhost:8000/api/relay/from-signer -H 'content-type: application/json' -d '{"glosses":["HELLO","ME","HEAD","PAIN"]}'
curl -X POST localhost:8000/api/relay/from-signer -H 'content-type: application/json' -d '{"glosses":["ME","CAN","NO","TAKE","ASPIRIN"]}'
curl -X POST localhost:8000/api/relay/from-signer -H 'content-type: application/json' -d '{"glosses":["YES","HOW-MUCH"]}'
curl -X POST localhost:8000/api/relay/from-signer -H 'content-type: application/json' -d '{"glosses":["THANK-YOU","BYE"]}'
```

If the call drops, open **Capture controls** and type the pharmacist's line.

## Script (90 seconds)

| Time | Who | Does or says |
|---|---|---|
| 0:00 | Julian | "If you're Deaf, you can't just call the pharmacy when you're sick. SignBridge lets you." |
| 0:10 | Julian | "Left: the signer's camera. Right: a normal phone call. On the line is **Mazed Percept-1**, a voice agent on LiveKit." |
| 0:15 | Daniil | Signs line 1. Percept says *"Hi! My head hurts."* |
| 0:25 | Pharmacist | "Do you have a fever?" The terminal shows `show_in_sign_language`, the page plays the signs. |
| 0:35 | Daniil | Signs line 3. Percept says *"I can't take an aspirin."* |
| 0:45 | Pharmacist | "I have ibuprofen for you." The page fingerspells I-B-U-P-R-O-F-E-N. |
| 0:55 | Daniil | `YES HOW-MUCH`, then `THANK-YOU BYE`. |
| 1:05 | Julian | "MediaPipe sees the hands in the browser. **Grok** turns signs into a sentence and English into sign order. **Percept-1** listens and speaks on the call. No video leaves the laptop." |
| 1:20 | Julian | "A new sign needs **two recordings**. That is how we added the pharmacy signs this afternoon." |
| 1:28 | Julian | "Built today with Grok Build." End. |

Before going on stage: set `XAI_API_KEY` and restart the API (without it the signer page says
"Grok is off"), reset the relay, press **Clear conversation**, run the whole conversation once.
