import { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import { Conversation } from "./components/Conversation";
import { SignerPanel } from "./components/SignerPanel";
import { SpeakerPanel } from "./components/SpeakerPanel";
import { TestBench } from "./components/TestBench";
import { useRelay } from "./lib/useRelay";
import "./styles.css";

type View = "live" | "bench";

function App() {
  const [view, setView] = useState<View>("live");
  // Teach a sign, local TTS and the typed caller stand-in stay mounted, hidden until asked for (from #20).
  const [controls, setControls] = useState(false);
  const relay = useRelay();

  return (
    <div className={`app ${view}`}>
      <header className="top">
        <h1 className="wordmark">
          Sign<span>Bridge</span>
        </h1>
        <p className="lede">A Deaf signer and a hearing caller order coffee, each in their own language.</p>
        <nav className="views" aria-label="View">
          <button type="button" aria-pressed={view === "live"} onClick={() => setView("live")}>
            Live call
          </button>
          <button type="button" aria-pressed={view === "bench"} onClick={() => setView("bench")}>
            Test bench
          </button>
        </nav>
        {view === "live" && (
          <button type="button" className="quiet" aria-pressed={controls} onClick={() => setControls((c) => !c)}>
            {controls ? "Hide capture controls" : "Capture controls"}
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
            <p className="side-head">
              <b>Deaf signer</b> signs to the camera. The caller hears it in English.
            </p>
            <SignerPanel />
          </div>
          <div className="side caller-side">
            <p className="side-head">
              <b>Hearing caller</b> speaks on the call. The signer sees it in signs.
            </p>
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
