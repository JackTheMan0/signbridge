// Speech -> Sign. The caller's tile: their words as sign clips, and a box to stand in for them.
// Caller lines arrive on the relay with sign tokens attached (see lib/useRelay.ts).
// The mic and text box stand in for the caller when the LiveKit call isn't connected.
import { useRef, useState } from "react";
import type { SignToken } from "../lib/api";
import { SignPlayer, type Speaker } from "./SignPlayer";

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
    <section className="tile caller-tile" aria-label="The caller, in signs">
      <SignPlayer tokens={tokens} sentence={sentence} speaker={speaker} />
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
