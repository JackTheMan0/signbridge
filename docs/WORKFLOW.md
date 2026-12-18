# Demo workflow

SignBridge translates. Percept-1 is the voice on the LiveKit call. The hearing caller is the only person in that room. The Deaf signer stays on the SignBridge page.

Percept-1 talks to one participant and sees only that participant's camera. Point it at the caller. Do not ask it to read signs. Recognition stays in SignBridge: MediaPipe, the few-shot recogniser, then Grok.

Percept-1 understands and speaks English only during the beta. The demo is an English call to a pharmacy (`DEMO-PHARMACY.md`). The signs can be ÖGS or ASL. Record the small vocabulary yourselves.

This is the hackathon path. It uses the [Percept-1 LiveKit plugin](https://percept.mazed.ai/). The Mazed Canvas plus MCP server in `ARCHITECTURE.md` is the fallback if the plugin is unavailable.

## Sign to speech

1. The signer signs at the SignBridge webcam.
2. MediaPipe sends hand landmarks. The server recognizes a gloss.
3. Grok turns the gloss into an English sentence.
4. The LiveKit agent calls `generate_reply` and tells Percept-1 to speak that sentence verbatim, in the first person.
5. The caller hears Percept-1 in the room.

## Speech to sign

1. The caller talks in the LiveKit room.
2. Percept-1 calls the tool `show_in_sign_language` with the caller's text. The tool runs in our process.
3. Grok rewrites the sentence as glosses, using only signs we can show.
4. The SignBridge page plays the clips. Unknown words are fingerspelled.

## Demo line

The signer signs `HELLO ME HEAD PAIN`. The caller hears "Hi! My head hurts." The pharmacist asks "Do you have a fever?", and the signer sees `YOU HAVE FEVER`. Drug names such as ibuprofen are fingerspelled, as in real ASL.
