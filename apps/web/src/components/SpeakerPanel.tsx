// Speech -> Sign. Caller lines arrive on the relay with Grok's sign tokens attached.
// The mic and text box stand in for the caller when the LiveKit call isn't connected.
import { useEffect, useRef, useState } from "react";
import { resetRelay, sendCallerText, subscribeRelay, type RelayMessage, type SignToken } from "../lib/api";
import { SignPlayer, type Speaker } from "./SignPlayer";

type SR = { start(): void; stop(): void; lang: string; interimResults: boolean; onresult: (e: any) => void; onend: () => void };

export function SpeakerPanel() {
  const [text, setText] = useState("");
  const [tokens, setTokens] = useState<SignToken[]>([]);
  const [sentence, setSentence] = useState<string>(); // the caller's words, captioned under the signs
  const [speaker, setSpeaker] = useState<Speaker>(); // undefined: SignPlayer shows "Caller" while signs play
  const [listening, setListening] = useState(false);
  const [waiting, setWaiting] = useState(false);
  const rec = useRef<SR | null>(null);
  const [log, setLog] = useState<RelayMessage[]>([]);

  // Caller lines from the call agent (or the box below) arrive here already translated to signs.
  useEffect(
    () =>
      subscribeRelay((m) => {
        setLog((l) => [...l.slice(-20), m]);
        if (m.direction === "to_signer" && m.payload.tokens) {
          setTokens(m.payload.tokens);
          setSentence(m.text);
          setSpeaker(undefined);
          setWaiting(false);
        }
        if (m.direction === "from_signer") setSpeaker("signer");
      }),
    [],
  );

  const translate = async (t: string) => {
    if (!t.trim()) return;
    setText(t);
    setTokens([]);
    setSentence(undefined);
    setWaiting(true);
    try {
      await sendCallerText(t);
    } catch (e) {
      setWaiting(false);
      alert(`Couldn't translate: ${e}`);
    }
  };

  const toggleMic = () => {
    if (listening) return rec.current?.stop();
    const Ctor = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!Ctor) return alert("Browser speech recognition unavailable: type instead.");
    const r: SR = new Ctor();
    r.lang = "en-US";
    r.interimResults = false;
    r.onresult = (e) => translate(e.results[e.results.length - 1][0].transcript);
    r.onend = () => setListening(false);
    rec.current = r;
    r.start();
    setListening(true);
  };

  return (
    <section className="panel">
      <h2>Speech → Signer</h2>
      <SignPlayer tokens={tokens} sentence={sentence} speaker={speaker} />
      {waiting && <p className="status">Translating…</p>}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          translate(text);
        }}
      >
        <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Say or type something…" />
        <button type="button" onClick={toggleMic}>{listening ? "Stop" : "🎤 Speak"}</button>
        <button type="submit">Sign it</button>
        <button
          type="button"
          onClick={() => {
            resetRelay();
            setLog([]);
            setTokens([]);
            setSentence(undefined);
            setSpeaker(undefined);
          }}
        >
          Reset
        </button>
      </form>
      <ul className="log">
        {log.map((m) => (
          <li key={m.ts} className={m.direction}>
            <b>{m.direction === "to_signer" ? "Caller" : "Signer"}:</b> {m.text}
          </li>
        ))}
      </ul>
    </section>
  );
}
