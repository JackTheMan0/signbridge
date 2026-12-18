import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { SignerPanel } from "./components/SignerPanel";
import { SpeakerPanel } from "./components/SpeakerPanel";
import "./styles.css";

function App() {
  return (
    <main>
      <header>
        <h1>SignBridge</h1>
        <p>Sign language ⇄ speech, live. Grok translates; Mazed Percept-1 speaks on the call.</p>
      </header>
      <div className="grid">
        <SignerPanel />
        <SpeakerPanel />
      </div>
    </main>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
