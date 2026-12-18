// Speech -> Sign. Captures the hearing person's speech, turns it into sign tokens via Grok,
// and plays them. Browser speech recognition keeps the MVP dependency-free; the Mazed
// call agent replaces it once wired in (it already transcribes the caller).
import { useEffect, useRef, useState } from "react";
import { subscribeRelay, textToSign, type RelayMessage, type SignToken } from "../lib/api";
import { SignPlayer } from "./SignPlayer";

type SR = { start(): void; stop(): void; lang: string; interimResults: boolean; onresult: (e: any) => void; onend: () => void };

export function SpeakerPanel() {
  const [text, setText] = useState("");
  const [tokens, setTokens] = useState<SignToken[]>([]);
  const [listening, setListening] = useState(false);
  const rec = useRef<SR | null>(null);
  const [log, setLog] = useState<RelayMessage[]>([]);

  // Caller lines from the Mazed call agent arrive here already translated to sign tokens.
  useEffect(
    () =>
      subscribeRelay((m) => {
        setLog((l) => [...l.slice(-20), m]);
        if (m.direction === "to_signer" && m.payload.tokens) setTokens(m.payload.tokens);
      }),
    [],
  );

  const translate = async (t: string) => {
    if (!t.trim()) return;
    setText(t);
    setTokens((await textToSign(t)).tokens);
  };

  const toggleMic = () => {
    if (listening) return rec.current?.stop();
    const Ctor = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!Ctor) return alert("Browser speech recognition unavailable: type instead, or use the Mazed agent.");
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
      <SignPlayer tokens={tokens} />
      <form
        onSubmit={(e) => {
          e.preventDefault();
          translate(text);
        }}
      >
        <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Say or type something…" />
        <button type="button" onClick={toggleMic}>{listening ? "Stop" : "🎤 Speak"}</button>
        <button type="submit">Sign it</button>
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
