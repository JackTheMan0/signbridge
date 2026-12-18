// One subscription to the relay for the whole page: the caller's tile, the transcript and the
// caller line box all read from here, so Clear empties all three at once.
import { useEffect, useRef, useState } from "react";
import type { Speaker } from "../components/SignPlayer";
import { resetRelay, sendCallerText, subscribeRelay, type RelayMessage, type SignToken } from "./api";

const SIGNER_BADGE_MS = 4000; // the green "Signer signing" badge falls back to idle after this

export function useRelay() {
  const [log, setLog] = useState<RelayMessage[]>([]);
  const [tokens, setTokens] = useState<SignToken[]>([]);
  const [sentence, setSentence] = useState<string>(); // the caller's words, captioned under the signs
  const [speaker, setSpeaker] = useState<Speaker>(); // undefined: SignPlayer shows "Caller" while signs play
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string>();
  const idle = useRef<number | undefined>(undefined);

  useEffect(() => {
    const stop = subscribeRelay((m) => {
      setLog((l) => [...l.slice(-40), m]);
      if (m.direction === "to_signer" && m.payload.tokens) {
        window.clearTimeout(idle.current);
        setTokens(m.payload.tokens);
        setSentence(m.text);
        setSpeaker(undefined);
        setPending(false);
      }
      if (m.direction === "from_signer") {
        setSpeaker("signer");
        window.clearTimeout(idle.current);
        idle.current = window.setTimeout(() => setSpeaker("idle"), SIGNER_BADGE_MS);
      }
    });
    return () => {
      stop();
      window.clearTimeout(idle.current);
    };
  }, []);

  /** Stand in for the caller: the server turns the English into signs and the stream brings them back. */
  const sendAsCaller = async (text: string) => {
    if (!text.trim()) return;
    setError(undefined);
    setTokens([]);
    setSentence(undefined);
    setPending(true);
    try {
      await sendCallerText(text);
    } catch (e) {
      setPending(false);
      setError(`Couldn't show that in signs: ${e instanceof Error ? e.message : e}`);
    }
  };

  const clear = async () => {
    window.clearTimeout(idle.current);
    setLog([]);
    setTokens([]);
    setSentence(undefined);
    setSpeaker(undefined);
    setPending(false);
    setError(undefined);
    try {
      await resetRelay();
    } catch (e) {
      setError(`Couldn't clear the conversation on the server: ${e instanceof Error ? e.message : e}`);
    }
  };

  return { log, tokens, sentence, speaker, pending, error, sendAsCaller, clear };
}
