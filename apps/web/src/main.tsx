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
  // Record mode, local readout, and the typed stand-in for the caller stay in the tiles, hidden until asked for.
  const [controls, setControls] = useState(false);
  const relay = useRelay();

  return (
    <div className={`app ${view}`}>
      <header className="top">
        <h1 className="wordmark">SignBridge</h1>
        <p className="lede">Sign to a hearing caller. Their words come back to you as signs.</p>
        <nav className="views" aria-label="View">
          <button type="button" aria-pressed={view === "live"} onClick={() => setView("live")}>
            Live call
          </button>
          <button type="button" aria-pressed={view === "bench"} onClick={() => setView("bench")}>
            Test bench
          </button>
        </nav>
        {view === "live" && (
          <button type="button" className="quiet" aria-pressed={controls} onClick={() => setControls((open) => !open)}>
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
        <main className={`call${controls ? " controls-open" : ""}`}>
          <SignerPanel />
          <SpeakerPanel
            tokens={relay.tokens}
            sentence={relay.sentence}
            speaker={relay.speaker}
            pending={relay.pending}
            error={relay.error}
            onSend={relay.sendAsCaller}
          />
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
