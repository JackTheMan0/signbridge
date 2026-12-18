import { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import { SignerPanel } from "./components/SignerPanel";
import { SpeakerPanel } from "./components/SpeakerPanel";
import { TestBench } from "./components/TestBench";
import "./styles.css";

type View = "demo" | "bench";

function App() {
  const [view, setView] = useState<View>("demo");
  // Record mode, local TTS and the typed stand-in for the caller stay in the panels, hidden until asked for.
  const [controls, setControls] = useState(false);

  return (
    <main>
      <header>
        <div>
          <h1>SignBridge</h1>
          <p className="lede">A Deaf signer and a hearing caller order coffee, each in their own language.</p>
        </div>
        <nav className="tabs">
          {view === "demo" && (
            <button type="button" className={controls ? "active" : "ghost"} aria-pressed={controls} onClick={() => setControls((c) => !c)}>
              {controls ? "Hide capture controls" : "Capture controls"}
            </button>
          )}
          <button type="button" className={view === "bench" ? "active" : "ghost"} onClick={() => setView(view === "bench" ? "demo" : "bench")}>
            {view === "bench" ? "Back to demo" : "Test bench"}
          </button>
        </nav>
      </header>
      {view === "bench" ? (
        <TestBench />
      ) : (
        <div className={`grid demo${controls ? " controls-open" : ""}`}>
          <div className="side signer-side">
            <div className="side-head">
              <span className="who">Deaf signer</span>
              <span className="what">Signs to the camera. The caller hears it in English.</span>
            </div>
            <SignerPanel />
          </div>
          <div className="side caller-side">
            <div className="side-head">
              <span className="who">Hearing caller</span>
              <span className="what">Speaks on the call. The signer sees it in signs.</span>
            </div>
            <SpeakerPanel />
          </div>
        </div>
      )}
    </main>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
