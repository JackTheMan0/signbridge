// Sign -> Speech. Webcam, landmark overlay, live gloss captions, spoken sentence.
// "Record" mode saves labelled examples to the server so the recogniser learns new signs.
import { useEffect, useRef, useState } from "react";
import { LandmarkTracker, type Frame } from "../lib/landmarks";
import { SignSegmenter } from "../lib/segmenter";
import { addTemplate, recogniseSign, sendGlosses, snapshot, speak, subscribeRelay } from "../lib/api";

const SENTENCE_PAUSE_MS = 1800; // no new sign for this long = sentence finished

export function SignerPanel() {
  const video = useRef<HTMLVideoElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [status, setStatus] = useState("Starting camera…");
  const [glosses, setGlosses] = useState<string[]>([]);
  const [sentence, setSentence] = useState("");
  const [recordLabel, setRecordLabel] = useState("");
  const recordRef = useRef(recordLabel);
  recordRef.current = recordLabel;
  const [speakLocally, setSpeakLocally] = useState(true);
  const speakLocallyRef = useRef(speakLocally);
  speakLocallyRef.current = speakLocally;
  const keyframes = useRef<string[]>([]);
  const glossBuf = useRef<string[]>([]);
  const flushTimer = useRef<number | undefined>(undefined);

  useEffect(
    () =>
      subscribeRelay((m) => {
        if (m.direction !== "translation") return;
        setSentence(m.text);
        setStatus("Mazed translated");
        if (speakLocallyRef.current) {
          speak(m.text)
            .then((url) => new Audio(url).play())
            .catch(() => setStatus("Mazed translated. Local voice needs an xAI key."));
        }
      }),
    [],
  );

  useEffect(() => {
    let stop = false;
    const tracker = new LandmarkTracker();

    const finishSentence = async () => {
      const words = glossBuf.current;
      glossBuf.current = [];
      if (!words.length) return;
      // Mazed translates the glosses and speaks the sentence on the call.
      setSentence("");
      setStatus("Sent to Mazed for translation…");
      await sendGlosses(words);
    };

    const segmenter = new SignSegmenter(async (frames: Frame[]) => {
      const label = recordRef.current.trim();
      const shots = keyframes.current.slice(-4);
      keyframes.current = [];
      if (label) {
        const { count } = await addTemplate(label, frames);
        setStatus(`Saved example ${count} of ${label.toUpperCase()}`);
        return;
      }
      const r = await recogniseSign(frames, shots);
      if (!r.gloss) return setStatus("Didn't catch that sign");
      setStatus(`${r.gloss} (${r.source}, ${(r.confidence * 100).toFixed(0)}%)`);
      glossBuf.current.push(r.gloss);
      setGlosses((g) => [...g.slice(-12), r.gloss!]);
      window.clearTimeout(flushTimer.current);
      flushTimer.current = window.setTimeout(finishSentence, SENTENCE_PAUSE_MS);
    });

    (async () => {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } });
      video.current!.srcObject = stream;
      await video.current!.play();
      setStatus("Loading hand tracking…");
      await tracker.init();
      setStatus("Ready: start signing");
      let lastShot = 0;
      const loop = () => {
        if (stop) return;
        const t = performance.now();
        const f = tracker.detect(video.current!, t);
        draw(canvas.current!, video.current!, f);
        if ((f.left || f.right) && t - lastShot > 250) {
          keyframes.current.push(snapshot(video.current!));
          keyframes.current = keyframes.current.slice(-8);
          lastShot = t;
        }
        segmenter.push(f);
        requestAnimationFrame(loop);
      };
      loop();
    })().catch((e) => setStatus(String(e)));

    return () => {
      stop = true;
      (video.current?.srcObject as MediaStream | null)?.getTracks().forEach((t) => t.stop());
    };
  }, []);

  return (
    <section className="panel">
      <h2>Signer → Speech</h2>
      <div className="stage">
        <video ref={video} muted playsInline className="mirror" />
        <canvas ref={canvas} className="overlay mirror" />
      </div>
      <p className="status">{status}</p>
      <p className="glosses">{glosses.join(" ") || "…"}</p>
      <p className="sentence">{sentence}</p>
      <label className="record">
        Record mode: label the next sign as{" "}
        <input value={recordLabel} onChange={(e) => setRecordLabel(e.target.value)} placeholder="e.g. HELLO (empty = recognise)" />
      </label>
      <label className="record">
        <input type="checkbox" checked={speakLocally} onChange={(e) => setSpeakLocally(e.target.checked)} /> Also play
        Mazed's sentence here
      </label>
    </section>
  );
}

function draw(c: HTMLCanvasElement, v: HTMLVideoElement, f: Frame) {
  c.width = v.videoWidth;
  c.height = v.videoHeight;
  const g = c.getContext("2d")!;
  g.clearRect(0, 0, c.width, c.height);
  for (const [hand, colour] of [[f.left, "#4ade80"], [f.right, "#60a5fa"]] as const) {
    if (!hand) continue;
    g.fillStyle = colour;
    for (const [x, y] of hand) g.fillRect(x * c.width - 3, y * c.height - 3, 6, 6);
  }
}
