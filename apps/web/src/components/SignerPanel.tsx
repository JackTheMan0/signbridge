// Sign -> Speech. Your tile: webcam, landmark overlay, and a subtitle bar that shows the glosses
// as they are read, then the English sentence sent to the caller.
// "Teach a sign" saves labelled examples to the server so the recogniser learns new signs.
import { useEffect, useRef, useState } from "react";
import { LandmarkTracker, type Frame } from "../lib/landmarks";
import { SignSegmenter } from "../lib/segmenter";
import { addTemplate, getVocabulary, recogniseSign, sendGlosses, snapshot, speak } from "../lib/api";

const SENTENCE_PAUSE_MS = 1800; // no new sign for this long = sentence finished

export function SignerPanel() {
  const video = useRef<HTMLVideoElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [ready, setReady] = useState(false);
  const [status, setStatus] = useState("Starting the camera…");
  const [glosses, setGlosses] = useState<string[]>([]); // the sentence being signed now
  const [sentence, setSentence] = useState(""); // the last sentence sent to the caller
  const [vocabulary, setVocabulary] = useState<string[]>();
  const [handsInView, setHandsInView] = useState(false);
  const [teachLabel, setTeachLabel] = useState("");
  const teachRef = useRef(teachLabel);
  teachRef.current = teachLabel;
  const [speakLocally, setSpeakLocally] = useState(true);
  const speakLocallyRef = useRef(speakLocally);
  speakLocallyRef.current = speakLocally;
  const keyframes = useRef<string[]>([]);
  const glossBuf = useRef<string[]>([]);
  const flushTimer = useRef<number | undefined>(undefined);

  const refreshVocabulary = () =>
    getVocabulary()
      .then(setVocabulary)
      .catch(() => setVocabulary(undefined));

  useEffect(() => {
    refreshVocabulary();
  }, []);

  useEffect(() => {
    let stop = false;
    let hands = false;
    const tracker = new LandmarkTracker();

    const finishSentence = async () => {
      const words = glossBuf.current;
      glossBuf.current = [];
      if (!words.length) return;
      // The server writes the sentence; the call agent speaks it to the caller.
      setStatus("Writing the sentence…");
      let text: string;
      try {
        const sent = await sendGlosses(words);
        text = sent.text;
        setSentence(text);
        setGlosses((g) => g.slice(words.length));
        setStatus(sent.source === "grok" ? "Sent to the caller" : "Sent to the caller, worded by the phrasebook (Grok is off)");
      } catch (e) {
        setStatus(`Couldn't send that to the caller: ${e instanceof Error ? e.message : e}`);
        return;
      }
      if (!speakLocallyRef.current) return;
      try {
        await new Audio(await speak(text)).play();
      } catch {
        setStatus("Sent to the caller. Reading it aloud here needs Grok, which is off.");
      }
    };

    const segmenter = new SignSegmenter(async (frames: Frame[]) => {
      const label = teachRef.current.trim().toUpperCase();
      const shots = keyframes.current.slice(-4);
      keyframes.current = [];
      if (label) {
        try {
          const { count } = await addTemplate(label, frames);
          setStatus(`Saved example ${count} of ${label}. Sign it again, or clear the name to go back to reading signs.`);
          refreshVocabulary();
        } catch (e) {
          setStatus(`Couldn't save that example: ${e instanceof Error ? e.message : e}`);
        }
        return;
      }
      const r = await recogniseSign(frames, shots);
      if (!r.gloss) return setStatus("Didn't catch that sign. Try it again, a little slower.");
      setStatus(`Read ${r.gloss}, ${(r.confidence * 100).toFixed(0)}% sure`);
      if (!glossBuf.current.length) setSentence("");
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
      setReady(true);
      setStatus("");
      let lastShot = 0;
      const loop = () => {
        if (stop) return;
        const t = performance.now();
        const f = tracker.detect(video.current!, t);
        draw(canvas.current!, video.current!, f);
        const seen = Boolean(f.left || f.right);
        if (seen !== hands) setHandsInView((hands = seen));
        if (seen && t - lastShot > 250) {
          keyframes.current.push(snapshot(video.current!));
          keyframes.current = keyframes.current.slice(-8);
          lastShot = t;
        }
        segmenter.push(f);
        requestAnimationFrame(loop);
      };
      loop();
    })().catch((e) =>
      setStatus(
        e?.name === "NotAllowedError"
          ? "The camera is blocked. Allow it from the camera icon in the address bar, then reload."
          : `The camera didn't start: ${e?.message ?? e}`,
      ),
    );

    return () => {
      stop = true;
      window.clearTimeout(flushTimer.current);
      (video.current?.srcObject as MediaStream | null)?.getTracks().forEach((t) => t.stop());
    };
  }, []);

  const teaching = teachLabel.trim().toUpperCase();
  const untaught = vocabulary !== undefined && vocabulary.length === 0;
  const hint = !ready
    ? status
    : teaching
      ? `Sign ${teaching} once, then rest your hands.`
      : untaught
        ? "No signs taught yet. Open Teach a sign below."
        : "Sign to the camera. Rest your hands to finish a sentence.";
  // The quiet line under the subtitle. Before the camera is ready, the hint above already says it.
  const detail = ready ? status : "";

  return (
    <section className="tile signer-tile" aria-label="The signer's camera">
      <div className={handsInView ? "camera hands" : "camera"}>
        <div className="stage">
          <video ref={video} muted playsInline className="mirror" />
          <canvas ref={canvas} className="overlay mirror" />
          <div className={teaching ? "name-tag teaching" : "name-tag"}>
            <span className="dot" aria-hidden="true" />
            {teaching ? `Teaching ${teaching}` : "Deaf signer · ASL"}
            <span className="sr-only">{handsInView ? ", hands in view" : ", no hands in view"}</span>
          </div>
        </div>
        <div className="subtitles" aria-live="polite">
          {sentence ? (
            <p className="said">{sentence}</p>
          ) : glosses.length ? (
            <p className="signs">
              {glosses.map((g, n) => (
                <span key={n} className={n === glosses.length - 1 ? "cur" : undefined}>
                  {g}
                </span>
              ))}
            </p>
          ) : (
            <p className="hint">{hint}</p>
          )}
          <p className="detail">{sentence && glosses.length ? glosses.join(" ") : detail}</p>
        </div>
      </div>
      <details className="teach">
        <summary>
          Teach a sign
          {vocabulary !== undefined && (
            <span className="known">
              {vocabulary.length === 1 ? "1 sign known" : `${vocabulary.length} signs known`}
            </span>
          )}
        </summary>
        <label className="field">
          Sign name
          <input
            value={teachLabel}
            onChange={(e) => setTeachLabel(e.target.value)}
            placeholder="HELLO"
            autoComplete="off"
            spellCheck={false}
          />
        </label>
        <p className="help">
          While a name is set, every sign you make is saved as an example of it. Three to five examples per sign
          work best. Clear the name to go back to reading signs.
        </p>
        <label className="check">
          <input type="checkbox" checked={speakLocally} onChange={(e) => setSpeakLocally(e.target.checked)} />
          Also read my sentences aloud on this device
        </label>
      </details>
    </section>
  );
}

function draw(c: HTMLCanvasElement, v: HTMLVideoElement, f: Frame) {
  c.width = v.videoWidth;
  c.height = v.videoHeight;
  const g = c.getContext("2d")!;
  g.clearRect(0, 0, c.width, c.height);
  for (const [hand, colour] of [[f.left, "#4ade80"], [f.right, "#4ade80"]] as const) {
    if (!hand) continue;
    g.fillStyle = colour;
    for (const [x, y] of hand) g.fillRect(x * c.width - 3, y * c.height - 3, 6, 6);
  }
}
