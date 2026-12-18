// Speech -> Sign. The caller's tile: their words as sign clips, and a box to stand in for them.
// Caller lines arrive on the relay with sign tokens attached (see lib/useRelay.ts).
// The mic and text box stand in for the caller when the LiveKit call isn't connected.
import { useEffect, useRef, useState } from "react";
import type { SignToken } from "../lib/api";
import { SignPlayer, type Speaker } from "./SignPlayer";

// After the last sign, keep the player up this long so the signer can read the caption.
const HOLD_AFTER_MS = 4000;

type SR = { start(): void; stop(): void; lang: string; interimResults: boolean; onresult: (e: any) => void; onend: () => void };

interface Props {
  tokens: SignToken[];
  sentence?: string;
  speaker?: Speaker;
  pending: boolean;
  error?: string;
  onSend: (text: string) => void;
}

export function SpeakerPanel({ tokens, sentence, speaker, pending, error, onSend }: Props) {
  const [text, setText] = useState("");
  const [listening, setListening] = useState(false);
  const [micError, setMicError] = useState<string>();
  const rec = useRef<SR | null>(null);

  // The dark player shows only while the caller's words are being signed. In between, a small
  // card says who is on the other end, so the page is not a black box waiting for speech.
  const [doneWith, setDoneWith] = useState<SignToken[]>();
  const hold = useRef<number | undefined>(undefined);
  useEffect(() => () => window.clearTimeout(hold.current), [tokens]);
  const active = tokens.length > 0 && doneWith !== tokens;
  const finished = () => {
    window.clearTimeout(hold.current);
    const these = tokens;
    hold.current = window.setTimeout(() => setDoneWith(these), HOLD_AFTER_MS);
  };

  const send = (t: string) => {
    if (!t.trim()) return;
    setText(t);
    onSend(t);
  };

  const toggleMic = () => {
    if (listening) return rec.current?.stop();
    const Ctor = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!Ctor) return setMicError("This browser can't listen. Type the caller's line instead.");
    setMicError(undefined);
    const r: SR = new Ctor();
    r.lang = "en-US";
    r.interimResults = false;
    r.onresult = (e) => send(e.results[e.results.length - 1][0].transcript);
    r.onend = () => setListening(false);
    rec.current = r;
    r.start();
    setListening(true);
  };

  return (
    <section className={active ? "tile caller-tile" : "tile caller-tile standby"} aria-label="The caller, in signs">
      {!active && (
        <div className="caller-card" role="status">
          <span className="caller-card-icon" aria-hidden="true">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z" />
            </svg>
          </span>
          <span>
            <b>Hearing caller · English</b>
            <span className="caller-card-note">{pending ? "Translating into signs…" : "Their words appear here in sign language."}</span>
          </span>
        </div>
      )}
      <SignPlayer tokens={tokens} sentence={sentence} speaker={speaker} onFinished={finished} />
      <form
        className="composer"
        onSubmit={(e) => {
          e.preventDefault();
          send(text);
        }}
      >
        <label htmlFor="caller-line" className="sr-only">
          A line for the caller
        </label>
        <input
          id="caller-line"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Type what the caller says"
          autoComplete="off"
        />
        <button type="button" className="quiet" onClick={toggleMic} aria-pressed={listening}>
          {listening ? "Stop listening" : "Listen"}
        </button>
        <button type="submit" className="primary" disabled={pending || !text.trim()}>
          {pending ? "Translating…" : "Show in signs"}
        </button>
      </form>
      {(error || micError) && (
        <p className="problem" role="alert">
          {error ?? micError}
        </p>
      )}
    </section>
  );
}
