// Bench for the pieces that already work without a live Mazed call:
// health, gloss → sentence, English → sign tokens, and the signer/caller relay.
import { useEffect, useState } from "react";
import {
  composeSentence,
  getHealth,
  sendAsCaller,
  sendGlosses,
  speak,
  subscribeRelay,
  textToSign,
  type Health,
  type RelayMessage,
  type SignToken,
} from "../lib/api";
import { SignPlayer } from "./SignPlayer";

const CAFE_GLOSSES = [
  "HELLO",
  "THANK-YOU",
  "PLEASE",
  "YES",
  "NO",
  "ME",
  "YOU",
  "WANT",
  "COFFEE",
  "TEA",
  "WATER",
  "TWO",
  "HOW-MUCH",
  "NAME",
  "WHAT",
  "READY",
  "WAIT",
  "GOOD",
  "BYE",
];

const SAMPLE_LINES = [
  "Hi, I would like two coffees please.",
  "What is your name?",
  "Thank you, goodbye.",
];

function errText(e: unknown) {
  return e instanceof Error ? e.message : String(e);
}

export function TestBench() {
  const [health, setHealth] = useState<Health | null>(null);
  const [offline, setOffline] = useState("");
  const [glosses, setGlosses] = useState("ME WANT COFFEE TWO");
  const [sentence, setSentence] = useState("");
  const [composeError, setComposeError] = useState("");
  const [composing, setComposing] = useState(false);
  const [english, setEnglish] = useState(SAMPLE_LINES[0]);
  const [tokens, setTokens] = useState<SignToken[]>([]);
  const [signError, setSignError] = useState("");
  const [signing, setSigning] = useState(false);
  const [log, setLog] = useState<RelayMessage[]>([]);

  useEffect(() => {
    let stop = false;
    const pull = async () => {
      try {
        const h = await getHealth();
        if (!stop) {
          setHealth(h);
          setOffline("");
        }
      } catch (e) {
        if (!stop) setOffline(errText(e));
      }
    };
    pull();
    const id = window.setInterval(pull, 4000);
    return () => {
      stop = true;
      window.clearInterval(id);
    };
  }, []);

  useEffect(
    () =>
      subscribeRelay((m) => {
        setLog((l) => [...l.slice(-30), m]);
        if (m.direction === "to_signer" && m.payload.tokens) setTokens(m.payload.tokens);
      }),
    [],
  );

  const recorded = new Set(health?.vocabulary ?? []);
  const clips = new Set(health?.clips ?? []);
  const glossChoices = [
    ...CAFE_GLOSSES,
    ...(health?.lexicon ?? []).filter((g) => !CAFE_GLOSSES.includes(g)),
  ];

  const addGloss = (g: string) => setGlosses((cur) => (cur.trim() ? `${cur.trim()} ${g}` : g));

  const compose = async () => {
    const words = glosses.trim().split(/\s+/).filter(Boolean);
    if (!words.length) return;
    setComposing(true);
    setComposeError("");
    try {
      const { text } = await composeSentence(words);
      setSentence(text);
    } catch (e) {
      setComposeError(errText(e));
    } finally {
      setComposing(false);
    }
  };

  const saySentence = async () => {
    if (!sentence) return;
    setComposeError("");
    try {
      const url = await speak(sentence);
      const audio = new Audio(url);
      audio.onended = () => URL.revokeObjectURL(url);
      await audio.play();
    } catch (e) {
      setComposeError(errText(e));
    }
  };

  const pushSigner = async () => {
    const words = glosses.trim().split(/\s+/).filter(Boolean);
    if (!words.length) return;
    setComposeError("");
    try {
      const { text } = await sendGlosses(words);
      setSentence(text);
    } catch (e) {
      setComposeError(errText(e));
    }
  };

  const showSigns = async (text: string) => {
    if (!text.trim()) return;
    setEnglish(text);
    setSigning(true);
    setSignError("");
    try {
      setTokens((await textToSign(text)).tokens);
    } catch (e) {
      setSignError(errText(e));
    } finally {
      setSigning(false);
    }
  };

  const pushCaller = async () => {
    if (!english.trim()) return;
    setSigning(true);
    setSignError("");
    try {
      setTokens((await sendAsCaller(english)).tokens);
    } catch (e) {
      setSignError(errText(e));
    } finally {
      setSigning(false);
    }
  };

  return (
    <section className="bench">
      <div className="pills" role="status">
        {offline ? (
          <span className="pill bad">API offline</span>
        ) : health ? (
          <span className="pill ok">API online</span>
        ) : (
          <span className="pill">Checking API…</span>
        )}
        <span className="pill">
          {health ? `${health.sign_language} → ${health.spoken_language}` : "ASL → en"}
        </span>
        <span className={health?.grok ? "pill ok" : "pill warn"}>{health?.grok ? "Grok key set" : "Grok key missing"}</span>
        <span className={health?.mazed ? "pill ok" : "pill warn"}>{health?.mazed ? "Mazed key set" : "Mazed key missing"}</span>
        <span className="pill">{health ? `${health.vocabulary.length} recorded signs` : "…"}</span>
        <span className="pill">{health ? `${health.clips.length} sign clips` : "…"}</span>
      </div>
      {offline && (
        <p className="error">
          The bench cannot reach the API ({offline}). Start it with{" "}
          <code>cd apps/server && uv run uvicorn signbridge.main:app --reload --port 8000</code>.
        </p>
      )}
      {!offline && health && !health.grok && (
        <p className="note">
          English → signs still runs word by word. Gloss → sentence and local speech need <code>XAI_API_KEY</code> in{" "}
          <code>apps/server/.env</code>.
        </p>
      )}

      <div className="grid">
        <article className="panel">
          <h2>Signs → English</h2>
          <p className="note">
            Tap a gloss. The list is the café script plus the ASL Citizen lexicon. An outline means you have recorded a template for it.
          </p>
          <div className="chips">
            {glossChoices.map((g) => (
              <button
                key={g}
                type="button"
                className={recorded.has(g) ? "chip known" : "chip"}
                title={recorded.has(g) ? "Template recorded" : "No recorded template yet"}
                onClick={() => addGloss(g)}
              >
                {g}
              </button>
            ))}
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              compose();
            }}
          >
            <input
              value={glosses}
              onChange={(e) => setGlosses(e.target.value.toUpperCase())}
              placeholder="ME WANT COFFEE"
              aria-label="Gloss stream"
            />
            <button type="submit" disabled={composing}>
              {composing ? "Composing…" : "Compose"}
            </button>
            <button type="button" className="ghost" onClick={() => setGlosses("")}>
              Clear
            </button>
          </form>
          <p className="sentence">{sentence || "…"}</p>
          <div className="row">
            <button type="button" onClick={saySentence} disabled={!sentence}>
              Speak here
            </button>
            <button type="button" className="ghost" onClick={pushSigner} disabled={!sentence && !glosses.trim()}>
              Send as signer
            </button>
          </div>
          {composeError && <p className="error">{composeError}</p>}
        </article>

        <article className="panel">
          <h2>English → signs</h2>
          <p className="note">
            A word with a clip in <code>public/signs</code> plays as video. Every other word is fingerspelled, one letter at a time.
          </p>
          <div className="chips">
            {SAMPLE_LINES.map((line) => (
              <button key={line} type="button" className="chip" onClick={() => showSigns(line)}>
                {line}
              </button>
            ))}
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              showSigns(english);
            }}
          >
            <input
              value={english}
              onChange={(e) => setEnglish(e.target.value)}
              placeholder="Say or type something…"
              aria-label="English sentence"
            />
            <button type="submit" disabled={signing}>
              {signing ? "Translating…" : "Show signs"}
            </button>
          </form>
          <div className="row">
            <button type="button" className="ghost" onClick={pushCaller} disabled={signing || !english.trim()}>
              Send as caller
            </button>
          </div>
          <div className="tokens">
            {tokens.map((t, i) => (
              <span key={`${i}-${t.gloss}`} className={t.fingerspell ? "token spell" : "token"} title={t.fingerspell ? "Fingerspelled" : "In vocabulary"}>
                {t.gloss}
                {clips.has(t.gloss) ? "" : t.fingerspell ? " · spell" : " · no clip"}
              </span>
            ))}
          </div>
          <SignPlayer tokens={tokens} />
          {signError && <p className="error">{signError}</p>}
        </article>
      </div>

      <article className="panel log-panel">
        <h2>Call relay</h2>
        <p className="note">
          This is the queue the Mazed agent reads. “Send as signer” and “Send as caller” land here over the live stream.
        </p>
        {log.length === 0 ? (
          <p className="status">No messages yet.</p>
        ) : (
          <ul className="log">
            {log.map((m) => (
              <li key={m.ts} className={m.direction}>
                <b>{m.direction === "to_signer" ? "Caller" : "Signer"}:</b> {m.text}
              </li>
            ))}
          </ul>
        )}
      </article>
    </section>
  );
}
