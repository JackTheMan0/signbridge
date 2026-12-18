import { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import { SignerPanel } from "./components/SignerPanel";
import { SpeakerPanel } from "./components/SpeakerPanel";
import { TestBench } from "./components/TestBench";
import "./styles.css";

type View = "bench" | "live";

function App() {
  const [view, setView] = useState<View>("bench");

  return (
    <main>
      <header>
        <div>
          <h1>SignBridge</h1>
          <p>Test the sign ⇄ speech pipeline. Grok writes the language. Mazed carries the call.</p>
        </div>
        <nav className="tabs">
          <button type="button" className={view === "bench" ? "active" : "ghost"} onClick={() => setView("bench")}>
            Test bench
          </button>
          <button type="button" className={view === "live" ? "active" : "ghost"} onClick={() => setView("live")}>
            Live camera
          </button>
        </nav>
      </header>
      {view === "bench" ? (
        <TestBench />
      ) : (
        <div className="grid">
          <SignerPanel />
          <SpeakerPanel />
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
