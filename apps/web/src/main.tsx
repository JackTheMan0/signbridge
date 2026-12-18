import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { Conversation } from "./components/Conversation";
import { SignerPanel } from "./components/SignerPanel";
import { SpeakerPanel } from "./components/SpeakerPanel";
import { TestBench } from "./components/TestBench";
import { getHealth } from "./lib/api";
import { useRelay } from "./lib/useRelay";
import "./styles.css";

type View = "live" | "bench";

function App() {
  const [view, setView] = useState<View>("live");
  // Teach a sign, local TTS and the typed caller stand-in stay mounted, hidden until asked for (from #20).
  const [controls, setControls] = useState(false);
  const relay = useRelay();
  // Opening the controls puts the cursor in "Sign name", so teaching starts with typing.
  useEffect(() => {
    if (controls) window.setTimeout(() => document.querySelector<HTMLInputElement>(".teach .field input")?.focus(), 0);
  }, [controls]);
  // Which model bridges the two languages right now, straight from the server.
  const [model, setModel] = useState("…");
  useEffect(() => {
    getHealth()
      .then((h) => {
        const llm = (h as { llm?: string | null }).llm ?? (h.grok ? "grok" : null);
        setModel(llm === "grok" ? "Grok" : llm === "claude" ? "Claude" : "Rules");
      })
      .catch(() => setModel("Offline"));
  }, []);

  return (
    <div className={`app ${view}`}>
      <header className="top">
        <h1 className="wordmark">
          <svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true">
            <circle cx="15" cy="20" r="12" fill="#1F9D55" />
            <circle cx="25" cy="20" r="12" fill="#2F6BFF" fillOpacity=".9" />
            <path d="M13 20h14M23 16l4 4-4 4" stroke="#fff" strokeWidth="2.4" fill="none" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          SignBridge
        </h1>
        <p className="lede">Sign language ⇄ speech, live on a real video call.</p>
        <nav className="views" aria-label="View">
          <button type="button" aria-pressed={view === "live"} onClick={() => setView("live")}>
            Live call
          </button>
          <button type="button" aria-pressed={view === "bench"} onClick={() => setView("bench")}>
            Test bench
          </button>
        </nav>
        {view === "live" && (
          <button
            type="button"
            className="quiet labelled"
            aria-pressed={controls}
            title={controls ? "Hide capture controls" : "Capture controls: teach a sign, type for the caller"}
            onClick={() => setControls((c) => !c)}
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
              <path d="M4 7h10M18 7h2M4 17h4M12 17h8" />
              <circle cx="16" cy="7" r="2" />
              <circle cx="10" cy="17" r="2" />
            </svg>
            {controls ? "Done" : "Teach & type"}
          </button>
        )}
        {view === "live" && relay.log.length > 0 && (
          <button type="button" className="quiet clear" onClick={relay.clear}>
            Clear conversation
          </button>
        )}
      </header>
      {view === "live" ? (
        <main className={controls ? "call controls-open" : "call"}>
          <div className="side signer-side">
            <SignerPanel />
          </div>
          <div className="bridge" aria-label={`Translated by ${model}`}>
            <svg className="flow to-caller" width="30" height="16" viewBox="0 0 30 16" aria-hidden="true">
              <path d="M2 8h24M20 2l6 6-6 6" stroke="currentColor" strokeWidth="3" fill="none" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            <div className="bridge-card">
              <span className="bridge-label">Bridge</span>
              <span className="bridge-model">{model}</span>
            </div>
            <svg className="flow to-signer" width="30" height="16" viewBox="0 0 30 16" aria-hidden="true">
              <path d="M28 8H4M10 2L4 8l6 6" stroke="currentColor" strokeWidth="3" fill="none" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </div>
          <div className="side caller-side">
            <SpeakerPanel
              tokens={relay.tokens}
              sentence={relay.sentence}
              speaker={relay.speaker}
              pending={relay.pending}
              error={relay.error}
              onSend={relay.sendAsCaller}
            />
          </div>
          <Conversation log={relay.log} />
        </main>
      ) : (
        <main className="bench-view">
          <TestBench />
        </main>
      )}
    </div>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
