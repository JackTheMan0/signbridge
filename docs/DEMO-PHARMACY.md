# Demo: a Deaf person calls a pharmacy

The 90-second jury demo. A Deaf person with a headache calls a pharmacy. The signer is at the
SignBridge page; the pharmacist is on a LiveKit call with Mazed Percept-1. How to start everything
is in [`DEMO.md`](DEMO.md).

Every signer line below is the output of the no-key phrasebook on `main`, and every caller line the
output of the no-key English-to-sign path. With `XAI_API_KEY` set, Grok words the sentences and can
use the conversation so far.

## The conversation

Sign language ASL, speech English. Signer at the webcam. Caller = the pharmacist, on the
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

## Signs and clips for this scene

- **Recognised from the webcam:** `HELLO`, `ME`, `HEAD`, `PAIN`, `CAN`, `NO`, `TAKE`, `ASPIRIN`,
  `YES`, `HOW-MUCH`, `THANK-YOU`, `BYE`, each recorded by the team on the day. `ASPIRIN` is a
  consistent sign for a pill rather than a standard one.
- **Shown as clips:** `HAVE`, `FEVER`, `FOR`, `NOW`, `TEN`, `IT`, `YOU`, `ME`, `READY` and the rest
  of the 25 clips in [`apps/web/public/signs`](../apps/web/public/signs/CREDITS.md).
- **Fingerspelled on purpose:** `IBUPROFEN` and `EURO`. Drug names are fingerspelled in real ASL
  too.

To add a sign on the demo laptop, open **Teach & type**, type the gloss, and sign it two or more
times. Check `curl localhost:8000/api/health`: `vocabulary` must list it.

## Fallback injects (from a terminal)

Paste these if the camera misses a line, so the call still hears the sentence:

```bash
curl -X POST localhost:8000/api/relay/from-signer -H 'content-type: application/json' -d '{"glosses":["HELLO","ME","HEAD","PAIN"]}'
curl -X POST localhost:8000/api/relay/from-signer -H 'content-type: application/json' -d '{"glosses":["ME","CAN","NO","TAKE","ASPIRIN"]}'
curl -X POST localhost:8000/api/relay/from-signer -H 'content-type: application/json' -d '{"glosses":["YES","HOW-MUCH"]}'
curl -X POST localhost:8000/api/relay/from-signer -H 'content-type: application/json' -d '{"glosses":["THANK-YOU","BYE"]}'
```

If the call drops, open **Teach & type** and type the pharmacist's line.

## Script (90 seconds)

| Time | Who | Does or says |
|---|---|---|
| 0:00 | Julian | "If you're Deaf, you can't just call the pharmacy when you're sick. SignBridge lets you." |
| 0:10 | Julian | "Left: the signer's camera. Right: a normal phone call. On the line is **Mazed Percept-1**, a voice agent on LiveKit." |
| 0:15 | Signer | Signs line 1. Percept says *"Hi! My head hurts."* |
| 0:25 | Pharmacist | "Do you have a fever?" The terminal shows `show_in_sign_language`, the page plays the signs. |
| 0:35 | Signer | Signs line 3. Percept says *"I can't take an aspirin."* |
| 0:45 | Pharmacist | "I have ibuprofen for you." The page fingerspells I-B-U-P-R-O-F-E-N. |
| 0:55 | Signer | `YES HOW-MUCH`, then `THANK-YOU BYE`. |
| 1:05 | Julian | "MediaPipe sees the hands in the browser. **Grok** turns signs into a sentence and English into sign order. **Percept-1** listens and speaks on the call. No video leaves the laptop." |
| 1:20 | Julian | "A new sign needs **two recordings**. That is how we added the pharmacy signs this afternoon." |
| 1:28 | Julian | "Built today with Grok Build." End. |

Before going on stage: set `XAI_API_KEY` and restart the API (without it the signer page says
"Grok is off"), reset the relay, press **Clear conversation**, run the whole conversation once.
