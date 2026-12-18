// The shared transcript. The signer's lines sit on the left under their camera, the caller's on the
// right under their tile, and each line keeps the glosses it was signed in.
import { useEffect, useRef } from "react";
import type { RelayMessage } from "../lib/api";

export function Conversation({ log }: { log: RelayMessage[] }) {
  const list = useRef<HTMLOListElement>(null);

  useEffect(() => {
    const el = list.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [log]);

  return (
    <section className="conversation" aria-label="Conversation">
      <ol className="thread" ref={list} aria-live="polite">
        {log.length === 0 && (
          <li className="empty">Nothing said yet. Sign to the camera, or type a line for the caller.</li>
        )}
        {log.map((m) => {
          const caller = m.direction === "to_signer";
          const glosses = caller ? m.payload.tokens?.map((t) => t.gloss) : m.payload.glosses;
          return (
            <li key={`${m.ts}-${m.direction}`} className={caller ? "line caller" : "line signer"}>
              <span className="who">{caller ? "Caller" : "Signer"}</span>
              <p className="words">{m.text}</p>
              {glosses?.length ? (
                <p className="gloss-line">
                  {glosses.map((g, n) => (
                    <span key={n}>{g}</span>
                  ))}
                </p>
              ) : null}
            </li>
          );
        })}
      </ol>
    </section>
  );
}
