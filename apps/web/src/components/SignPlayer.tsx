// Plays a sequence of sign tokens.
// MVP renderer: a video clip per gloss from /public/signs/<GLOSS>.mp4 (record these yourselves),
// falling back to fingerspelling letter cards. Stretch goal: drive a 3D avatar from pose sequences.
import { useEffect, useState } from "react";
import type { SignToken } from "../lib/api";

const LETTER_MS = 450;

export function SignPlayer({ tokens }: { tokens: SignToken[] }) {
  const [i, setI] = useState(0);
  const [letter, setLetter] = useState<string | null>(null);
  const tok = tokens[i];

  useEffect(() => setI(0), [tokens]);

  useEffect(() => {
    if (!tok?.fingerspell) return;
    const letters = tok.gloss.replace(/[^A-Z]/gi, "").toUpperCase().split("");
    let k = 0;
    setLetter(letters[0] ?? null);
    const id = window.setInterval(() => {
      k += 1;
      if (k >= letters.length) {
        window.clearInterval(id);
        setLetter(null);
        setI((n) => n + 1);
      } else setLetter(letters[k]);
    }, LETTER_MS);
    return () => window.clearInterval(id);
  }, [tok]);

  if (!tok) return <div className="sign-player idle">Waiting for speech…</div>;

  return (
    <div className="sign-player">
      {tok.fingerspell ? (
        <div className="letter">{letter}</div>
      ) : (
        <video
          key={`${i}-${tok.gloss}`}
          src={`/signs/${encodeURIComponent(tok.gloss)}.mp4`}
          autoPlay
          muted
          playsInline
          onEnded={() => setI((n) => n + 1)}
          onError={() => setI((n) => n + 1)}
        />
      )}
      <div className="caption">{tokens.map((t, k) => (k === i ? `[${t.gloss}]` : t.gloss)).join(" ")}</div>
    </div>
  );
}
